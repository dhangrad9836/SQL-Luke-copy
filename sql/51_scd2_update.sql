-- =====================================================================
-- MRI Ops SQL Bootcamp — 51 SCD2 update (slowly changing dimension, type 2)
-- Scenario: a protocol change arrives from the RIS. The old row is closed,
-- a new version is opened, and the fact table keeps pointing at the version
-- that was valid on the day of the exam.
-- =====================================================================

-- Incoming change: cardiac and body protocols were re-timed for the new
-- software release. In a real pipeline this comes from the source feed.
CREATE OR REPLACE TEMP TABLE protocol_changes AS
SELECT
    protocol_id,
    acquisition_min AS new_acquisition_min,
    DATE '2026-07-01' AS change_date
FROM staging.stg_protocols
WHERE body_part IN ('Cardiac', 'Body');

-- Only the protocols whose value really moved. Without this filter, a second
-- run would close and reopen nine versions that did not change: the dimension
-- grows every time you run the file. Run it twice to see the difference.
CREATE OR REPLACE TEMP TABLE changed_protocols AS
SELECT p.protocol_id, p.new_acquisition_min, p.change_date
FROM protocol_changes p
JOIN wh.dim_protocol_scd2 d
  ON d.protocol_id = p.protocol_id
 AND d.is_current = TRUE
WHERE d.acquisition_min <> p.new_acquisition_min;

SELECT count(*) AS protocols_to_change FROM changed_protocols;  -- expect 9

-- Step 1 — close the current version for every changed protocol.
UPDATE wh.dim_protocol_scd2 AS d
SET valid_to = p.change_date - INTERVAL 1 DAY,
    is_current = FALSE
FROM changed_protocols p
WHERE d.protocol_id = p.protocol_id
  AND d.is_current = TRUE;

-- Step 2 — open the new version.
INSERT INTO wh.dim_protocol_scd2
SELECT
    (SELECT coalesce(max(protocol_version_key), 0) FROM wh.dim_protocol_scd2)
      + row_number() OVER (ORDER BY p.protocol_id)                    AS protocol_version_key,
    s.protocol_id,
    s.protocol_name,
    s.body_part,
    s.sequence_label,
    s.sequence_type,
    s.requires_contrast,
    p.new_acquisition_min                                             AS acquisition_min,
    p.change_date                                                     AS valid_from,
    DATE '9999-12-31'                                                 AS valid_to,
    TRUE                                                              AS is_current
FROM changed_protocols p
JOIN staging.stg_protocols s USING (protocol_id);

-- Step 3 — check: exactly one open version per protocol.
SELECT protocol_id, count(*) FILTER (WHERE is_current) AS open_versions
FROM wh.dim_protocol_scd2
GROUP BY 1
HAVING count(*) FILTER (WHERE is_current) <> 1;

-- Step 4 — join a fact to the version that was valid on the exam date.
SELECT
    f.exam_id,
    d.protocol_name,
    f.scheduled_at,
    d.acquisition_min,
    d.valid_from,
    d.valid_to
FROM wh.fact_exam f
JOIN wh.dim_protocol p ON p.protocol_key = f.protocol_key
JOIN wh.dim_protocol_scd2 d
  ON d.protocol_id = p.protocol_id
 AND CAST(f.scheduled_at AS DATE) BETWEEN d.valid_from AND d.valid_to
WHERE p.body_part = 'Cardiac'
ORDER BY f.scheduled_at DESC
LIMIT 10;

-- Run this file a second time: 0 protocols to change, and the dimension keeps
-- 67 rows. That is the point of the guard.
--
-- Rebuild the SCD2 dimension from scratch if you want the original state back:
--   .read sql/20_build_warehouse.sql
