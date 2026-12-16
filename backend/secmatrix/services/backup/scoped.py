"""Scoped per-pentest export.

Produces a backup bundle containing a single pentest and everything needed to
summarise it elsewhere: its company, its full content (members, tactical
positions, activities + evidences + shares, retests + evidences, Blue/Purple
Team detections/responses/detection-evidences/refutations, requirements, scope,
schedule), the report theme and PPTX templates it uses, and every report file
already generated for it.

It reuses the full-system engine (``engine._write_bundle``) but restricts each
model's rows to the ones tied to the pentest, so the bundle is importable with
the ordinary restore flow. Two deliberate differences from a full backup make
the bundle safe to hand to another team / install:

* Reference catalogs (MITRE / OWASP / Framework) are **not** included — the
  rows carry natural-key hints and are reconciled against the destination's own
  catalog on import (see ``spec.NAT_LOOKUP``).
* Referenced users are exported as **placeholders** — name + email only, with no
  password, MFA secret or privilege flags — and marked *create-only* in the
  manifest, so importing never creates a usable login and never overwrites an
  existing account on the destination.
"""

from collections import OrderedDict

from django.conf import settings
from django.db import models

from . import engine, spec

# Models carried by a scoped bundle, each with a queryset builder that limits
# rows to a single pentest. ``User`` is appended dynamically (the referenced
# set is derived from the other querysets). Order is irrelevant here — the
# engine always writes/reads in spec.MASTER_ORDER.
_PENTEST = "pentest"
_COMPANY = "company"


def _qs(name):
    return engine._model(name)._base_manager


def pentest_querysets(pentest):
    """Return ``OrderedDict{model_name: queryset}`` of exactly the rows that
    belong to ``pentest`` (plus its company, theme, templates and reports)."""
    P = pentest.pk
    company_id = pentest.company_id
    theme_id = pentest.company.report_theme_id if pentest.company_id else None

    qs = OrderedDict()

    # Company + the theme/policies/members it carries. Ship the company's PDF
    # theme only when it is a *custom* theme. If the company inherits the global
    # default (no theme, or a pointer to this install's default), do NOT ship it:
    # the destination already has its own default, and shipping it would create a
    # duplicate "Default" theme and a second row flagged is_default on import.
    if theme_id:
        theme_qs = _qs("ReportTheme").filter(pk=theme_id, is_default=False)
        if theme_qs.exists():
            qs["ReportTheme"] = theme_qs
    if company_id:
        qs["Company"] = _qs("Company").filter(pk=company_id)
        qs["CompanyMember"] = _qs("CompanyMember").filter(company_id=company_id)
        qs["CompanyPasswordPolicy"] = _qs("CompanyPasswordPolicy").filter(company_id=company_id)

    # The pentest's type (reconciled by slug on import; its framework M2M by
    # framework slug).
    if pentest.pentest_type_id:
        qs["PentestType"] = _qs("PentestType").filter(pk=pentest.pentest_type_id)

    # The pentest and all of its content.
    qs["Pentest"] = _qs("Pentest").filter(pk=P)
    qs["PentestMember"] = _qs("PentestMember").filter(pentest_id=P)
    qs["TacticalPosition"] = _qs("TacticalPosition").filter(pentest_id=P)
    qs["Activity"] = _qs("Activity").filter(pentest_id=P)
    qs["ActivityEvidence"] = _qs("ActivityEvidence").filter(activity__pentest_id=P)
    qs["ActivityShare"] = _qs("ActivityShare").filter(activity__pentest_id=P)
    qs["Retest"] = _qs("Retest").filter(pentest_id=P)
    qs["RetestActivity"] = _qs("RetestActivity").filter(retest__pentest_id=P)
    qs["RetestEvidence"] = _qs("RetestEvidence").filter(
        retest_activity__retest__pentest_id=P)

    # Blue / Purple Team.
    qs["DetectionLog"] = _qs("DetectionLog").filter(pentest_id=P)
    qs["ResponseLog"] = _qs("ResponseLog").filter(detection__pentest_id=P)
    qs["DetectionEvidence"] = _qs("DetectionEvidence").filter(
        models.Q(detection__pentest_id=P) | models.Q(response__detection__pentest_id=P)
    ).distinct()
    qs["RefutedDetection"] = _qs("RefutedDetection").filter(pentest_id=P)
    # Detection tools referenced by this pentest's detections (reconciled by
    # name on import; unresolved ones are simply dropped from the M2M).
    qs["DetectionTool"] = _qs("DetectionTool").filter(detection_logs__pentest_id=P).distinct()

    # Planning content.
    qs["PentestRequirement"] = _qs("PentestRequirement").filter(pentest_id=P)
    qs["PentestScope"] = _qs("PentestScope").filter(pentest_id=P)
    qs["PentestScheduleItem"] = _qs("PentestScheduleItem").filter(pentest_id=P)

    # Generated reports + the PPTX templates they used.
    reports = _qs("Report").filter(pentest_id=P)
    qs["Report"] = reports
    template_ids = list(
        reports.exclude(pptx_template=None)
        .values_list("pptx_template_id", flat=True).distinct()
    )
    if template_ids:
        qs["PptxTemplate"] = _qs("PptxTemplate").filter(pk__in=template_ids)
        qs["PptxSlideLayout"] = _qs("PptxSlideLayout").filter(template_id__in=template_ids)
        qs["PptxComponentMapping"] = _qs("PptxComponentMapping").filter(
            template_id__in=template_ids)
        qs["PptxPlaceholderMapping"] = _qs("PptxPlaceholderMapping").filter(
            component_mapping__template_id__in=template_ids)

    # Users referenced anywhere above, as placeholders.
    user_ids = _referenced_user_ids(qs)
    if user_ids:
        User = engine._model("User")
        qs["User"] = User._base_manager.filter(pk__in=user_ids)

    return qs


