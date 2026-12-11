"""Generate the synthetic MRI operations dataset used by the bootcamp.

The data is fake but shaped like a real RIS / PACS export: study level
(exams), series level (DICOM series), and the operational logs around them
(arrivals, scanner downtime, contrast injections, report turnaround).

Run from the repo root:  python tools/generate_dataset.py
Writes CSVs to data/csv/ with a fixed seed, so results are reproducible.
"""

import csv
import os
import random
from datetime import datetime, timedelta

random.seed(20260101)
OUT = os.path.join("data", "csv")
os.makedirs(OUT, exist_ok=True)

START = datetime(2025, 1, 1, 7, 0, 0)
END = datetime(2026, 6, 30, 20, 0, 0)


def write_csv(name, rows, headers):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    print("%-26s %6d rows" % (name, len(rows)))


def iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def rand_dt(a, b):
    delta = int((b - a).total_seconds())
    return a + timedelta(seconds=random.randint(0, max(delta, 1)))


# ---------------------------------------------------------------- sites
sites = [
    (1, "Northgate Imaging Center", "Portland", "OR", 3),
    (2, "Riverbend Hospital MRI", "Salem", "OR", 2),
    (3, "Cascade Ortho & Spine", "Bend", "OR", 2),
]
write_csv("sites.csv", sites, ["site_id", "site_name", "city", "state", "scanner_count"])

# ---------------------------------------------------------------- scanners
scanner_rows = [
    (101, 1, "Siemens", "MAGNETOM Vida", 3.0, "2021-03-14", "VE11C"),
    (102, 1, "GE", "SIGNA Premier", 3.0, "2019-08-02", "SIGNA MR30"),
    (103, 1, "Siemens", "MAGNETOM Altea", 1.5, "2016-05-27", "VE11C"),
    (104, 2, "Philips", "Ingenia Ambition", 1.5, "2020-11-09", "R5.7"),
    (105, 2, "GE", "SIGNA Voyager", 3.0, "2022-06-18", "SIGNA MR30"),
    (106, 3, "Siemens", "MAGNETOM Sola", 1.5, "2018-02-21", "VE11C"),
    (107, 3, "Canon", "Vantage Elan", 1.5, "2017-09-30", "V6.0"),
    (108, 1, "Siemens", "MAGNETOM Vida", 3.0, "2024-01-15", "XA30"),
]
write_csv(
    "scanners.csv",
    scanner_rows,
    ["scanner_id", "site_id", "manufacturer", "model", "field_strength_t", "install_date", "software_version"],
)

scanner_site = {r[0]: r[1] for r in scanner_rows}

