from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("operators.urls")),
    path("", include("operators.frontend")),
    path("", include("accounts.urls")),
]