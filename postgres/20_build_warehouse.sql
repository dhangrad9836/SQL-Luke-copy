-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 20 build warehouse (star schema)
-- Grain of the fact table: one row per exam (study). One study = one accession.
-- Run from the repo root:   psql "$PGURL" -f postgres/20_build_warehouse.sql
-- =====================================================================

-- PostgreSQL notes for this file:
--   CREATE OR REPLACE TABLE does not exist. Every table is dropped, then made.
--   strftime(d, '%Y%m%d') becomes to_char(d, 'YYYYMMDD').
--   strftime returns padded names ('January  '), so trim() the month and day.
--   generate_series with INTERVAL needs an explicit ::date cast.
--   The fact table keeps its PRIMARY KEY: that is what makes ON CONFLICT work
--   in the Week 4 incremental load.

-- ---------------------------------------------------------------- dim_date
DROP TABLE IF EXISTS wh.dim_date;
CREATE TABLE wh.dim_date AS
SELECT
    to_char(d, 'YYYYMMDD')::INTEGER                   AS date_key,
    d::DATE                                           AS full_date,
    EXTRACT(YEAR FROM d)::INTEGER                     AS year,
    EXTRACT(QUARTER FROM d)::INTEGER                  AS quarter,
    EXTRACT(MONTH FROM d)::INTEGER                    AS month,
    trim(to_char(d, 'Month'))                         AS month_name,
    to_char(d, 'YYYY-MM')                             AS year_month,
    EXTRACT(ISODOW FROM d)::INTEGER                   AS day_of_week,
    trim(to_char(d, 'Day'))                           AS day_name,
    CASE WHEN EXTRACT(ISODOW FROM d) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend
FROM (
    SELECT generate_series(DATE '2024-01-01', DATE '2026-12-31', INTERVAL '1 day')::DATE AS d
) days;

-- ---------------------------------------------------------------- dim_patient
DROP TABLE IF EXISTS wh.dim_patient;
CREATE TABLE wh.dim_patient AS
SELECT
    row_number() OVER (ORDER BY patient_id) AS patient_key,
    patient_id                             AS patient_id,
    mrn,
    sex,
    insurance,
    preferred_language,
    age_at_extract,
    CASE
        WHEN age_at_extract < 30 THEN '18-29'
        WHEN age_at_extract < 45 THEN '30-44'
        WHEN age_at_extract < 60 THEN '45-59'
        WHEN age_at_extract < 75 THEN '60-74'
        ELSE '75+'
    END AS age_band
FROM staging.stg_patients;

-- ---------------------------------------------------------------- dim_scanner
DROP TABLE IF EXISTS wh.dim_scanner;
CREATE TABLE wh.dim_scanner AS
SELECT
    row_number() OVER (ORDER BY sc.scanner_id) AS scanner_key,
    sc.scanner_id,
    sc.scanner_label,
    sc.manufacturer,
    sc.model,
    sc.field_strength_t,
    EXTRACT(YEAR FROM sc.install_date)::INTEGER AS install_year,
    sc.software_version,
    sc.site_id,
    s.site_name,
    s.city
FROM staging.stg_scanners sc
LEFT JOIN raw.sites s USING (site_id);

-- ---------------------------------------------------------------- dim_protocol
DROP TABLE IF EXISTS wh.dim_protocol;
CREATE TABLE wh.dim_protocol AS
SELECT
    row_number() OVER (ORDER BY protocol_id) AS protocol_key,
    protocol_id,
    protocol_name,
    body_part,
    sequence_label,
    sequence_type,
    requires_contrast,
    acquisition_min
FROM staging.stg_protocols;

-- ---------------------------------------------------------------- deduplicated exams
-- Two source feeds wrote the same accession. Keep the newest ingested row.
-- The dedup is a window function inside a subquery: PostgreSQL cannot filter
-- on a window result in WHERE, and it has no QUALIFY.
DROP TABLE IF EXISTS staging.stg_exams_dedup;
CREATE TABLE staging.stg_exams_dedup AS
SELECT
    exam_id, accession, patient_id, scanner_id, protocol_id, site_id,
    scheduled_at, arrived_at, started_at, ended_at, status, priority,
    scheduled_by, ingested_at, body_part, wait_minutes, scan_minutes
FROM (
    SELECT
        e.*,
        row_number() OVER (
            PARTITION BY accession
            ORDER BY ingested_at DESC, exam_id DESC
        ) AS rn
    FROM staging.stg_exams e
) ranked
WHERE rn = 1;

