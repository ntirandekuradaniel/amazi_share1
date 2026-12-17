from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone
from analytics.models import BillForecast, LeakAlert
from billing.models import HouseholdBillShare, WasacBill
from compounds.models import Compound, Household, UsageSession
from compounds.views import is_landlord


@login_required
def dashboard_home(request):
    now = timezone.localtime(timezone.now())
    landlord_mode = is_landlord(request.user)

    if landlord_mode:
        compounds = Compound.objects.filter(landlord=request.user)
        households = Household.objects.filter(compound__landlord=request.user, is_active=True)
        month_liters = (
            UsageSession.objects.filter(
                household__compound__landlord=request.user,
                started_at__year=now.year,
                started_at__month=now.month,
            ).aggregate(total=Sum("liters_dispensed"))["total"]
            or Decimal("0.00")
        )
        open_alerts = LeakAlert.objects.filter(compound__landlord=request.user, is_resolved=False)
        recent_bills = WasacBill.objects.filter(compound__landlord=request.user)[:5]

        household_labels = []
        household_liters = []
        for hh in households:
            hh_total = (
                UsageSession.objects.filter(
                    household=hh,
                    started_at__year=now.year,
                    started_at__month=now.month,
                ).aggregate(total=Sum("liters_dispensed"))["total"]
                or Decimal("0.00")
            )
            household_labels.append(hh.label)
            household_liters.append(float(hh_total))

        return render(
            request,
            "dashboard/landlord_dashboard.html",
            {
                "compounds_count": compounds.count(),
                "households_count": households.count(),
                "month_liters": month_liters,
                "open_alerts_count": open_alerts.count(),
                "recent_bills": recent_bills,
                "household_labels": household_labels,
                "household_liters": household_liters,
            },
        )

    household = getattr(request.user, "household", None)
    month_liters = Decimal("0.00")
    recent_sessions = []
    shares = []
    forecasts = []

    if household:
        month_liters = (
            UsageSession.objects.filter(
                household=household,
                started_at__year=now.year,
                started_at__month=now.month,
            ).aggregate(total=Sum("liters_dispensed"))["total"]
            or Decimal("0.00")
        )
        recent_sessions = household.usage_sessions.all()[:10]
        shares = HouseholdBillShare.objects.filter(household=household, bill__is_published=True).select_related("bill")[:5]
        forecasts = BillForecast.objects.filter(household=household)[:3]

    return render(
        request,
        "dashboard/tenant_dashboard.html",
        {
            "household": household,
            "month_liters": month_liters,
            "recent_sessions": recent_sessions,
            "shares": shares,
            "forecasts": forecasts,
        },
    )