def _referenced_user_ids(querysets):
    """Collect every user PK referenced by a FK/O2O from any row in
    ``querysets`` (introspected, so new user FKs are picked up automatically)."""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    ids = set()
    for name, qs in querysets.items():
        model = qs.model
        for f in model._meta.get_fields():
            if isinstance(f, (models.ForeignKey, models.OneToOneField)) and f.concrete \
                    and f.related_model is User:
                ids |= set(
                    qs.exclude(**{f.name: None}).values_list(f.attname, flat=True)
                )
    return ids


# Fields neutralised on every exported user so a shared bundle never carries a
# credential or a privilege. ``otp_key`` is regenerated by ``User.save`` on the
# destination; ``password`` is replaced by an explicitly *unusable* hash so the
# placeholder can never authenticate (``has_usable_password()`` is False).
_USER_REDACT = {
    "otp_key": "",
    "is_admin": False,
    "is_superuser": False,
    "is_staff": False,
    "last_login": None,
    "change_password_next_login": False,
}


def _sanitize_user(row, obj):
    from django.contrib.auth.hashers import make_password
    if "password" in row["fields"]:
        row["fields"]["password"] = make_password(None)  # unusable hash
    for key, value in _USER_REDACT.items():
        if key in row["fields"]:
            row["fields"][key] = value


def _sanitize_theme(row, obj):
    """A shared bundle's report theme must never claim the destination's global
    default slot. The import deserializer bypasses ``ReportTheme.save()`` (which
    keeps a single default), so a theme arriving with ``is_default=True`` would
    silently create a second default. Import it as a normal, selectable theme."""
    if "is_default" in row["fields"]:
        row["fields"]["is_default"] = False


def export_pentest_bundle(pentest, out_path):
    """Write a scoped .tar.gz for ``pentest`` to ``out_path``; return the manifest."""
    querysets = pentest_querysets(pentest)
    # Write in full dependency order, limited to the models we actually carry.
    present = set(querysets.keys())
    models_to_do = [m for m in spec.MASTER_ORDER if m in present]

    manifest = {
        "format_version": spec.FORMAT_VERSION,
        "system_version": getattr(settings, "VERSION", ""),
        "created_at": engine._now_iso(),
        "kind": "pentest",
        "pentest": {
            "id": str(pentest.pk),
            "name": pentest.name,
            "company": pentest.company.name if pentest.company_id else "",
        },
        # Sections the bundle populates, so the restore flow picks them up.
        # "users" carries the placeholder user rows (create-only); the catalog
        # sections (frameworks) are intentionally absent and reconciled by key.
        "sections": ["users", "themes", "pptx_templates", "companies",
                     "settings", "tests"],
        "create_only": ["User"],
        "models": {},
        "includes_secrets": False,
    }

    return engine._write_bundle(
        models_to_do, out_path, manifest,
        querysets=querysets,
        sanitizers={"User": _sanitize_user, "ReportTheme": _sanitize_theme},
        include_secrets=False,
    )
