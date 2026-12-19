from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Wallet(models.Model):
    """A virtual wallet. Amounts are whole Toman."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
    )
    balance = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(balance__gte=0), name="wallet_balance_not_negative"
            )
        ]

    def __str__(self):
        return f"Wallet of {self.user_id}: {self.balance}"


class WalletTransaction(models.Model):
    """One entry in the wallet ledger. Positive amounts add money."""

    class Kind(models.TextChoices):
        TOPUP = "topup", "Top-up"
        BOOKING_CHARGE = "booking_charge", "Booking charge"
        DEPOSIT_HOLD = "deposit_hold", "Deposit hold"
        REFUND = "refund", "Refund"
        PAYOUT = "payout", "Payout"
        COMMISSION = "commission", "Commission"

    wallet = models.ForeignKey(
        Wallet, on_delete=models.CASCADE, related_name="transactions"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    amount = models.BigIntegerField()
    balance_after = models.BigIntegerField()
    reference = models.CharField(max_length=60, blank=True)
    idempotency_key = models.CharField(max_length=64, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["wallet", "idempotency_key"],
                condition=Q(idempotency_key__isnull=False),
                name="wallet_transaction_idempotent",
            )
        ]

    def __str__(self):
        return f"{self.kind} {self.amount}"

class TopUpPayment(models.Model):
    """Tracks a gateway top-up attempt separately from the wallet ledger."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="topup_payments",
    )
    amount = models.BigIntegerField()
    authority = models.CharField(max_length=100, unique=True)
    ref_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    idempotency_key = models.CharField(max_length=64, null=True, blank=True)
    wallet_transaction = models.OneToOneField(
        WalletTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="topup_payment",
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                condition=Q(idempotency_key__isnull=False),
                name="topup_payment_idempotent",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="topup_payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"TopUp {self.amount} ({self.status})"
