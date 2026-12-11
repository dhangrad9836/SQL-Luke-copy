"""Build the lab database and print a data profile.

The profile numbers are the expected answers used in the course pages.
Run from the repo root:  .venv/bin/python tools/build_lab.py
"""

import os
import duckdb

DB = "mri_ops.duckdb"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

if os.path.exists(DB):
    os.remove(DB)

con = duckdb.connect(DB)
for script in (
    "sql/01_create_schema.sql",
    "sql/02_load_raw.sql",
    "sql/10_build_staging.sql",
    "sql/20_build_warehouse.sql",
    "sql/30_build_marts.sql",
):
    con.execute(open(script).read()).fetchall()
    print("ran", script)

QUERIES = {
    "row counts": """
        SELECT 'sites' t, count(*) n FROM raw.sites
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
        ORDER BY t""",
    "status mix": "SELECT status, count(*) n FROM raw.exams GROUP BY 1 ORDER BY 2 DESC",
    "priority mix": "SELECT priority, count(*) n FROM raw.exams GROUP BY 1 ORDER BY 2 DESC",
    "duplicate accessions": """
        SELECT count(*) AS accessions, count(DISTINCT accession) AS distinct_accessions,
               count(*) - count(DISTINCT accession) AS duplicate_rows
        FROM raw.exams""",
    "nulls": """
        SELECT
          sum(CASE WHEN scanner_id IS NULL THEN 1 ELSE 0 END) AS null_scanner,
          sum(CASE WHEN protocol_id IS NULL THEN 1 ELSE 0 END) AS null_protocol,
          sum(CASE WHEN started_at IS NULL THEN 1 ELSE 0 END) AS null_start,
          sum(CASE WHEN ended_at IS NULL THEN 1 ELSE 0 END) AS null_end
        FROM raw.exams""",
    "patient nulls": """
        SELECT count(*) AS patients,
               sum(CASE WHEN insurance IS NULL THEN 1 ELSE 0 END) AS null_insurance
        FROM raw.patients""",
    "date range": "SELECT min(scheduled_at) first_exam, max(scheduled_at) last_exam FROM raw.exams",
    "site volume": """
        SELECT e.site_id, s.site_name, count(*) exams
        FROM raw.exams e LEFT JOIN raw.sites s USING (site_id)
        GROUP BY 1,2 ORDER BY 3 DESC""",
    "scanner volume": """
        SELECT e.scanner_id, sc.manufacturer, sc.model, sc.field_strength_t,
               count(*) exams,
               round(avg(date_diff('minute', e.started_at, e.ended_at)),1) avg_min
        FROM raw.exams e
        LEFT JOIN raw.scanners sc USING (scanner_id)
        WHERE e.status = 'completed'
        GROUP BY 1,2,3,4 ORDER BY exams DESC""",
    "body part volume": """
        SELECT body_part, count(*) exams FROM raw.exams GROUP BY 1 ORDER BY 2 DESC""",
    "top protocols": """
        SELECT p.protocol_name, count(*) exams
        FROM raw.exams e JOIN raw.protocols p USING (protocol_id)
        GROUP BY 1 ORDER BY 2 DESC LIMIT 10""",
    "contrast split": """
        SELECT p.requires_contrast, count(*) exams
        FROM raw.exams e JOIN raw.protocols p USING (protocol_id)
        WHERE e.status = 'completed' GROUP BY 1""",
    "exam duration stats": """
        SELECT round(avg(date_diff('minute', started_at, ended_at)),1) avg_min,
               min(date_diff('minute', started_at, ended_at)) min_min,
               max(date_diff('minute', started_at, ended_at)) max_min,
               round(quantile_cont(date_diff('minute', started_at, ended_at), 0.5),1) med_min
        FROM raw.exams WHERE status='completed' AND started_at IS NOT NULL AND ended_at IS NOT NULL""",
    "turnaround time": """
        SELECT round(avg(date_diff('minute', r.dictation_start, r.signed_at)),1) avg_tat,
               round(quantile_cont(date_diff('minute', r.dictation_start, r.signed_at), 0.5),1) med_tat,
               round(quantile_cont(date_diff('minute', r.dictation_start, r.signed_at), 0.9),1) p90_tat
        FROM raw.reports r""",
    "tat by priority": """
        SELECT e.priority, count(*) n,
               round(quantile_cont(date_diff('minute', r.dictation_start, r.signed_at),0.5),1) med_tat
        FROM raw.reports r JOIN raw.exams e USING (exam_id)
        GROUP BY 1 ORDER BY 3""",
    "report status": "SELECT report_status, count(*) n FROM raw.reports GROUP BY 1 ORDER BY 2 DESC",
    "findings mix": "SELECT findings, count(*) n FROM raw.reports GROUP BY 1 ORDER BY 2 DESC",
    "contrast agents": """
        SELECT agent, count(*) n, round(avg(volume_ml),1) avg_ml, round(avg(flow_rate_ml_s),2) avg_flow
        FROM raw.contrast_injections GROUP BY 1 ORDER BY 2 DESC""",
    "events by type": """
        SELECT event_type, count(*) events, sum(minutes_down) AS minutes_total, round(avg(minutes_down),0) AS avg_minutes
        FROM raw.scanner_events GROUP BY 1 ORDER BY 3 DESC""",
    "downtime by scanner": """
        SELECT scanner_id, sum(minutes_down) minutes_down, count(*) events
        FROM raw.scanner_events GROUP BY 1 ORDER BY 2 DESC""",
    "orphans": """
        SELECT
          (SELECT count(*) FROM raw.exams e LEFT JOIN raw.patients p USING (patient_id) WHERE p.patient_id IS NULL) AS exam_no_patient,
          (SELECT count(*) FROM raw.exams e LEFT JOIN raw.scanners s USING (scanner_id) WHERE e.scanner_id IS NOT NULL AND s.scanner_id IS NULL) AS exam_bad_scanner,
          (SELECT count(*) FROM raw.exams e LEFT JOIN raw.reports r USING (exam_id) WHERE r.report_id IS NULL AND e.status='completed') AS completed_no_report,
          (SELECT count(*) FROM raw.series s LEFT JOIN raw.exams e USING (exam_id) WHERE e.exam_id IS NULL) AS series_no_exam""",
    "patients per exam count": """
        SELECT exams_per_patient, count(*) patients FROM (
          SELECT patient_id, count(*) exams_per_patient FROM raw.exams GROUP BY 1
        ) GROUP BY 1 ORDER BY 1 LIMIT 8""",
    "repeat patients": """
        SELECT count(*) total_patients,
               sum(CASE WHEN n > 1 THEN 1 ELSE 0 END) repeat_patients
        FROM (SELECT patient_id, count(*) n FROM raw.exams GROUP BY 1)""",
    "no show / cancel": """
        SELECT round(100.0 * sum(CASE WHEN status='no-show' THEN 1 ELSE 0 END)/count(*), 2) no_show_pct,
               round(100.0 * sum(CASE WHEN status='cancelled' THEN 1 ELSE 0 END)/count(*), 2) cancel_pct
        FROM raw.exams""",
    "monthly trend": """
        SELECT strftime(date_trunc('month', scheduled_at), '%Y-%m') AS month_key, count(*) AS exams
        FROM raw.exams GROUP BY 1 ORDER BY 1""",
    "sequence mix": "SELECT sequence_type, count(*) n FROM raw.series GROUP BY 1 ORDER BY 2 DESC",
}

