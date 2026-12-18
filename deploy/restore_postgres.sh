#!/usr/bin/env bash
# Encrypted PostgreSQL restore & verification drill script for UACP
set -euo pipefail

ENC_FILE="${1:?Usage: ./restore_postgres.sh /path/to/uacp_TIMESTAMP.sql.gz.enc}"
PASSPHRASE="${UACP_BACKUP_PASSPHRASE:?Set UACP_BACKUP_PASSPHRASE}"

sha256sum -c "${ENC_FILE}.sha256"
openssl enc -d -aes-256-cbc -pbkdf2 -pass "env:UACP_BACKUP_PASSPHRASE" -in "${ENC_FILE}" \
  | gunzip \
  | docker compose -f docker-compose.uacp.yml exec -T postgres \
      psql -U "${POSTGRES_USER:-uacp_user}" -d "${POSTGRES_DB:-uacp}"

echo "Restore completed. Run GET /api/v1/audit/verify-chain as Auditor to confirm audit integrity."
