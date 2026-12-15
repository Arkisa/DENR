from django.conf import settings
from django.db import models


class SlfProfile(models.Model):
    """Maps to the existing `slf_profiles` table in denr_landfill_db."""

    name_of_operator = models.CharField(max_length=255)
    operator_id = models.CharField(max_length=30, primary_key=True)  # e.g. SLF-2026-003
    client_type = models.CharField(max_length=100)
    address = models.TextField()
    date_established = models.DateField()
    email_address = models.CharField(max_length=255)
    contact_number = models.CharField(max_length=30)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    ceo_owner_president = models.CharField(max_length=255)
    pco_authorized_representative = models.CharField(max_length=255)
    date_of_registration = models.DateField()
    # Which account registered this profile (links to the Registration app's users)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="slf_profiles",
    )

    class Meta:
        db_table = "slf_profiles"

    def __str__(self):
        return f"{self.operator_id} - {self.name_of_operator}"


class HaulerProfile(models.Model):
    """Waste haulers (transport companies, LGUs, private collectors). Table: hauler_profiles."""

    operator_id = models.CharField(max_length=30, primary_key=True)  # e.g. HLR-2026-003
    name_of_operator = models.CharField(max_length=255)
    date_established = models.DateField()
    address = models.TextField()  # company office or yard address, free text
    email_address = models.CharField(max_length=255)
    contact_number = models.CharField(max_length=30)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    ceo_owner_president = models.CharField(max_length=255)
    pco_authorized_person = models.CharField(max_length=255)
    date_of_registration = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="hauler_profiles",
    )

    class Meta:
        db_table = "hauler_profiles"

    def __str__(self):
        return f"{self.operator_id} - {self.name_of_operator}"


class HaulerVehicle(models.Model):
    """Vehicles owned by a hauler. Table: hauler_vehicles."""

    vehicle_id = models.CharField(max_length=30, primary_key=True)  # e.g. VEH-2026-001
    hauler = models.ForeignKey(
        HaulerProfile,
        on_delete=models.PROTECT,
        related_name="vehicles",
    )
    plate_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=100)
    capacity_mt = models.DecimalField(max_digits=10, decimal_places=2)
    date_of_registration = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="hauler_vehicles",
    )

    class Meta:
        db_table = "hauler_vehicles"

    def __str__(self):
        return f"{self.vehicle_id} - {self.plate_number}"