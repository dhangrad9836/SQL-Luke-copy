-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 30 build marts
-- Engine: PostgreSQL 16
-- Run from the repo root:   psql "$PGURL" -f postgres/30_build_marts.sql
-- Marts answer one question each and are rebuilt from the warehouse.
-- =====================================================================

-- PostgreSQL has no CREATE OR REPLACE TABLE, so each mart is dropped and
-- rebuilt. The DROP is what makes a re-run safe: you never append twice.

-- 1) Scanner utilisation by month.
-- Capacity model: 10 bookable hours per weekday = 600 minutes.
DROP TABLE IF EXISTS marts.scanner_utilization_monthly;
CREATE TABLE marts.scanner_utilization_monthly AS
WITH capacity AS (
    SELECT
        d.year_month,
        sc.scanner_key,
        count(*) * 600 AS capacity_minutes
    FROM wh.dim_date d
    CROSS JOIN wh.dim_scanner sc
    WHERE d.is_weekend = FALSE
      AND d.full_date BETWEEN DATE '2025-01-01' AND DATE '2026-06-30'
    GROUP BY 1, 2
),
scan_time AS (
    -- DuckDB: strftime(ts, '%Y-%m').  PostgreSQL: to_char(ts, 'YYYY-MM'). Same text.
    SELECT
        to_char(f.scheduled_at, 'YYYY-MM') AS year_month,
        f.scanner_key,
        count(*)                                   AS exams,
        sum(f.is_completed)                        AS completed_exams,
        sum(CASE WHEN f.is_completed = 1 THEN f.scan_minutes ELSE 0 END) AS scan_minutes
    FROM wh.fact_exam f
    GROUP BY 1, 2
),
downtime AS (
    SELECT
        to_char(e.started_at, 'YYYY-MM') AS year_month,
        sc.scanner_key,
        sum(e.minutes_down) AS downtime_minutes
    FROM staging.stg_events e
    JOIN wh.dim_scanner sc USING (scanner_id)
    GROUP BY 1, 2
)
SELECT
    c.year_month,
    sc.scanner_key,
    sc.scanner_label,
    sc.site_name,
    coalesce(st.exams, 0)              AS exams,
    coalesce(st.completed_exams, 0)    AS completed_exams,
    coalesce(st.scan_minutes, 0)       AS scan_minutes,
    c.capacity_minutes,
    coalesce(dt.downtime_minutes, 0)   AS downtime_minutes,
    round(100.0 * coalesce(st.scan_minutes, 0) / c.capacity_minutes, 1) AS utilization_pct,
    round(
        100.0 * coalesce(st.scan_minutes, 0) / nullif(c.capacity_minutes - coalesce(dt.downtime_minutes, 0), 0),
        1
    ) AS utilization_of_available_pct
FROM capacity c
JOIN wh.dim_scanner sc ON sc.scanner_key = c.scanner_key
LEFT JOIN scan_time st ON st.year_month = c.year_month AND st.scanner_key = c.scanner_key
LEFT JOIN downtime dt  ON dt.year_month = c.year_month AND dt.scanner_key = c.scanner_key;

-- 2) Report turnaround time by month, priority and body part.
-- Percentiles are the one place where DuckDB and PostgreSQL read very
-- differently. DuckDB: quantile_cont(x, 0.9).
-- PostgreSQL: percentile_cont(0.9) WITHIN GROUP (ORDER BY x).
-- The result is double precision, so cast to numeric before round(.., 1).
DROP TABLE IF EXISTS marts.report_tat_monthly;
CREATE TABLE marts.report_tat_monthly AS
SELECT
    to_char(f.scheduled_at, 'YYYY-MM') AS year_month,
    f.priority,
    f.body_part,
    count(*)                                                AS reports,
    round(avg(f.tat_minutes), 1)                            AS avg_tat_minutes,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.tat_minutes)::numeric, 1) AS median_tat_minutes,
    round(percentile_cont(0.9) WITHIN GROUP (ORDER BY f.tat_minutes)::numeric, 1) AS p90_tat_minutes,
    sum(CASE WHEN f.tat_minutes <= 60 THEN 1 ELSE 0 END)    AS reports_within_60_min,
    round(100.0 * sum(CASE WHEN f.tat_minutes <= 60 THEN 1 ELSE 0 END) / count(*), 1) AS pct_within_60_min
