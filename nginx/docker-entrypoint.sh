#!/bin/sh
set -e

TLS_DIR="/etc/nginx/tls"
CERT_FILE="${TLS_DIR}/tls.cer"
KEY_FILE="${TLS_DIR}/tls.key"

# Generate self-signed certificate if none exists
if [ ! -f "$CERT_FILE" ] || [ ! -f "$KEY_FILE" ]; then
    echo "[nginx-entrypoint] TLS certificate not found, generating self-signed..."
    mkdir -p "$TLS_DIR"
    openssl req -x509 -nodes -days 3650 \
        -newkey rsa:2048 \
        -keyout "$KEY_FILE" \
        -out "$CERT_FILE" \
        -subj "/C=BR/ST=SP/L=SaoPaulo/O=SecMatrix/CN=secmatrix.local"
    echo "[nginx-entrypoint] Self-signed certificate created."
else
    echo "[nginx-entrypoint] TLS certificate found, using existing."
fi

exec nginx -g "daemon off;"