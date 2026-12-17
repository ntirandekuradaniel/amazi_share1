import json
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from accounts.views import get_or_create_profile
from .models import Compound, Household, UsageSession


def is_landlord(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    profile = get_or_create_profile(user)
    return profile.role == "LANDLORD"


@login_required
def compound_list(request):
    if is_landlord(request.user):
        compounds = Compound.objects.filter(landlord=request.user).prefetch_related("households")
    else:
        household = getattr(request.user, "household", None)
        compounds = Compound.objects.filter(id=household.compound_id) if household else Compound.objects.none()

    if request.method == "POST" and is_landlord(request.user):
        name = request.POST.get("name", "").strip()
        location = request.POST.get("location", "").strip()
        wasac_meter_number = request.POST.get("wasac_meter_number", "").strip()

        if name and location and wasac_meter_number:
            Compound.objects.create(
                name=name,
                location=location,
                wasac_meter_number=wasac_meter_number,
                landlord=request.user,
            )
            messages.success(request, f"Compound '{name}' added.")
            return redirect("compounds:list")
        messages.error(request, "All compound fields are required.")

    return render(
        request,
        "compounds/compound_list.html",
        {"compounds": compounds, "is_landlord": is_landlord(request.user)},
    )


@login_required
def compound_detail(request, compound_id):
    compound = get_object_or_404(Compound, id=compound_id)
    if not is_landlord(request.user):
        household = getattr(request.user, "household", None)
        if not household or household.compound_id != compound.id:
            messages.error(request, "You do not have access to this compound.")
            return redirect("dashboard_home")

    if request.method == "POST" and is_landlord(request.user):
        label = request.POST.get("label", "").strip()
        pin_code = request.POST.get("pin_code", "").strip()
        occupants = request.POST.get("occupants_count", "1").strip()

        if len(pin_code) != 4 or not pin_code.isdigit():
            messages.error(request, "PIN code must be exactly 4 digits.")
        elif Household.objects.filter(compound=compound, pin_code=pin_code).exists():
            messages.error(request, f"PIN {pin_code} is already assigned in this compound.")
        elif label:
            Household.objects.create(
                compound=compound,
                label=label,
                pin_code=pin_code,
                occupants_count=int(occupants) if occupants.isdigit() and int(occupants) > 0 else 1,
            )
            messages.success(request, f"Household '{label}' added with PIN {pin_code}.")
            return redirect("compounds:detail", compound_id=compound.id)
        else:
            messages.error(request, "Household label is required.")

    households = compound.households.all()
    recent_sessions = UsageSession.objects.filter(household__compound=compound).select_related("household")[:25]

    return render(
        request,
        "compounds/compound_detail.html",
        {
            "compound": compound,
            "households": households,
            "recent_sessions": recent_sessions,
            "is_landlord": is_landlord(request.user),
        },
    )


@login_required
def simulate_session(request):
    if is_landlord(request.user):
        households = Household.objects.filter(compound__landlord=request.user, is_active=True).select_related("compound")
    else:
        own = getattr(request.user, "household", None)
        households = Household.objects.filter(id=own.id, is_active=True) if own else Household.objects.none()

    if request.method == "POST":
        household_id = request.POST.get("household_id")
        liters_raw = request.POST.get("liters_dispensed", "").strip()
        stop_reason = request.POST.get("stop_reason", "STOP_BUTTON")

        household = get_object_or_404(Household, id=household_id)
        try:
            liters = Decimal(liters_raw)
        except InvalidOperation:
            liters = Decimal("0")

        if liters <= 0:
            messages.error(request, "Liters dispensed must be greater than 0.")
        else:
            UsageSession.objects.create(
                household=household,
                liters_dispensed=liters.quantize(Decimal("0.01")),
                started_at=timezone.now(),
                ended_at=timezone.now(),
                stop_reason=stop_reason,
                source="SIMULATOR",
            )
            messages.success(request, f"Logged {liters} L for {household.label}.")
            return redirect("compounds:simulate_session")

    return render(request, "compounds/simulate_session.html", {"households": households})


@csrf_exempt
@require_POST
def esp32_ingest_session(request):
    """
    Endpoint for ESP32 (or test scripts) to post usage using compound meter + 4-digit PIN.
    Expected JSON:
    {
      "wasac_meter_number": "WASAC-001",
      "pin_code": "1234",
      "liters_dispensed": 20.5,
      "stop_reason": "STOP_BUTTON"
    }
    """
    try:
        payload = json.loads(request.body.decode("utf-8"))
        meter_no = str(payload.get("wasac_meter_number", "")).strip()
        pin_code = str(payload.get("pin_code", "")).strip()
        liters = Decimal(str(payload.get("liters_dispensed", "0")))
        stop_reason = str(payload.get("stop_reason", "STOP_BUTTON")).strip()
    except (ValueError, InvalidOperation, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON or numeric values."}, status=400)

    if liters <= 0:
        return JsonResponse({"ok": False, "error": "liters_dispensed must be > 0."}, status=400)

    household = Household.objects.filter(
        compound__wasac_meter_number=meter_no,
        pin_code=pin_code,
        is_active=True,
    ).first()

    if not household:
        return JsonResponse({"ok": False, "error": "Matching active household/PIN not found."}, status=404)

    if stop_reason not in dict(UsageSession.STOP_REASON_CHOICES):
        stop_reason = "STOP_BUTTON"

    session = UsageSession.objects.create(
        household=household,
        liters_dispensed=liters.quantize(Decimal("0.01")),
        started_at=timezone.now(),
        ended_at=timezone.now(),
        stop_reason=stop_reason,
        source="ESP32",
    )

    return JsonResponse(
        {
            "ok": True,
            "session_id": session.id,
            "household": household.label,
            "liters_dispensed": str(session.liters_dispensed),
        },
        status=201,
    )