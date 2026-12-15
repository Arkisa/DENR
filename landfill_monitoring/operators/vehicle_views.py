import json
import re
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import HaulerProfile, HaulerVehicle
from .views import api_login_required, error_response, today_ph

PLATE_RE = re.compile(r"^([A-Z]{2,3})[ -]?(\d{3,4})$")
MAX_CAPACITY_MT = Decimal("1000")


def next_sequence(year):
    prefix = f"VEH-{year}-"
    used = []
    for code in HaulerVehicle.objects.filter(vehicle_id__startswith=prefix).values_list("vehicle_id", flat=True):
        tail = code[len(prefix):]
        if tail.isdigit():
            used.append(int(tail))
    return (max(used) if used else 0) + 1


def make_code(year, seq):
    return f"VEH-{year}-{seq:03d}"


def validate(data, user):
    """Returns (clean_values, errors). errors is {field: message}."""
    errors = {}

    # Hauler must be one this user registered
    raw_hauler = data.get("hauler_id")
    hauler = None
    if isinstance(raw_hauler, str) and raw_hauler.strip():
        hauler = HaulerProfile.objects.filter(operator_id=raw_hauler.strip(), created_by=user).first()
    if hauler is None:
        errors["hauler_id"] = "Select one of your registered haulers."

    plate = data.get("plate_number")
    plate = re.sub(r"\s+", " ", plate.strip().upper()) if isinstance(plate, str) else ""
    m = PLATE_RE.match(plate)
    if not plate:
        errors["plate_number"] = "Plate number is required."
    elif not m:
        errors["plate_number"] = "Use a valid plate number, for example ABC 1234."
    else:
        plate = f"{m.group(1)} {m.group(2)}"  # "abc1234" -> "ABC 1234"

    vtype = data.get("vehicle_type")
    vtype = vtype.strip() if isinstance(vtype, str) else ""
    if not vtype:
        errors["vehicle_type"] = "Vehicle type is required."
    elif len(vtype) > 100:
        errors["vehicle_type"] = "Vehicle type must be 100 characters or less."

    capacity = None
    try:
        capacity = Decimal(str(data.get("capacity_mt")).strip())
        if not capacity.is_finite() or capacity <= 0:
            raise InvalidOperation
        if capacity > MAX_CAPACITY_MT:
            errors["capacity_mt"] = "Capacity must be 1000 MT or less."
        else:
            capacity = capacity.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        errors["capacity_mt"] = "Enter a capacity greater than 0, e.g. 8.5."

    clean = {
        "hauler": hauler,
        "plate_number": plate,
        "vehicle_type": vtype,
        "capacity_mt": capacity,
    }
    return clean, errors


@require_GET
@api_login_required
def next_id(request):
    return JsonResponse({"vehicle_id": next_sequence(today_ph().year)})


@require_GET
@api_login_required
def my_haulers(request):
    rows = (
        HaulerProfile.objects.filter(created_by=request.user)
        .order_by("operator_id")
        .values("operator_id", "name_of_operator")
    )
    return JsonResponse({"haulers": list(rows)})


@require_POST
@api_login_required
def create_vehicle(request):
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return error_response(400, "Invalid JSON body.")
    if not isinstance(data, dict):
        return error_response(400, "Invalid JSON body.")

    today = today_ph()
    clean, errors = validate(data, request.user)
    if errors:
        return error_response(400, next(iter(errors.values())), errors=errors)

    plate_taken = lambda: HaulerVehicle.objects.filter(  # noqa: E731
        plate_number=clean["plate_number"]
    ).exists()
    if plate_taken():
        return error_response(409, "This plate number is already registered.", code="PLATE_EXISTS")

    for _ in range(5):  # retry if two people save at the same moment
        seq = next_sequence(today.year)
        try:
            with transaction.atomic():
                HaulerVehicle.objects.create(
                    vehicle_id=make_code(today.year, seq),
                    date_of_registration=today,
                    created_by=request.user,
                    **clean,
                )
        except IntegrityError:
            if plate_taken():
                return error_response(409, "This plate number is already registered.", code="PLATE_EXISTS")
            continue
        return JsonResponse(
            {
                "vehicle_id": seq,
                "vehicle_code": make_code(today.year, seq),
                "date_of_registration": today.isoformat(),
            },
            status=201,
        )

    return error_response(503, "Could not assign a Vehicle ID. Please try again.")

@require_GET
@api_login_required
def list_vehicles(request):
    qs = HaulerVehicle.objects.filter(created_by=request.user).select_related("hauler")
    rows = [
        {
            "vehicle_code": v.vehicle_id,
            "plate_number": v.plate_number,
            "vehicle_type": v.vehicle_type,
            "capacity_mt": str(v.capacity_mt),
            "hauler_name": v.hauler.name_of_operator,
            "date_of_registration": v.date_of_registration.isoformat(),
        }
        for v in qs.order_by("-vehicle_id")[:10]
    ]
    return JsonResponse({"vehicles": rows, "total": qs.count()})