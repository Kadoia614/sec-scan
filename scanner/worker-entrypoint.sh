#!/bin/sh
set -eu

install -d /app/data/scan-results /app/data/media/scans
chown -R zap:zap /app/data/scan-results /app/data/media/scans

exec runuser -u zap -- "$@"
