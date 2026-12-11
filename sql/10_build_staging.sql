-- =====================================================================
-- MRI Ops SQL Bootcamp — 10 build staging
-- One row per source row, cleaned and typed. No business logic yet.
-- =====================================================================

CREATE OR REPLACE VIEW staging.stg_exams AS
SELECT
    exam_id,
    trim(accession)                                  AS accession,
    patient_id,
    scanner_id,
    protocol_id,
    site_id,
    scheduled_at,
    arrived_at,
    started_at,
    ended_at,
    lower(trim(status)) AS status,
    trim(priority)                   AS priority,
    scheduled_by,
    CAST(trim(ingested_at) AS TIMESTAMP)             AS ingested_at,
    trim(body_part)                  AS body_part,
    date_diff('minute', scheduled_at, started_at)    AS wait_minutes,
    date_diff('minute', started_at, ended_at)        AS scan_minutes
FROM raw.exams;

CREATE OR REPLACE VIEW staging.stg_patients AS
SELECT
    patient_id,
    mrn,
    birth_date,
    sex,
    zip_code,
    coalesce(nullif(trim(insurance), ''), 'Unknown') AS insurance,
    preferred_language,
    first_visit_date,
    date_diff('year', birth_date, DATE '2026-06-30') AS age_at_extract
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
    lower(trim(report_status)) AS report_status,
    findings,
    date_diff('minute', dictation_start, signed_at) AS tat_minutes
FROM raw.reports;

CREATE OR REPLACE VIEW staging.stg_events AS
SELECT
    event_id,
    scanner_id,
    started_at,
    ended_at,
    lower(trim(event_type)) AS event_type,
    cause,
    minutes_down,
    lower(trim(status)) AS status,
    CAST(started_at AS DATE) AS event_date
FROM raw.scanner_events;