WAREHOUSE = {
    "warehouse fact": """
        SELECT count(*) AS fact_rows, count(DISTINCT accession) AS accessions,
               sum(is_completed) AS completed, count(tat_minutes) AS with_tat,
               count(DISTINCT patient_key) AS patients,
               count(DISTINCT scanner_key) AS scanners
        FROM wh.fact_exam""",
    "warehouse dimensions": """
        SELECT (SELECT count(*) FROM wh.dim_date) AS dates,
               (SELECT count(*) FROM wh.dim_patient) AS patients,
               (SELECT count(*) FROM wh.dim_scanner) AS scanners,
               (SELECT count(*) FROM wh.dim_protocol) AS protocols,
               (SELECT count(*) FROM wh.dim_protocol_scd2) AS protocol_versions""",
    "utilisation summary": """
        SELECT round(avg(utilization_pct),1) AS avg_pct,
               round(min(utilization_pct),1) AS min_pct,
               round(max(utilization_pct),1) AS max_pct
        FROM marts.scanner_utilization_monthly""",
    "utilisation by scanner 2025-03": """
        SELECT scanner_label, exams, scan_minutes, downtime_minutes, utilization_pct
        FROM marts.scanner_utilization_monthly
        WHERE year_month = '2025-03' ORDER BY utilization_pct DESC""",
    "tat percentiles": """
        SELECT round(avg(tat_minutes),1) AS avg_tat,
               round(quantile_cont(tat_minutes,0.5),1) AS med_tat,
               round(quantile_cont(tat_minutes,0.75),1) AS p75_tat,
               round(quantile_cont(tat_minutes,0.9),1) AS p90_tat,
               sum(CASE WHEN tat_minutes <= 60 THEN 1 ELSE 0 END) AS within_60
        FROM wh.fact_exam WHERE tat_minutes IS NOT NULL""",
    "protocol mart top": """
        SELECT protocol_name, exams, avg_scan_minutes, p90_scan_minutes, avg_series, attrition_pct
        FROM marts.protocol_performance ORDER BY exams DESC LIMIT 8""",
    "patient access totals": """
        SELECT patient_type, sum(exams) AS exams, sum(no_shows) AS no_shows,
               round(100.0*sum(no_shows)/sum(exams),2) AS no_show_pct
        FROM marts.patient_access GROUP BY 1 ORDER BY 1""",
}

out = []
for label, sql in QUERIES.items():
    rel = con.sql(sql)
    df = rel.df()
    out.append("## " + label)
    out.append(df.to_string(index=False))
    out.append("")
    print("\n=== " + label + " ===")
    print(df.to_string(index=False))

for label, sql in WAREHOUSE.items():
    df = con.sql(sql).df()
    out.append("## WH: " + label)
    out.append(df.to_string(index=False))
    out.append("")
    print("\n=== WH: " + label + " ===")
    print(df.to_string(index=False))

os.makedirs("docs", exist_ok=True)
with open("docs/data-profile.md", "w") as fh:
    fh.write("# MRI ops lab — data profile (generated)\n\n")
    fh.write("Generated by `tools/build_lab.py` against `mri_ops.duckdb`.\n")
    fh.write("These numbers are the expected answers used in the course pages.\n\n")
    fh.write("```\n" + "\n".join(out) + "\n```\n")

print("\nwrote docs/data-profile.md")
