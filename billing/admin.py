from django.contrib import admin
from .models import WasacBill, HouseholdBillShare


class HouseholdBillShareInline(admin.TabularInline):
    model = HouseholdBillShare
    extra = 0


@admin.register(WasacBill)
class WasacBillAdmin(admin.ModelAdmin):
    list_display = (
        "compound",
        "billing_month",
        "total_amount_rwf",
        "total_recorded_liters",
        "is_published",
    )
    list_filter = ("is_published", "compound")
    search_fields = ("compound__name", "billing_month")
    inlines = [HouseholdBillShareInline]


@admin.register(HouseholdBillShare)
class HouseholdBillShareAdmin(admin.ModelAdmin):
    list_display = ("bill", "household", "liters_used", "percentage_share", "amount_due_rwf", "is_paid")
    list_filter = ("is_paid", "bill__billing_month", "bill__compound")
    search_fields = ("household__label", "bill__billing_month")