# ---------------------------------------------------------------- protocols
protocol_defs = [
    ("MRI Brain WO Contrast", "Brain", "T1 MPRAGE", "T1", 0, 8.2, 2000, 1.0, 18),
    ("MRI Brain WO Contrast", "Brain", "T2 TSE", "T2", 0, 94.0, 4200, 4.0, 14),
    ("MRI Brain WO Contrast", "Brain", "FLAIR", "FLAIR", 0, 96.0, 9000, 4.0, 16),
    ("MRI Brain WO Contrast", "Brain", "DWI EPI", "DWI", 0, 88.0, 5200, 5.0, 12),
    ("MRI Brain W Contrast", "Brain", "T1 MPRAGE", "T1", 1, 8.2, 2000, 1.0, 18),
    ("MRI Brain W Contrast", "Brain", "T1 POST GAD", "T1", 1, 9.4, 2100, 1.0, 17),
    ("MRI Pituitary WO/W Contrast", "Brain", "T1 Dynamic POST", "T1", 1, 12.0, 450, 2.0, 22),
    ("MRI C-Spine", "Spine", "T2 Sag TSE", "T2", 0, 108.0, 3800, 3.0, 15),
    ("MRI C-Spine", "Spine", "T1 Sag TSE", "T1", 0, 11.0, 620, 3.0, 13),
    ("MRI L-Spine WO Contrast", "Spine", "T2 Sag TSE", "T2", 0, 110.0, 4000, 3.0, 16),
    ("MRI L-Spine WO Contrast", "Spine", "STIR", "STIR", 0, 62.0, 5000, 4.0, 14),
    ("MRI L-Spine W/WO Contrast", "Spine", "T1 POST GAD", "T1", 1, 12.5, 700, 3.0, 14),
    ("MRI Knee WO Contrast", "Musculoskeletal", "PD FatSat", "PD", 0, 38.0, 3400, 3.0, 17),
    ("MRI Knee WO Contrast", "Musculoskeletal", "T2 FatSat", "T2", 0, 76.0, 4200, 3.0, 15),
    ("MRI Shoulder Arthrogram", "Musculoskeletal", "T1 FatSat", "T1", 1, 10.0, 650, 2.5, 19),
    ("MRI Ankle WO Contrast", "Musculoskeletal", "PD FatSat", "PD", 0, 36.0, 3200, 2.5, 16),
    ("MRI Abdomen WO/W Contrast", "Body", "LAVA POST", "T1", 1, 4.2, 4.0, 5.0, 12),
    ("MRI Abdomen WO/W Contrast", "Body", "T2 SSFSE", "T2", 0, 88.0, 1100, 6.0, 11),
    ("MRI Liver WO/W Contrast", "Body", "LAVA Dynamic", "T1", 1, 4.4, 4.5, 5.0, 11),
    ("MRI Pelvis WO/W Contrast", "Body", "T2 Propeller", "T2", 0, 102.0, 5200, 5.0, 16),
    ("MRI Prostate Multiparametric", "Body", "DWI High-B", "DWI", 0, 78.0, 4800, 3.0, 24),
    ("MRI Prostate Multiparametric", "Body", "DCE Perfusion", "T1", 1, 3.6, 5.0, 3.0, 26),
    ("MRCP", "Body", "3D MRCP", "T2", 0, 620.0, 4000, 2.0, 20),
    ("MRA Head WO Contrast", "Vascular", "TOF 3D", "MRA", 0, 3.6, 21.0, 0.8, 17),
    ("MRA Neck WO Contrast", "Vascular", "TOF 3D", "MRA", 0, 4.1, 24.0, 0.9, 18),
    ("MRI Cardiac Function", "Cardiac", "Cine SSFP", "CINE", 0, 1.4, 45.0, 6.0, 28),
    ("MRI Cardiac Viability", "Cardiac", "LGE", "IR", 1, 3.2, 700, 6.0, 30),
    ("MRI Breast WO/W Contrast", "Breast", "DCE VIBRANT", "T1", 1, 2.4, 5.4, 1.2, 24),
    ("MRI Breast WO/W Contrast", "Breast", "T2 STIR", "STIR", 0, 68.0, 4800, 4.0, 13),
]

protocol_rows = []
protocol_ids = {}
pid = 2001
for name, body, seq_label, seq_type, contrast, te, tr, slice, acq in protocol_defs:
    protocol_rows.append(
        (pid, name, body, seq_label, seq_type, "Y" if contrast else "N", te, tr, slice, acq)
    )
    protocol_ids[(name, seq_label)] = pid
    pid += 1
write_csv(
    "protocols.csv",
    protocol_rows,
    [
        "protocol_id",
        "protocol_name",
        "body_part",
        "sequence_label",
        "sequence_type",
        "requires_contrast",
        "te_ms",
        "tr_ms",
        "slice_thickness_mm",
        "acquisition_min",
    ],
)

# ---------------------------------------------------------------- staff
staff_rows = []
role_list = [
    ("Radiologist", 14),
    ("MRI Technologist", 22),
    ("Scheduler", 6),
    ("Front Desk", 8),
    ("Imaging Nurse", 5),
    ("Physicist", 2),
]
sid = 900
first = ["Dana", "Avery", "Rae", "Kai", "Noor", "Sam", "Ines", "Tomas", "Priya", "Owen",
         "Lena", "Micah", "Jules", "Ana", "Dev", "Maya", "Ravi", "Nia", "Eli", "Zoe",
         "Hugo", "Iris", "Wren", "Jae", "Milo", "Tess", "Arun", "Cara", "Nico", "Bea",
         "Leah", "Theo", "Sana", "Quinn", "Ira", "Marta", "Pax", "Rosa", "Yuki", "Alex"]
