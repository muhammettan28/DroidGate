import json
import logging
import subprocess

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import queries

logger = logging.getLogger(__name__)


def _service_status():
    try:
        out = subprocess.run(["systemctl", "is-active", settings.KANGAL_SERVICE_NAME],
                             stdout=subprocess.PIPE, text=True, check=False)
        return out.stdout.strip() or "unknown"
    except FileNotFoundError:  # no systemd on this host
        return "unknown"


def index(request):
    return render(request, "dashboard/index.html")


def scans(request):
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    search = request.GET.get("q", "")
    per_page = 25
    rows, total = queries.scans(page, per_page, search)
    return render(request, "dashboard/scans.html", {
        "rows": rows, "page": page, "search": search, "total": total,
        "pages": max(1, (total + per_page - 1) // per_page),
    })


def report(request):
    return render(request, "dashboard/report.html", {
        "disagreements": queries.disagreements(),
        "vt_threshold": queries.VT_THRESHOLD,
    })


def service(request):
    return render(request, "dashboard/service.html", {
        "service_status": _service_status(),
        "service_name": settings.KANGAL_SERVICE_NAME,
        "watch_dir": settings.KANGAL_WATCH_DIR,
    })


@require_POST
def latest_events_view(request):
    return JsonResponse(queries.latest_events(), safe=False)


@require_POST
def summary_view(request):
    return JsonResponse(queries.summary())


@require_POST
def daily_view(request):
    return JsonResponse(queries.daily(), safe=False)


@require_POST
def engines_view(request):
    sha = json.loads(request.body).get("sha_value", "")
    return JsonResponse(queries.engine_results(sha), safe=False)


@require_POST
def service_control(request):
    action = json.loads(request.body).get("action")
    if action not in ("start", "stop"):
        return JsonResponse({"status": "error", "message": "unknown action"}, status=400)
    try:
        subprocess.run(["sudo", "systemctl", action, settings.KANGAL_SERVICE_NAME],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return JsonResponse({"status": "ok", "action": action})
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        logger.error("service %s failed: %s", action, exc)
        return JsonResponse({"status": "error", "message": str(exc)}, status=500)
