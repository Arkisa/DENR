import json
import re
from datetime import date, datetime
from decimal import Decimal
from functools import wraps
from zoneinfo import ZoneInfo

from django.contrib.auth import logout
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import SlfProfile

PH_TZ = ZoneInfo("Asia/Manila")
CLIENT_TYPES = {"LGU", "Private", "Others"}

# Same limits as the React form (operator-profile-frontend/src/utils/validation.js)
LIMITS = {
    "name_of_operator": 255,
    "address_street": 255,
    "address_brgy": 100,
    "address_municipality_city": 100,
    "address_province": 100,
    "email_add": 150,
    "contact": 30,
    "ceo_owner_pres": 150,
    "name_of_pco_representative": 150,
}
LABELS = {
    "name_of_operator": "Name of operator",
    "address_brgy": "Barangay",
    "address_municipality_city": "City/Municipality",
    "address_province": "Province",
    "email_add": "Email address",
    "contact": "Contact number",
    "ceo_owner_pres": "CEO / Owner / President",
    "name_of_pco_representative": "PCO / Authorized Representative",
}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
GEO_RE = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$")
CONTACT_CHARS_RE = re.compile(r"^[0-9+()\-\s]+$")


def today_ph():
    return datetime.now(PH_TZ).date()


def api_login_required(view):
    """Only logged-in users with a verified email may use the API."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_authenticated and user.is_verified):
            return error_response(401, "Please log in to continue.", code="AUTH_REQUIRED")
        return view(request, *args, **kwargs)

    return wrapper


def error_response(status, message, code=None, errors=None):
    detail = {"message": message}
    if code:
        detail["code"] = code
    if errors:
        detail["errors"] = errors
    return JsonResponse({"detail": detail}, status=status)


def next_sequence(year):
    """Next running number for the year, e.g. SLF-2026-003 is taken, so returns 4."""
    prefix = f"SLF-{year}-"
    used = []
    for code in SlfProfile.objects.filter(operator_id__startswith=prefix).values_list("operator_id", flat=True):
        tail = code[len(prefix):]
        if tail.isdigit():
            used.append(int(tail))
    return (max(used) if used else 0) + 1


def make_code(year, seq):
    return f"SLF-{year}-{seq:03d}"


def validate(data, today):
    """Returns (clean_values, errors). errors is {field: message}."""
    errors = {}

    def text(key, required=True):
        v = data.get(key)
        v = v.strip() if isinstance(v, str) else ""
        if required and not v:
            errors[key] = f"{LABELS.get(key, key)} is required."
        elif len(v) > LIMITS.get(key, 10**6):
            errors[key] = f"{LABELS.get(key, key)} must be {LIMITS[key]} characters or less."
        return v

    name = text("name_of_operator")
    ceo = text("ceo_owner_pres")
    pco = text("name_of_pco_representative")
    province = text("address_province")
    city = text("address_municipality_city")
    brgy = text("address_brgy")
    street = text("address_street", required=False)

    client_type = data.get("client_type")
    if client_type not in CLIENT_TYPES:
        errors["client_type"] = "Select a valid client type (LGU, Private or Others)."

    # date established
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

    # email
    email = text("email_add").lower()
    if email and "email_add" not in errors and not EMAIL_RE.match(email):
        errors["email_add"] = "Enter a valid email, for example operator@slf-domain.ph."

    # contact number
    contact = text("contact")
    if contact and "contact" not in errors:
        digits = re.sub(r"\D", "", contact)
        if not CONTACT_CHARS_RE.match(contact) or not 7 <= len(digits) <= 13:
            errors["contact"] = "Enter a valid mobile or landline number, e.g. 09171234567 or (032) 234-5678."

    # geotag "lat, long" -> latitude + longitude columns
    lat = lon = None
    raw_geo = data.get("geotag")
    m = GEO_RE.match(raw_geo) if isinstance(raw_geo, str) else None
    if not m:
        errors["geotag"] = "Use latitude, longitude, for example 10.3157, 123.8854."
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
        "client_type": client_type,
        # the 4 address parts from the form are stored in the single `address` column
        "address": ", ".join(p for p in (street, brgy, city, province) if p),
        "date_established": established,
        "email_address": email,
        "contact_number": contact,
        "latitude": lat,
        "longitude": lon,
        "ceo_owner_president": ceo,
        "pco_authorized_representative": pco,
    }
    return clean, errors


@ensure_csrf_cookie  # also hands the browser the CSRF cookie the form needs for POSTs
@require_GET
@api_login_required
def me(request):
    return JsonResponse({"email": request.user.email})


@require_POST
def logout_api(request):
    logout(request)
    return JsonResponse({"ok": True})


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

    email_taken = lambda: SlfProfile.objects.filter(  # noqa: E731
        email_address__iexact=clean["email_address"]
    ).exists()
    if email_taken():
        return error_response(409, "This email is already registered to another operator.", code="EMAIL_EXISTS")

    # Retry a few times in case two people save at the same moment and get the same ID
    for _ in range(5):
        seq = next_sequence(today.year)
        try:
            with transaction.atomic():
                SlfProfile.objects.create(
                    operator_id=make_code(today.year, seq),
                    date_of_registration=today,
                    created_by=request.user,
                    **clean,
                )
        except IntegrityError:
            if email_taken():
                return error_response(
                    409, "This email is already registered to another operator.", code="EMAIL_EXISTS"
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