last = ["Okafor", "Nguyen", "Patel", "Morales", "Kim", "Hansen", "Diaz", "Brennan", "Silva",
        "Wexler", "Banerjee", "Ortiz", "Chen", "Abara", "Novak", "Fischer", "Reyes", "Lund",
        "Mbeki", "Rossi", "Park", "Dube", "Ellis", "Kumar", "Sato"]
for role, count in role_list:
    for _ in range(count):
        sid += 1
        staff_rows.append(
            (
                sid,
                random.choice(first) + " " + random.choice(last),
                role,
                random.choice([1, 1, 2, 2, 3, 3]),
                (START - timedelta(days=random.randint(200, 4200))).strftime("%Y-%m-%d"),
                random.choice(["active", "active", "active", "active", "inactive"]),
            )
        )
write_csv("staff.csv", staff_rows, ["staff_id", "staff_name", "role", "site_id", "hire_date", "employment_status"])
radiologists = [r[0] for r in staff_rows if r[2] == "Radiologist"]
schedulers = [r[0] for r in staff_rows if r[2] == "Scheduler"]

# ---------------------------------------------------------------- patients
patients = []
insurances = ["Commercial", "Medicare", "Medicaid", "Self-pay", "Workers Comp", None]
for i in range(1, 2601):
    age = random.randint(18, 88)
    birth = datetime(2026, 1, 1) - timedelta(days=age * 365 + random.randint(0, 364))
    patients.append(
        (
            i,
            "MRN%06d" % (100000 + i),
            birth.strftime("%Y-%m-%d"),
            random.choice(["F", "M", "F", "M", "X"]),
            "%05d" % random.randint(97000, 97999),
            random.choice(insurances),
            random.choice(["English", "English", "English", "Spanish", "Vietnamese", "ASL"]),
            (START - timedelta(days=random.randint(10, 900))).strftime("%Y-%m-%d"),
        )
    )
write_csv(
    "patients.csv",
    patients,
    ["patient_id", "mrn", "birth_date", "sex", "zip_code", "insurance", "preferred_language", "first_visit_date"],
)

# ---------------------------------------------------------------- exams
protocol_names = sorted({p[0] for p in protocol_defs})
protocol_by_name = {}
for p in protocol_defs:
    protocol_by_name.setdefault(p[0], []).append(p)

exams = []
series = []
reports = []
injections = []
contrast_agents = ["Gadobutrol", "Gadoteridol", "Gadavist", "Dotarem"]
low_demand = {"Cardiac", "Breast", "Pituitary", "Vascular"}

exam_id = 500000
series_id = 7000000
report_id = 800000
injection_id = 900000
scan_ids = [r[0] for r in scanner_rows]

# repeat visitors are common in imaging, so patient picks are skewed (zipf-like)
patient_weights = [1.0 / (i + 2) for i in range(len(patients))]

# schedule 3 slots per hour across the work day, 5 days a week
slot = START
slots = []
while slot < END:
    if slot.weekday() < 5:
        for hour in (7, 8, 9, 10, 11, 13, 14, 15, 16, 17):
            for minute in (0, 20, 40):
                slots.append(slot.replace(hour=hour, minute=minute))
    slot += timedelta(days=1)

random.shuffle(slots)
slots = sorted(slots[:11000])

