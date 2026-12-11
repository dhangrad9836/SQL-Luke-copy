# Build the whole PostgreSQL lab on Windows PowerShell, in order.
#
# Usage:
#   ./postgres/run_all.ps1 -Url "postgresql://mri:change_me_locally@localhost:5432/mri_ops"
#   $env:PGURL = "postgresql://..."; ./postgres/run_all.ps1
#
# Stops at the first error: psql with ON_ERROR_STOP=1 returns a non-zero exit code.

param(
    [string]$Url = $env:PGURL
)

if ([string]::IsNullOrWhiteSpace($Url)) {
    Write-Error "No connection string. Use -Url, or set the PGURL environment variable."
    exit 1
}

# psql must run from the repo root: 02_load_raw.sql uses paths like data/csv/exams.csv
Set-Location (Join-Path $PSScriptRoot "..")

$files = @(
    "postgres/01_create_schema.sql",
    "postgres/02_load_raw.sql",
    "postgres/03_verify.sql",
    "postgres/10_build_staging.sql",
    "postgres/20_build_warehouse.sql",
    "postgres/30_build_marts.sql",
    "postgres/40_tests.sql"
)

foreach ($file in $files) {
    Write-Host "==> $file"
    psql $Url -v ON_ERROR_STOP=1 -q -f $file
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed at $file"
        exit $LASTEXITCODE
    }
}

Write-Host "Done. Warehouse, marts and tests are in place."
