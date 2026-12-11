-- =====================================================================
-- MRI Ops SQL Bootcamp — 03 verify the lab
-- Run these after 01 and 02. Expect the row counts shown in the comments.
-- =====================================================================

SELECT 'sites' AS table_name, count(*) AS rows FROM raw.sites
UNION ALL SELECT 'scanners', count(*) FROM raw.scanners
UNION ALL SELECT 'protocols', count(*) FROM raw.protocols
UNION ALL SELECT 'staff', count(*) FROM raw.staff
UNION ALL SELECT 'patients', count(*) FROM raw.patients
UNION ALL SELECT 'exams', count(*) FROM raw.exams
UNION ALL SELECT 'series', count(*) FROM raw.series
UNION ALL SELECT 'reports', count(*) FROM raw.reports
UNION ALL SELECT 'scanner_events', count(*) FROM raw.scanner_events
UNION ALL SELECT 'contrast_injections', count(*) FROM raw.contrast_injections
UNION ALL SELECT 'pacs_metadata', count(*) FROM raw.pacs_metadata
UNION ALL SELECT 'exams_incremental', count(*) FROM raw.exams_incremental
ORDER BY table_name;

-- Expect: sites 3, scanners 8, protocols 29, staff 57, patients 2600,
-- exams 11160, series 69039, reports 10578, scanner_events 290,
-- contrast_injections 4412, pacs_metadata 2500, exams_incremental 465.

-- Two smoke tests. If these return rows, your lab is ready.
SELECT count(*) AS completed_exams
FROM raw.exams
WHERE status = 'completed';                 -- expect 10731

SELECT round(avg(date_diff('minute', started_at, ended_at)), 1) AS avg_scan_minutes
FROM raw.exams
WHERE status = 'completed'
  AND started_at IS NOT NULL
  AND ended_at IS NOT NULL;                 -- expect 52.8
