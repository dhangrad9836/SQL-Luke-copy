"""Generate problems.html from queries that are executed against mri_ops.duckdb.

Every solution shown on the page is the query that produced the printed answer,
so the page can never drift from the lab database.

Run from the repo root:
    python3 tools/build_problems.py
"""

import html
import duckdb

DB = "mri_ops.duckdb"

WEEKS = {
    1: {
        "title": "Week 1 · Foundations",
        "sub": "SELECT, filters, CASE, aggregates, joins, CTEs",
        "blurb": "Ask the raw RIS and PACS exports real questions. These problems use <code>raw.*</code> and <code>staging.*</code>.",
    },
    2: {
        "title": "Week 2 · Modelling and production SQL",
        "sub": "Star schema, deduplication, SCD2, incremental feeds, data tests",
        "blurb": "Work inside the warehouse. The numbers here are the numbers your pipeline will be tested against.",
    },
    3: {
        "title": "Week 3 · Advanced SQL for imaging analytics",
        "sub": "Windows, gaps and islands, percentiles, cohorts, text and JSON",
        "blurb": "Operations questions that a simple <code>GROUP BY</code> cannot answer.",
    },
    4: {
        "title": "Week 4 · Pipelines, performance, capstone",
        "sub": "Marts, capacity, backfills, orchestration, idempotency",
        "blurb": "The questions a hiring manager asks about a pipeline you claim to own.",
    },
}

