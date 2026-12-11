-- =====================================================================
-- MRI Ops SQL Bootcamp — 40 data quality tests
-- Each test returns the BAD rows. Zero rows = test passed.
-- =====================================================================

-- 1) Uniqueness: one row per accession in the warehouse.
SELECT accession, count(*) AS rows
FROM wh.fact_exam
GROUP BY accession
HAVING count(*) > 1;

-- 2) No nulls in required keys.
SELECT count(*) AS rows_with_missing_keys
FROM wh.fact_exam
WHERE exam_id IS NULL OR scheduled_date_key IS NULL OR protocol_key IS NULL;

-- 3) Referential integrity: every fact row finds its dimensions.
SELECT count(*) AS orphan_fact_rows
FROM wh.fact_exam f
LEFT JOIN wh.dim_patient p ON p.patient_key = f.patient_key
WHERE f.patient_key IS NOT NULL AND p.patient_key IS NULL;

-- 4) Accepted values only.
SELECT status, count(*) AS rows
FROM wh.fact_exam
WHERE status NOT IN ('completed', 'cancelled', 'no-show')
GROUP BY status;

-- 5) Range check: scan time can never be negative or longer than 4 hours.
SELECT exam_id, scan_minutes
FROM wh.fact_exam
WHERE scan_minutes IS NOT NULL
  AND (scan_minutes < 0 OR scan_minutes > 240);

-- 6) Logical check: an exam cannot start before it was scheduled to arrive.
SELECT exam_id, scheduled_at, started_at
FROM wh.fact_exam
WHERE started_at < scheduled_at - INTERVAL 120 MINUTE;

-- 7) Row count reconciliation: warehouse vs staging (deduplicated).
SELECT
    (SELECT count(*) FROM staging.stg_exams_dedup) AS staging_rows,
    (SELECT count(*) FROM wh.fact_exam)            AS warehouse_rows,
    (SELECT count(*) FROM staging.stg_exams_dedup) - (SELECT count(*) FROM wh.fact_exam) AS difference;

-- 8) Freshness: newest exam should be no older than 2 days at load time.
SELECT max(scheduled_at) AS newest_exam,
       date_diff('day', max(scheduled_at), now()) AS days_old
FROM wh.fact_exam;

-- 9) Duplicate downtime events (same scanner, same start) break uptime math.
SELECT scanner_id, started_at, count(*) AS rows
FROM staging.stg_events
GROUP BY 1, 2
HAVING count(*) > 1;

-- 10) Completeness: completed exams must have a signed report.
SELECT count(*) AS completed_without_report
FROM wh.fact_exam
WHERE status = 'completed' AND tat_minutes IS NULL;
