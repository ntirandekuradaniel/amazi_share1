from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum
from compounds.models import UsageSession
from .models import HouseholdBillShare


def calculate_proportional_shares(wasac_bill):
    """
    Calculates each household's proportional share of wasac_bill based on liters
    dispensed between period_start and period_end (inclusive).
    """
    compound = wasac_bill.compound
    households = list(compound.households.filter(is_active=True))
    total_bill = Decimal(str(wasac_bill.total_amount_rwf))

    usage_by_household = {}
    total_liters = Decimal("0.00")

    for hh in households:
        agg = UsageSession.objects.filter(
            household=hh,
            started_at__date__gte=wasac_bill.period_start,
            started_at__date__lte=wasac_bill.period_end,
        ).aggregate(total=Sum("liters_dispensed"))
        liters = (agg["total"] or Decimal("0.00")).quantize(Decimal("0.01"))
        usage_by_household[hh.id] = liters
        total_liters += liters

    wasac_bill.total_recorded_liters = total_liters.quantize(Decimal("0.01"))
    wasac_bill.save(update_fields=["total_recorded_liters"])

    shares = []
    for hh in households:
        liters = usage_by_household[hh.id]
        if total_liters > 0:
            ratio = liters / total_liters
            pct = (ratio * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            amount = (total_bill * ratio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            pct = Decimal("0.00")
            amount = Decimal("0.00")

        share, _ = HouseholdBillShare.objects.update_or_create(
            bill=wasac_bill,
            household=hh,
            defaults={
                "liters_used": liters,
                "percentage_share": pct,
                "amount_due_rwf": amount,
            },
        )
        shares.append(share)

    return shares