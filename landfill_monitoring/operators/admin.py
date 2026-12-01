from django.contrib import admin

from .models import SlfProfile


@admin.register(SlfProfile)
class SlfProfileAdmin(admin.ModelAdmin):
    list_display = ("operator_id", "name_of_operator", "client_type", "email_address", "date_of_registration")
    search_fields = ("operator_id", "name_of_operator", "email_address")
    list_filter = ("client_type",)
    ordering = ("operator_id",)