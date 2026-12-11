-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 02 load raw
-- Engine: PostgreSQL 16
-- Run from the repo root:   psql "$PGURL" -f postgres/02_load_raw.sql
--
-- Why \copy and not COPY:
--   COPY reads the file on the SERVER. \copy reads it on YOUR machine and
--   streams the rows over the connection. Use \copy when the database runs
--   in Docker and the CSVs are in your project folder.
--   This file uses \copy, so psql must run from the repo root.
--
-- NULL '': the generator writes an empty field for "no value". PostgreSQL
--   would store an empty string by default, so say it is a null.
-- =====================================================================

\copy raw.sites               FROM 'data/csv/sites.csv'               WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.scanners            FROM 'data/csv/scanners.csv'            WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.protocols           FROM 'data/csv/protocols.csv'           WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.staff               FROM 'data/csv/staff.csv'               WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.patients            FROM 'data/csv/patients.csv'            WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.exams               FROM 'data/csv/exams.csv'               WITH (FORMAT csv, HEADER true, NULL '')

-- Exams first, then what hangs off them.
\copy raw.series              FROM 'data/csv/series.csv'              WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.reports             FROM 'data/csv/reports.csv'             WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.contrast_injections FROM 'data/csv/contrast_injections.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.scanner_events      FROM 'data/csv/scanner_events.csv'      WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.pacs_metadata       FROM 'data/csv/pacs_metadata.csv'       WITH (FORMAT csv, HEADER true, NULL '')
\copy raw.exams_incremental   FROM 'data/csv/exams_incremental.csv'   WITH (FORMAT csv, HEADER true, NULL '')
