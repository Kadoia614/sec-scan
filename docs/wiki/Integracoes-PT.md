# Integrações

[🏠 Início](Home) · [🇺🇸 English](Integrations-EN)

Além da interface web, o SecMatrix expõe os dados por **API REST** e por um
**servidor MCP**, e ingere os **frameworks de referência** usados nos testes.

## API REST

Toda a plataforma é construída sobre uma **API REST (DRF)** documentada em
**API Docs** (OpenAPI/Swagger) no menu. A autenticação de automações usa
**Personal Access Tokens (PAT)**. Serializers e permissões são aplicados em um
único lugar — a API é a fonte de verdade.

## Servidor MCP

O **servidor MCP** (menu **MCP Docs**, endpoint `/mcp`) é uma projeção fina da
API: cada ferramenta MCP despacha para a **mesma view** do DRF, de modo que
permissões e regras de negócio valem igualmente. Ele dá **paridade de UI** para
um teste e seus achados (pentests, apontamentos com evidências, Blue/Purple Team,
retests, escopo, cronograma, requisitos) além de empresas, tipos de teste,
relatórios e frameworks somente leitura. O MCP **nunca** expõe gestão de
usuários, configurações do ChatGPT nem Backup.

> 📘 Passo a passo completo (criar o token e conectar Claude/ChatGPT/Cursor):
> **[Configurar o MCP](Configurar-MCP-PT)**.

## Ingestão de frameworks

Os dados de referência são carregados por comandos de gestão (uma vez):

```bash
docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
docker compose exec backend python manage.py ingest_mitre_attack --domain ics
docker compose exec backend python manage.py ingest_owasp
docker compose exec backend python manage.py ingest_owasp_tests
```

Isso popula **MITRE ATT&CK** (Enterprise e ICS) e **OWASP** Top 10 / API / Mobile
com os respectivos guias de teste, que passam a estar disponíveis para os tipos
de teste e apontamentos.

## Como usar

1. Em **API Docs**, gere um **PAT** e explore os endpoints.
2. Aponte seu cliente MCP para `/mcp` (veja **MCP Docs**) para operar via IA.
3. Rode a ingestão numa base nova antes de cadastrar tipos de teste.
