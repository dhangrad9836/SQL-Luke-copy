-- =====================================================================
-- MRI Ops SQL Bootcamp — 01 create schema
-- Engine: DuckDB (also valid on PostgreSQL, except where noted)
-- Run from the repo root:   duckdb mri_ops.duckdb -c ".read sql/01_create_schema.sql"
-- =====================================================================

-- Four layers, one direction of data flow:
--   raw      -> landed source files, exactly as the systems sent them
--   staging  -> cleaned + typed, still one row per source row
--   wh       -> star schema: dimensions + fact
--   marts    -> wide, question-shaped tables for reporting

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS wh;
CREATE SCHEMA IF NOT EXISTS marts;

-- ---------------------------------------------------------------- raw
-- The RIS export. Note: ingested_at is TEXT on purpose (messy source feed),
-- requires_contrast is 'Y'/'N' on purpose, and zip_code keeps leading zeros.

CREATE OR REPLACE TABLE raw.sites (
  site_id         INTEGER,
  site_name       VARCHAR,
  city            VARCHAR,
  state           VARCHAR,
  scanner_count   VARCHAR           -- messy: text, cast when you need a number
);

CREATE OR REPLACE TABLE raw.scanners (
  scanner_id        INTEGER,
  site_id           INTEGER,
  manufacturer      VARCHAR,
  model             VARCHAR,
  field_strength_t  DECIMAL(3,1),
  install_date      DATE,
  software_version  VARCHAR
);

CREATE OR REPLACE TABLE raw.protocols (
  protocol_id       INTEGER,
  protocol_name     VARCHAR,
  body_part         VARCHAR,
  sequence_label    VARCHAR,
  sequence_type     VARCHAR,
  requires_contrast VARCHAR,        -- 'Y' / 'N'
  te_ms             DECIMAL(8,2),
  tr_ms             DECIMAL(10,2),
  slice_thickness_mm DECIMAL(4,1),
  acquisition_min   INTEGER
);

CREATE OR REPLACE TABLE raw.staff (
  staff_id          INTEGER,
  staff_name        VARCHAR,
  role              VARCHAR,
  site_id           INTEGER,
  hire_date         DATE,
  employment_status VARCHAR
);

CREATE OR REPLACE TABLE raw.patients (
  patient_id        INTEGER,
  mrn               VARCHAR,
  birth_date        DATE,
  sex               VARCHAR,
  zip_code          VARCHAR,
  insurance         VARCHAR,
  preferred_language VARCHAR,
  first_visit_date  DATE
);

CREATE OR REPLACE TABLE raw.exams (
  exam_id      INTEGER,
  accession    VARCHAR,
  patient_id   INTEGER,
  scanner_id   INTEGER,
  protocol_id  INTEGER,
  site_id      INTEGER,
  scheduled_at TIMESTAMP,
  arrived_at   TIMESTAMP,
  started_at   TIMESTAMP,
  ended_at     TIMESTAMP,
  status       VARCHAR,
  priority     VARCHAR,
  scheduled_by INTEGER,
  ingested_at  VARCHAR,             -- messy: text timestamp from the feed
  body_part    VARCHAR
);

CREATE OR REPLACE TABLE raw.series (
  series_id      INTEGER,
  exam_id        INTEGER,
  series_number  INTEGER,
  sequence_type  VARCHAR,
  instance_count INTEGER,
  series_min     DECIMAL(5,1),
  coil           VARCHAR
);

CREATE OR REPLACE TABLE raw.reports (
  report_id      INTEGER,
  exam_id        INTEGER,
  dictation_start TIMESTAMP,
  signed_at      TIMESTAMP,
  radiologist_id INTEGER,
  report_status  VARCHAR,
  findings       VARCHAR
);

CREATE OR REPLACE TABLE raw.scanner_events (
  event_id     INTEGER,
  scanner_id   INTEGER,
  started_at   TIMESTAMP,
  ended_at     TIMESTAMP,
  event_type   VARCHAR,
  cause        VARCHAR,
  minutes_down INTEGER,
  status       VARCHAR
);

CREATE OR REPLACE TABLE raw.contrast_injections (
  injection_id  INTEGER,
  exam_id       INTEGER,
  agent         VARCHAR,
  volume_ml     DECIMAL(4,1),
  flow_rate_ml_s DECIMAL(3,1),
  access_site   VARCHAR,
  injected_at   TIMESTAMP
);

CREATE OR REPLACE TABLE raw.pacs_metadata (
  series_id  INTEGER,
  exam_id    INTEGER,
  dicom_json VARCHAR
);

-- A small late feed used in Week 4 to practise incremental loads.
CREATE OR REPLACE TABLE raw.exams_incremental (
  exam_id      INTEGER,
  accession    VARCHAR,
  patient_id   INTEGER,
  scanner_id   INTEGER,
  protocol_id  INTEGER,
  site_id      INTEGER,
  scheduled_at TIMESTAMP,
  arrived_at   TIMESTAMP,
  started_at   TIMESTAMP,
  ended_at     TIMESTAMP,
  status       VARCHAR,
  priority     VARCHAR,
  scheduled_by INTEGER,
  ingested_at  VARCHAR,
  body_part    VARCHAR
);

-- Every pipeline run writes one row here. Ops teams live and die by this table.
CREATE OR REPLACE TABLE raw.pipeline_run_log (
  run_id        INTEGER,
  run_at        TIMESTAMP,
  step          VARCHAR,
  status        VARCHAR,
  rows_affected BIGINT,
  note          VARCHAR
);
