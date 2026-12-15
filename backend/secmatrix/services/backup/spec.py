"""Declarative description of what the backup/restore engine covers.

RULE (see repo CLAUDE.md): every new persistent model/field/file location MUST
be registered here so it is carried by backup/restore. If you add a model, add
it to a section below (and, if it is reference data ingested per-install, give it
a natural key in ``NATURAL_KEYS``).

Everything is introspected from the models at runtime (fields, FKs, M2Ms, file
fields); this module only declares *grouping*, *ordering* and *identity*.
"""

# ---------------------------------------------------------------------------
# Sections the user can pick in the UI. Order within a section is informational;
# the engine always writes/reads in MASTER_ORDER (full dependency order) so FK
# targets exist before their referrers, across sections.
# ---------------------------------------------------------------------------

SECTIONS = [
    {
        "key": "users",
        "label": "Usuários",
        "description": "Usuários, com hash de senha, segredo MFA e tokens (PAT).",
        "models": ["User", "PersonalAccessToken"],
    },
    {
        "key": "settings",
        "label": "Configurações",
        "description": "Configurações gerais, política de senha, ChatGPT, "
                       "tipos de teste e ferramentas de detecção.",
        "models": ["UiSettings", "PasswordPolicy", "ChatGPTSettings",
                   "PentestType", "DetectionTool"],
    },
    {
        "key": "themes",
        "label": "Temas de Relatório",
        "description": "Temas de relatório PDF (cores, capa, cabeçalho/rodapé).",
        "models": ["ReportTheme"],
    },
    {
        "key": "pptx_templates",
        "label": "Templates PPTX",
        "description": "Templates PPTX e seus mapeamentos de layout/placeholder.",
        "models": ["PptxTemplate", "PptxSlideLayout",
                   "PptxComponentMapping", "PptxPlaceholderMapping"],
    },
    {
        "key": "companies",
        "label": "Empresas",
        "description": "Empresas, membros e políticas de senha por empresa.",
        "models": ["Company", "CompanyMember", "CompanyPasswordPolicy"],
    },
    {
        "key": "frameworks",
        "label": "Frameworks de referência",
        "description": "Catálogos MITRE ATT&CK e OWASP. Itens de mesmo nome em "
                       "destinos diferentes são reconciliados pela chave natural.",
        "models": ["Framework", "MitreTactic", "MitreTechnique",
                   "MitreMitigation", "MitreGroup", "MitreSoftware",
                   "MitreDataSource", "MitreDataComponent",
                   "OwaspItem", "OwaspTestGuide"],
    },
    {
        "key": "tests",
        "label": "Testes",
        "description": "Testes e todo o seu conteúdo: atividades, evidências, "
                       "detecções/respostas, retestes, relatórios gerados, escopo, "
                       "cronograma e requisitos.",
        "models": ["Pentest", "PentestMember", "TacticalPosition", "Activity",
                   "ActivityEvidence", "ActivityShare", "Retest", "Report",
                   "RetestActivity", "RetestEvidence", "DetectionLog",
                   "ResponseLog", "DetectionEvidence", "RefutedDetection",
                   "PentestRequirement", "PentestScope", "PentestScheduleItem"],
    },
    {
        "key": "secrets",
        "label": "Segredos de infraestrutura (.env)",
        "description": "Arquivo .env do servidor (SMTP, OIDC, URLs, etc.). "
                       "A chave privada JWE NÃO é incluída; SECRET_KEY, "
                       "EMAIL_HOST_PASSWORD e OIDC_CLIENT_SECRET são ofuscados "
                       "(o destino mantém os seus). Bundle sensível.",
        "models": [],  # file-based, handled specially
        "sensitive": True,
    },
]

# Full dependency order (parents before children), derived from model
# introspection. The engine filters this to the selected models.
MASTER_ORDER = [
    "ReportTheme", "Company", "User", "CompanyMember", "PasswordPolicy",
    "CompanyPasswordPolicy", "UiSettings", "Framework", "MitreTactic",
    "MitreTechnique", "MitreMitigation", "MitreGroup", "MitreSoftware",
    "MitreDataSource", "MitreDataComponent", "OwaspItem", "OwaspTestGuide",
    "PentestType", "Pentest", "PentestMember", "TacticalPosition", "Activity",
    "ActivityEvidence", "ActivityShare", "Retest", "PptxTemplate", "Report",
    "RetestActivity", "RetestEvidence", "DetectionTool", "DetectionLog",
    "ResponseLog", "DetectionEvidence", "RefutedDetection", "PentestRequirement",
    "PentestScope", "PentestScheduleItem", "ChatGPTSettings",
    "PersonalAccessToken", "PptxSlideLayout", "PptxComponentMapping",
    "PptxPlaceholderMapping",
]

# Transient/derived/operational data that is never exported (regenerated,
# ephemeral, or itself a backup artifact).
EXCLUDED_MODELS = {"PentestStats", "PentestHistory", "DownloadToken", "BackupArchive"}

# model name -> section key
SECTION_OF = {m: s["key"] for s in SECTIONS for m in s["models"]}

# ---------------------------------------------------------------------------
# Natural keys: how to recognise "the same item" on a different install, where
# the row carries a fresh UUID per install (reference catalogs, users, seeded
# config). Values are Django ORM filter kwargs built from a live instance, so
# FK-based keys use spanning lookups (``framework__slug``) and match regardless
# of the target install's PKs. Models absent here are matched by their UUID PK
# (UUIDs are globally unique, so an equal UUID *is* the same row).
# ---------------------------------------------------------------------------

def _mitre(o):
    return {"mitre_id": o.mitre_id}


NAT_LOOKUP = {
    "User": lambda o: {"email": o.email},
    "Framework": lambda o: {"slug": o.slug},
    "PentestType": lambda o: {"slug": o.slug},
    "DetectionTool": lambda o: {"name": o.name},
    "MitreTactic": _mitre,
    "MitreTechnique": _mitre,
    "MitreMitigation": _mitre,
    "MitreGroup": _mitre,
    "MitreSoftware": _mitre,
    "MitreDataSource": _mitre,
    "MitreDataComponent": lambda o: {
        "data_source__mitre_id": o.data_source.mitre_id, "name": o.name,
    },
    "OwaspItem": lambda o: {
        "framework__slug": o.framework.slug, "owasp_id": o.owasp_id,
    },
    "OwaspTestGuide": lambda o: {
        "owasp_item__framework__slug": o.owasp_item.framework.slug,
        "owasp_item__owasp_id": o.owasp_item.owasp_id,
        "test_id": o.test_id,
    },
}

# Singletons-by-convention: at most one live row; always reconcile onto the
# existing one regardless of UUID.
SINGLETONS = {"UiSettings", "PasswordPolicy", "ChatGPTSettings"}

# ---------------------------------------------------------------------------
# Secrets (.env) handling.
# ---------------------------------------------------------------------------

# .env keys whose VALUES are redacted (blanked) in the bundle.
REDACTED_ENV_KEYS = {"SECRET_KEY", "EMAIL_HOST_PASSWORD", "OIDC_CLIENT_SECRET"}

# The JWE private key file is never bundled.
EXCLUDED_SECRET_FILES = {"rsa_private.pem"}

FORMAT_VERSION = 1
