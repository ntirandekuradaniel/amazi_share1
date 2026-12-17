from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from compounds.models import Compound
from compounds.views import is_landlord
from .models import BillForecast, LeakAlert
from .services import run_compound_analytics


@login_required
def analytics_overview(request):
    if is_landlord(request.user):
        compounds = Compound.objects.filter(landlord=request.user)
        alerts = LeakAlert.objects.filter(compound__landlord=request.user).select_related("compound")
        forecasts = BillForecast.objects.filter(household__compound__landlord=request.user).select_related(
            "household", "household__compound"
        )
    else:
        household = getattr(request.user, "household", None)
        compounds = Compound.objects.filter(id=household.compound_id) if household else Compound.objects.none()
        alerts = (
            LeakAlert.objects.filter(compound_id=household.compound_id).select_related("compound")
            if household
            else LeakAlert.objects.none()
        )
        forecasts = (
            BillForecast.objects.filter(household_id=household.id).select_related("household", "household__compound")
            if household
            else BillForecast.objects.none()
        )

    if request.method == "POST" and is_landlord(request.user):
        compound_id = request.POST.get("compound_id")
        compound = get_object_or_404(Compound, id=compound_id, landlord=request.user)
        run_compound_analytics(compound)
        messages.success(request, f"Ran leak detection & bill forecasts for {compound.name}.")
        return redirect("analytics:overview")

    return render(
        request,
        "analytics/overview.html",
        {
            "compounds": compounds,
            "alerts": alerts,
            "forecasts": forecasts,
            "is_landlord": is_landlord(request.user),
        },
    )


@login_required
def resolve_alert(request, alert_id):
    if not is_landlord(request.user):
        messages.error(request, "Only landlords can resolve alerts.")
        return redirect("analytics:overview")

    alert = get_object_or_404(LeakAlert, id=alert_id, compound__landlord=request.user)
    alert.is_resolved = True
    alert.save(update_fields=["is_resolved"])
    messages.success(request, "Alert marked as resolved.")
    return redirect("analytics:overview")