-- ---------------------------------------------------------------- fact_exam
-- The fact table gets explicit DDL (not CTAS) for two reasons:
--   1. a primary key lets an incremental load upsert instead of duplicate
--   2. typed columns stop silent drift when the source feed changes
DROP TABLE IF EXISTS wh.fact_exam;
CREATE TABLE wh.fact_exam (
    exam_id             INTEGER PRIMARY KEY,
    accession           VARCHAR NOT NULL,
    patient_key         INTEGER,
    scanner_key         INTEGER,
    protocol_key        INTEGER,
    scheduled_date_key  INTEGER,
    site_id             INTEGER,
    status              VARCHAR,
    priority            VARCHAR,
    body_part           VARCHAR,
    scheduled_at        TIMESTAMP,
    started_at          TIMESTAMP,
    ended_at            TIMESTAMP,
    wait_minutes        INTEGER,
    scan_minutes        INTEGER,
    requires_contrast   BOOLEAN,
    is_completed        INTEGER,
    is_no_show          INTEGER,
    is_cancelled        INTEGER,
    tat_minutes         INTEGER,
    report_status       VARCHAR,
    series_count        INTEGER,
    instance_count      BIGINT,
    injection_id        INTEGER,
    volume_ml           DECIMAL(4,1),
    agent               VARCHAR
);

INSERT INTO wh.fact_exam
SELECT
    e.exam_id,
    e.accession,
    p.patient_key,
    sc.scanner_key,
    pr.protocol_key,
    to_char(e.scheduled_at, 'YYYYMMDD')::INTEGER AS scheduled_date_key,
    e.site_id,
    e.status,
    e.priority,
    e.body_part,
    e.scheduled_at,
    e.started_at,
    e.ended_at,
    e.wait_minutes,
    e.scan_minutes,
    pr.requires_contrast,
    CASE WHEN e.status = 'completed' THEN 1 ELSE 0 END AS is_completed,
    CASE WHEN e.status = 'no-show' THEN 1 ELSE 0 END   AS is_no_show,
    CASE WHEN e.status = 'cancelled' THEN 1 ELSE 0 END AS is_cancelled,
    r.tat_minutes,
    r.report_status,
    COALESCE(sr.series_count, 0)  AS series_count,
    COALESCE(sr.instances, 0)     AS instance_count,
    ci.injection_id,
    ci.volume_ml,
    ci.agent
FROM staging.stg_exams_dedup e
LEFT JOIN wh.dim_patient  p  ON p.patient_id  = e.patient_id
LEFT JOIN wh.dim_scanner  sc ON sc.scanner_id = e.scanner_id
LEFT JOIN wh.dim_protocol pr ON pr.protocol_id = e.protocol_id
LEFT JOIN staging.stg_reports r ON r.exam_id = e.exam_id
LEFT JOIN (
    SELECT exam_id, count(*) AS series_count, sum(instance_count) AS instances
    FROM staging.stg_series
    GROUP BY exam_id
) sr ON sr.exam_id = e.exam_id
LEFT JOIN raw.contrast_injections ci ON ci.exam_id = e.exam_id;

-- ---------------------------------------------------------------- SCD2 protocol
-- Protocol settings change over time (here: the 2026 software release re-timed
-- cardiac and body sequences). A Type 2 dimension keeps every version, so a
-- 2025 exam still joins to the settings that were valid on that date.
DROP TABLE IF EXISTS wh.dim_protocol_scd2;
CREATE TABLE wh.dim_protocol_scd2 AS
WITH versions AS (
    SELECT
        protocol_id, protocol_name, body_part, sequence_label, sequence_type,
        requires_contrast, acquisition_min,
        DATE '2025-01-01' AS valid_from,
        DATE '2026-01-01' AS valid_to,
        FALSE             AS is_current
    FROM staging.stg_protocols
    UNION ALL
    SELECT
        protocol_id, protocol_name, body_part, sequence_label, sequence_type,
        requires_contrast,
        acquisition_min + CASE WHEN body_part = 'Cardiac' THEN 2 ELSE 1 END AS acquisition_min,
        DATE '2026-01-01' AS valid_from,
        DATE '9999-12-31' AS valid_to,
        TRUE              AS is_current
    FROM staging.stg_protocols
)
SELECT
    row_number() OVER (ORDER BY protocol_id, valid_from) AS protocol_version_key,
    *
FROM versions;