for sched in slots:
    exam_id += 1
    patient = random.choices(patients, weights=patient_weights)[0]
    name = random.choice(protocol_names)
    body = protocol_by_name[name][0][1]
    scanner = random.choices(scan_ids, weights=[16, 15, 8, 10, 13, 10, 7, 6])[0]
    site = scanner_site[scanner]
    # mostly scheduled, some walk-in / add-on
    priority = random.choices(["Routine", "Urgent", "STAT"], weights=[86, 11, 3])[0]
    status = random.choices(
        ["completed", "completed", "completed", "completed", "completed", "cancelled", "no-show"],
        weights=[89, 4, 2, 2, 2, 3, 1],
    )[0]

    arrive = sched - timedelta(minutes=random.randint(2, 34))
    if patient[6] == "ASL":
        arrive = sched - timedelta(minutes=random.randint(10, 45))

    wait = random.randint(2, 38) if priority == "Routine" else random.randint(0, 12)
    if scanner == 103:
        wait += random.randint(0, 15)  # older 1.5T is overbooked
    start = sched + timedelta(minutes=wait)

    base = 22 + random.randint(0, 26)
    if body in ("Body", "Cardiac", "Breast", "Vascular"):
        base += random.randint(10, 30)
    if priority == "STAT":
        base = int(base * 0.8)
    end = start + timedelta(minutes=base + random.randint(0, 12))

    if status == "cancelled":
        end = None
    if status == "no-show":
        start = None
        end = None

    # 1.5T scanners are slower: add scan time
    if end and scanner in (103, 104, 106, 107):
        end = end + timedelta(minutes=random.randint(0, 8))

    proto_id = protocol_ids[(name, protocol_by_name[name][0][2])]
    contrast = protocol_by_name[name][0][4]

    batch = datetime(2025, 1, 2, 2, 0) if sched < datetime(2025, 7, 1) else datetime(2025, 7, 2, 2, 0)
    ingested = batch
    if random.random() < 0.035:
        ingested = batch + timedelta(days=random.randint(1, 9))  # late arriving rows

    exams.append(
        (
            exam_id,
            "ACC%08d" % (60000000 + exam_id),
            patient[0],
            scanner,
            proto_id,
            site,
            iso(sched),
            iso(arrive),
            iso(start),
            iso(end),
            status,
            priority,
            random.choice(schedulers),
            iso(ingested),
            body,
        )
    )

    # DICOM series for completed exams
    if status == "completed":
        n_series = random.randint(4, 9)
        seq_types = ["LOCALIZER", "T1", "T2", "FLAIR", "DWI", "STIR", "PD", "MRA", "CINE", "IR"]
        for s in range(1, n_series + 1):
            series_id += 1
            stype = seq_types[s % len(seq_types)]
            inst = random.randint(18, 96)
            if stype == "DWI":
                inst = random.randint(3, 5)
            series.append(
                (
                    series_id,
                    exam_id,
                    s,
                    stype,
                    inst,
                    round(random.uniform(0.6, 5.4), 1),
                    random.choice(["Body", "Head", "Flex", "Spine", "Knee"]),
                )
            )

        # contrast injection
        if contrast == 1:
            injection_id += 1
            injections.append(
                (
                    injection_id,
                    exam_id,
                    random.choice(contrast_agents),
                    round(random.uniform(7.0, 17.0), 1),
                    round(random.uniform(1.2, 3.0), 1),
                    random.choice(["IV - Right AC", "IV - Left AC", "IV - Right Hand"]),
                    iso(start + timedelta(minutes=random.randint(3, 14))),
                )
            )

        # radiology report: turnaround time
        report_id += 1
        dictation = end + timedelta(minutes=random.randint(4, 55))
        turnaround = random.randint(18, 240)
        if priority == "STAT":
            turnaround = random.randint(6, 40)
        if body in ("Body", "Cardiac"):
            turnaround += random.randint(0, 90)
        if random.random() < 0.02:
            turnaround = random.randint(700, 2400)  # peer review / re-read drift
        signed = dictation + timedelta(minutes=turnaround)
        rstatus = "final" if random.random() > 0.025 else random.choice(["addendum", "preliminary"])
        reports.append(
            (
                report_id,
                exam_id,
                iso(dictation),
                iso(signed),
                random.choice(radiologists),
                rstatus,
                random.choice(["normal", "normal", "abnormal", "abnormal", "inconclusive"]),
            )
        )

# duplicate rows: two source feeds both wrote the same study
dupes = random.sample(exams, 160)
for row in dupes:
    copy = list(row)
    copy[0] = row[0] + 900000  # different surrogate id from the second feed
    copy[11] = row[11] if random.random() > 0.4 else "Routine"
    copy[13] = iso(datetime(2026, 7, 1, 3, 0))
    exams.append(copy)

# a few exams with no scanner assigned (room hold / unassigned)
for i in range(40):
    idx = i * 7
    row = list(exams[idx])
    row[3] = None
    row[5] = None
    exams[idx] = tuple(row)

exams.sort(key=lambda r: r[6])
write_csv(
    "exams.csv",
    exams,
    [
        "exam_id",
        "accession",
        "patient_id",
        "scanner_id",
        "protocol_id",
        "site_id",
        "scheduled_at",
        "arrived_at",
        "started_at",
        "ended_at",
        "status",
        "priority",
        "scheduled_by",
        "ingested_at",
        "body_part",
    ],
)

