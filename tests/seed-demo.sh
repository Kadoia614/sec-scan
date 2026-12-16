#!/usr/bin/env bash
#
# Popula o banco do SecMatrix com DADOS DE DEMONSTRAÇÃO fictícios (empresa
# "Empresa Exemplo Ltda", domínio tests.local) para capturar screenshots do
# repositório público. Cria um pentest por tipo de teste, com apontamentos,
# evidências, Blue/Purple Team, retests, escopo, cronograma, requisitos e
# relatórios.
#
# Pré-requisito: a stack no ar E os frameworks ingeridos. Numa base nova:
#   docker compose up -d
#   docker compose exec backend python manage.py ingest_mitre_attack --domain enterprise
#   docker compose exec backend python manage.py ingest_mitre_attack --domain ics
#   docker compose exec backend python manage.py ingest_owasp
#   docker compose exec backend python manage.py ingest_owasp_tests
#
# Uso:
#   ./tests/seed-demo.sh                 # usa docker-compose.yml (prod)
#   COMPOSE_FILE=docker-compose.dev.yml ./tests/seed-demo.sh
#   ./tests/seed-demo.sh --keep          # não limpa dados antes de inserir
#   ./tests/seed-demo.sh --no-report     # não gera os PDFs (mais rápido)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.yml}"
SERVICE="${SERVICE:-backend}"

cd "$ROOT_DIR"

echo "==> Verificando stack ($COMPOSE_FILE / serviço $SERVICE)..."
if ! docker compose -f "$COMPOSE_FILE" ps --status running "$SERVICE" | grep -q "$SERVICE"; then
  echo "ERRO: o serviço '$SERVICE' não está rodando. Suba a stack: docker compose -f $COMPOSE_FILE up -d" >&2
  exit 1
fi

echo "==> Copiando scripts de seed para o container..."
docker compose -f "$COMPOSE_FILE" exec -T "$SERVICE" rm -rf /app/demo_seed || true
docker compose -f "$COMPOSE_FILE" cp "$SCRIPT_DIR/demo_data" "$SERVICE:/app/demo_seed"

echo "==> Executando seed..."
docker compose -f "$COMPOSE_FILE" exec -T "$SERVICE" python /app/demo_seed/seed_demo_data.py "$@"

echo "==> Exportando relatórios de demonstração (PT+EN) para docs/reports/ ..."
mkdir -p "$ROOT_DIR/docs/reports"
if docker compose -f "$COMPOSE_FILE" cp "$SERVICE:/app/demo_reports/." "$ROOT_DIR/docs/reports/" 2>/dev/null; then
  echo "   PDFs copiados para docs/reports/"
else
  echo "   (nenhum relatório exportado — seed rodou com --no-report?)"
fi
docker compose -f "$COMPOSE_FILE" exec -T "$SERVICE" rm -rf /app/demo_reports || true

echo "==> Limpando artefatos de seed do container..."
docker compose -f "$COMPOSE_FILE" exec -T "$SERVICE" rm -rf /app/demo_seed || true

echo "==> Pronto. Acesse https://localhost:10443 (login: demo@tests.local / Demo@2026!)"
