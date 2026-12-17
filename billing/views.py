from datetime import date
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from compounds.models import Compound
from compounds.views import is_landlord
from .models import HouseholdBillShare, WasacBill
from .services import calculate_proportional_shares


@login_required
def bill_list(request):
    if is_landlord(request.user):
        compounds = Compound.objects.filter(landlord=request.user)
        bills = WasacBill.objects.filter(compound__landlord=request.user).select_related("compound")
    else:
        household = getattr(request.user, "household", None)
        compounds = Compound.objects.filter(id=household.compound_id) if household else Compound.objects.none()
        bills = (
            WasacBill.objects.filter(compound_id=household.compound_id, is_published=True).select_related("compound")
            if household
            else WasacBill.objects.none()
        )

    if request.method == "POST" and is_landlord(request.user):
        compound_id = request.POST.get("compound_id")
        billing_month = request.POST.get("billing_month", "").strip()
        amount_raw = request.POST.get("total_amount_rwf", "").strip()
        wasac_liters_raw = request.POST.get("wasac_liters", "").strip()
        is_published = request.POST.get("is_published") == "on"

        compound = get_object_or_404(Compound, id=compound_id, landlord=request.user)
        try:
            total_amount = Decimal(amount_raw)
            year_str, month_str = billing_month.split("-")
            yr, mo = int(year_str), int(month_str)
            start_dt = date(yr, mo, 1)
            if mo == 12:
                end_dt = date(yr, 12, 31)
            else:
                end_dt = date(yr, mo + 1, 1) - timezone.timedelta(days=1)
        except (ValueError, InvalidOperation):
            messages.error(request, "Enter a valid billing month (YYYY-MM) and bill amount.")
            return redirect("billing:list")

        wasac_liters = None
        if wasac_liters_raw:
            try:
                wasac_liters = Decimal(wasac_liters_raw).quantize(Decimal("0.01"))
            except InvalidOperation:
                wasac_liters = None

        bill, _ = WasacBill.objects.update_or_create(
            compound=compound,
            billing_month=billing_month,
            defaults={
                "period_start": start_dt,
                "period_end": end_dt,
                "total_amount_rwf": total_amount.quantize(Decimal("0.01")),
                "wasac_liters": wasac_liters,
                "is_published": is_published,
            },
        )
        calculate_proportional_shares(bill)
        messages.success(request, f"Calculated proportional shares for {compound.name} ({billing_month}).")
        return redirect("billing:receipt", bill_id=bill.id)

    return render(
        request,
        "billing/bill_list.html",
        {"compounds": compounds, "bills": bills, "is_landlord": is_landlord(request.user)},
    )


@login_required
def bill_receipt(request, bill_id):
    bill = get_object_or_404(WasacBill, id=bill_id)
    if not is_landlord(request.user):
        household = getattr(request.user, "household", None)
        if not household or household.compound_id != bill.compound_id or not bill.is_published:
            messages.error(request, "Receipt unavailable.")
            return redirect("billing:list")

    shares = bill.shares.select_related("household", "household__tenant")
    return render(
        request,
        "billing/receipt.html",
        {"bill": bill, "shares": shares, "is_landlord": is_landlord(request.user)},
    )


@login_required
def toggle_share_paid(request, share_id):
    if not is_landlord(request.user):
        messages.error(request, "Only landlords can update payment status.")
        return redirect("billing:list")

    share = get_object_or_404(HouseholdBillShare, id=share_id, bill__compound__landlord=request.user)
    share.is_paid = not share.is_paid
    share.paid_at = timezone.now() if share.is_paid else None
    share.save(update_fields=["is_paid", "paid_at"])
    messages.success(request, f"Updated payment status for {share.household.label}.")
    return redirect("billing:receipt", bill_id=share.bill.id)