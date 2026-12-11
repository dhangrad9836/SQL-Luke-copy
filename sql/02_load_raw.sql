-- =====================================================================
-- MRI Ops SQL Bootcamp — 02 load raw
-- Copies the CSV files into the raw schema. Run from the repo root.
-- =====================================================================

COPY raw.sites               FROM 'data/csv/sites.csv'               (HEADER, NULLSTR '');
COPY raw.scanners            FROM 'data/csv/scanners.csv'            (HEADER, NULLSTR '');
COPY raw.protocols           FROM 'data/csv/protocols.csv'           (HEADER, NULLSTR '');
COPY raw.staff               FROM 'data/csv/staff.csv'               (HEADER, NULLSTR '');
COPY raw.patients            FROM 'data/csv/patients.csv'            (HEADER, NULLSTR '');
COPY raw.exams               FROM 'data/csv/exams.csv'               (HEADER, NULLSTR '');

-- Exams first, then what hangs off them.
COPY raw.series              FROM 'data/csv/series.csv'              (HEADER, NULLSTR '');
COPY raw.reports             FROM 'data/csv/reports.csv'             (HEADER, NULLSTR '');
COPY raw.contrast_injections FROM 'data/csv/contrast_injections.csv' (HEADER, NULLSTR '');
COPY raw.scanner_events      FROM 'data/csv/scanner_events.csv'      (HEADER, NULLSTR '');
COPY raw.pacs_metadata       FROM 'data/csv/pacs_metadata.csv'       (HEADER, NULLSTR '');
COPY raw.exams_incremental   FROM 'data/csv/exams_incremental.csv'   (HEADER, NULLSTR '');
