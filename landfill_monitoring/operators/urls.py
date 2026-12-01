from django.urls import path

from . import hauler_views, views

urlpatterns = [
    path("auth/me", views.me, name="auth_me"),
    path("auth/logout", views.logout_api, name="auth_logout"),
    path("operator-profile/next-id", views.next_id, name="operator_next_id"),
    path("operator-profile", views.create_profile, name="operator_create"),
    path("hauler-profile/next-id", hauler_views.next_id, name="hauler_next_id"),
    path("hauler-profile", hauler_views.create_profile, name="hauler_create"),
]