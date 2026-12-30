#!/usr/bin/env bash
set -euo pipefail

# RTQI Encrypted Database + Evidence Backup Script
# Usage: ./backup_db.sh [BACKUP_DIR]
# Optional: Set BACKUP_PASSPHRASE env var to encrypt with AES-256-CBC (openssl).

BACKUP_DIR="${1:-/var/backups/rtqi}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SERVER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EVIDENCE_ROOT="${EVIDENCE_STORAGE_ROOT:-${SERVER_DIR}/data/evidence}"
DB_URL="${DATABASE_URL:-sqlite:///${SERVER_DIR}/rtqi_server.db}"

mkdir -p "${BACKUP_DIR}"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

if [[ "${DB_URL}" == postgresql* ]]; then
    echo "Dumping PostgreSQL database..."
    PG_CONN="${DB_URL/postgresql+psycopg2:/postgresql:}"
    pg_dump "${PG_CONN}" --format=custom --file="${WORK_DIR}/rtqi_db.dump"
else
    DB_PATH="${DB_URL#sqlite:///}"
    if [[ "${DB_PATH}" != /* ]]; then
        DB_PATH="${SERVER_DIR}/${DB_PATH}"
    fi
    echo "Backing up SQLite database (${DB_PATH})..."
    sqlite3 "${DB_PATH}" ".backup '${WORK_DIR}/rtqi_db.sqlite'"
fi

if [ -d "${EVIDENCE_ROOT}" ]; then
    echo "Archiving evidence storage (${EVIDENCE_ROOT})..."
    tar -C "$(dirname "${EVIDENCE_ROOT}")" -czf "${WORK_DIR}/evidence.tar.gz" "$(basename "${EVIDENCE_ROOT}")"
fi

ARCHIVE_PATH="${BACKUP_DIR}/rtqi_backup_${TIMESTAMP}.tar.gz"
tar -C "${WORK_DIR}" -czf "${ARCHIVE_PATH}" .

if [ -n "${BACKUP_PASSPHRASE:-}" ]; then
    openssl enc -aes-256-cbc -salt -pbkdf2 -in "${ARCHIVE_PATH}" -out "${ARCHIVE_PATH}.enc" -pass env:BACKUP_PASSPHRASE
    rm -f "${ARCHIVE_PATH}"
    ARCHIVE_PATH="${ARCHIVE_PATH}.enc"
fi

sha256sum "${ARCHIVE_PATH}" > "${ARCHIVE_PATH}.sha256"
echo "Backup created: ${ARCHIVE_PATH}"
