#!/usr/bin/env bash
# Daily encrypted PostgreSQL backup script for UACP (run via cron on Uzbekistan/BuxDU Linux host)
set -euo pipefail

BACKUP_DIR="${UACP_BACKUP_DIR:-/var/backups/uacp}"
PASSPHRASE="${UACP_BACKUP_PASSPHRASE:?Set UACP_BACKUP_PASSPHRASE in root-only env}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/uacp_${TIMESTAMP}.sql.gz.enc"

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

docker compose -f docker-compose.uacp.yml exec -T postgres \
  pg_dump -U "${POSTGRES_USER:-uacp_user}" -d "${POSTGRES_DB:-uacp}" --no-owner --no-acl \
  | gzip -9 \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass "env:UACP_BACKUP_PASSPHRASE" -out "${OUT_FILE}"

chmod 600 "${OUT_FILE}"
sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
echo "Encrypted backup created: ${OUT_FILE}"
