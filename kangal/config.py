"""Runtime configuration, read from environment variables or a .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _path(name, default):
    value = os.getenv(name)
    if not value:
        return default
    path = Path(value).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


# Intake and archive directories
WATCH_DIR = _path("KANGAL_WATCH_DIR", BASE_DIR / "intake")
ARCHIVE_DIR = _path("KANGAL_ARCHIVE_DIR", BASE_DIR / "archive")
POLL_INTERVAL_S = float(os.getenv("KANGAL_POLL_INTERVAL", "20"))
NICE_INCREMENT = int(os.getenv("KANGAL_NICE", "10"))

# Model files (not distributed with the repository, see models/README.md)
VISUAL_MODEL = _path("KANGAL_VISUAL_MODEL", BASE_DIR / "models" / "visual" / "DL_MODEL.keras")
STATIC_MODEL = _path("KANGAL_STATIC_MODEL", BASE_DIR / "models" / "static" / "malware_model.h5")
STATIC_FEATURES = BASE_DIR / "models" / "static" / "feature_names.txt"
STATIC_LISTS = BASE_DIR / "models" / "static" / "lists"
APKTOOL = os.getenv("KANGAL_APKTOOL", "apktool")

# Fusion rule (Eqs. 1-2 of the paper)
STATIC_WEIGHT = 0.5
VISUAL_WEIGHT = 0.5
DECISION_THRESHOLD = 0.5

# VirusTotal
VT_API_KEY = os.getenv("VT_API_KEY", "")
VT_TIMEOUT_S = float(os.getenv("VT_TIMEOUT", "30"))

# PostgreSQL
DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "kangal"),
    "user": os.getenv("DB_USER", "kangal"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# Web dashboard
DASHBOARD_ADDR = os.getenv("KANGAL_DASHBOARD_ADDR", "127.0.0.1:7777")
