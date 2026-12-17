from calendar import monthrange
from decimal import Decimal
from django.utils import timezone
from compounds.models import Household, UsageSession
from .models import BillForecast, LeakAlert


def run_compound_analytics(compound):
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    _, days_in_month = monthrange(now.year, now.month)
    elapsed_days = max(1, (now.date() - month_start.date()).days + 1)

    sessions = UsageSession.objects.filter(
        household__compound=compound,
        started_at__gte=month_start,
        started_at__lte=now,
    ).select_related("household")

    # 1. Late-night continuous flow leak detection (00:00 to 04:59)
    late_night_sessions = sessions.filter(started_at__hour__lt=5)
    total_late_night_liters = sum(
        (s.liters_dispensed for s in late_night_sessions), Decimal("0.00")
    )
    long_late_sessions = late_night_sessions.filter(duration_seconds__gte=900)

    if total_late_night_liters >= Decimal("20.00") or long_late_sessions.exists():
        existing_alert = LeakAlert.objects.filter(
            compound=compound,
            alert_type="LATE_NIGHT_FLOW",
            is_resolved=False,
        ).first()
        if not existing_alert:
            LeakAlert.objects.create(
                compound=compound,
                alert_type="LATE_NIGHT_FLOW",
                severity="HIGH" if total_late_night_liters >= Decimal("50.00") else "MEDIUM",
                estimated_wasted_liters=total_late_night_liters,
                details=(
                    f"Detected {total_late_night_liters} L dispensed between 00:00 and 05:00 "
                    f"({late_night_sessions.count()} sessions, {long_late_sessions.count()} >= 15 mins)."
                ),
            )

    # 2. End-of-month usage & bill forecast per active household
    households = Household.objects.filter(compound=compound, is_active=True)
    latest_bill = compound.bills.order_by("-billing_month", "-created_at").first()

    if latest_bill and latest_bill.total_recorded_liters > 0:
        rate_per_liter = latest_bill.total_amount_rwf / latest_bill.total_recorded_liters
    else:
        # Default fallback estimate (~1.15 RWF/L) when no prior bill is recorded yet
        rate_per_liter = Decimal("1.15")

    for household in households:
        used_so_far = sum(
            (s.liters_dispensed for s in sessions if s.household_id == household.id),
            Decimal("0.00"),
        )
        projected_liters = (used_so_far / Decimal(elapsed_days)) * Decimal(days_in_month)
        projected_bill = projected_liters * rate_per_liter

        BillForecast.objects.update_or_create(
            household=household,
            billing_month=month_start.date(),
            defaults={
                "liters_used_so_far": used_so_far.quantize(Decimal("0.01")),
                "projected_month_liters": projected_liters.quantize(Decimal("0.01")),
                "projected_amount_rwf": projected_bill.quantize(Decimal("0.01")),
                "generated_at": now,
            },
        )