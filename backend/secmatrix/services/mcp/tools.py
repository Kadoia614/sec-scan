"""MCP tool registry.

Each tool is a thin wrapper over an existing DRF API view (see dispatch.py):
the same URL, serializers, permissions and business rules the REST API already
enforces. Nothing here re-implements logic — adding a tool means pointing at a
view. This is deliberate (see the project rule in CLAUDE.md): the MCP surface
must stay a projection of the API so the two can never drift or disagree.

ONLY these resources are exposed (by product decision):
  - Empresas (companies)
  - Testes (pentests)
  - Apontamentos (activities + evidence listing)
  - Tipos de teste (pentest types)
  - Relatórios (reports, incl. PDF/PPTX download)
  - Frameworks (read-only)
  - Temas de relatório (read-only)

Never exposed: user management, ChatGPT settings, backup, PPTX templates,
detections, scope/schedule/requirements/retests. If it is not in TOOLS, MCP
cannot reach it.

Tool fields:
  name        unique MCP tool name
  title       short human label
  description one line shown to the agent
  access      'read' | 'write'  (write tools require a read+write PAT)
  view        dotted path to the DRF view class
  method      http method to invoke on it
  path        URL template; {url_name} placeholders filled from path_params
  path_params list of [arg_name, url_kwarg] — arg_name is what the agent sends,
              url_kwarg is the view keyword argument / template placeholder
  body        'json' for write tools that take a free-form `data` object
  query       True for read tools that accept an optional `query` object
  binary      True if the view returns a file (handled specially; base64 out)
"""

# Reusable JSON-schema fragments -------------------------------------------

_ID = {"type": "string", "description": "UUID"}
_QUERY = {
    "type": "object",
    "description": "Optional query-string filters, passed through to the API.",
    "additionalProperties": True,
}


def _data(required, desc):
    return {
        "type": "object",
        "description": desc + " Fields match the REST API body for this "
        "resource; the API serializer validates them and returns any errors.",
        "additionalProperties": True,
    }