# diff: easy | medium | hard
# note: optional commentary printed under the answer (no numbers needed).
P = [
    # ---------------------------------------------------------------- week 1
    dict(
        n="1.1", week=1, diff="easy", title="Count every exam",
        prompt="How many rows are in <code>raw.exams</code>? Name the column <code>exams</code>.",
        hint="<code>count(*)</code> counts rows. <code>count(column)</code> skips NULLs in that column. You want every row.",
        sql="SELECT count(*) AS exams\nFROM raw.exams;",
        note="This is the raw feed, so it still holds the duplicate accessions you clean in Week 2.",
    ),
    dict(
        n="1.2", week=1, diff="easy", title="Status mix",
        prompt="How many exams are in each <code>status</code>? Show <code>status</code> and the count, largest first.",
        hint="Group by the column, count the rows, order by the count.",
        sql="SELECT status, count(*) AS exams\nFROM raw.exams\nGROUP BY status\nORDER BY exams DESC;",
        note="Three statuses only. A value that is not in this list is a data quality problem, not a new status.",
    ),
    dict(
        n="1.3", week=1, diff="easy", title="Read the scanner fleet",
        prompt="List every scanner: id, manufacturer, model and field strength. Strongest field first, then id.",
        hint="Two sort keys. Field strength is <code>DECIMAL</code>, so it sorts as a number.",
        sql="SELECT scanner_id, manufacturer, model, field_strength_t\nFROM raw.scanners\nORDER BY field_strength_t DESC, scanner_id;",
        note="Two <code>MAGNETOM Vida</code> rows: same model, different room. Always check whether a report needs the model or the scanner id.",
    ),
    dict(
        n="1.4", week=1, diff="easy", title="Which coils do we use?",
        prompt="List every distinct <code>coil</code> in <code>raw.series</code>, alphabetically.",
        hint="<code>SELECT DISTINCT</code> removes duplicate rows from the output.",
        sql="SELECT DISTINCT coil\nFROM raw.series\nORDER BY coil;",
        note="A short list is easy to check. If you see an empty string or a stray space, that is a cleaning task for Week 2, not a coil.",
    ),
    dict(
        n="1.5", week=1, diff="medium", title="Busiest three months",
        prompt="Show exam volume per month as <code>month_key</code> (<code>YYYY-MM</code>) and return the three busiest months.",
        hint="<code>strftime(scheduled_at, '%Y-%m')</code> makes the month key. PostgreSQL uses <code>to_char</code>.",
        sql="SELECT strftime(scheduled_at, '%Y-%m') AS month_key, count(*) AS exams\nFROM raw.exams\nGROUP BY 1\nORDER BY exams DESC, month_key\nLIMIT 3;",
        note="The second sort key keeps ties stable, so the answer is the same on every run.",
    ),
    dict(
        n="1.6", week=1, diff="medium", title="Who is insured?",
        prompt="How many patients are in each insurance group? Show the top four groups, largest first. Replace a missing value with <code>(missing)</code>.",
        hint="<code>coalesce(insurance, '(missing)')</code> fills the gap. Group by the expression, not the raw column.",
        sql="SELECT coalesce(insurance, '(missing)') AS insurance,\n       count(*) AS patients\nFROM raw.patients\nGROUP BY 1\nORDER BY patients DESC\nLIMIT 4;",
        note="The missing group is the one that matters for access reporting: you cannot bill a plan you do not know.",
    ),
    dict(
        n="1.7", week=1, diff="medium", title="Average lies, median tells",
        prompt="For completed exams, show the count, the average and the median scan minutes per body part. Longest median first.",
        hint="<code>quantile_cont(x, 0.5)</code> is the median in DuckDB. PostgreSQL uses <code>percentile_cont(0.5) WITHIN GROUP (ORDER BY x)</code>.",
        sql="SELECT body_part,\n       count(*) AS completed_exams,\n       round(avg(scan_minutes), 1) AS avg_min,\n       round(quantile_cont(scan_minutes, 0.5), 1) AS median_min\nFROM staging.stg_exams\nWHERE status = 'completed' AND scan_minutes IS NOT NULL\nGROUP BY 1\nORDER BY median_min DESC;",
        note="When the average and the median disagree by more than a minute or two, the tail is doing the talking.",
    ),
    dict(
        n="1.8", week=1, diff="medium", title="Lost slots by site",
        prompt="For each site, show exams, cancelled plus no-show exams, and that loss as a percentage with two decimals. Worst site first.",
        hint="Count the bad statuses with <code>CASE</code> inside <code>sum()</code>. Guard the division with <code>100.0</code> so the result is not an integer.",
        sql="SELECT s.site_name,\n       count(*) AS exams,\n       sum(CASE WHEN e.status IN ('cancelled', 'no-show') THEN 1 ELSE 0 END) AS lost_exams,\n       round(100.0 * sum(CASE WHEN e.status IN ('cancelled', 'no-show') THEN 1 ELSE 0 END) / count(*), 2) AS lost_pct\nFROM raw.exams e\nJOIN raw.sites s USING (site_id)\nGROUP BY 1\nORDER BY lost_pct DESC;",
        note="<code>INNER JOIN</code> drops the exams with no site. That is correct here, because a loss you cannot attribute to a site is a data problem. Say so in your report.",
    ),
    dict(
        n="1.9", week=1, diff="hard", title="The slow 3.0T room",
        prompt="Among 3.0T scanners with at least 500 completed exams, find the room with the highest average scan minutes. Show its label, completed exams and average minutes.",
        hint="Filter in <code>WHERE</code>, filter the groups in <code>HAVING</code>. Join the fact to the scanner dimension first.",
        sql="SELECT sc.scanner_label,\n       count(*) AS completed_exams,\n       round(avg(f.scan_minutes), 1) AS avg_scan_minutes\nFROM wh.fact_exam f\nJOIN wh.dim_scanner sc ON sc.scanner_key = f.scanner_key\nWHERE f.is_completed = 1\n  AND sc.field_strength_t = 3.0\nGROUP BY 1\nHAVING count(*) >= 500\nORDER BY avg_scan_minutes DESC\nLIMIT 1;",
        note="The <code>HAVING</code> clause is the point of the problem. Without it, a small room with a bad week wins the league table.",
    ),
    dict(
        n="1.10", week=1, diff="hard", title="Busiest month per site",
        prompt="For each site, return the month with the most exams and the count. One row per site.",
        hint="Two steps: group to month level, then <code>row_number()</code> per site ordered by exams. Keep <code>rn = 1</code>.",
        sql="WITH monthly AS (\n    SELECT s.site_name,\n           strftime(e.scheduled_at, '%Y-%m') AS month_key,\n           count(*) AS exams\n    FROM raw.exams e\n    JOIN raw.sites s USING (site_id)\n    GROUP BY 1, 2\n), ranked AS (\n    SELECT site_name, month_key, exams,\n           row_number() OVER (PARTITION BY site_name ORDER BY exams DESC, month_key) AS rn\n    FROM monthly\n)\nSELECT site_name, month_key, exams\nFROM ranked\nWHERE rn = 1\nORDER BY site_name;",
        note="A window runs after <code>GROUP BY</code>. You cannot filter on <code>rn</code> in the same <code>WHERE</code>, which is why it sits in a CTE.",
    ),
    # ---------------------------------------------------------------- week 2
    dict(
        n="2.1", week=2, diff="easy", title="One row per study",
        prompt="How many rows does <code>wh.fact_exam</code> hold?",
        hint="The fact table is at exam grain: one row per study.",
        sql="SELECT count(*) AS fact_rows\nFROM wh.fact_exam;",
        note="Compare this with 11,160 raw rows. The 160 difference is the duplicate accessions you removed.",
    ),
    dict(
        n="2.2", week=2, diff="easy", title="Size of each dimension",
        prompt="Show one row per dimension with its name and row count: <code>dim_patient</code>, <code>dim_scanner</code>, <code>dim_protocol</code>, <code>dim_date</code>.",
        hint="<code>UNION ALL</code> stacks the results. Keep the column names the same in every branch.",
        sql="SELECT 'dim_patient' AS dimension, count(*) AS rows FROM wh.dim_patient\nUNION ALL SELECT 'dim_scanner', count(*) FROM wh.dim_scanner\nUNION ALL SELECT 'dim_protocol', count(*) FROM wh.dim_protocol\nUNION ALL SELECT 'dim_date', count(*) FROM wh.dim_date;",
        note="<code>dim_date</code> covers three years of calendar days, not exam days. A calendar is built once and reused.",
    ),
    dict(
        n="2.3", week=2, diff="easy", title="Completed but never reported",
        prompt="How many completed exams have no report? A missing turnaround time (<code>tat_minutes IS NULL</code>) is the signal.",
        hint="Filter both conditions with <code>AND</code>. Do not use <code>tat_minutes = NULL</code>.",
        sql="SELECT count(*) AS completed_without_report\nFROM wh.fact_exam\nWHERE is_completed = 1\n  AND tat_minutes IS NULL;",
        note="This is the number that goes in a data quality report. Week 2 turns it into a test that fails loudly.",
    ),
    dict(
        n="2.4", week=2, diff="easy", title="How many protocols need contrast?",
        prompt="From <code>wh.dim_protocol</code>, show the number of protocols and the number that require contrast.",
        hint="<code>requires_contrast</code> is a BOOLEAN in the warehouse, so <code>CASE WHEN requires_contrast THEN 1</code> is enough.",
        sql="SELECT count(*) AS protocols,\n       sum(CASE WHEN requires_contrast THEN 1 ELSE 0 END) AS with_contrast\nFROM wh.dim_protocol;",
        note="The source column was <code>'Y'</code>/<code>'N'</code> text. Typing it in staging means every later query is simple.",
    ),
    dict(
        n="2.5", week=2, diff="medium", title="Prove the fact grain",
        prompt="Show fact rows, distinct accessions and the difference. A correct fact table returns the same number twice.",
        hint="<code>count(*)</code> minus <code>count(DISTINCT accession)</code> is your duplicate count.",
        sql="SELECT count(*) AS fact_rows,\n       count(DISTINCT accession) AS distinct_accessions,\n       count(*) - count(DISTINCT accession) AS duplicate_rows\nFROM wh.fact_exam;",
        note="This three-number check is the first test in every warehouse review. Save it as a query you can paste.",
    ),
    dict(
        n="2.6", week=2, diff="medium", title="Orphan patient keys",
        prompt="How many fact rows point at a patient key that does not exist in <code>wh.dim_patient</code>?",
        hint="<code>LEFT JOIN</code> the dimension, then keep the rows where the dimension key is NULL. Ignore facts with a NULL key on purpose.",
        sql="SELECT count(*) AS orphan_patient_keys\nFROM wh.fact_exam f\nLEFT JOIN wh.dim_patient p ON p.patient_key = f.patient_key\nWHERE f.patient_key IS NOT NULL\n  AND p.patient_key IS NULL;",
        note="Zero is the only acceptable answer. A referential integrity test should assert exactly that.",
    ),
    dict(
        n="2.7", week=2, diff="medium", title="Two versions per protocol",
        prompt="In <code>wh.dim_protocol_scd2</code>, count the protocols, the protocols with two versions, and the largest version count.",
        hint="Count versions per protocol first in a subquery, then aggregate that result.",
        sql="SELECT count(*) AS protocols,\n       sum(CASE WHEN versions = 2 THEN 1 ELSE 0 END) AS with_two_versions,\n       max(versions) AS max_versions\nFROM (\n    SELECT protocol_id, count(*) AS versions\n    FROM wh.dim_protocol_scd2\n    GROUP BY 1\n) per_protocol;",
        note="Every protocol has the 2025 settings and the 2026 release. That is 2 rows per protocol, 58 in total.",
    ),
    dict(
        n="2.8", week=2, diff="medium", title="Orphans in the late feed",
        prompt="How many rows of <code>raw.exams_incremental</code> have a <code>scanner_id</code> that does not exist in <code>raw.scanners</code>?",
        hint="<code>LEFT JOIN</code> to the scanner list and count the misses. A NULL scanner id also counts as a miss, so say why in your answer.",
        sql="SELECT count(*) AS feed_rows,\n       sum(CASE WHEN s.scanner_id IS NULL THEN 1 ELSE 0 END) AS bad_scanner\nFROM raw.exams_incremental i\nLEFT JOIN raw.scanners s ON s.scanner_id = i.scanner_id;",
        note="Unassigned exams are a scheduling fact, not always an error. Decide the rule before you write the test.",
    ),
    dict(
        n="2.9", week=2, diff="hard", title="Which scanner loses reports?",
        prompt="For each scanner, show completed exams, the completed exams without a report, and that share as a percentage. Return only scanners above 1.5%.",
        hint="Filter to completed exams, <code>GROUP BY</code> the label, then repeat the CASE expression in <code>HAVING</code>.",
        sql="SELECT sc.scanner_label,\n       count(*) AS completed_exams,\n       sum(CASE WHEN f.tat_minutes IS NULL THEN 1 ELSE 0 END) AS missing_reports,\n       round(100.0 * sum(CASE WHEN f.tat_minutes IS NULL THEN 1 ELSE 0 END) / count(*), 1) AS missing_pct\nFROM wh.fact_exam f\nJOIN wh.dim_scanner sc ON sc.scanner_key = f.scanner_key\nWHERE f.is_completed = 1\nGROUP BY 1\nHAVING 100.0 * sum(CASE WHEN f.tat_minutes IS NULL THEN 1 ELSE 0 END) / count(*) > 1.5\nORDER BY missing_pct DESC;",
        note="You cannot use the alias <code>missing_pct</code> in <code>HAVING</code>. Repeat the expression, or wrap the query in a CTE and filter outside.",
    ),
    dict(
        n="2.10", week=2, diff="hard", title="Prove which duplicate you kept",
        prompt="Find accessions that arrived twice in <code>raw.exams</code>. Show the row count, the oldest and newest <code>ingested_at</code>, and the gap in minutes. Largest gap first, top three.",
        hint="<code>ingested_at</code> is text. Cast it before <code>min</code>, <code>max</code> and <code>date_diff</code>.",
        sql="SELECT accession,\n       count(*) AS rows_in_feed,\n       min(CAST(ingested_at AS TIMESTAMP)) AS oldest_ingest,\n       max(CAST(ingested_at AS TIMESTAMP)) AS newest_ingest,\n       date_diff('minute', min(CAST(ingested_at AS TIMESTAMP)), max(CAST(ingested_at AS TIMESTAMP))) AS gap_minutes\nFROM raw.exams\nGROUP BY 1\nHAVING count(*) > 1\nORDER BY gap_minutes DESC\nLIMIT 3;",
        note="Your deduplication keeps <code>ORDER BY ingested_at DESC</code>, so the newest row wins. This query shows the choices that were made.",
    ),
    # ---------------------------------------------------------------- week 3
    dict(
        n="3.1", week=3, diff="easy", title="Rank the body parts",
        prompt="Show each body part, its exam count and a <code>RANK()</code> by volume, highest first.",
        hint="A window function can see the aggregate: <code>rank() OVER (ORDER BY count(*) DESC)</code>.",
        sql="SELECT body_part,\n       count(*) AS exams,\n       rank() OVER (ORDER BY count(*) DESC) AS body_rank\nFROM wh.fact_exam\nGROUP BY 1\nORDER BY body_rank;",
        note="<code>RANK()</code> leaves a gap after a tie. <code>DENSE_RANK()</code> does not. Pick on purpose.",
    ),
    dict(
        n="3.2", week=3, diff="easy", title="Running total of exams",
        prompt="Show month, exams and the cumulative exam count from January 2025 forward.",
        hint="<code>sum(exams) OVER (ORDER BY month_key)</code> adds the rows above, in order.",
        sql="WITH monthly AS (\n    SELECT strftime(scheduled_at, '%Y-%m') AS month_key, count(*) AS exams\n    FROM wh.fact_exam\n    GROUP BY 1\n)\nSELECT month_key,\n       exams,\n       sum(exams) OVER (ORDER BY month_key) AS running_exams\nFROM monthly\nORDER BY month_key;",
        note="A running total needs a deterministic order. Without <code>ORDER BY</code> in the window it sums the whole set on every row.",
    ),
    dict(
        n="3.3", week=3, diff="easy", title="Turnaround bands",
        prompt="Bucket completed exams by report turnaround: 60 minutes or less, 61–180, 181–360, over 360, and no report. Show the band and the count, in that order.",
        hint="A <code>CASE</code> checked top to bottom. The NULL check must come first, or it falls into <code>ELSE</code>.",
        sql="SELECT CASE\n           WHEN tat_minutes IS NULL THEN '5 · no report'\n           WHEN tat_minutes <= 60 THEN '1 · 60 min or less'\n           WHEN tat_minutes <= 180 THEN '2 · 61-180 min'\n           WHEN tat_minutes <= 360 THEN '3 · 181-360 min'\n           ELSE '4 · over 360 min'\n       END AS tat_band,\n       count(*) AS exams\nFROM wh.fact_exam\nWHERE is_completed = 1\nGROUP BY 1\nORDER BY 1;",
        note="Bands are a report, not a rule. Keep the cut points in one place so the next report does not use different ones.",
    ),
    dict(
        n="3.4", week=3, diff="easy", title="Names that start with MRI",
        prompt="How many protocol names start with <code>MRI </code>, and how many do not?",
        hint="<code>LIKE 'MRI %'</code> with a space. Use <code>count(*) FILTER (WHERE ...)</code> for the second count.",
        sql="SELECT count(*) AS protocols,\n       count(*) FILTER (WHERE protocol_name LIKE 'MRI %') AS mri_prefixed,\n       count(*) FILTER (WHERE protocol_name NOT LIKE 'MRI %') AS other_names\nFROM wh.dim_protocol;",
        note="The space matters: <code>'MRI%'</code> also matches <code>MRCP</code>. Measure a pattern before you clean it.",
    ),
    dict(
        n="3.5", week=3, diff="medium", title="Top two protocols per body part",
        prompt="For each body part, return its two busiest protocols with exam counts.",
        hint="Count exams per body part and protocol, rank inside each body part, then keep <code>rn &lt;= 2</code>.",
        sql="WITH counts AS (\n    SELECT p.body_part, p.protocol_name, count(*) AS exams\n    FROM wh.fact_exam f\n    JOIN wh.dim_protocol p ON p.protocol_key = f.protocol_key\n    GROUP BY 1, 2\n), ranked AS (\n    SELECT body_part, protocol_name, exams,\n           row_number() OVER (PARTITION BY body_part ORDER BY exams DESC, protocol_name) AS rn\n    FROM counts\n)\nSELECT body_part, protocol_name, exams\nFROM ranked\nWHERE rn <= 2\nORDER BY body_part, exams DESC;",
        note="Add <code>protocol_name</code> as a tie-breaker, or the same query can return different rows tomorrow.",
    ),
    dict(
        n="3.6", week=3, diff="medium", title="Biggest drop in volume",
        prompt="Show the three largest month-over-month drops in exam volume, with month, exams and the change.",
        hint="<code>lag(exams) OVER (ORDER BY month_key)</code> gives the previous month. Subtract it, then sort ascending.",
        sql="WITH monthly AS (\n    SELECT strftime(scheduled_at, '%Y-%m') AS month_key, count(*) AS exams\n    FROM wh.fact_exam\n    GROUP BY 1\n), deltas AS (\n    SELECT month_key,\n           exams,\n           exams - lag(exams) OVER (ORDER BY month_key) AS change\n    FROM monthly\n)\nSELECT month_key, exams, change\nFROM deltas\nORDER BY change ASC NULLS LAST\nLIMIT 3;",
        note="The first month has no previous month, so its change is NULL. <code>NULLS LAST</code> keeps it out of the league table.",
    ),
    dict(
        n="3.7", week=3, diff="medium", title="1.5T versus 3.0T scan time",
        prompt="For completed exams, show field strength, exam count, median and 90th percentile scan minutes.",
        hint="Two <code>quantile_cont</code> calls, both over <code>scan_minutes</code>, grouped by field strength.",
        sql="SELECT sc.field_strength_t,\n       count(*) AS exams,\n       round(quantile_cont(f.scan_minutes, 0.5), 1) AS p50_scan_minutes,\n       round(quantile_cont(f.scan_minutes, 0.9), 1) AS p90_scan_minutes\nFROM wh.fact_exam f\nJOIN wh.dim_scanner sc ON sc.scanner_key = f.scanner_key\nWHERE f.is_completed = 1\nGROUP BY 1\nORDER BY 1;",
        note="Two rows is a weak comparison. Break it down by body part before you claim a field strength is slower.",
    ),
    dict(
        n="3.8", week=3, diff="medium", title="How many patients come back?",
        prompt="Count patients with at least one exam, the repeat patients with two or more, and the repeat share as a percentage.",
        hint="Count exams per patient first, then aggregate. Use <code>count(*)</code> over the whole result for the denominator.",
        sql="WITH per_patient AS (\n    SELECT patient_id, count(*) AS exams\n    FROM staging.stg_exams_dedup\n    GROUP BY 1\n)\nSELECT count(*) AS patients,\n       sum(CASE WHEN exams > 1 THEN 1 ELSE 0 END) AS repeat_patients,\n       round(100.0 * sum(CASE WHEN exams > 1 THEN 1 ELSE 0 END) / count(*), 1) AS repeat_pct\nFROM per_patient;",
        note="Repeat share is the number a service line cares about. It also explains why a cohort analysis is possible at all.",
    ),
    dict(
        n="3.9", week=3, diff="hard", title="Which protocols make up 80% of the work?",
        prompt="Order protocols by exam count. Find the smallest number of protocols that together reach 80% of all exams, and the cumulative share at that point.",
        hint="Sort by exams, add a running total with a window, divide by the total with a second window over the empty frame, then keep the first row that crosses 80%.",
        sql="WITH counts AS (\n    SELECT p.protocol_name, count(*) AS exams\n    FROM wh.fact_exam f\n    JOIN wh.dim_protocol p ON p.protocol_key = f.protocol_key\n    GROUP BY 1\n), shares AS (\n    SELECT protocol_name,\n           exams,\n           sum(exams) OVER (ORDER BY exams DESC, protocol_name) AS running_exams,\n           sum(exams) OVER () AS total_exams\n    FROM counts\n), ranked AS (\n    SELECT protocol_name,\n           row_number() OVER (ORDER BY exams DESC, protocol_name) AS rn,\n           1.0 * running_exams / total_exams AS cumulative_share\n    FROM shares\n)\nSELECT rn AS protocols_needed,\n       protocol_name AS last_protocol,\n       round(100 * cumulative_share, 1) AS cumulative_pct\nFROM ranked\nWHERE cumulative_share >= 0.8\nORDER BY rn\nLIMIT 1;",
        note="<code>sum(exams) OVER ()</code> is a grand total, not a running one: no <code>ORDER BY</code> inside the window. This is the Pareto check every service line should run.",
    ),
    dict(
        n="3.10", week=3, diff="hard", title="Longest quiet gap per scanner",
        prompt="For each scanner, find the longest gap in days between two completed exams. Show the three largest gaps.",
        hint="<code>lag()</code> the exam date per scanner. The difference to the current date is the gap. Ignore the first row.",
        sql="WITH per_scanner AS (\n    SELECT sc.scanner_label,\n           CAST(f.scheduled_at AS DATE) AS exam_date,\n           lag(CAST(f.scheduled_at AS DATE)) OVER (\n               PARTITION BY sc.scanner_label ORDER BY f.scheduled_at\n           ) AS previous_date\n    FROM wh.fact_exam f\n    JOIN wh.dim_scanner sc ON sc.scanner_key = f.scanner_key\n    WHERE f.is_completed = 1\n), gaps AS (\n    SELECT scanner_label,\n           max(CAST(exam_date - previous_date AS INTEGER)) AS longest_gap_days\n    FROM per_scanner\n    WHERE previous_date IS NOT NULL\n    GROUP BY 1\n)\nSELECT scanner_label, longest_gap_days\nFROM gaps\nORDER BY longest_gap_days DESC\nLIMIT 3;",
        note="A long gap next to a downtime event is a story. Join <code>staging.stg_events</code> to check it.",
    ),
    # ---------------------------------------------------------------- week 4
    dict(
        n="4.1", week=4, diff="easy", title="Count the marts",
        prompt="Show each mart table and its row count, in one result.",
        hint="Five tables, five <code>SELECT</code> branches, joined with <code>UNION ALL</code>.",
        sql="SELECT 'scanner_utilization_monthly' AS mart, count(*) AS rows FROM marts.scanner_utilization_monthly\nUNION ALL SELECT 'report_tat_monthly', count(*) FROM marts.report_tat_monthly\nUNION ALL SELECT 'protocol_performance', count(*) FROM marts.protocol_performance\nUNION ALL SELECT 'patient_access', count(*) FROM marts.patient_access\nUNION ALL SELECT 'exam_wide', count(*) FROM marts.exam_wide;",
        note="A row count per mart is the cheapest smoke test after a build. Zero rows is a failed run, not an empty month.",
    ),
    dict(
        n="4.2", week=4, diff="easy", title="Weakest room in March 2026",
        prompt="From the utilisation mart, show the three scanners with the lowest utilisation in <code>2026-03</code>.",
        hint="Filter the month with a plain string, then sort by the percentage.",
        sql="SELECT scanner_label, exams, utilization_pct\nFROM marts.scanner_utilization_monthly\nWHERE year_month = '2026-03'\nORDER BY utilization_pct\nLIMIT 3;",
        note="Low utilisation with high downtime is a maintenance story. Low utilisation with no downtime is a booking story. Check both columns.",
    ),
    dict(
        n="4.3", week=4, diff="easy", title="Scan minutes by month in 2026",
        prompt="For completed exams from 2026 onward, show month, total scan minutes and exam count.",
        hint="<code>sum(scan_minutes)</code> and <code>count(*)</code> in the same <code>SELECT</code>, filtered by a date literal.",
        sql="SELECT strftime(scheduled_at, '%Y-%m') AS month_key,\n       sum(scan_minutes) AS scan_minutes,\n       count(*) AS exams\nFROM wh.fact_exam\nWHERE is_completed = 1\n  AND scheduled_at >= DATE '2026-01-01'\nGROUP BY 1\nORDER BY 1;",
        note="Minutes are the unit of capacity. Exams are the unit of billing. Keep both in a report so nobody has to ask.",
    ),
    dict(
        n="4.4", week=4, diff="easy", title="How wide is the wide mart?",
        prompt="How many columns does <code>marts.exam_wide</code> have? Read the catalog, not the code.",
        hint="<code>information_schema.columns</code> lists every column of every table.",
        sql="SELECT count(*) AS columns_in_exam_wide\nFROM information_schema.columns\nWHERE table_schema = 'marts'\n  AND table_name = 'exam_wide';",
        note="The catalog is the source of truth. A view can be wider than the script that made it, after one careless <code>SELECT *</code>.",
    ),
    dict(
        n="4.5", week=4, diff="medium", title="Capacity minus downtime",
        prompt="For June 2025, show each scanner's capacity, downtime, available minutes and availability percentage. Lowest availability first.",
        hint="<code>capacity_minutes - downtime_minutes</code> is available time. Divide by capacity, not by available time.",
        sql="SELECT scanner_label,\n       capacity_minutes,\n       downtime_minutes,\n       capacity_minutes - downtime_minutes AS available_minutes,\n       round(100.0 * (capacity_minutes - downtime_minutes) / capacity_minutes, 1) AS availability_pct\nFROM marts.scanner_utilization_monthly\nWHERE year_month = '2025-06'\nORDER BY availability_pct\nLIMIT 3;",
        note="Availability is the ceiling. Utilisation can never be higher than it, so always report the two together.",
    ),
    dict(
        n="4.6", week=4, diff="medium", title="Months above half capacity",
        prompt="List the months in which at least one scanner ran above 50% utilisation, with the number of scanners and the best percentage.",
        hint="Filter rows in <code>WHERE</code>, then group by month. Use <code>max()</code> for the best.",
        sql="SELECT year_month,\n       count(*) AS scanner_months,\n       round(max(utilization_pct), 1) AS best_pct\nFROM marts.scanner_utilization_monthly\nWHERE utilization_pct > 50\nGROUP BY 1\nORDER BY 1;",
        note="A single busy room is not a busy site. Compare <code>count(*)</code> with the fleet size before you call a month full.",
    ),
    dict(
        n="4.7", week=4, diff="medium", title="Late feed, already loaded?",
        prompt="How many rows of <code>raw.exams_incremental</code> are already in the fact table, and how many are new?",
        hint="<code>count(f.exam_id)</code> counts matches, because <code>count(*)</code> would count the NULL side of the join too.",
        sql="SELECT count(*) AS feed_rows,\n       count(f.exam_id) AS already_in_fact,\n       count(*) - count(f.exam_id) AS new_rows\nFROM raw.exams_incremental i\nLEFT JOIN wh.fact_exam f ON f.exam_id = i.exam_id;",
        note="This is the pre-flight check before an incremental load. If <code>new_rows</code> is zero, the upsert is a no-op and that is fine.",
    ),
    dict(
        n="4.8", week=4, diff="medium", title="Four-week moving average",
        prompt="Show weekly completed exams and a four-week moving average for the five most recent weeks.",
        hint="<code>avg(exams) OVER (ORDER BY week_start ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)</code>. Sort the output descending after the window is computed.",
        sql="WITH weekly AS (\n    SELECT date_trunc('week', scheduled_at) AS week_start,\n           count(*) AS exams\n    FROM wh.fact_exam\n    WHERE is_completed = 1\n    GROUP BY 1\n)\nSELECT week_start,\n       exams,\n       round(avg(exams) OVER (\n           ORDER BY week_start\n           ROWS BETWEEN 3 PRECEDING AND CURRENT ROW\n       ), 1) AS ma_4_weeks\nFROM weekly\nORDER BY week_start DESC\nLIMIT 5;",
        note="The first three weeks have a shorter window, so their average is not comparable. Say so when you chart it.",
    ),
    dict(
        n="4.9", week=4, diff="hard", title="Backfill the late feed",
        prompt="Show monthly fact volume from 2026 on, the late rows that would be added from <code>raw.exams_incremental</code>, and the total after the backfill. Count only feed rows whose <code>exam_id</code> is not already in the fact table.",
        hint="Two CTEs: one grouped feed of genuinely new rows, one grouped fact. <code>LEFT JOIN</code> them and add with <code>coalesce</code>.",
        sql="WITH late AS (\n    SELECT strftime(scheduled_at, '%Y-%m') AS month_key, count(*) AS exams\n    FROM raw.exams_incremental i\n    WHERE NOT EXISTS (\n        SELECT 1 FROM wh.fact_exam f WHERE f.exam_id = i.exam_id\n    )\n    GROUP BY 1\n), current_month AS (\n    SELECT strftime(scheduled_at, '%Y-%m') AS month_key, count(*) AS exams\n    FROM wh.fact_exam\n    GROUP BY 1\n)\nSELECT c.month_key,\n       c.exams AS before_backfill,\n       coalesce(l.exams, 0) AS late_rows,\n       c.exams + coalesce(l.exams, 0) AS after_backfill\nFROM current_month c\nLEFT JOIN late l USING (month_key)\nWHERE c.month_key >= '2026-01'\nORDER BY c.month_key;",
        note="The <code>NOT EXISTS</code> guard is what makes a backfill safe to run twice. Without it, a second run duplicates the month.",
    ),
    dict(
        n="4.10", week=4, diff="hard", title="Worst month against the best month",
        prompt="For each scanner, show its worst month by utilisation, the utilisation in that month, its best month's utilisation, and the gap in points. Largest gap first, top five.",
        hint="<code>row_number()</code> finds the worst month. <code>max(...) OVER (PARTITION BY ...)</code> puts the best in the same row.",
        sql="WITH ranked AS (\n    SELECT scanner_label,\n           year_month,\n           utilization_pct,\n           row_number() OVER (PARTITION BY scanner_label ORDER BY utilization_pct) AS worst_rank,\n           max(utilization_pct) OVER (PARTITION BY scanner_label) AS best_pct\n    FROM marts.scanner_utilization_monthly\n)\nSELECT scanner_label,\n       year_month AS worst_month,\n       utilization_pct AS worst_pct,\n       best_pct,\n       round(best_pct - utilization_pct, 1) AS gap_points\nFROM ranked\nWHERE worst_rank = 1\nORDER BY gap_points DESC\nLIMIT 5;",
        note="A wide gap between best and worst month is a scheduling problem you can fix. A flat profile is a capacity problem you cannot fix with a rota.",
    ),
]

