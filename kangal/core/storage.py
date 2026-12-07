"""PostgreSQL prediction log and APK archive."""
import datetime as dt
import logging
import shutil
from pathlib import Path

import psycopg

logger = logging.getLogger(__name__)


def connect(db):
    return psycopg.connect(**db)


def already_logged(conn, file_name):
    """An APK is skipped if its file name, or its name without extension
    (APKs are usually named by their SHA-256), is already in the log."""
    stem = Path(file_name).stem
    with conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS (SELECT 1 FROM scanned WHERE file_name = %s OR sha_value = %s)",
            (file_name, stem),
        )
        return cur.fetchone()[0]


def archive(apk_path, archive_dir, is_malware):
    """Copy the APK into archive/malware or archive/benign according to the
    VirusTotal verdict; the archive is a labelled pool for retraining."""
    target_dir = Path(archive_dir) / ("malware" if is_malware else "benign")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / Path(apk_path).name
    if not target.exists():
        shutil.copy2(apk_path, target)
    return True


def insert_scan(conn, record, verdicts):
    """Store one prediction record and its per-engine VirusTotal verdicts."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO scanned (
                file_name, path, sha_value, file_size_mb,
                vis_prob, static_prob, hybrid_prob, predicted_label,
                malicious_count, vt_result, no_vt_result, is_added_dataset,
                detection_date, start_prediction_date, end_prediction_date, scan_date)
            VALUES (%(file_name)s, %(path)s, %(sha_value)s, %(file_size_mb)s,
                    %(vis_prob)s, %(static_prob)s, %(hybrid_prob)s, %(predicted_label)s,
                    %(malicious_count)s, %(vt_result)s, FALSE, %(is_added_dataset)s,
                    %(detection_date)s, %(start_prediction_date)s, %(end_prediction_date)s,
                    %(scan_date)s)
            RETURNING id
            """,
            {**record, "scan_date": dt.datetime.now()},
        )
        scan_id = cur.fetchone()[0]
        cur.executemany(
            "INSERT INTO antivirus_results (scanned_id, sha_hash, antivirus_name, av_result) "
            "VALUES (%s, %s, %s, %s)",
            [(scan_id, record["sha_value"], engine, category) for engine, category in verdicts.items()],
        )
    conn.commit()
    return scan_id
