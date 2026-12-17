from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


pin_validator = RegexValidator(
    regex=r"^\d{4}$",
    message="PIN code must be exactly 4 digits.",
)


class Compound(models.Model):
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=150, help_text="e.g., Kacyiru, Kigali")
    wasac_meter_number = models.CharField(max_length=50, unique=True)
    landlord = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="compounds",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.wasac_meter_number})"


class Household(models.Model):
    compound = models.ForeignKey(
        Compound,
        on_delete=models.CASCADE,
        related_name="households",
    )
    tenant = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="household",
    )
    label = models.CharField(max_length=60, help_text="e.g., Room 1 - Family A")
    pin_code = models.CharField(max_length=4, validators=[pin_validator])
    occupants_count = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("compound", "pin_code")
        ordering = ["compound", "label"]

    def __str__(self):
        return f"{self.compound.name} - {self.label}"


class UsageSession(models.Model):
    STOP_REASON_CHOICES = [
        ("STOP_BUTTON", "Physical Stop Button"),
        ("NO_FLOW_10S", "10-Second No-Flow Shutoff"),
        ("COMPLETED", "Completed"),
    ]

    SOURCE_CHOICES = [
        ("SIMULATOR", "Simulator / Manual"),
        ("ESP32", "ESP32 Smart Tap"),
    ]

    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="usage_sessions",
    )
    liters_dispensed = models.DecimalField(max_digits=8, decimal_places=2)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    stop_reason = models.CharField(
        max_length=20,
        choices=STOP_REASON_CHOICES,
        default="STOP_BUTTON",
    )
    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default="SIMULATOR",
    )

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.household.label} - {self.liters_dispensed} L ({self.started_at:%Y-%m-%d %H:%M})"