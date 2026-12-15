#!/bin/bash
set -e

SERVER="root@SERVER_IP"

# Raiz do projeto: diretório deste script (funciona de qualquer cwd).
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

rsync -av --delete \
  --exclude='.git/' \
  --exclude='*.log' \
  --exclude='*.ini' \
  --exclude='*.sqlite3' \
  --exclude='secmatrix_data/' \
  --exclude='.env' \
  --exclude='frontend/node_modules/' \
  --exclude='frontend/build/' \
 "${SRC_DIR}"/* "${SERVER}:/u01/secmatrix/"

ssh "${SERVER}" << 'EOF'
#!/bin/bash
cd /u01/secmatrix/
docker compose up -d --build
EOF
