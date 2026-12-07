#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Uso: $0 <caminho_do_backup.sql.gz>" >&2
  exit 1
fi

if [ -z "${DATABASE_URL:-}" ]; then
  echo "Erro: defina a variável DATABASE_URL antes de restaurar." >&2
  exit 1
fi

ARQUIVO="$1"
if [ ! -f "${ARQUIVO}" ]; then
  echo "Erro: arquivo não encontrado: ${ARQUIVO}" >&2
  exit 1
fi

gunzip -c "${ARQUIVO}" | psql "${DATABASE_URL}"
echo "Backup restaurado de: ${ARQUIVO}"
