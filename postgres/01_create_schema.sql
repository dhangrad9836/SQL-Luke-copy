-- =====================================================================
-- MRI Ops SQL Bootcamp — PostgreSQL edition — 01 create schema
-- Engine: PostgreSQL 16
-- Run from the repo root:   psql "$PGURL" -f postgres/01_create_schema.sql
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
-- PostgreSQL has no CREATE OR REPLACE TABLE, so drop then create.
-- Order matters only for foreign keys; these raw tables have none.

DROP TABLE IF EXISTS raw.sites;
CREATE TABLE raw.sites (
  site_id         INTEGER,
  site_name       VARCHAR,
  city            VARCHAR,
  state           VARCHAR,
  scanner_count   VARCHAR           -- messy: text, cast when you need a number
);

DROP TABLE IF EXISTS raw.scanners;
CREATE TABLE raw.scanners (
  scanner_id        INTEGER,
  site_id           INTEGER,
  manufacturer      VARCHAR,
  model             VARCHAR,
  field_strength_t  DECIMAL(3,1),
  install_date      DATE,
  software_version  VARCHAR
);

DROP TABLE IF EXISTS raw.protocols;
CREATE TABLE raw.protocols (
  protocol_id        INTEGER,
  protocol_name      VARCHAR,
  body_part          VARCHAR,
  sequence_label     VARCHAR,
  sequence_type      VARCHAR,
  requires_contrast  VARCHAR,        -- 'Y' / 'N'
  te_ms              DECIMAL(8,2),
  tr_ms              DECIMAL(10,2),
  slice_thickness_mm DECIMAL(4,1),
  acquisition_min    INTEGER
);

DROP TABLE IF EXISTS raw.staff;
CREATE TABLE raw.staff (
  staff_id           INTEGER,
  staff_name         VARCHAR,
  role               VARCHAR,
  site_id            INTEGER,
  hire_date          DATE,
  employment_status  VARCHAR
);

DROP TABLE IF EXISTS raw.patients;
CREATE TABLE raw.patients (
  patient_id         INTEGER,
  mrn                VARCHAR,
  birth_date         DATE,
  sex                VARCHAR,
  zip_code           VARCHAR,
  insurance          VARCHAR,
  preferred_language VARCHAR,
  first_visit_date   DATE
);

DROP TABLE IF EXISTS raw.exams;
CREATE TABLE raw.exams (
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
  ingested_at  VARCHAR,              -- messy: text timestamp from the feed
  body_part    VARCHAR
);

DROP TABLE IF EXISTS raw.series;
CREATE TABLE raw.series (
  series_id      INTEGER,
  exam_id        INTEGER,
  series_number  INTEGER,
  sequence_type  VARCHAR,
  instance_count INTEGER,
  series_min     DECIMAL(5,1),
  coil           VARCHAR
);

DROP TABLE IF EXISTS raw.reports;
CREATE TABLE raw.reports (
  report_id       INTEGER,
  exam_id         INTEGER,
  dictation_start TIMESTAMP,
  signed_at       TIMESTAMP,
  radiologist_id  INTEGER,
  report_status   VARCHAR,
  findings        VARCHAR
);

DROP TABLE IF EXISTS raw.scanner_events;
CREATE TABLE raw.scanner_events (
  event_id     INTEGER,
  scanner_id   INTEGER,
  started_at   TIMESTAMP,
  ended_at     TIMESTAMP,
  event_type   VARCHAR,
  cause        VARCHAR,
  minutes_down INTEGER,
  status       VARCHAR
);

DROP TABLE IF EXISTS raw.contrast_injections;
CREATE TABLE raw.contrast_injections (
  injection_id   INTEGER,
  exam_id        INTEGER,
  agent          VARCHAR,
  volume_ml      DECIMAL(4,1),
  flow_rate_ml_s DECIMAL(3,1),
  access_site    VARCHAR,
  injected_at    TIMESTAMP
);

DROP TABLE IF EXISTS raw.pacs_metadata;
CREATE TABLE raw.pacs_metadata (
  series_id  INTEGER,
  exam_id    INTEGER,
  dicom_json TEXT
);

-- A small late feed used in Week 4 to practise incremental loads.
DROP TABLE IF EXISTS raw.exams_incremental;
CREATE TABLE raw.exams_incremental (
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
DROP TABLE IF EXISTS raw.pipeline_run_log;
CREATE TABLE raw.pipeline_run_log (
  run_id        INTEGER,
  run_at        TIMESTAMP,
  step          VARCHAR,
  status        VARCHAR,
  rows_affected BIGINT,
  note          VARCHAR
);
