from django.db import models
from compounds.models import Compound, Household


class LeakAlert(models.Model):
    ALERT_TYPE_CHOICES = [
        ("NIGHT_FLOW", "Continuous Late-Night Flow"),
        ("METER_GAP", "WASAC Meter vs Tap Log Discrepancy"),
        ("TAMPERING", "Possible Tap Tampering"),
    ]

    SEVERITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
    ]

    compound = models.ForeignKey(
        Compound,
        on_delete=models.CASCADE,
        related_name="leak_alerts",
    )
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="MEDIUM")
    description = models.TextField()
    detected_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-detected_at"]

    def __str__(self):
        return f"[{self.severity}] {self.compound.name} - {self.get_alert_type_display()}"


class BillForecast(models.Model):
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="forecasts",
    )
    forecast_month = models.CharField(max_length=7, help_text="Format: YYYY-MM")
    predicted_liters = models.DecimalField(max_digits=10, decimal_places=2)
    predicted_amount_rwf = models.DecimalField(max_digits=12, decimal_places=2)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("household", "forecast_month")
        ordering = ["-forecast_month"]

    def __str__(self):
        return f"{self.household.label} ({self.forecast_month}): ~{self.predicted_amount_rwf} RWF"