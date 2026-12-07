"""DroidGate service (Kangal).

    python kangal.py run               monitor the intake directory and start the dashboard
    python kangal.py run --no-web      monitor only
    python kangal.py predict app.apk   score one APK, no database or VirusTotal needed

Processing of one APK (Section 3.1 of the paper):
  1. intake      the monitor finds an APK that is not yet in the log
  2. inference   visualization branch -> p_v, static branch -> p_s
  3. decision    p_e = 0.5 p_s + 0.5 p_v, malware if p_e >= 0.5
  4. logging     SHA-256, VirusTotal report, archive copy, PostgreSQL record
The decision is fixed in step 3, before any external request.
"""
import argparse
import datetime as dt
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")

import config  # noqa: E402
from core import fusion, storage, virustotal  # noqa: E402

LOG_DIR = config.BASE_DIR / "log"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / "kangal.log")],
)
logger = logging.getLogger("kangal")


def load_branches():
    from core.static import StaticBranch
    from core.visual import VisualBranch

    t0 = time.perf_counter()
    visual = VisualBranch(config.VISUAL_MODEL)
    static = StaticBranch(config.STATIC_MODEL, config.STATIC_FEATURES,
                          config.STATIC_LISTS, config.APKTOOL)
    logger.info("models loaded in %.1f s", time.perf_counter() - t0)
    return visual, static


def classify(apk_path, visual, static):
    p_v = visual.predict(apk_path)
    p_s = static.predict(apk_path)
    p_e, is_malware = fusion.fuse(p_s, p_v, config.STATIC_WEIGHT,
                                  config.VISUAL_WEIGHT, config.DECISION_THRESHOLD)
    return p_v, p_s, p_e, is_malware


def process(apk_path, conn, visual, static):
    detected = dt.datetime.now()
    started = dt.datetime.now()
    p_v, p_s, p_e, is_malware = classify(apk_path, visual, static)
    logger.info("%s  p_v=%.4f p_s=%.4f p_e=%.4f -> %s", apk_path.name, p_v, p_s, p_e,
                "MALWARE" if is_malware else "benign")

    # Post-decision steps: they do not change the decision above.
    sha = virustotal.sha256_of(apk_path)
    report = virustotal.file_report(sha, config.VT_API_KEY, config.VT_TIMEOUT_S)
    if report is None:
        # Not recorded, so the APK is retried in the next scan cycle.
        logger.warning("no VirusTotal report for %s, will retry", apk_path.name)
        return
    malicious_count, verdicts = report
    archived = storage.archive(apk_path, config.ARCHIVE_DIR, malicious_count >= 1)
    finished = dt.datetime.now()

    storage.insert_scan(conn, {
        "file_name": apk_path.name,
        "path": str(apk_path),
        "sha_value": sha,
        "file_size_mb": round(apk_path.stat().st_size / (1024 * 1024), 2),
        "vis_prob": p_v,
        "static_prob": p_s,
        "hybrid_prob": p_e,
        "predicted_label": is_malware,
        "malicious_count": malicious_count,
        "vt_result": malicious_count >= 1,
        "is_added_dataset": archived,
        "detection_date": detected,
        "start_prediction_date": started,
        "end_prediction_date": finished,
    }, verdicts)


def start_dashboard():
    web_dir = config.BASE_DIR / "web"
    log_file = open(LOG_DIR / "dashboard.log", "a")
    proc = subprocess.Popen(
        [sys.executable, "manage.py", "runserver", config.DASHBOARD_ADDR, "--noreload"],
        cwd=web_dir, stdout=log_file, stderr=log_file,
    )
    logger.info("dashboard at http://%s (pid %d)", config.DASHBOARD_ADDR, proc.pid)


def run(with_dashboard=True):
    if config.NICE_INCREMENT:
        os.nice(config.NICE_INCREMENT)  # yield CPU to other workloads on the host
    watch_dir = Path(config.WATCH_DIR)
    watch_dir.mkdir(parents=True, exist_ok=True)
    if with_dashboard:
        start_dashboard()

    visual, static = load_branches()
    conn = storage.connect(config.DB)
    logger.info("monitoring %s", watch_dir)
    while True:
        if conn.closed:
            conn = storage.connect(config.DB)
        for apk_path in sorted(watch_dir.rglob("*.apk")):
            try:
                if not storage.already_logged(conn, apk_path.name):
                    process(apk_path, conn, visual, static)
            except Exception:
                conn.rollback()
                logger.exception("processing failed for %s", apk_path)
        time.sleep(config.POLL_INTERVAL_S)


def predict(paths):
    visual, static = load_branches()
    for path in paths:
        t0 = time.perf_counter()
        p_v, p_s, p_e, is_malware = classify(Path(path), visual, static)
        print(f"{path}\n  p_v={p_v:.4f}  p_s={p_s:.4f}  p_e={p_e:.4f}  "
              f"decision={'malware' if is_malware else 'benign'}  "
              f"({time.perf_counter() - t0:.2f} s)")


def main():
    parser = argparse.ArgumentParser(description="DroidGate pre-filtering service")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="monitor the intake directory")
    p_run.add_argument("--no-web", action="store_true", help="do not start the dashboard")
    p_pred = sub.add_parser("predict", help="score APK files without logging")
    p_pred.add_argument("apk", nargs="+")
    args = parser.parse_args()

    if args.command == "run":
        run(with_dashboard=not args.no_web)
    else:
        predict(args.apk)


if __name__ == "__main__":
    main()
