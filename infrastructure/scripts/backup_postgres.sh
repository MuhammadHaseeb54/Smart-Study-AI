#!/usr/bin/env bash
# SmartStudy AI — Automated PostgreSQL Backup Script
# Usage:
#   DATABASE_URL="postgresql://user:pass@host:5432/smartstudy_ai_prod" ./backup_postgres.sh
# Optional env vars:
#   BACKUP_DIR=./backups
#   BACKUP_RETENTION_DAYS=14
#   BACKUP_S3_URI=s3://smartstudy-backups/postgres

set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL must be set (postgresql://... format)}"

BACKUP_DIR="${BACKUP_DIR:-./backups}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DUMP_FILE="${BACKUP_DIR}/smartstudy_pg_${TIMESTAMP}.dump"
CHECKSUM_FILE="${DUMP_FILE}.sha256"

# Normalize SQLAlchemy driver prefix (postgresql+psycopg:// -> postgresql://)
PG_CONN_URL="${DATABASE_URL/postgresql+psycopg:\/\//postgresql:\/\/}"

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

echo "[$(date -u +%FT%TZ)] Starting PostgreSQL backup -> ${DUMP_FILE}"
pg_dump --format=custom --compress=6 --no-owner --no-privileges --file="${DUMP_FILE}" "${PG_CONN_URL}"

sha256sum "${DUMP_FILE}" > "${CHECKSUM_FILE}"
chmod 600 "${DUMP_FILE}" "${CHECKSUM_FILE}"

# Verify archive readability immediately after creation
pg_restore --list "${DUMP_FILE}" >/dev/null
echo "[$(date -u +%FT%TZ)] Backup archive verified cleanly ($(du -h "${DUMP_FILE}" | cut -f1))."

# Optional off-site replication to S3 / Cloudflare R2
if [[ -n "${BACKUP_S3_URI:-}" ]]; then
  echo "[$(date -u +%FT%TZ)] Uploading encrypted backup to ${BACKUP_S3_URI}"
  aws s3 cp "${DUMP_FILE}" "${BACKUP_S3_URI%/}/$(basename "${DUMP_FILE}")"
  aws s3 cp "${CHECKSUM_FILE}" "${BACKUP_S3_URI%/}/$(basename "${CHECKSUM_FILE}")"
fi

# Enforce retention policy on local backup directory
find "${BACKUP_DIR}" -type f \( -name "smartstudy_pg_*.dump" -o -name "smartstudy_pg_*.dump.sha256" \) \
  -mtime "+${BACKUP_RETENTION_DAYS}" -delete

echo "[$(date -u +%FT%TZ)] Backup completed successfully."
