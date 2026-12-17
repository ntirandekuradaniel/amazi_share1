from decimal import Decimal
from django.db import models
from compounds.models import Compound, Household


class WasacBill(models.Model):
    compound = models.ForeignKey(
        Compound,
        on_delete=models.CASCADE,
        related_name="wasac_bills",
    )
    billing_month = models.CharField(max_length=7, help_text="Format: YYYY-MM (e.g., 2026-12)")
    period_start = models.DateField()
    period_end = models.DateField()
    total_amount_rwf = models.DecimalField(max_digits=12, decimal_places=2)
    wasac_liters = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Optional total liters shown on the main WASAC meter bill.",
    )
    total_recorded_liters = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    is_published = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("compound", "billing_month")
        ordering = ["-billing_month"]

    def __str__(self):
        return f"{self.compound.name} - {self.billing_month} ({self.total_amount_rwf} RWF)"


class HouseholdBillShare(models.Model):
    bill = models.ForeignKey(
        WasacBill,
        on_delete=models.CASCADE,
        related_name="shares",
    )
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="bill_shares",
    )
    liters_used = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    percentage_share = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    amount_due_rwf = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("bill", "household")
        ordering = ["household__label"]

    def __str__(self):
        status = "PAID" if self.is_paid else "UNPAID"
        return f"{self.household.label} - {self.bill.billing_month}: {self.amount_due_rwf} RWF ({status})"