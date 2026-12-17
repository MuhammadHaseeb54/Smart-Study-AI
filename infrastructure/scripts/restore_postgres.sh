#!/usr/bin/env bash
# SmartStudy AI — PostgreSQL Restore & Verification Script
# Usage:
#   TARGET_DATABASE_URL="postgresql://user:pass@host:5432/smartstudy_restore" \
#     ./restore_postgres.sh ./backups/smartstudy_pg_20261209T000000Z.dump

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: TARGET_DATABASE_URL=postgresql://... $0 <backup_file.dump>" >&2
  exit 1
fi

DUMP_FILE="$1"
CHECKSUM_FILE="${DUMP_FILE}.sha256"
: "${TARGET_DATABASE_URL:?TARGET_DATABASE_URL must be set}"

PG_CONN_URL="${TARGET_DATABASE_URL/postgresql+psycopg:\/\//postgresql:\/\/}"

if [[ ! -f "${DUMP_FILE}" ]]; then
  echo "ERROR: Backup file not found: ${DUMP_FILE}" >&2
  exit 1
fi

if [[ -f "${CHECKSUM_FILE}" ]]; then
  echo "[$(date -u +%FT%TZ)] Verifying SHA-256 checksum..."
  sha256sum -c "${CHECKSUM_FILE}"
fi

echo "[$(date -u +%FT%TZ)] Validating backup archive structure..."
pg_restore --list "${DUMP_FILE}" >/dev/null

echo "[$(date -u +%FT%TZ)] Restoring backup into target database..."
pg_restore \
  --clean \
  --if-exists \
  --no-owner \
  --no-privileges \
  --exit-on-error \
  --dbname="${PG_CONN_URL}" \
  "${DUMP_FILE}"

echo "[$(date -u +%FT%TZ)] Verifying alembic_version and core tables..."
psql "${PG_CONN_URL}" -v ON_ERROR_STOP=1 -c "SELECT version_num FROM alembic_version;"
psql "${PG_CONN_URL}" -v ON_ERROR_STOP=1 -c "SELECT count(*) AS boards FROM education_boards; SELECT count(*) AS users FROM users;"

echo "[$(date -u +%FT%TZ)] Restore and verification completed successfully."
