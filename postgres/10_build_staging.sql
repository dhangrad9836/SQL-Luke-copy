-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 10 build staging
-- One row per source row, cleaned and typed. No business logic yet.
-- Run from the repo root:   psql "$PGURL" -f postgres/10_build_staging.sql
-- =====================================================================

-- PostgreSQL notes for this file:
--   date_diff('minute', a, b) does not exist. Subtract the timestamps to get
--   an interval, take the epoch seconds, divide by 60. Same answer, more words.
--   date_diff('year', birth_date, DATE '2026-06-30') in DuckDB counts year
--   boundaries: 2026 minus the birth year, whatever the birthday.
--   date_part('year', age(...)) would count whole years and lose the patients
--   with a birthday after 30 June, so this file subtracts the years instead.
--   CREATE OR REPLACE VIEW exists in PostgreSQL, so the views stay in place.

CREATE OR REPLACE VIEW staging.stg_exams AS
SELECT
    exam_id,
    trim(accession)                                        AS accession,
    patient_id,
    scanner_id,
    protocol_id,
    site_id,
    scheduled_at,
    arrived_at,
    started_at,
    ended_at,
    lower(trim(status))                                    AS status,
    trim(priority)                                         AS priority,
    scheduled_by,
    CAST(trim(ingested_at) AS TIMESTAMP)                   AS ingested_at,
    trim(body_part)                                        AS body_part,
    (EXTRACT(EPOCH FROM (started_at - scheduled_at)) / 60)::INTEGER AS wait_minutes,
    (EXTRACT(EPOCH FROM (ended_at  - started_at))  / 60)::INTEGER  AS scan_minutes
FROM raw.exams;

CREATE OR REPLACE VIEW staging.stg_patients AS
SELECT
    patient_id,
    mrn,
    birth_date,
    sex,
    zip_code,
    coalesce(nullif(trim(insurance), ''), 'Unknown')       AS insurance,
    preferred_language,
    first_visit_date,
    (EXTRACT(YEAR FROM DATE '2026-06-30') - EXTRACT(YEAR FROM birth_date))::INTEGER AS age_at_extract
FROM raw.patients;

CREATE OR REPLACE VIEW staging.stg_scanners AS
SELECT
    scanner_id,
    site_id,
    manufacturer,
    model,
    field_strength_t,
    install_date,
    software_version,
    'MR-' || scanner_id || ' ' || manufacturer || ' ' || model || ' (' || field_strength_t || 'T)' AS scanner_label
FROM raw.scanners;

CREATE OR REPLACE VIEW staging.stg_protocols AS
SELECT
    protocol_id,
    protocol_name,
    body_part,
    sequence_label,
    sequence_type,
    CASE WHEN upper(trim(requires_contrast)) = 'Y' THEN TRUE ELSE FALSE END AS requires_contrast,
    te_ms,
    tr_ms,
    slice_thickness_mm,
    acquisition_min
FROM raw.protocols;

CREATE OR REPLACE VIEW staging.stg_series AS
SELECT
    series_id,
    exam_id,
    series_number,
    sequence_type,
    instance_count,
    series_min,
    coil
FROM raw.series;

CREATE OR REPLACE VIEW staging.stg_reports AS
SELECT
    report_id,
    exam_id,
    dictation_start,
    signed_at,
    radiologist_id,
    lower(trim(report_status))                             AS report_status,
    findings,
    (EXTRACT(EPOCH FROM (signed_at - dictation_start)) / 60)::INTEGER AS tat_minutes
FROM raw.reports;

CREATE OR REPLACE VIEW staging.stg_events AS
SELECT
    event_id,
    scanner_id,
    started_at,
    ended_at,
    lower(trim(event_type))   AS event_type,
    cause,
    minutes_down,
    lower(trim(status))       AS status,
    CAST(started_at AS DATE)  AS event_date
FROM raw.scanner_events;
