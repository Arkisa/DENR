import json
import re
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import HaulerProfile
from .views import (
    CONTACT_CHARS_RE,
    EMAIL_RE,
    GEO_RE,
    api_login_required,
    error_response,
    today_ph,
)

LIMITS = {
    "name_of_operator": 255,
    "address": 500,
    "email_add": 150,
    "contact": 30,
    "ceo_owner_pres": 150,
    "pco_authorized_person": 150,
}
LABELS = {
    "name_of_operator": "Name of operator",
    "address": "Address",
    "email_add": "Email address",
    "contact": "Contact number",
    "ceo_owner_pres": "CEO / Owner / President",
    "pco_authorized_person": "PCO / Authorized Person",
}


def next_sequence(year):
    prefix = f"HLR-{year}-"
    used = []
    for code in HaulerProfile.objects.filter(operator_id__startswith=prefix).values_list("operator_id", flat=True):
        tail = code[len(prefix):]
        if tail.isdigit():
            used.append(int(tail))
    return (max(used) if used else 0) + 1


def make_code(year, seq):
    return f"HLR-{year}-{seq:03d}"


def validate(data, today):
    """Returns (clean_values, errors). errors is {field: message}."""
    errors = {}

    def text(key):
        v = data.get(key)
        v = v.strip() if isinstance(v, str) else ""
        if not v:
            errors[key] = f"{LABELS[key]} is required."
        elif len(v) > LIMITS[key]:
            errors[key] = f"{LABELS[key]} must be {LIMITS[key]} characters or less."
        return v

    name = text("name_of_operator")
    address = text("address")
    ceo = text("ceo_owner_pres")
    pco = text("pco_authorized_person")

    established = None
    raw_date = data.get("date_established")
    try:
        established = date.fromisoformat(raw_date) if isinstance(raw_date, str) else None
    except ValueError:
        established = None
    if established is None or established < date(1900, 1, 1):
        errors["date_established"] = "Enter a valid date (YYYY-MM-DD)."
    elif established > today:
        errors["date_established"] = "Date established cannot be in the future."

    email = text("email_add").lower()
    if email and "email_add" not in errors and not EMAIL_RE.match(email):
        errors["email_add"] = "Enter a valid email, for example hauler@logistics.com."

    contact = text("contact")
    if contact and "contact" not in errors:
        digits = re.sub(r"\D", "", contact)
        if not CONTACT_CHARS_RE.match(contact) or not 7 <= len(digits) <= 13:
            errors["contact"] = "Enter a valid mobile or landline number, e.g. 09181234567."

    lat = lon = None
    raw_geo = data.get("geotag")
    m = GEO_RE.match(raw_geo) if isinstance(raw_geo, str) else None
    if not m:
        errors["geotag"] = "Use latitude, longitude, for example 10.3201, 123.8912."
    else:
        lat, lon = Decimal(m.group(1)), Decimal(m.group(2))
        if abs(lat) > 90:
            errors["geotag"] = "Latitude must be between -90 and 90."
        elif abs(lon) > 180:
            errors["geotag"] = "Longitude must be between -180 and 180."
        else:
            q = Decimal("0.0000001")
            lat, lon = lat.quantize(q), lon.quantize(q)

    clean = {
        "name_of_operator": name,
        "date_established": established,
        "address": address,
        "email_address": email,
        "contact_number": contact,
        "latitude": lat,
        "longitude": lon,
        "ceo_owner_president": ceo,
        "pco_authorized_person": pco,
    }
    return clean, errors


@require_GET
@api_login_required
def next_id(request):
    return JsonResponse({"operator_id": next_sequence(today_ph().year)})


@require_POST
@api_login_required
def create_profile(request):
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return error_response(400, "Invalid JSON body.")
    if not isinstance(data, dict):
        return error_response(400, "Invalid JSON body.")

    today = today_ph()
    clean, errors = validate(data, today)
    if errors:
        return error_response(400, next(iter(errors.values())), errors=errors)

    email_taken = lambda: HaulerProfile.objects.filter(  # noqa: E731
        email_address__iexact=clean["email_address"]
    ).exists()
    if email_taken():
        return error_response(409, "This email is already registered to another hauler.", code="EMAIL_EXISTS")

    for _ in range(5):  # retry if two people save at the same moment
        seq = next_sequence(today.year)
        try:
            with transaction.atomic():
                HaulerProfile.objects.create(
                    operator_id=make_code(today.year, seq),
                    date_of_registration=today,
                    created_by=request.user,
                    **clean,
                )
        except IntegrityError:
            if email_taken():
                return error_response(
                    409, "This email is already registered to another hauler.", code="EMAIL_EXISTS"
                )
            continue
        return JsonResponse(
            {
                "operator_id": seq,
                "operator_code": make_code(today.year, seq),
                "date_of_registration": today.isoformat(),
            },
            status=201,
        )

    return error_response(503, "Could not assign an Operator ID. Please try again.")