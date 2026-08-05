#!/bin/bash
# Database backup script for Z2 Notes
# Usage: ./scripts/backup.sh [backup_dir]
# Requires: PostgreSQL client tools (pg_dump)

set -euo pipefail

BACKUP_DIR="${1:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/z2db_$TIMESTAMP.sql.gz"

# Load environment variables
if [ -f .env ]; then
    source .env
fi

# Check required variables
if [ -z "${POSTGRES_USER:-}" ] || [ -z "${POSTGRES_PASSWORD:-}" ] || [ -z "${POSTGRES_DB:-}" ]; then
    echo "Error: POSTGRES_USER, POSTGRES_PASSWORD, and POSTGRES_DB must be set"
    exit 1
fi

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Perform backup
echo "Creating backup: $BACKUP_FILE"
pg_dump -U "$POSTGRES_USER" -h localhost -p 5432 "$POSTGRES_DB" | gzip > "$BACKUP_FILE"

# Verify backup
if [ -f "$BACKUP_FILE" ] && [ -s "$BACKUP_FILE" ]; then
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "Backup created successfully: $BACKUP_FILE ($SIZE)"
else
    echo "Error: Backup failed"
    exit 1
fi

# Retain only last 7 backups
echo "Cleaning old backups (keeping last 7)..."
ls -t "$BACKUP_DIR"/z2db_*.sql.gz 2>/dev/null | tail -n +8 | xargs -r rm -f

echo "Backup complete!"