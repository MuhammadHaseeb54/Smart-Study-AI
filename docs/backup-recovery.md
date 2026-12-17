# SmartStudy AI — Backup & Disaster Recovery Guide

This document defines backup procedures, retention policies, object storage protection, and verified recovery workflows for SmartStudy AI.

---

## 1. PostgreSQL Database Backup Strategy

### Automated Daily Backups
Use [`infrastructure/scripts/backup_postgres.sh`](../infrastructure/scripts/backup_postgres.sh) via cron or your managed Postgres provider's automated snapshot schedule:

```bash
# Example daily cron at 02:00 UTC (07:00 PKT)
0 2 * * * DATABASE_URL="$PROD_DATABASE_URL" BACKUP_DIR=/var/backups/smartstudy BACKUP_RETENTION_DAYS=14 BACKUP_S3_URI=s3://smartstudy-backups/postgres /opt/smartstudy/infrastructure/scripts/backup_postgres.sh >> /var/log/smartstudy-backup.log 2>&1
```

What the script enforces:
1. Creates compressed custom-format dump (`pg_dump --format=custom --compress=6 --no-owner --no-privileges`).
2. Computes and saves a `.sha256` integrity checksum (`chmod 600`).
3. Immediately verifies archive readability using `pg_restore --list`.
4. Uploads both `.dump` and `.sha256` to off-site S3 / R2 storage when `BACKUP_S3_URI` is set.
5. Prunes local backup files older than `BACKUP_RETENTION_DAYS` (default: **14 days**).

### Recommended Retention Policy
- **Daily automated backups**: Retained 14 days locally + 30 days in off-site S3/R2.
- **Pre-migration backups**: Always take a manual snapshot before applying production Alembic upgrades.
- **Monthly restore drills**: Test restoring the latest backup into a staging database at least once per month.

---

## 2. Database Recovery Procedure

To restore a backup into a target PostgreSQL instance, run [`infrastructure/scripts/restore_postgres.sh`](../infrastructure/scripts/restore_postgres.sh):

```bash
TARGET_DATABASE_URL="postgresql://user:pass@host:5432/smartstudy_ai_prod" \
  ./infrastructure/scripts/restore_postgres.sh /var/backups/smartstudy/smartstudy_pg_YYYYMMDDTHHMMSSZ.dump
```

The restore script:
1. Verifies the `.sha256` checksum before touching the target database.
2. Validates the archive TOC via `pg_restore --list`.
3. Restores objects cleanly (`--clean --if-exists --no-owner --exit-on-error`).
4. Verifies `alembic_version` and row counts on core tables (`education_boards`, `users`).

After restore:
- Run `alembic current` and confirm it matches the deployed code revision.
- Hit `GET /health` to verify `database: "connected"`.

---

## 3. Object File Storage Protection (PDFs & Covers)

- In production (`STORAGE_PROVIDER=s3`), enable **Bucket Versioning** and **Block Public Access** on your S3 or Cloudflare R2 bucket so overwritten or accidentally deleted textbooks/past papers can be restored to a prior object version.
- Configure a lifecycle rule transitioning noncurrent object versions to infrequent-access storage after 30 days and expiring noncurrent versions after 90 days.
- Never serve private storage buckets directly to the internet; all student downloads flow through authenticated FastAPI streaming or short-lived signed URLs (`SIGNED_URL_EXPIRE_SECONDS=300`).

---

## 4. Verification Status & Honest Limitations

- **Verified Locally**: [`infrastructure/scripts/verify_db_lifecycle.py`](../infrastructure/scripts/verify_db_lifecycle.py) was executed and passed all 6 database reliability checks:
  1. Fresh DB migration (`58` tables at `0007_phase7_performance_indexes`).
  2. Incremental step-by-step upgrade (`0001` → `0007`) preserving existing rows.
  3. Idempotent academic & gamification seeding (`9` boards, `32` subjects, `8` rules, `18` achievements).
  4. Online consistent backup + SHA-256 verification.
  5. Simulated destructive table deletion + full verified restoration.
  6. Connection failure error handling & clean recovery.
- **Manual Production Step Remaining**: Live production cron / managed PostgreSQL automated snapshots and off-site S3 bucket versioning are **not operational until provisioned** in your production cloud environment (`DATABASE_URL`, `BACKUP_S3_URI`, and S3 bucket versioning policy must be configured during deployment).