FROM wh.fact_exam f
WHERE f.tat_minutes IS NOT NULL
GROUP BY 1, 2, 3;

-- 3) Protocol performance: how long each protocol really takes.
-- Planned time per protocol lives at sequence level (raw.protocols.acquisition_min),
-- so compare actual exam minutes to the number of sequences booked instead.
DROP TABLE IF EXISTS marts.protocol_performance;
CREATE TABLE marts.protocol_performance AS
SELECT
    f.protocol_key,
    p.protocol_name,
    p.body_part,
    p.requires_contrast,
    p.sequence_label,
    p.acquisition_min AS sequence_minutes,
    count(*)                                              AS exams,
    sum(f.is_completed)                                   AS completed_exams,
    round(avg(CASE WHEN f.is_completed = 1 THEN f.scan_minutes END), 1) AS avg_scan_minutes,
    round(percentile_cont(0.9) WITHIN GROUP (ORDER BY CASE WHEN f.is_completed = 1 THEN f.scan_minutes END)::numeric, 0) AS p90_scan_minutes,
    round(avg(CASE WHEN f.is_completed = 1 THEN f.series_count END), 1) AS avg_series,
    round(100.0 * sum(f.is_cancelled + f.is_no_show) / count(*), 1) AS attrition_pct
FROM wh.fact_exam f
JOIN wh.dim_protocol p ON p.protocol_key = f.protocol_key
GROUP BY 1, 2, 3, 4, 5, 6;

-- 4) Patient access: new vs returning, no-show rate by scheduling lead time.
DROP TABLE IF EXISTS marts.patient_access;
CREATE TABLE marts.patient_access AS
WITH first_visit AS (
    SELECT patient_id, min(scheduled_at) AS first_exam_at
    FROM staging.stg_exams_dedup
    GROUP BY 1
)
SELECT
    CASE WHEN f.scheduled_at = fv.first_exam_at THEN 'new' ELSE 'returning' END AS patient_type,
    CASE
        WHEN f.wait_minutes IS NULL THEN 'unknown'
        WHEN f.wait_minutes < 15 THEN 'wait <15 min'
        WHEN f.wait_minutes < 30 THEN 'wait 15-29 min'
        WHEN f.wait_minutes < 45 THEN 'wait 30-44 min'
        ELSE 'wait 45+ min'
    END AS wait_band,
    f.body_part,
    count(*)                                       AS exams,
    sum(f.is_no_show)                              AS no_shows,
    sum(f.is_cancelled)                            AS cancellations,
    round(100.0 * sum(f.is_no_show) / count(*), 2) AS no_show_pct
FROM wh.fact_exam f
JOIN wh.dim_patient p ON p.patient_key = f.patient_key
LEFT JOIN first_visit fv ON fv.patient_id = p.patient_id
GROUP BY 1, 2, 3;

-- 5) Flat wide mart: one row per exam, ready for BI tools or a CSV export.
DROP TABLE IF EXISTS marts.exam_wide;
CREATE TABLE marts.exam_wide AS
SELECT
    f.exam_id,
    f.accession,
    f.scheduled_at,
    to_char(f.scheduled_at, 'YYYY-MM') AS year_month,
    p.patient_id,
    p.age_band,
    p.sex,
    p.insurance,
    p.preferred_language,
    sc.scanner_label,
    sc.field_strength_t,
    sc.site_name,
    pr.protocol_name,
    pr.body_part,
    pr.requires_contrast,
    f.status,
    f.priority,
    f.wait_minutes,
    f.scan_minutes,
    f.tat_minutes,
    f.report_status,
    f.series_count,
    f.instance_count,
    f.agent,
    f.volume_ml
FROM wh.fact_exam f
LEFT JOIN wh.dim_patient  p  ON p.patient_key  = f.patient_key
LEFT JOIN wh.dim_scanner  sc ON sc.scanner_key = f.scanner_key
LEFT JOIN wh.dim_protocol pr ON pr.protocol_key = f.protocol_key;
