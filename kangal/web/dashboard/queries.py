"""Read-only queries on the prediction log."""
import psycopg
from django.conf import settings

# Proxy-label threshold used by the dashboard (VT >= 3 is the primary
# threshold of the paper).
VT_THRESHOLD = 3


def _rows(sql, params=()):
    with psycopg.connect(**settings.KANGAL_DB) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def latest_events(limit=10):
    return _rows(
        "SELECT file_name, predicted_label, scan_date FROM scanned "
        "ORDER BY scan_date DESC LIMIT %s", (limit,))


def summary():
    total, malware, benign, agree = _rows(
        """
        SELECT COUNT(*),
               COUNT(*) FILTER (WHERE predicted_label),
               COUNT(*) FILTER (WHERE NOT predicted_label),
               COUNT(*) FILTER (WHERE predicted_label = (malicious_count >= %s))
        FROM scanned
        """, (VT_THRESHOLD,))[0]
    return {"total": total, "malware": malware, "benign": benign,
            "agreement": round(100 * agree / total, 2) if total else None,
            "vt_threshold": VT_THRESHOLD}


def daily(days=30):
    """Counts for the most recent days on which APKs were processed."""
    rows = _rows(
        """
        SELECT scan_date::date AS day, COUNT(*),
               COUNT(*) FILTER (WHERE predicted_label = (malicious_count >= %s))
        FROM scanned
        GROUP BY day ORDER BY day DESC LIMIT %s
        """, (VT_THRESHOLD, days))
    return [{"day": str(day), "scans": n, "agree": a, "disagree": n - a}
            for day, n, a in reversed(rows)]


def disagreements(limit=10):
    return _rows(
        """
        SELECT file_name, predicted_label, malicious_count, hybrid_prob
        FROM scanned WHERE predicted_label <> (malicious_count >= %s)
        ORDER BY scan_date DESC LIMIT %s
        """, (VT_THRESHOLD, limit))


def scans(page=1, per_page=25, search=""):
    where, params = "", []
    if search:
        where = "WHERE file_name ILIKE %s OR sha_value ILIKE %s"
        params = [f"%{search}%", f"%{search}%"]
    total = _rows(f"SELECT COUNT(*) FROM scanned {where}", params)[0][0]
    rows = _rows(
        f"""
        SELECT file_name, sha_value, vis_prob, static_prob, hybrid_prob,
               predicted_label, malicious_count, file_size_mb,
               EXTRACT(EPOCH FROM end_prediction_date - start_prediction_date),
               scan_date
        FROM scanned {where}
        ORDER BY scan_date DESC LIMIT %s OFFSET %s
        """, params + [per_page, (page - 1) * per_page])
    return rows, total


def engine_results(sha):
    return _rows(
        "SELECT antivirus_name, av_result FROM antivirus_results "
        "WHERE sha_hash = %s ORDER BY antivirus_name", (sha,))
