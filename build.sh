#!/bin/bash
set -e

# Raiz do projeto: diretório deste script (funciona de qualquer cwd).
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Destino do deploy (user@host): lido da tag SERVER do .env na raiz.
ENV_FILE="${SRC_DIR}/.env"
if [ ! -f "${ENV_FILE}" ]; then
    echo "Erro: ${ENV_FILE} não encontrado." >&2
    exit 1
fi
SERVER="$(grep -E '^[[:space:]]*SERVER[[:space:]]*=' "${ENV_FILE}" | tail -n1 | cut -d= -f2- | tr -d '"'"'"' \t\r')"
if [ -z "${SERVER}" ]; then
    echo "Erro: defina SERVER=user@host no ${ENV_FILE}." >&2
    exit 1
fi
echo "Deploy para ${SERVER}"

rsync -av --delete \
  --exclude='.git/' \
  --exclude='*.log' \
  --exclude='*.ini' \
  --exclude='*.sqlite3' \
  --exclude='secmatrix_data/' \
  --exclude='.env' \
  --exclude='frontend/node_modules/' \
  --exclude='frontend/build/' \
  --exclude='tests/' \
 "${SRC_DIR}"/* "${SERVER}:/u01/secmatrix/"

ssh "${SERVER}" << 'EOF'
#!/bin/bash
cd /u01/secmatrix/
export APP_VERSION="$(tr -d ' \n\r' < VERSION)"
echo "Deploying APP_VERSION=${APP_VERSION}"
docker compose up -d --build
EOF
