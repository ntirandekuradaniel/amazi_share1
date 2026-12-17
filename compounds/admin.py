from django.contrib import admin
from .models import Compound, Household, UsageSession


@admin.register(Compound)
class CompoundAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "wasac_meter_number", "landlord", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "location", "wasac_meter_number")


@admin.register(Household)
class HouseholdAdmin(admin.ModelAdmin):
    list_display = ("label", "compound", "pin_code", "tenant", "occupants_count", "is_active")
    list_filter = ("compound", "is_active")
    search_fields = ("label", "pin_code", "tenant__username")


@admin.register(UsageSession)
class UsageSessionAdmin(admin.ModelAdmin):
    list_display = ("household", "liters_dispensed", "started_at", "stop_reason", "source")
    list_filter = ("stop_reason", "source", "household__compound")
    search_fields = ("household__label",)
    date_hierarchy = "started_at"