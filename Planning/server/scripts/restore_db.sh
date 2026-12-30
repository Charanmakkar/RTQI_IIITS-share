#!/usr/bin/env bash
set -euo pipefail

# RTQI Database & Evidence Restore Script
# Usage: ./restore_db.sh <BACKUP_ARCHIVE(.tar.gz|.tar.gz.enc)>

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <BACKUP_ARCHIVE>" >&2
    exit 1
fi

ARCHIVE_PATH="$1"
SERVER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EVIDENCE_ROOT="${EVIDENCE_STORAGE_ROOT:-${SERVER_DIR}/data/evidence}"
DB_URL="${DATABASE_URL:-sqlite:///${SERVER_DIR}/rtqi_server.db}"

if [ -f "${ARCHIVE_PATH}.sha256" ]; then
    sha256sum -c "${ARCHIVE_PATH}.sha256"
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

PLAIN_ARCHIVE="${WORK_DIR}/backup.tar.gz"
if [[ "${ARCHIVE_PATH}" == *.enc ]]; then
    if [ -z "${BACKUP_PASSPHRASE:-}" ]; then
        echo "BACKUP_PASSPHRASE must be set to decrypt ${ARCHIVE_PATH}" >&2
        exit 1
    fi
    openssl enc -d -aes-256-cbc -pbkdf2 -in "${ARCHIVE_PATH}" -out "${PLAIN_ARCHIVE}" -pass env:BACKUP_PASSPHRASE
else
    cp "${ARCHIVE_PATH}" "${PLAIN_ARCHIVE}"
fi

tar -C "${WORK_DIR}" -xzf "${PLAIN_ARCHIVE}"

if [ -f "${WORK_DIR}/rtqi_db.dump" ]; then
    PG_CONN="${DB_URL/postgresql+psycopg2:/postgresql:}"
    pg_restore --clean --if-exists --dbname="${PG_CONN}" "${WORK_DIR}/rtqi_db.dump"
elif [ -f "${WORK_DIR}/rtqi_db.sqlite" ]; then
    DB_PATH="${DB_URL#sqlite:///}"
    if [[ "${DB_PATH}" != /* ]]; then
        DB_PATH="${SERVER_DIR}/${DB_PATH}"
    fi
    cp "${WORK_DIR}/rtqi_db.sqlite" "${DB_PATH}"
fi

if [ -f "${WORK_DIR}/evidence.tar.gz" ]; then
    mkdir -p "$(dirname "${EVIDENCE_ROOT}")"
    tar -C "$(dirname "${EVIDENCE_ROOT}")" -xzf "${WORK_DIR}/evidence.tar.gz"
fi

echo "Restore completed successfully."