TOOLS = [
    # ---- Empresas --------------------------------------------------------
    {
        "name": "companies_list", "title": "Listar empresas", "access": "read",
        "description": "Lista as empresas às quais o usuário tem acesso.",
        "view": "secmatrix.views.company.CompanyListCreateView",
        "method": "get", "path": "/api/companies/", "query": True,
    },
    {
        "name": "company_get", "title": "Obter empresa", "access": "read",
        "description": "Detalha uma empresa pelo id.",
        "view": "secmatrix.views.company.CompanyDetailView",
        "method": "get", "path": "/api/companies/{pk}/",
        "path_params": [["company_id", "pk"]],
    },
    {
        "name": "company_create", "title": "Criar empresa", "access": "write",
        "description": "Cria uma empresa.",
        "view": "secmatrix.views.company.CompanyListCreateView",
        "method": "post", "path": "/api/companies/", "body": "json",
    },
    {
        "name": "company_update", "title": "Atualizar empresa", "access": "write",
        "description": "Atualiza uma empresa existente.",
        "view": "secmatrix.views.company.CompanyDetailView",
        "method": "put", "path": "/api/companies/{pk}/",
        "path_params": [["company_id", "pk"]], "body": "json",
    },
    {
        "name": "company_delete", "title": "Excluir empresa", "access": "write",
        "description": "Exclui uma empresa.",
        "view": "secmatrix.views.company.CompanyDetailView",
        "method": "delete", "path": "/api/companies/{pk}/",
        "path_params": [["company_id", "pk"]],
    },

    # ---- Testes (pentests) ----------------------------------------------
    {
        "name": "pentests_list", "title": "Listar testes", "access": "read",
        "description": "Lista os testes de invasão acessíveis ao usuário.",
        "view": "secmatrix.views.pentest.PentestListCreateView",
        "method": "get", "path": "/api/pentests/", "query": True,
    },
    {
        "name": "pentest_get", "title": "Obter teste", "access": "read",
        "description": "Detalha um teste pelo id.",
        "view": "secmatrix.views.pentest.PentestDetailView",
        "method": "get", "path": "/api/pentests/{pk}/",
        "path_params": [["pentest_id", "pk"]],
    },
    {
        "name": "pentest_dashboard", "title": "Dashboard do teste", "access": "read",
        "description": "Estatísticas e indicadores consolidados do teste.",
        "view": "secmatrix.views.dashboard.PentestDashboardView",
        "method": "get", "path": "/api/pentests/{pk}/dashboard/",
        "path_params": [["pentest_id", "pk"]],
    },
    {
        "name": "pentest_create", "title": "Criar teste", "access": "write",
        "description": "Cria um teste de invasão.",
        "view": "secmatrix.views.pentest.PentestListCreateView",
        "method": "post", "path": "/api/pentests/", "body": "json",
    },
    {
        "name": "pentest_update", "title": "Atualizar teste", "access": "write",
        "description": "Atualiza um teste existente.",
        "view": "secmatrix.views.pentest.PentestDetailView",
        "method": "put", "path": "/api/pentests/{pk}/",
        "path_params": [["pentest_id", "pk"]], "body": "json",
    },
    {
        "name": "pentest_delete", "title": "Excluir teste", "access": "write",
        "description": "Exclui um teste.",
        "view": "secmatrix.views.pentest.PentestDetailView",
        "method": "delete", "path": "/api/pentests/{pk}/",
        "path_params": [["pentest_id", "pk"]],
    },
    {
        "name": "pentest_close_reopen", "title": "Fechar/reabrir teste",
        "access": "write",
        "description": "Fecha ou reabre um teste (corpo define a ação).",
        "view": "secmatrix.views.pentest.PentestCloseReopenView",
        "method": "post", "path": "/api/pentests/{pk}/close-reopen/",
        "path_params": [["pentest_id", "pk"]], "body": "json",
    },

    # ---- Apontamentos (activities) --------------------------------------
    {
        "name": "activities_list", "title": "Listar apontamentos", "access": "read",
        "description": "Lista os apontamentos (atividades) de um teste.",
        "view": "secmatrix.views.activity.ActivityListCreateView",
        "method": "get", "path": "/api/pentests/{pk}/activities/",
        "path_params": [["pentest_id", "pk"]], "query": True,
    },
    {
        "name": "activity_get", "title": "Obter apontamento", "access": "read",
        "description": "Detalha um apontamento de um teste.",
        "view": "secmatrix.views.activity.ActivityDetailView",
        "method": "get", "path": "/api/pentests/{pk}/activities/{activity_pk}/",
        "path_params": [["pentest_id", "pk"], ["activity_id", "activity_pk"]],
    },
    {
        "name": "activity_evidences_list", "title": "Listar evidências",
        "access": "read",
        "description": "Lista as evidências de um apontamento.",
        "view": "secmatrix.views.activity.ActivityEvidenceListCreateView",
        "method": "get",
        "path": "/api/pentests/{pk}/activities/{activity_pk}/evidences/",
        "path_params": [["pentest_id", "pk"], ["activity_id", "activity_pk"]],
    },
    {
        "name": "activity_create", "title": "Criar apontamento", "access": "write",
        "description": "Cria um apontamento em um teste.",
        "view": "secmatrix.views.activity.ActivityListCreateView",
        "method": "post", "path": "/api/pentests/{pk}/activities/",
        "path_params": [["pentest_id", "pk"]], "body": "json",
    },
    {
        "name": "activity_update", "title": "Atualizar apontamento",
        "access": "write",
        "description": "Atualiza parcialmente um apontamento.",
        "view": "secmatrix.views.activity.ActivityDetailView",
        "method": "patch", "path": "/api/pentests/{pk}/activities/{activity_pk}/",
        "path_params": [["pentest_id", "pk"], ["activity_id", "activity_pk"]],
        "body": "json",
    },
    {
        "name": "activity_delete", "title": "Excluir apontamento",
        "access": "write",
        "description": "Exclui um apontamento.",
        "view": "secmatrix.views.activity.ActivityDetailView",
        "method": "delete", "path": "/api/pentests/{pk}/activities/{activity_pk}/",
        "path_params": [["pentest_id", "pk"], ["activity_id", "activity_pk"]],
    },
    {
        "name": "activity_clone", "title": "Clonar apontamento", "access": "write",
        "description": "Clona um apontamento (corpo define o destino).",
        "view": "secmatrix.views.activity.ActivityCloneView",
        "method": "post",
        "path": "/api/pentests/{pk}/activities/{activity_pk}/clone/",
        "path_params": [["pentest_id", "pk"], ["activity_id", "activity_pk"]],
        "body": "json",
    },

    # ---- Tipos de teste --------------------------------------------------
    {
        "name": "pentest_types_list", "title": "Listar tipos de teste",
        "access": "read",
        "description": "Lista os tipos de teste e seus frameworks associados.",
        "view": "secmatrix.views.pentest_type.PentestTypeListCreateView",
        "method": "get", "path": "/api/pentest-types/", "query": True,
    },
    {
        "name": "pentest_type_get", "title": "Obter tipo de teste",
        "access": "read",
        "description": "Detalha um tipo de teste.",
        "view": "secmatrix.views.pentest_type.PentestTypeDetailView",
        "method": "get", "path": "/api/pentest-types/{pk}/",
        "path_params": [["pentest_type_id", "pk"]],
    },
    {
        "name": "pentest_type_create", "title": "Criar tipo de teste",
        "access": "write",
        "description": "Cria um tipo de teste.",
        "view": "secmatrix.views.pentest_type.PentestTypeListCreateView",
        "method": "post", "path": "/api/pentest-types/", "body": "json",
    },
    {
        "name": "pentest_type_update", "title": "Atualizar tipo de teste",
        "access": "write",
        "description": "Atualiza um tipo de teste.",
        "view": "secmatrix.views.pentest_type.PentestTypeDetailView",
        "method": "put", "path": "/api/pentest-types/{pk}/",
        "path_params": [["pentest_type_id", "pk"]], "body": "json",
    },
    {
        "name": "pentest_type_delete", "title": "Excluir tipo de teste",
        "access": "write",
        "description": "Exclui um tipo de teste.",
        "view": "secmatrix.views.pentest_type.PentestTypeDetailView",
        "method": "delete", "path": "/api/pentest-types/{pk}/",
        "path_params": [["pentest_type_id", "pk"]],
    },

    # ---- Relatórios ------------------------------------------------------
    {
        "name": "reports_list", "title": "Listar relatórios", "access": "read",
        "description": "Lista os relatórios gerados de um teste.",
        "view": "secmatrix.views.report.ReportListCreateView",
        "method": "get", "path": "/api/pentests/{pk}/reports/",
        "path_params": [["pentest_id", "pk"]], "query": True,
    },
    {
        "name": "report_get", "title": "Obter relatório", "access": "read",
        "description": "Detalha um relatório (status, formato, metadados).",
        "view": "secmatrix.views.report.ReportDetailView",
        "method": "get", "path": "/api/pentests/{pk}/reports/{report_pk}/",
        "path_params": [["pentest_id", "pk"], ["report_id", "report_pk"]],
    },
    {
        "name": "report_download", "title": "Baixar relatório", "access": "read",
        "description": "Baixa o arquivo do relatório (PDF/PPTX) como conteúdo "
                       "binário embutido (base64).",
        "view": "secmatrix.views.report.ReportDownloadView",
        "method": "get",
        "path": "/api/pentests/{pk}/reports/{report_pk}/download/",
        "path_params": [["pentest_id", "pk"], ["report_id", "report_pk"]],
        "binary": True,
    },
    {
        "name": "report_generate", "title": "Gerar relatório", "access": "write",
        "description": "Gera um novo relatório (PDF ou PPTX) para o teste.",
        "view": "secmatrix.views.report.ReportListCreateView",
        "method": "post", "path": "/api/pentests/{pk}/reports/",
        "path_params": [["pentest_id", "pk"]], "body": "json",
    },
    {
        "name": "report_regenerate", "title": "Regerar relatório",
        "access": "write",
        "description": "Regera um relatório existente.",
        "view": "secmatrix.views.report.ReportRegenerateView",
        "method": "post",
        "path": "/api/pentests/{pk}/reports/{report_pk}/regenerate/",
        "path_params": [["pentest_id", "pk"], ["report_id", "report_pk"]],
        "body": "json",
    },
    {
        "name": "report_delete", "title": "Excluir relatório", "access": "write",
        "description": "Exclui um relatório gerado.",
        "view": "secmatrix.views.report.ReportDetailView",
        "method": "delete", "path": "/api/pentests/{pk}/reports/{report_pk}/",
        "path_params": [["pentest_id", "pk"], ["report_id", "report_pk"]],
    },

    # ---- Frameworks (somente leitura) -----------------------------------
    {
        "name": "frameworks_list", "title": "Listar frameworks", "access": "read",
        "description": "Lista os frameworks de referência (MITRE/OWASP/etc.).",
        "view": "secmatrix.views.pentest_type.FrameworkListView",
        "method": "get", "path": "/api/frameworks/", "query": True,
    },
    {
        "name": "owasp_item_get", "title": "Obter item OWASP", "access": "read",
        "description": "Detalha um item de framework OWASP.",
        "view": "secmatrix.views.pentest_type.OwaspItemDetailView",
        "method": "get", "path": "/api/owasp-items/{pk}/",
        "path_params": [["owasp_item_id", "pk"]],
    },
    {
        "name": "owasp_test_guides_list", "title": "Listar guias de teste OWASP",
        "access": "read",
        "description": "Lista os guias de teste de um item OWASP.",
        "view": "secmatrix.views.pentest_type.OwaspTestGuideListView",
        "method": "get", "path": "/api/owasp-items/{pk}/test-guides/",
        "path_params": [["owasp_item_id", "pk"]],
    },

    # ---- Temas de relatório (somente leitura) ---------------------------
    {
        "name": "report_themes_list", "title": "Listar temas de relatório",
        "access": "read",
        "description": "Lista os temas de relatório (aparência do PDF).",
        "view": "secmatrix.views.report_theme.ReportThemeListCreateView",
        "method": "get", "path": "/api/report-themes/", "query": True,
    },
    {
        "name": "report_theme_get", "title": "Obter tema de relatório",
        "access": "read",
        "description": "Detalha um tema de relatório.",
        "view": "secmatrix.views.report_theme.ReportThemeDetailView",
        "method": "get", "path": "/api/report-themes/{pk}/",
        "path_params": [["report_theme_id", "pk"]],
    },
]


_BY_NAME = {t["name"]: t for t in TOOLS}


def get_tool(name):
    return _BY_NAME.get(name)


def _input_schema(tool):
    """Build the JSON Schema for a tool's arguments from its declaration."""
    props = {}
    required = []
    for arg_name, _url in tool.get("path_params", []):
        props[arg_name] = dict(_ID)
        required.append(arg_name)
    if tool.get("query"):
        props["query"] = dict(_QUERY)
    if tool.get("body"):
        write = tool["access"] == "write"
        props["data"] = _data(write, "Corpo da requisição.")
        if tool["method"] in ("post", "put"):
            required.append("data")
    return {
        "type": "object",
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }


def list_tools(scope):
    """MCP tools/list payload. Write tools are hidden for read-only tokens."""
    out = []
    for t in TOOLS:
        if t["access"] == "write" and scope != "auth":
            continue
        out.append({
            "name": t["name"],
            "title": t["title"],
            "description": t["description"],
            "inputSchema": _input_schema(t),
            "annotations": {
                "title": t["title"],
                "readOnlyHint": t["access"] == "read",
                "destructiveHint": t["method"] == "delete",
            },
        })
    return out
