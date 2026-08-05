# Database backup script for Z2 Notes (Windows)
# Usage: .\scripts\backup.ps1 [backup_dir]
# Requires: PostgreSQL client tools (pg_dump) in PATH

param(
    [string]$BackupDir = ".\backups"
)

$ErrorActionPreference = "Stop"

# Load environment variables if .env exists
if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        if ($_ -match '^([^=]+)=(.*)$') {
            Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2]
        }
    }
}

# Check required variables
if (-not $env:POSTGRES_USER -or -not $env:POSTGRES_PASSWORD -or -not $env:POSTGRES_DB) {
    Write-Error "POSTGRES_USER, POSTGRES_PASSWORD, and POSTGRES_DB must be set"
    exit 1
}

# Create backup directory
if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $BackupDir "z2db_$Timestamp.sql.gz"

# Perform backup
Write-Host "Creating backup: $BackupFile"
$env:PGPASSWORD = $env:POSTGRES_PASSWORD
pg_dump -U $env:POSTGRES_USER -h localhost -p 5432 $env:POSTGRES_DB | gzip > $BackupFile

# Verify backup
if (Test-Path $BackupFile) {
    $Size = (Get-Item $BackupFile).Length
    if ($Size -gt 0) {
        $SizeMB = [math]::Round($Size / 1MB, 2)
        Write-Host "Backup created successfully: $BackupFile ($SizeMB MB)"
    } else {
        Write-Error "Backup file is empty"
        Remove-Item $BackupFile
        exit 1
    }
} else {
    Write-Error "Backup failed"
    exit 1
}

# Retain only last 7 backups
Write-Host "Cleaning old backups (keeping last 7)..."
$Backups = Get-ChildItem (Join-Path $BackupDir "z2db_*.sql.gz") | Sort-Object LastWriteTime -Descending
if ($Backups.Count -gt 7) {
    $Backups | Select-Object -Skip 7 | Remove-Item -Force
}

Write-Host "Backup complete!"