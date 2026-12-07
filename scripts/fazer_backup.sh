#!/usr/bin/env bash
set -euo pipefail

if [ -z "${DATABASE_URL:-}" ]; then
  echo "Erro: defina a variável DATABASE_URL antes de executar o backup." >&2
  exit 1
fi

mkdir -p backups
ARQUIVO="backups/backup_$(date +%Y%m%d_%H%M%S).sql.gz"
pg_dump "${DATABASE_URL}" | gzip > "${ARQUIVO}"
echo "Backup gerado em: ${ARQUIVO}"
