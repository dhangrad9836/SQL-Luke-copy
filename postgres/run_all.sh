#!/usr/bin/env bash
# Build the whole PostgreSQL lab, in order, from an empty database.
#
# Usage:
#   ./postgres/run_all.sh "postgresql://mri:change_me_locally@localhost:5432/mri_ops"
#   PGURL="postgresql://..." ./postgres/run_all.sh
#
# Stops at the first error: psql -v ON_ERROR_STOP=1 exits non-zero, and set -e ends the script.
set -euo pipefail

url="${1:-${PGURL:-}}"
if [ -z "$url" ]; then
  echo "No connection string. Pass one as the first argument, or set PGURL." >&2
  exit 1
fi

# psql must run from the repo root: 02_load_raw.sql uses paths like data/csv/exams.csv
cd "$(dirname "$0")/.."

for file in \
  postgres/01_create_schema.sql \
  postgres/02_load_raw.sql \
  postgres/03_verify.sql \
  postgres/10_build_staging.sql \
  postgres/20_build_warehouse.sql \
  postgres/30_build_marts.sql \
  postgres/40_tests.sql
do
  echo "==> $file"
  psql "$url" -v ON_ERROR_STOP=1 -q -f "$file"
done

echo "Done. Warehouse, marts and tests are in place."
