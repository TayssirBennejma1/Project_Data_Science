import datetime as dt
import os
import random
import sqlite3

SCHEMA = """
machines(machine_id TEXT PK e.g. 'M1', name TEXT, line TEXT e.g. 'L1', type TEXT, install_year INT)
production(day TEXT 'YYYY-MM-DD', machine_id TEXT, planned_time_s INT, stop_time_s INT,
           ideal_cycle_time_s REAL, total_count INT, good_count INT)
  -> one row per machine per day; ALL times are in seconds; run time (s) = planned_time_s - stop_time_s
defects(day TEXT 'YYYY-MM-DD', line TEXT, defect_type TEXT, count INT)
  -> one row per line, day and defect type; `count` = number of defects detected that day,
     so totals must use SUM(count), not COUNT(*).
  defect_type in ('crazing','inclusion','patches','pitted_surface','rolled-in_scale','scratches')
Data covers 2026-11-24 to 2026-11-30.
"""

MACHINES = [
    ("M1", "Hot rolling mill stand 1", "L1", "rolling mill", 2015),
    ("M2", "Hot rolling mill stand 2", "L1", "rolling mill", 2018),
    ("M3", "Cold rolling mill", "L2", "rolling mill", 2020),
    ("M4", "Pickling line", "L2", "pickling", 2012),
    ("M5", "Slitting line", "L3", "slitter", 2021),
    ("M6", "Surface inspection station", "L3", "vision inspection", 2024),
]
DEFECTS = ["crazing", "inclusion", "patches", "pitted_surface", "rolled-in_scale", "scratches"]


def build(path, seed=7):
    rnd = random.Random(seed)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    c = con.cursor()
    c.execute("CREATE TABLE machines(machine_id TEXT PRIMARY KEY, name TEXT, line TEXT, type TEXT, install_year INT)")
    c.execute("CREATE TABLE production(day TEXT, machine_id TEXT, planned_time_s INT, stop_time_s INT, "
              "ideal_cycle_time_s REAL, total_count INT, good_count INT)")
    c.execute("CREATE TABLE defects(day TEXT, line TEXT, defect_type TEXT, count INT)")
    c.executemany("INSERT INTO machines VALUES (?,?,?,?,?)", MACHINES)
    start = dt.date(2026, 11, 24)
    for d in range(7):
        day = (start + dt.timedelta(days=d)).isoformat()
        for mid, _, line, _, year in MACHINES:
            planned = 480 * 2
            stop = rnd.randint(20, 160) + (40 if year < 2016 else 0)
            cycle = {"L1": 4.0, "L2": 5.0, "L3": 3.0}[line]
            run_s = (planned - stop) * 60
            total = int(run_s / cycle * rnd.uniform(0.70, 0.95))
            good = int(total * rnd.uniform(0.94, 0.995))
            c.execute("INSERT INTO production VALUES (?,?,?,?,?,?,?)", (day, mid, planned * 60, stop * 60, cycle, total, good))
        for line in ("L1", "L2", "L3"):
            for dtype in DEFECTS:
                base = {"rolled-in_scale": 30, "scratches": 22, "inclusion": 15}.get(dtype, 8)
                c.execute("INSERT INTO defects VALUES (?,?,?,?)", (day, line, dtype, max(0, int(rnd.gauss(base, base / 3)))))
    con.commit()
    con.close()
    print(f"SQLite factory database created at {path}")
