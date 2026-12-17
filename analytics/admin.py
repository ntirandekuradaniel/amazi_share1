from django.contrib import admin
from .models import LeakAlert, BillForecast


@admin.register(LeakAlert)
class LeakAlertAdmin(admin.ModelAdmin):
    list_display = ("compound", "alert_type", "severity", "detected_at", "is_resolved")
    list_filter = ("severity", "alert_type", "is_resolved", "compound")
    search_fields = ("compound__name", "description")


@admin.register(BillForecast)
class BillForecastAdmin(admin.ModelAdmin):
    list_display = ("household", "forecast_month", "predicted_liters", "predicted_amount_rwf", "generated_at")
    list_filter = ("forecast_month", "household__compound")
    search_fields = ("household__label",)