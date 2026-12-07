"""SHA-256 and VirusTotal file-report lookup (post-decision step)."""
import hashlib
import logging

import requests

logger = logging.getLogger(__name__)
VT_FILE_URL = "https://www.virustotal.com/api/v3/files/{}"


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def file_report(sha256, api_key, timeout=30):
    """Return (malicious_count, {engine: category}) or None if VirusTotal has
    no report for the hash or the request fails."""
    if not api_key:
        logger.error("VT_API_KEY is not set")
        return None
    try:
        response = requests.get(
            VT_FILE_URL.format(sha256),
            headers={"accept": "application/json", "x-apikey": api_key},
            timeout=timeout,
        )
    except requests.RequestException as exc:
        logger.error("VirusTotal request failed for %s: %s", sha256, exc)
        return None
    if response.status_code != 200:
        logger.error("VirusTotal returned %s for %s", response.status_code, sha256)
        return None

    results = response.json()["data"]["attributes"]["last_analysis_results"]
    verdicts = {engine: r["category"] for engine, r in results.items() if engine}
    malicious = sum(1 for category in verdicts.values() if category == "malicious")
    return malicious, verdicts
