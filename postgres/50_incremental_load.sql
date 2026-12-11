-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 50 incremental load (upsert)
-- Engine: PostgreSQL 16
-- Run from the repo root:   psql "$PGURL" -v ON_ERROR_STOP=1 -f postgres/50_incremental_load.sql
-- Re-running this file must not change the row count. That is the test.
-- =====================================================================

-- Step 1 — shape the incoming feed exactly like the fact table, keys included.
-- The feed is deduplicated on the business key (accession) before it lands:
-- two source systems still send the same study with different exam_id values.
-- PostgreSQL: DROP + CREATE TEMP TABLE, because there is no CREATE OR REPLACE.
DROP TABLE IF EXISTS incoming_raw;
CREATE TEMP TABLE incoming_raw AS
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
    (EXTRACT(EPOCH FROM (e.started_at - e.scheduled_at)) / 60)::INTEGER AS wait_minutes,
    (EXTRACT(EPOCH FROM (e.ended_at   - e.started_at)) / 60)::INTEGER   AS scan_minutes,
    pr.requires_contrast,
    CASE WHEN e.status = 'completed' THEN 1 ELSE 0 END AS is_completed,
    CASE WHEN e.status = 'no-show' THEN 1 ELSE 0 END  AS is_no_show,
    CASE WHEN e.status = 'cancelled' THEN 1 ELSE 0 END AS is_cancelled,
    r.tat_minutes,
    r.report_status,
    0 AS series_count,
    0 AS instance_count,
    NULL::INTEGER AS injection_id,
    NULL::DECIMAL(4,1) AS volume_ml,
    NULL::VARCHAR AS agent
FROM raw.exams_incremental e
LEFT JOIN wh.dim_patient  p  ON p.patient_id  = e.patient_id
LEFT JOIN wh.dim_scanner  sc ON sc.scanner_id = e.scanner_id
LEFT JOIN wh.dim_protocol  pr ON pr.protocol_id = e.protocol_id
LEFT JOIN staging.stg_reports r ON r.exam_id = e.exam_id;

-- Step 2 — keep one row per accession, and drop accessions already in the
-- warehouse unless this is an update to an exam_id we already hold.
DROP TABLE IF EXISTS incoming_exams;
CREATE TEMP TABLE incoming_exams AS
SELECT * FROM (
    SELECT i.*,
           row_number() OVER (PARTITION BY accession ORDER BY exam_id DESC) AS rn
    FROM incoming_raw i
) x
WHERE rn = 1
  AND (
        EXISTS (SELECT 1 FROM wh.fact_exam f WHERE f.exam_id = x.exam_id)
     OR NOT EXISTS (SELECT 1 FROM wh.fact_exam f WHERE f.accession = x.accession)
  );

-- Step 3 — count what is really new before you touch the table.
-- Expected on the shipped feed: 465 rows, 452 after dedup on accession,
-- 0 new studies and 452 updates. Every study in the late feed is already loaded.
SELECT
    (SELECT count(*) FROM incoming_exams) AS incoming_rows,
    (SELECT count(*) FROM incoming_exams i
       WHERE NOT EXISTS (SELECT 1 FROM wh.fact_exam f WHERE f.exam_id = i.exam_id)) AS new_rows,
    (SELECT count(*) FROM incoming_exams i
       WHERE EXISTS (SELECT 1 FROM wh.fact_exam f WHERE f.exam_id = i.exam_id))     AS existing_rows;

-- Step 4 — upsert. Insert new exams, refresh changed ones, never duplicate.
-- Name the columns. Never write INSERT ... SELECT * next to a helper column
-- like rn: the column counts stop matching and the load fails at run time.
-- PostgreSQL and DuckDB share ON CONFLICT ... DO UPDATE. PostgreSQL 15+ also
-- has MERGE INTO, if you prefer the standard syntax.
INSERT INTO wh.fact_exam (
    exam_id, accession, patient_key, scanner_key, protocol_key, scheduled_date_key,
    site_id, status, priority, body_part, scheduled_at, started_at, ended_at,
    wait_minutes, scan_minutes, requires_contrast, is_completed, is_no_show,
    is_cancelled, tat_minutes, report_status, series_count, instance_count,
    injection_id, volume_ml, agent
)
SELECT
    exam_id, accession, patient_key, scanner_key, protocol_key, scheduled_date_key,
    site_id, status, priority, body_part, scheduled_at, started_at, ended_at,
    wait_minutes, scan_minutes, requires_contrast, is_completed, is_no_show,
    is_cancelled, tat_minutes, report_status, series_count, instance_count,
    injection_id, volume_ml, agent
FROM incoming_exams
ON CONFLICT (exam_id) DO UPDATE SET
    status        = excluded.status,
    priority      = excluded.priority,
    started_at    = excluded.started_at,
    ended_at      = excluded.ended_at,
    wait_minutes  = excluded.wait_minutes,
    scan_minutes  = excluded.scan_minutes,
    tat_minutes   = excluded.tat_minutes,
    report_status = excluded.report_status;

-- Step 5 — prove idempotency: fact rows must equal distinct accessions.
SELECT
    (SELECT count(*) FROM wh.fact_exam)                  AS fact_rows,
    (SELECT count(DISTINCT accession) FROM wh.fact_exam) AS distinct_accessions,
    (SELECT count(*) FROM wh.fact_exam)
      - (SELECT count(DISTINCT accession) FROM wh.fact_exam) AS duplicates;

-- Step 6 — rebuild marts from the warehouse so reports never read stale numbers.
--   psql "$PGURL" -f postgres/30_build_marts.sql

-- Step 7 — log the run. Ops teams need to know what happened and when.
INSERT INTO raw.pipeline_run_log
SELECT
    (SELECT coalesce(max(run_id), 0) + 1 FROM raw.pipeline_run_log),
    now(),
    'incremental_load',
    'success',
    (SELECT count(*) FROM incoming_exams),
    'upsert into wh.fact_exam';
