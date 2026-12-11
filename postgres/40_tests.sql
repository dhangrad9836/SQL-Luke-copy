-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 40 data quality tests
-- Engine: PostgreSQL 16
-- Run from the repo root:   psql "$PGURL" -v ON_ERROR_STOP=1 -f postgres/40_tests.sql
--
-- How this file differs from the DuckDB version:
--   DuckDB: each test is a SELECT that returns the BAD rows. Your eyes do the checking.
--   PostgreSQL: each test is a DO block that counts the bad rows and raises an
--   exception. A failed test stops the run, so CI fails and nobody can ignore it.
--   Run with ON_ERROR_STOP=1 so psql stops at the first exception.
--
-- Two tests print a warning instead of raising: the synthetic lab data is
-- imperfect on purpose (it ends on 2026-06-30, and 153 completed exams have
-- no signed report). Flip those two to RAISE EXCEPTION in a real pipeline
-- once the source feed is fixed.
-- =====================================================================

-- 1) Uniqueness: one row per accession in the warehouse.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad FROM (
    SELECT accession FROM wh.fact_exam GROUP BY accession HAVING count(*) > 1
  ) d;
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 1 FAILED: % accessions appear more than once in wh.fact_exam', bad;
  END IF;
  RAISE NOTICE 'test 1 passed: every accession is unique';
END $$;

-- 2) No nulls in required keys.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam
  WHERE exam_id IS NULL OR scheduled_date_key IS NULL OR protocol_key IS NULL;
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 2 FAILED: % fact rows have a null required key', bad;
  END IF;
  RAISE NOTICE 'test 2 passed: required keys are never null';
END $$;

-- 3) Referential integrity: every fact row finds its dimensions.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam f
  LEFT JOIN wh.dim_patient p ON p.patient_key = f.patient_key
  WHERE f.patient_key IS NOT NULL AND p.patient_key IS NULL;
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 3 FAILED: % fact rows point at a missing patient', bad;
  END IF;
  RAISE NOTICE 'test 3 passed: no orphan patient keys';
END $$;

-- 4) Accepted values only.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam
  WHERE status NOT IN ('completed', 'cancelled', 'no-show');
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 4 FAILED: % fact rows carry an unknown status', bad;
  END IF;
  RAISE NOTICE 'test 4 passed: every status is a known value';
END $$;

-- 5) Range check: scan time can never be negative or longer than 4 hours.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam
  WHERE scan_minutes IS NOT NULL
    AND (scan_minutes < 0 OR scan_minutes > 240);
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 5 FAILED: % fact rows have an impossible scan time', bad;
  END IF;
  RAISE NOTICE 'test 5 passed: every scan time is between 0 and 240 minutes';
END $$;

-- 6) Logical check: an exam cannot start before it was scheduled to arrive.
-- PostgreSQL interval literal: INTERVAL '120 minutes'. DuckDB: INTERVAL 120 MINUTE.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam
  WHERE started_at < scheduled_at - INTERVAL '120 minutes';
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 6 FAILED: % fact rows start more than 2 hours before the scheduled time', bad;
  END IF;
  RAISE NOTICE 'test 6 passed: no exam starts absurdly early';
END $$;

-- 7) Row count reconciliation: warehouse vs staging (deduplicated).
DO $$
DECLARE staging_rows bigint;
DECLARE warehouse_rows bigint;
BEGIN
  SELECT count(*) INTO staging_rows FROM staging.stg_exams_dedup;
  SELECT count(*) INTO warehouse_rows FROM wh.fact_exam;
  IF staging_rows <> warehouse_rows THEN
    RAISE EXCEPTION 'TEST 7 FAILED: staging has % rows, warehouse has %', staging_rows, warehouse_rows;
  END IF;
  RAISE NOTICE 'test 7 passed: staging and warehouse agree at % rows', warehouse_rows;
END $$;

-- 8) Freshness: the newest exam should be no older than 2 days.
-- The lab data ends on 2026-06-30, so this is a warning, not a failure.
DO $$
DECLARE days_old numeric;
BEGIN
  SELECT EXTRACT(EPOCH FROM (now() - max(scheduled_at))) / 86400.0
  INTO days_old
  FROM wh.fact_exam;
  IF days_old > 2 THEN
    RAISE NOTICE 'test 8 warning: newest exam is % days old (lab data ends 2026-06-30)', round(days_old, 1);
  ELSE
    RAISE NOTICE 'test 8 passed: newest exam is % days old', round(days_old, 1);
  END IF;
END $$;

-- 9) Duplicate downtime events (same scanner, same start) break uptime math.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad FROM (
    SELECT scanner_id, started_at FROM staging.stg_events GROUP BY 1, 2 HAVING count(*) > 1
  ) d;
  IF bad > 0 THEN
    RAISE EXCEPTION 'TEST 9 FAILED: % duplicate downtime events', bad;
  END IF;
  RAISE NOTICE 'test 9 passed: no duplicate downtime events';
END $$;

-- 10) Completeness: completed exams must have a signed report.
-- The lab has 153 known gaps, so report the count as a warning.
DO $$
DECLARE bad integer;
BEGIN
  SELECT count(*) INTO bad
  FROM wh.fact_exam
  WHERE status = 'completed' AND tat_minutes IS NULL;
  IF bad > 0 THEN
    RAISE NOTICE 'test 10 warning: % completed exams have no signed report (known gaps in the lab data)', bad;
  ELSE
    RAISE NOTICE 'test 10 passed: every completed exam has a signed report';
  END IF;
END $$;

-- Final line: if you see this, every hard test passed.
SELECT 'all blocking tests passed' AS result;
