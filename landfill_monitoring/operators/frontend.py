"""Serves the built React app (operator-profile-frontend/dist) from Django,
so the whole system runs from one server: python manage.py runserver"""
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.urls import path, re_path
from django.views.decorators.http import require_GET
from django.views.static import serve

DIST = Path(settings.BASE_DIR) / "frontend" / "dist"

# Pages of the React app (see operator-profile-frontend/src/App.jsx)
PAGES = [
    "slf-profile",
    "dashboard",
    "report-submission",
    "hauler-profile",
    "hauler-vehicle",
    "databases",
]


@require_GET
def index(request):
    page = DIST / "index.html"
    if not page.exists():
        return HttpResponse(
            "The operator form has not been built yet.\n"
            "Run 'npm run build' inside the operator-profile-frontend folder, then refresh.",
            status=503,
            content_type="text/plain",
        )
    response = FileResponse(open(page, "rb"), content_type="text/html")
    response["Cache-Control"] = "no-cache"  # always pick up the newest build
    return response


urlpatterns = [
    re_path(r"^assets/(?P<path>.*)$", serve, {"document_root": DIST / "assets"}),
    *[path(p, index, name=f"app_{p}") for p in PAGES],
]