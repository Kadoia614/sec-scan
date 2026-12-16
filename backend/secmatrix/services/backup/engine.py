"""Full-system backup/restore engine.

A backup is a ``.tar.gz`` containing:

    manifest.json          metadata + per-model counts
    data/<Model>.json      Django-serialized rows (portable across DB engines),
                           augmented with natural-key lookups and relation hints
    media/<path>           every uploaded file referenced by an exported row
    secrets/.env           the server .env (sensitive keys redacted), optional

Import is two-phase: ``plan_import`` returns a conflict report (per model:
how many rows are new vs. updates) without touching the DB; ``apply_import``
re-runs the reconciliation inside a transaction and writes the data, remapping
every foreign key / many-to-many so references survive differing PKs between
the source and destination installs.

See ``spec.py`` and repo CLAUDE.md: new persistent data MUST be registered so it
flows through here.
"""

import json
import os
import shutil
import tarfile
import tempfile

from django.apps import apps
from django.conf import settings
from django.core import serializers
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models, transaction

from . import spec


# --------------------------------------------------------------------------- #
# Introspection helpers
# --------------------------------------------------------------------------- #

def _model(name):
    return apps.get_model("secmatrix", name)


def _relations(model):
    """Return (fks, m2ms, self_m2m, files) for a model, restricted to relations
    whose target lives in our own app (so e.g. User.groups -> auth.Group is
    ignored). ``fks`` items are (name, target_label, nullable)."""
    fks, m2ms, self_m2m, files = [], [], [], []
    for f in model._meta.get_fields():
        if isinstance(f, models.FileField):
            files.append(f.name)
        if isinstance(f, (models.ForeignKey, models.OneToOneField)) and f.concrete:
            fks.append((f.name, f.related_model.__name__, f.null))
        if isinstance(f, models.ManyToManyField):
            if f.related_model._meta.app_label != "secmatrix":
                continue
            if f.related_model is model:
                self_m2m.append(f.name)
            else:
                m2ms.append((f.name, f.related_model.__name__))
    return fks, m2ms, self_m2m, files


def _nat_lookup(obj):
    fn = spec.NAT_LOOKUP.get(obj.__class__.__name__)
    return fn(obj) if fn else None


def selected_models(sections):
    """Model names to process, in dependency order, for the chosen sections."""
    secs = set(sections)
    return [
        m for m in spec.MASTER_ORDER
        if m not in spec.EXCLUDED_MODELS
        and spec.SECTION_OF.get(m) in secs
    ]


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #

def _serialize_model(model, objs=None, sanitizer=None):
    """Serialize rows of ``model`` into our row dicts, and yield the set of media
    file paths referenced. Returns (rows, file_paths).

    ``objs`` lets a caller restrict the rows (e.g. a scoped per-pentest export);
    when None, every row is serialized. ``sanitizer`` is an optional
    ``fn(row, obj) -> None`` hook that may mutate a row in place before it is
    emitted (used to strip credentials from shared bundles)."""
    if objs is None:
        objs = list(model._base_manager.all())
    else:
        objs = list(objs)
    rows = []
    file_paths = set()
    if not objs:
        return rows, file_paths

    fks, m2ms, self_m2m, files = _relations(model)
    nat_fk = [n for (n, tgt, _) in fks if tgt in spec.NAT_LOOKUP]
    nat_m2m = [n for (n, tgt) in m2ms if tgt in spec.NAT_LOOKUP]
    all_m2m = [n for (n, _) in m2ms] + self_m2m

    serialized = serializers.serialize("python", objs)
    for obj, d in zip(objs, serialized):
        fields = dict(d["fields"])

        # Pull M2M out of fields; they are applied in a later pass.
        m2m = {}
        for name in all_m2m:
            if name in fields:
                m2m[name] = [str(x) for x in (fields.pop(name) or [])]

        # Natural-key hints so references resolve even across differing PKs.
        fk_nat = {}
        for name in nat_fk:
            target = getattr(obj, name, None)
            if target is not None:
                fk_nat[name] = _nat_lookup(target)
        m2m_nat = {}
        for name in nat_m2m:
            lk = {}
            for t in getattr(obj, name).all():
                lk[str(t.pk)] = _nat_lookup(t)
            if lk:
                m2m_nat[name] = lk

        file_map = {}
        for name in files:
            val = fields.get(name)
            if val:
                file_map[name] = val
                file_paths.add(val)

        row = {
            "pk": str(d["pk"]),
            "fields": fields,
            "natself": _nat_lookup(obj),
            "fk_nat": fk_nat,
            "m2m": m2m,
            "m2m_nat": m2m_nat,
            "files": file_map,
        }
        if sanitizer is not None:
            sanitizer(row, obj)
        rows.append(row)
    return rows, file_paths