write_csv(
    "series.csv",
    series,
    ["series_id", "exam_id", "series_number", "sequence_type", "instance_count", "series_min", "coil"],
)
write_csv(
    "reports.csv",
    reports,
    ["report_id", "exam_id", "dictation_start", "signed_at", "radiologist_id", "report_status", "findings"],
)
write_csv(
    "contrast_injections.csv",
    injections,
    ["injection_id", "exam_id", "agent", "volume_ml", "flow_rate_ml_s", "access_site", "injected_at"],
)

# ---------------------------------------------------------------- scanner events
events = []
event_id = 1
types = [
    ("downtime", ["helium boil-off", "gradient coil fault", "patient table fault", "receive coil fault", "software crash"]),
    ("maintenance", ["annual PM", "quench pipe inspection", "coolant top-up", "gradient calibration"]),
    ("calibration", ["QA phantom scan", "SNR phantom", "geometric accuracy"]),
    ("power_outage", ["UPS failover", "facility power dip"]),
]
for scanner in scan_ids:
    moment = START
    while moment < END:
        moment = moment + timedelta(days=random.randint(4, 26))
        if moment >= END:
            break
        kind, causes = random.choice(types)
        dur = {
            "downtime": random.randint(40, 520),
            "maintenance": random.randint(120, 480),
            "calibration": random.randint(25, 75),
            "power_outage": random.randint(15, 180),
        }[kind]
        events.append(
            (
                event_id,
                scanner,
                iso(moment),
                iso(moment + timedelta(minutes=dur)),
                kind,
                random.choice(causes),
                dur,
                random.choice(["resolved", "resolved", "resolved", "resolved", "open"]),
            )
        )
        event_id += 1

# a handful of overlapping events to break naive uptime math
for i in range(6):
    scanner = random.choice(scan_ids)
    base = rand_dt(START, END - timedelta(days=2))
    events.append(
        (
            event_id,
            scanner,
            iso(base),
            iso(base + timedelta(minutes=90)),
            "downtime",
            "coolant top-up",
            90,
            "resolved",
        )
    )
    event_id += 1

events.sort(key=lambda r: r[2])
write_csv(
    "scanner_events.csv",
    events,
    ["event_id", "scanner_id", "started_at", "ended_at", "event_type", "cause", "minutes_down", "status"],
)

# ---------------------------------------------------------------- PACS metadata (JSON-ish nested)
meta = []
for row in series[:2500]:
    meta.append(
        (
            row[0],
            row[1],
            '{"manufacturer":"%s","software":"%s","sequence":{"type":"%s","instances":%d},'
            '"acq":{"tr_ms":%d,"te_ms":%d,"slice_mm":%.1f},"tags":["%s","%s"]}'
            % (
                random.choice(["SIEMENS", "GE MEDICAL", "PHILIPS", "CANON"]),
                random.choice(["VE11C", "SIGNA MR30", "R5.7", "V6.0"]),
                row[3],
                row[4],
                random.choice([450, 600, 2000, 4200, 5000, 9000]),
                random.choice([2.4, 8.2, 88.0, 96.0, 110.0]),
                random.choice([1.0, 2.5, 3.0, 4.0, 5.0, 6.0]),
                random.choice(["BRAIN", "SPINE", "KNEE", "ABDOMEN"]),
                random.choice(["ROUTINE", "RESEARCH", "SURVEILLANCE"]),
            ),
        )
    )
write_csv("pacs_metadata.csv", meta, ["series_id", "exam_id", "dicom_json"])

# ---------------------------------------------------------------- incremental feed
latest = max(datetime.strptime(r[6], "%Y-%m-%d %H:%M:%S") for r in exams)
incr = [r for r in exams if r[6] >= "2026-06-08" and r[10] == "completed"]
write_csv(
    "exams_incremental.csv",
    incr,
    [
        "exam_id",
        "accession",
        "patient_id",
        "scanner_id",
        "protocol_id",
        "site_id",
        "scheduled_at",
        "arrived_at",
        "started_at",
        "ended_at",
        "status",
        "priority",
        "scheduled_by",
        "ingested_at",
        "body_part",
    ],
)

print("\nDone. Latest exam date:", latest)
