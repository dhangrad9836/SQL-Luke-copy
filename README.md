# MRI Ops SQL Bootcamp

A four-week, project-based SQL for data engineering course built on synthetic MRI operations data.

**Live site:** publish this repo with GitHub Pages (Settings → Pages → Deploy from branch → `main` / root).
`.nojekyll` is included so the `assets/` folder serves as-is.

## What is in here

| Path | What it is |
| --- | --- |
| `index.html` | Course overview and 4-week plan |
| `setup.html` | Step-by-step DuckDB lab setup (Windows, macOS, Linux) |
| `problems.html` | 40 graded SQL tasks (easy, medium, hard): write the query, check the shape, then open the hint or solution |
| `postgres.html` | Alternative PostgreSQL 16 track: setup, syntax map, week-by-week changes |
| `postgres/` | Tested PostgreSQL build: schema, load, staging, warehouse, marts, tests, upsert, SCD2 |
| `week-1.html` … `week-4.html` | 20 lab days: lessons, walkthroughs, exercises, problems |
| `projects.html` | Guided and solo project briefs |
| `project-1.html` … `project-3.html` | Guided walkthrough projects |
| `capstone.html` | Guided + solo capstone, rubric, submission checklist |
| `data/csv/` | Synthetic MRI operations dataset (11,160 exams, 8 scanners, 18 months) |
| `sql/` | Lab scripts: schema, load, staging, warehouse, marts, tests, incremental load |
| `tools/` | Dataset generator, lab builder, problem set generator |
| `docs/data-profile.md` | Generated profile with the expected answers used in the lessons |

## Build the lab in 3 commands

```bash
python3 tools/generate_dataset.py     # only needed if data/csv is missing
pip install duckdb pandas             # pandas is used to print the data profile
python3 tools/build_lab.py            # creates mri_ops.duckdb and docs/data-profile.md
```

Then open the database:

```bash
duckdb mri_ops.duckdb
```

## PostgreSQL alternative

The whole course also runs on PostgreSQL 16. The scripts in `postgres/` were tested against
PostgreSQL 16.2 and return the same numbers as the DuckDB lab.

```bash
docker compose -f postgres/docker-compose.yml up -d
./postgres/run_all.sh "postgresql://mri:change_me_locally@localhost:5432/mri_ops"
```

Start with `postgres/01_create_schema.sql`, `02_load_raw.sql` and `03_verify.sql`, then follow
`postgres.html`. Run psql from the repo root: the load file uses relative CSV paths.

## Dataset

Fully synthetic. No real patient, scanner or site data. 2,600 patients, 11,160 exams
(2025-01-01 → 2026-06-30), 8 scanners across 3 sites, 69,039 DICOM series, 10,578 reports,
290 scanner downtime events, 4,412 contrast injections, plus a late feed for incremental loads.
Regenerate any time with `python3 tools/generate_dataset.py` (fixed random seed).

Never commit real patient data, DICOM files or RIS exports to a repository.

## Credit

Structure inspired by public SQL for data engineering courses. All lessons, exercises,
projects and data here are original and MRI-specific.
