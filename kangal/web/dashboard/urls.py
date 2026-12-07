from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("scans/", views.scans, name="scans"),
    path("report/", views.report, name="report"),
    path("service/", views.service, name="service"),
    # JSON endpoints used by the pages
    path("api/latest/", views.latest_events_view, name="latest_events"),
    path("api/summary/", views.summary_view, name="summary"),
    path("api/daily/", views.daily_view, name="daily"),
    path("api/engines/", views.engines_view, name="engines"),
    path("api/service/", views.service_control, name="service_control"),
]