# The task brief shown on the page. The learner writes this query; the walkthrough
# above it in the week page shows the pattern.
TASKS = {
    "1.1": "Write a query that counts every row in <code>raw.exams</code> and names the column <code>exams</code>.",
    "1.2": "Write a query that counts the exams in each <code>status</code>, largest count first.",
    "1.3": "Write a query that lists every scanner with its id, manufacturer, model and field strength. Strongest field first, then id.",
    "1.4": "Write a query that lists each distinct <code>coil</code> in <code>raw.series</code>, alphabetically.",
    "1.5": "Write a query that counts exams per month as <code>YYYY-MM</code> and returns the three busiest months.",
    "1.6": "Write a query that counts patients per insurance group, replaces a missing value with <code>(missing)</code>, and returns the top four groups.",
    "1.7": "Write a query that shows completed exams per body part with the average and median scan minutes, longest median first.",
    "1.8": "Write a query that shows exams, lost exams (cancelled plus no-show) and lost percentage per site, worst site first.",
    "1.9": "Write a query that returns the 3.0T scanner with the highest average scan minutes among rooms with 500 or more completed exams.",
    "1.10": "Write a query that returns the busiest month and its exam count for each site, one row per site.",
    "2.1": "Write a query that counts the rows in <code>wh.fact_exam</code>.",
    "2.2": "Write a query that returns one row per dimension with its name and row count, for four dimensions.",
    "2.3": "Write a query that counts completed exams that have no report.",
    "2.4": "Write a query that returns the number of protocols and the number that require contrast.",
    "2.5": "Write a query that returns fact rows, distinct accessions and the difference, to prove the fact grain.",
    "2.6": "Write a query that counts fact rows whose patient key is missing from the patient dimension.",
    "2.7": "Write a query that returns the protocol count, the protocols with two versions, and the largest version count.",
    "2.8": "Write a query that counts feed rows whose <code>scanner_id</code> is not in <code>raw.scanners</code>.",
    "2.9": "Write a query that shows completed exams, missing reports and missing percentage per scanner, only above 1.5%.",
    "2.10": "Write a query that returns the accessions with two feed rows, their oldest and newest ingest time, and the gap in minutes. Largest gap first, top three.",
    "3.1": "Write a query that shows each body part, its exam count and its volume rank.",
    "3.2": "Write a query that returns month, exams and the cumulative exam count, in month order.",
    "3.3": "Write a query that buckets completed exams into turnaround bands and counts each band, in band order.",
    "3.4": "Write a query that returns the protocol count, how many names start with <code>MRI </code>, and how many do not.",
    "3.5": "Write a query that returns the two busiest protocols for each body part.",
    "3.6": "Write a query that returns the three largest month-over-month drops in exam volume.",
    "3.7": "Write a query that compares 1.5T and 3.0T rooms: exam count, median and 90th percentile scan minutes.",
    "3.8": "Write a query that returns patient count, repeat patients and the repeat share as a percentage.",
    "3.9": "Write a query that returns the smallest number of protocols that reach 80% of all exams, and the cumulative share at that point.",
    "3.10": "Write a query that returns the three largest gaps in days between completed exams on each scanner.",
    "4.1": "Write a query that returns each mart table with its row count, in one result.",
    "4.2": "Write a query that returns the three scanners with the lowest utilisation in March 2026.",
    "4.3": "Write a query that returns month, total scan minutes and exam count for completed exams from 2026 on.",
    "4.4": "Write a query that counts the columns of <code>marts.exam_wide</code> from the catalog.",
    "4.5": "Write a query that returns capacity, downtime, available minutes and availability percentage for June 2025. Lowest availability first.",
    "4.6": "Write a query that lists the months where at least one scanner ran above 50% utilisation, with the scanner count and the best percentage.",
    "4.7": "Write a query that returns feed rows, rows already in the fact table, and new rows.",
    "4.8": "Write a query that returns weekly completed exams and a four-week moving average, newest five weeks.",
    "4.9": "Write a query that shows monthly fact volume from 2026 on, the late feed rows and the total after the backfill.",
    "4.10": "Write a query that shows each scanner's worst month, its worst and best utilisation, and the gap in points. Largest gap first, top five.",
}

