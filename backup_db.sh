#!/bin/bash
# Database Backup Script for Anime Story Platform

BACKUP_DIR="backups"
DB_PATH="instance/database.db"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/database_backup_$TIMESTAMP.db"

# Create backups directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Copy database file
if [ -f "$DB_PATH" ]; then
    cp "$DB_PATH" "$BACKUP_FILE"
    echo "✅ Backup created: $BACKUP_FILE"
    
    # Keep only last 10 backups
    ls -t "$BACKUP_DIR"/database_backup_*.db | tail -n +11 | xargs rm -f 2>/dev/null
    echo "✅ Old backups cleaned (keeping last 10)"
else
    echo "❌ Database file not found: $DB_PATH"
    exit 1
fi