def _export_secrets(tar):
    """Add the project-root .env to the tar as secrets/.env, redacting selected
    values. The JWE key material lives in secmatrix_data/.env (DATA_DIR) and is
    intentionally never included."""
    env_path = os.path.join(str(settings.BASE_DIR), ".env")
    if not os.path.isfile(env_path):
        return False
    out_lines = []
    with open(env_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            raw = line.rstrip("\n")
            stripped = raw.lstrip()
            if stripped and not stripped.startswith("#") and "=" in raw:
                key = raw.split("=", 1)[0].strip()
                if key in spec.REDACTED_ENV_KEYS:
                    out_lines.append(f"{key}=")
                    continue
            out_lines.append(raw)
    data = ("\n".join(out_lines) + "\n").encode("utf-8")
    info = tarfile.TarInfo("secrets/.env")
    info.size = len(data)
    import io
    tar.addfile(info, io.BytesIO(data))
    return True


def _write_bundle(models_to_do, out_path, manifest,
                  querysets=None, sanitizers=None, include_secrets=False):
    """Serialize ``models_to_do`` (in the given order) and write the .tar.gz.

    ``querysets`` maps a model name to the queryset of rows to export (any model
    not listed exports every row); ``sanitizers`` maps a model name to a
    ``fn(row, obj)`` hook. Both are used by the scoped per-pentest export.
    Returns the (mutated) manifest."""
    media_root = settings.MEDIA_ROOT
    manifest.setdefault("models", {})

    with tempfile.TemporaryDirectory() as tmp:
        data_dir = os.path.join(tmp, "data")
        os.makedirs(data_dir, exist_ok=True)
        all_files = set()

        for name in models_to_do:
            model = _model(name)
            objs = querysets.get(name) if querysets else None
            sanitizer = sanitizers.get(name) if sanitizers else None
            rows, files = _serialize_model(model, objs=objs, sanitizer=sanitizer)
            all_files |= files
            payload = {"model": name, "pk_field": model._meta.pk.name, "rows": rows}
            with open(os.path.join(data_dir, f"{name}.json"), "w", encoding="utf-8") as fh:
                json.dump(payload, fh, cls=DjangoJSONEncoder)
            manifest["models"][name] = {
                "section": spec.SECTION_OF.get(name),
                "count": len(rows),
            }

        with tarfile.open(out_path, "w:gz") as tar:
            # data files
            tar.add(data_dir, arcname="data")
            # media
            for rel in sorted(all_files):
                src = os.path.join(media_root, rel)
                if os.path.isfile(src):
                    tar.add(src, arcname=os.path.join("media", rel))
            # Branding (logo/favicon) lives outside MEDIA_ROOT, under
            # DATA_DIR/branding, and is referenced by UiSettings. Ship it only
            # when UiSettings travels (full backups) so a scoped per-pentest
            # export never overwrites the destination's own branding.
            if "UiSettings" in models_to_do:
                branding_dir = os.path.join(str(settings.DATA_DIR), "branding")
                if os.path.isdir(branding_dir):
                    for bname in sorted(os.listdir(branding_dir)):
                        bsrc = os.path.join(branding_dir, bname)
                        if os.path.isfile(bsrc):
                            tar.add(bsrc, arcname=os.path.join("branding", bname))
            # secrets
            if include_secrets:
                manifest["includes_secrets"] = _export_secrets(tar)
            # manifest last so it reflects includes_secrets
            manifest_bytes = json.dumps(manifest, cls=DjangoJSONEncoder, indent=2).encode("utf-8")
            info = tarfile.TarInfo("manifest.json")
            info.size = len(manifest_bytes)
            import io
            tar.addfile(info, io.BytesIO(manifest_bytes))
    return manifest


def export_bundle(sections, out_path):
    """Write a .tar.gz backup of the chosen sections to ``out_path``."""
    models_to_do = selected_models(sections)
    manifest = {
        "format_version": spec.FORMAT_VERSION,
        "system_version": getattr(settings, "VERSION", ""),
        "created_at": _now_iso(),
        "kind": "full",
        "sections": list(sections),
        "models": {},
        "includes_secrets": False,
    }
    return _write_bundle(models_to_do, out_path, manifest,
                         include_secrets="secrets" in sections)


# --------------------------------------------------------------------------- #
# Import
# --------------------------------------------------------------------------- #

def read_manifest(bundle_path):
    with tarfile.open(bundle_path, "r:gz") as tar:
        member = tar.getmember("manifest.json")
        return json.loads(tar.extractfile(member).read().decode("utf-8"))


def _extract(bundle_path, tmp):
    """Safely extract the bundle into ``tmp`` (guards against path traversal)."""
    with tarfile.open(bundle_path, "r:gz") as tar:
        base = os.path.realpath(tmp)
        for member in tar.getmembers():
            dest = os.path.realpath(os.path.join(tmp, member.name))
            if not (dest == base or dest.startswith(base + os.sep)):
                raise ValueError(f"Caminho inválido no backup: {member.name}")
        tar.extractall(tmp)


def _load_rows(tmp, name):
    path = os.path.join(tmp, "data", f"{name}.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _match_existing(model, row):
    label = model.__name__
    if label in spec.SINGLETONS:
        return model._base_manager.all().first()
    nk = row.get("natself")
    if nk:
        return model._base_manager.filter(**nk).first()
    return model._base_manager.filter(pk=row["pk"]).first()


def _plan(models_to_do, tmp):
    """Build pk_map (source pk -> destination pk) and per-model create/update
    counts, without writing. Processes in dependency order so natural-key
    matches that span a parent FK see the parent already in pk_map if needed."""
    pk_map = {}
    report = []
    rows_by_model = {}
    for name in models_to_do:
        payload = _load_rows(tmp, name)
        if payload is None:
            continue
        model = _model(name)
        rows = payload["rows"]
        rows_by_model[name] = rows
        creates = updates = 0
        for row in rows:
            existing = _match_existing(model, row)
            if existing is not None:
                pk_map[row["pk"]] = str(existing.pk)
                updates += 1
            else:
                pk_map[row["pk"]] = row["pk"]
                creates += 1
        report.append({
            "model": name,
            "section": spec.SECTION_OF.get(name),
            "incoming": len(rows),
            "create": creates,
            "update": updates,
        })
    return pk_map, report, rows_by_model


def import_blockers(manifest):
    """Conditions that must be resolved before an import may be applied.

    Reference catalogs (frameworks) are reconciled by natural key, so a scoped
    per-pentest bundle deliberately omits them. If the bundle carries no
    framework catalog AND the destination has none either, every framework link
    in the imported tests would be silently dropped — block the import and tell
    the admin to ingest the frameworks (MITRE ATT&CK / OWASP) first."""
    blockers = []
    sections = set(manifest.get("sections") or [])
    if "frameworks" not in sections:
        Framework = _model("Framework")
        if Framework._base_manager.count() == 0:
            blockers.append({
                "code": "no_frameworks",
                "message": (
                    "Este pacote não inclui os frameworks de referência (MITRE "
                    "ATT&CK / OWASP) e nenhum framework está cadastrado neste "
                    "ambiente. Faça a ingestão dos frameworks antes de restaurar "
                    "este pacote — caso contrário os vínculos de framework dos "
                    "testes (técnicas, táticas e itens OWASP) serão perdidos."
                ),
            })
    return blockers


def plan_import(bundle_path, sections, progress=None):
    """Dry run: return {manifest, report, warnings} describing what an import of
    the chosen sections would create vs. update. No DB writes.

    ``progress(stage)`` — optional callback invoked with the current stage
    ("extracting", "analysing") so a caller can report sub-progress."""
    def _emit(stage):
        if progress:
            try:
                progress(stage)
            except Exception:
                pass
    manifest = read_manifest(bundle_path)
    available = set(manifest.get("sections", []))
    chosen = [s for s in sections if s in available]
    models_to_do = selected_models(chosen)
    warnings = []
    if manifest.get("format_version", 1) > spec.FORMAT_VERSION:
        warnings.append(
            "Este backup foi gerado por uma versão mais recente do sistema "
            f"(formato v{manifest.get('format_version')} > v{spec.FORMAT_VERSION}). "
            "A restauração pode ser incompleta.")
    for s in sections:
        if s not in available:
            warnings.append(f"Seção '{s}' não está presente neste backup e será ignorada.")
    with tempfile.TemporaryDirectory() as tmp:
        _emit("extracting")
        _extract(bundle_path, tmp)
        _emit("analysing")
        _, report, _ = _plan(models_to_do, tmp)
    report = [r for r in report if r["incoming"]]
    return {
        "manifest": manifest,
        "sections": chosen,
        "report": report,
        "warnings": warnings,
        "blockers": import_blockers(manifest),
        "includes_secrets": "secrets" in chosen and manifest.get("includes_secrets"),
    }


def _resolve_ref(src, target_model, nat_hint, pk_map):
    """Resolve a source PK to a destination PK: in-bundle remap, then same-UUID,
    then natural key. Returns dest pk string or None."""
    if src is None:
        return None
    src = str(src)
    if src in pk_map:
        return pk_map[src]
    if target_model._base_manager.filter(pk=src).exists():
        return src
    if nat_hint:
        obj = target_model._base_manager.filter(**nat_hint).first()
        if obj is not None:
            return str(obj.pk)
    return None


def _reconcile_single_default_theme(prev_default_pk, summary):
    """Enforce ReportTheme's "exactly one default" invariant after an import.

    The import writes rows via the raw deserializer, which bypasses
    ``ReportTheme.save()`` (where the single-default rule normally lives), so an
    import can leave zero or several themes flagged ``is_default``. Keep exactly
    one: the install's previous default if it still exists (an import must not
    silently change the global default), otherwise the oldest theme."""
    ReportTheme = _model("ReportTheme")
    mgr = ReportTheme._base_manager
    defaults = list(mgr.filter(is_default=True).values_list("pk", flat=True))
    keep = None
    if prev_default_pk and mgr.filter(pk=prev_default_pk).exists():
        keep = prev_default_pk
    elif defaults:
        keep = str(mgr.filter(is_default=True).order_by("created")
                   .values_list("pk", flat=True).first())
    else:
        oldest = mgr.order_by("created").values_list("pk", flat=True).first()
        keep = str(oldest) if oldest else None
    if keep is None:
        return
    mgr.filter(is_default=True).exclude(pk=keep).update(is_default=False)
    mgr.filter(pk=keep).update(is_default=True)
    if len([d for d in defaults if str(d) != str(keep)]) > 0:
        summary.setdefault("warnings", []).append(
            "Mais de um tema de relatório ficou marcado como padrão após a "
            "importação; mantido apenas um.")


def apply_import(bundle_path, sections, progress=None):
    """Apply the import transactionally. Returns a summary dict.

    ``progress(stage)`` — optional callback invoked with the current stage
    ("extracting", "importing", "finishing") for sub-progress reporting."""
    def _emit(stage):
        if progress:
            try:
                progress(stage)
            except Exception:
                pass
    manifest = read_manifest(bundle_path)
    available = set(manifest.get("sections", []))
    chosen = [s for s in sections if s in available]
    models_to_do = selected_models(chosen)
    # Models a (scoped/shared) bundle marks create-only: a row that already
    # exists on this install is never overwritten — its FK is remapped to the
    # existing row and the incoming values are dropped. Used for placeholder
    # users in a per-pentest export so an import never clobbers a real account's
    # password, MFA secret or admin flags.
    create_only = set(manifest.get("create_only") or [])

    summary = {"created": 0, "updated": 0, "skipped": 0, "kept": 0,
               "models": {}, "warnings": [], "media_restored": 0,
               "branding_restored": 0, "secrets_restored": False}

    # Remember the install's current default theme so an import never silently
    # changes (or multiplies) the global default (see reconciliation below).
    prev_default_theme_pk = None
    if "ReportTheme" in models_to_do:
        pk = _model("ReportTheme")._base_manager.filter(
            is_default=True).values_list("pk", flat=True).first()
        prev_default_theme_pk = str(pk) if pk else None

    with tempfile.TemporaryDirectory() as tmp:
        _emit("extracting")
        _extract(bundle_path, tmp)
        _emit("importing")
        pk_map, report, rows_by_model = _plan(models_to_do, tmp)

        with transaction.atomic():
            # PASS B: write scalar + FK fields (M2M deferred).
            for name in models_to_do:
                rows = rows_by_model.get(name)
                if not rows:
                    continue
                model = _model(name)
                fks, _m2ms, _self, _files = _relations(model)
                fk_meta = {n: (_model(tgt), null) for (n, tgt, null) in fks}
                created = updated = skipped = kept = 0
                for row in rows:
                    dest_pk = pk_map[row["pk"]]
                    existed = model._base_manager.filter(pk=dest_pk).exists()
                    # Create-only: keep the existing row untouched (FKs already
                    # remapped to it via pk_map), skip writing.
                    if existed and name in create_only:
                        kept += 1
                        summary["kept"] += 1
                        continue
                    fields = dict(row["fields"])
                    bad = False
                    for fname, (tmodel, nullable) in fk_meta.items():
                        if fname not in fields:
                            continue
                        resolved = _resolve_ref(
                            fields[fname], tmodel,
                            row.get("fk_nat", {}).get(fname), pk_map)
                        if resolved is None and fields[fname] is not None and not nullable:
                            bad = True
                            break
                        fields[fname] = resolved
                    if bad:
                        skipped += 1
                        summary["skipped"] += 1
                        continue
                    d = {"model": f"secmatrix.{name.lower()}", "pk": dest_pk, "fields": fields}
                    obj = list(serializers.deserialize("python", [d]))[0]
                    obj.save()
                    if existed:
                        updated += 1
                        summary["updated"] += 1
                    else:
                        created += 1
                        summary["created"] += 1
                summary["models"][name] = {"created": created, "updated": updated,
                                           "skipped": skipped, "kept": kept}

            # PASS C: many-to-many (incl. self references).
            for name in models_to_do:
                rows = rows_by_model.get(name)
                if not rows:
                    continue
                model = _model(name)
                _fks, m2ms, self_m2m, _files = _relations(model)
                m2m_target = {n: _model(tgt) for (n, tgt) in m2ms}
                for sm in self_m2m:
                    m2m_target[sm] = model
                if not m2m_target:
                    continue
                for row in rows:
                    if not row.get("m2m"):
                        continue
                    dest_pk = pk_map[row["pk"]]
                    inst = model._base_manager.filter(pk=dest_pk).first()
                    if inst is None:
                        continue
                    for mname, srcs in row["m2m"].items():
                        tmodel = m2m_target.get(mname)
                        if tmodel is None:
                            continue
                        hints = row.get("m2m_nat", {}).get(mname, {})
                        dest_ids = []
                        for s in srcs:
                            r = _resolve_ref(s, tmodel, hints.get(str(s)), pk_map)
                            if r is not None:
                                dest_ids.append(r)
                        getattr(inst, mname).set(dest_ids)

            # Keep ReportTheme's single-default invariant (the raw deserializer
            # bypasses the model's save(), which normally enforces it).
            if "ReportTheme" in models_to_do:
                _reconcile_single_default_theme(prev_default_theme_pk, summary)

            # Media files.
            _emit("finishing")
            media_src = os.path.join(tmp, "media")
            if os.path.isdir(media_src):
                summary["media_restored"] = _restore_media(media_src, settings.MEDIA_ROOT)

            # Branding (logo/favicon), restored alongside the settings section
            # into DATA_DIR/branding (where the branding endpoints serve from).
            brand_src = os.path.join(tmp, "branding")
            if "settings" in chosen and os.path.isdir(brand_src):
                summary["branding_restored"] = _restore_branding(brand_src)

            # Secrets (.env merge into the project-root .env).
            if "secrets" in chosen:
                env_in = os.path.join(tmp, "secrets", ".env")
                if os.path.isfile(env_in):
                    try:
                        _merge_env(env_in, os.path.join(str(settings.BASE_DIR), ".env"))
                        summary["secrets_restored"] = True
                    except OSError:
                        summary["warnings"].append(
                            "Não foi possível gravar o .env (somente leitura).")

    return summary


def _restore_media(media_src, media_root):
    count = 0
    for root, _dirs, files in os.walk(media_src):
        rel_dir = os.path.relpath(root, media_src)
        dest_dir = os.path.join(media_root, "" if rel_dir == "." else rel_dir)
        os.makedirs(dest_dir, exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(root, f), os.path.join(dest_dir, f))
            count += 1
    return count


def _restore_branding(brand_src):
    """Copy bundled branding files (logo/favicon) into DATA_DIR/branding."""
    dest = os.path.join(str(settings.DATA_DIR), "branding")
    os.makedirs(dest, exist_ok=True)
    count = 0
    for name in os.listdir(brand_src):
        s = os.path.join(brand_src, name)
        if os.path.isfile(s):
            shutil.copy2(s, os.path.join(dest, name))
            count += 1
    return count


def _merge_env(src_env, dest_env):
    """Merge keys from the bundle .env into the live .env, preserving lines the
    bundle does not mention. Redacted (blank) values never overwrite a real one."""
    incoming = {}
    with open(src_env, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            incoming[k.strip()] = v.rstrip("\n")

    existing_lines = []
    seen = set()
    if os.path.isfile(dest_env):
        with open(dest_env, "r", encoding="utf-8", errors="replace") as fh:
            existing_lines = fh.read().splitlines()

    out = []
    for line in existing_lines:
        s = line.strip()
        if s and not s.startswith("#") and "=" in line:
            k = line.split("=", 1)[0].strip()
            if k in incoming:
                v = incoming[k]
                if k in spec.REDACTED_ENV_KEYS and v.strip() == "":
                    out.append(line)  # keep existing secret
                else:
                    out.append(f"{k}={v}")
                seen.add(k)
                continue
        out.append(line)
    # Append new keys not already present.
    for k, v in incoming.items():
        if k in seen:
            continue
        if k in spec.REDACTED_ENV_KEYS and v.strip() == "":
            continue
        out.append(f"{k}={v}")

    with open(dest_env, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


def _now_iso():
    from django.utils import timezone
    return timezone.now().isoformat()
