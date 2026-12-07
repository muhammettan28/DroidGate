"""Export the prediction log of a DroidGate instance for realtime_analysis.ipynb.

    python export_log.py            # uses the DB_* variables of ../../kangal/.env

Writes data/realtime_log.csv. File names and local paths are not exported.
The static probability is exported as text so that the fail-closed value
(stored as the integer 1) stays distinguishable from model outputs.
"""
import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parents[1] / "kangal" / ".env")

COLUMNS = [
    "id", "sha_value", "detection_date", "start_prediction_date",
    "end_prediction_date", "file_size_mb", "vis_prob", "static_prob::text",
    "hybrid_prob", "predicted_label", "malicious_count",
]

with psycopg.connect(
    host=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"),
    dbname=os.getenv("DB_NAME", "kangal"), user=os.getenv("DB_USER", "kangal"),
    password=os.getenv("DB_PASSWORD", ""),
) as conn, conn.cursor() as cur:
    cur.execute(f"SELECT {', '.join(COLUMNS)} FROM scanned WHERE NOT no_vt_result ORDER BY id")
    rows = cur.fetchall()

out = HERE / "data" / "realtime_log.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="") as fh:
    writer = csv.writer(fh)
    writer.writerow([c.split("::")[0] for c in COLUMNS])
    for row in rows:
        writer.writerow(["t" if v is True else "f" if v is False else v for v in row])
print(f"{len(rows)} records written to {out}")
