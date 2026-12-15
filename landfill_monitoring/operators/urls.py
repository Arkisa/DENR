from django.urls import path

from . import hauler_views, vehicle_views, views

urlpatterns = [
    path("auth/me", views.me, name="auth_me"),
    path("auth/logout", views.logout_api, name="auth_logout"),
    path("operator-profile/next-id", views.next_id, name="operator_next_id"),
    path("operator-profile", views.create_profile, name="operator_create"),
    path("hauler-profile/next-id", hauler_views.next_id, name="hauler_next_id"),
    path("hauler-profile", hauler_views.create_profile, name="hauler_create"),
    path("hauler-vehicle/next-id", vehicle_views.next_id, name="vehicle_next_id"),
    path("hauler-vehicle/haulers", vehicle_views.my_haulers, name="vehicle_haulers"),
    path("hauler-vehicle", vehicle_views.create_vehicle, name="vehicle_create"),
    path("hauler-vehicle/list", vehicle_views.list_vehicles, name="vehicle_list"),
]