BADGE = {"easy": "badge--ok", "medium": "badge--warn", "hard": "badge--danger"}
LABEL = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}


def fmt(v):
    if v is None:
        return "NULL"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def run(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return cols, rows


def check_line(cols, rows):
    """The self-check: shape of the result, without giving the answer away."""
    if not rows:
        return "Check: the result should not be empty."
    row_word = "row" if len(rows) == 1 else "rows"
    col_list = ", ".join(f"<code>{html.escape(c)}</code>" for c in cols)
    return (f"Check your result: <strong>{len(rows)} {row_word}</strong>, "
            f"columns {col_list}.")


def answer_line(cols, rows):
    if not rows:
        return "The query returned no rows."
    if len(rows) == 1 and len(cols) == 1:
        return f"Answer: <strong>{html.escape(fmt(rows[0][0]))}</strong>."
    shown = rows[:6]
    parts = []
    for r in shown:
        parts.append(" · ".join(html.escape(fmt(v)) for v in r))
    more = "" if len(rows) <= 6 else f" … and {len(rows) - 6} more."
    count = "1 row" if len(rows) == 1 else f"{len(rows)} rows"
    return f"Output ({count}): <code>{'; '.join(parts)}</code>{more}"


def main():
    con = duckdb.connect(DB, read_only=True)
    totals = {"easy": 0, "medium": 0, "hard": 0}
    for p in P:
        cols, rows = run(con, p["sql"])
        p["_answer"] = answer_line(cols, rows)
        p["_check"] = check_line(cols, rows)
        p["_task"] = TASKS[p["n"]]
        p["_cols"] = cols
        totals[p["diff"]] += 1
    con.close()

    out = []
    add = out.append
    add(HEAD.format(total=len(P), easy=totals["easy"], medium=totals["medium"], hard=totals["hard"]))

    # filter bar
    add('<div class="filter-row" role="group" aria-label="Filter problems by difficulty">')
    add(f'<button class="filter-btn is-on" type="button" data-diff="all">All <span class="filter-count">{len(P)}</span></button>')
    for d in ("easy", "medium", "hard"):
        add(f'<button class="filter-btn" type="button" data-diff="{d}">{LABEL[d]} <span class="filter-count">{totals[d]}</span></button>')
    add('<span class="small muted filter-note" id="filter-note">Showing all 40 problems.</span>')
    add("</div>")

    add('<div class="callout callout--mri">'
        '<span class="callout-title">How to work a problem</span>'
        '<p>Read the question. Write the query yourself. Open the hint only when you are stuck. '
        'Then open the solution and compare. The answer under the solution came from the lab database, '
        'so it is the answer your query must return.</p>'
        '<p style="margin-bottom:0;">Start at Easy. A task is finished when you can explain the query out loud, not when it runs.</p>'
        '</div>')

    for w in (1, 2, 3, 4):
        meta = WEEKS[w]
        probs = [p for p in P if p["week"] == w]
        add(f'<section id="week-{w}">')
        add(f'<h2>{html.escape(meta["title"])}</h2>')
        add(f'<p>{meta["blurb"]}</p>')
        add(f'<p class="small muted">Topics: {meta["sub"]} · {len(probs)} tasks · '
            f'{sum(1 for p in probs if p["diff"] == "hard")} hard · write the query, then check the solution</p>')
        for i, p in enumerate(probs, start=1):
            pid = f'p{p["n"].replace(".", "-")}'
            add(f'<article class="exercise problem" data-problem data-diff="{p["diff"]}" id="{pid}">')
            add('  <div class="exercise-head">'
                f'<span class="badge {BADGE[p["diff"]]}">{LABEL[p["diff"]]}</span>'
                f'<h4>Task {p["n"]} — {p["title"]}</h4>'
                f'<span class="small muted">Week {w}</span></div>')
            add(f'  <p class="task"><span class="task-label">Your task</span>{p["_task"]}</p>')
            add(f'  <p class="small muted">{p["_check"]}</p>')
            add(f'  <details class="hint"><summary>Hint</summary><p>{p["hint"]}</p></details>')
            add('  <details class="solution"><summary>Show solution</summary>')
            add('    <div class="code code--sql"><div class="code-head"><span class="lang">sql</span></div>'
                f'<pre><code>{html.escape(p["sql"])}</code></pre></div>')
            add(f'    <p class="small">{p["_answer"]}</p>')
            add(f'    <p class="small muted">{p["note"]}</p>')
            add('  </details>')
            add('</article>')
        add('</section>')

    add(SOLO)
    add(FOOT)
    with open("problems.html", "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"wrote problems.html with {len(P)} problems: {totals}")


HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SQL task sets — 40 graded query tasks | MRI Ops SQL Bootcamp</title>
<meta name="description" content="Forty MRI operations SQL tasks graded easy, medium and hard. Write the query, check the result, then open the hint or the solution. Every answer matches the lab database.">
<link rel="stylesheet" href="assets/css/styles.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%2334e0cf'/%3E%3Ctext x='16' y='22' font-family='monospace' font-size='14' font-weight='bold' text-anchor='middle' fill='%2304121a'%3ESQL%3C/text%3E%3C/svg%3E">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>

<header class="topbar">
  <a class="brand" href="index.html">
    <span class="brand-mark">MR</span>
    <span>MRI Ops SQL Bootcamp<small>4 weeks · data engineering</small></span>
  </a>
  <button class="menu-toggle" type="button" aria-expanded="false">Menu</button>
  <nav class="nav" aria-label="Main">
    <a href="index.html">Overview</a>
    <a href="setup.html">Lab setup</a>
    <a href="postgres.html">Postgres</a>
    <a href="week-1.html">Week 1</a>
    <a href="week-2.html">Week 2</a>
    <a href="week-3.html">Week 3</a>
    <a href="week-4.html">Week 4</a>
    <a href="problems.html">Problems</a>
    <a href="projects.html">Projects</a>
    <a href="capstone.html">Capstone</a>
  </nav>
</header>

<main id="main" class="layout layout--single">

  <div class="page-head">
    <p class="eyebrow">Practice · graded SQL task sets</p>
    <h1>Forty SQL tasks. Three levels. One MRI lab.</h1>
    <p class="lede">
      Each task is a query an imaging operations team needs: scanner volume, protocol time, late reports.
      You write the SQL in your own lab. The page gives the result shape to check against, a hint,
      and the solution for when you are done.
    </p>
    <div class="meta-chips">
      <span class="chip"><strong>{total}</strong> SQL tasks</span>
      <span class="chip"><strong>{easy}</strong> easy</span>
      <span class="chip"><strong>{medium}</strong> medium</span>
      <span class="chip"><strong>{hard}</strong> hard</span>
      <span class="chip">hint + solution for every task</span>
    </div>
  </div>

  <h2 id="how">How a task works</h2>
  <p>
    Do the lesson walkthrough first. Then open the task set for that week and write the query yourself.
    You get the question, the columns and the row count to aim for, and a hint if you get stuck.
    The solution stays closed until you open it. Compare your query with it, not your memory.
  </p>
  <ol class="steps">
    <li><b>Read the task</b>The brief says what to return. The check line says how many rows and which columns.</li>
    <li><b>Write the query</b>Start from the walkthrough pattern in the lesson. Change the tables, filters and groups.</li>
    <li><b>Check the shape</b>Row count and column names must match the check line. That is how you know you are close.</li>
    <li><b>Open the solution</b>Only after a real attempt. If yours differs, decide which one you would put in a repo.</li>
  </ol>
  <div class="card-grid">
    <div class="card">
      <span class="tag">Easy</span>
      <h4>One table, one clause</h4>
      <p>Count, filter, sort, group. If you did the walkthrough, you have written this shape already.</p>
    </div>
    <div class="card">
      <span class="tag">Medium</span>
      <h4>Join plus logic</h4>
      <p>A join, a filter and a calculation, or a window over a grouped result. This is most of the job.</p>
    </div>
    <div class="card">
      <span class="tag">Hard</span>
      <h4>Plan before you type</h4>
      <p>Pareto cuts, orphan audits, a backfill that cannot duplicate. Write the steps on paper, then code them.</p>
    </div>
  </div>
  <p class="small muted">All answers run on DuckDB. On the PostgreSQL track, use the
  <a href="postgres.html#map">syntax map</a> for the handful of functions that differ.</p>

"""

SOLO = """  <h2 id="solo">Ready for the solo work?</h2>
  <p>
    The problem sets test one skill at a time. The projects test a whole pipeline. When Week 4 ends,
    the capstone is the only set with no worked answer, and that is on purpose.
  </p>
  <div class="card-grid">
    <div class="card">
      <span class="tag">Projects</span>
      <h4>Three guided builds</h4>
      <p>Warehouse EDA, pipeline build, and the reporting marts. Step-by-step, with the numbers to check against.</p>
      <p style="margin-bottom:0;"><a class="btn" href="projects.html">Open the projects →</a></p>
    </div>
    <div class="card">
      <span class="tag">Capstone</span>
      <h4>One build you own</h4>
      <p>A guided walkthrough plus a solo scope, a rubric out of 100 and a five-minute pitch.</p>
      <p style="margin-bottom:0;"><a class="btn btn--primary" href="capstone.html">Open the capstone →</a></p>
    </div>
  </div>

</main>

<footer class="footer">
  <div class="footer-inner">
    <div>
      <strong style="color:var(--text);">MRI Ops SQL Bootcamp</strong><br>
      SQL for data engineering, taught with imaging operations data.<br>
      Synthetic dataset · no protected health information.
    </div>
    <nav aria-label="Footer">
      <a href="setup.html">Lab setup</a>
      <a href="postgres.html">PostgreSQL</a>
      <a href="week-1.html">Week 1</a>
      <a href="week-2.html">Week 2</a>
      <a href="week-3.html">Week 3</a>
      <a href="week-4.html">Week 4</a>
      <a href="problems.html">Problems</a>
      <a href="projects.html">Projects</a>
      <a href="capstone.html">Capstone</a>
    </nav>
  </div>
</footer>

<script src="assets/js/app.js"></script>
</body>
</html>
"""

FOOT = ""


if __name__ == "__main__":
    main()
