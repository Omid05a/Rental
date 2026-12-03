from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum

from .models import Wallet, WalletTransaction


class InsufficientFunds(Exception):
    def __init__(self, balance, required):
        super().__init__("Insufficient wallet balance.")
        self.balance = balance
        self.required = required


def get_or_create_wallet(user):
    wallet, _ = Wallet.objects.get_or_create(user=user)
    return wallet


@transaction.atomic
def apply_transaction(user, amount, kind, *, reference="", idempotency_key=None):
    """Adds a signed amount to the user's wallet and records it in the ledger.

    The wallet row is locked, so concurrent calls cannot overspend. When an
    idempotency key was already used, the earlier transaction is returned and
    nothing is applied a second time.
    """
    wallet = get_or_create_wallet(user)
    wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)

    if idempotency_key:
        existing = WalletTransaction.objects.filter(
            wallet=wallet, idempotency_key=idempotency_key
        ).first()
        if existing:
            return existing

    new_balance = wallet.balance + amount
    if new_balance < 0:
        raise InsufficientFunds(balance=wallet.balance, required=-amount)

    wallet.balance = new_balance
    wallet.save(update_fields=["balance", "updated_at"])
    return WalletTransaction.objects.create(
        wallet=wallet,
        kind=kind,
        amount=amount,
        balance_after=new_balance,
        reference=reference,
        idempotency_key=idempotency_key,
    )


# Phone value of the internal user that owns the platform wallet. The user is
# inactive and has no usable password, so nobody can log in as the platform.
PLATFORM_PHONE = "platform"


def get_platform_user():
    User = get_user_model()
    user, created = User.objects.get_or_create(
        phone=PLATFORM_PHONE,
        defaults={"first_name": "Platform", "is_active": False},
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    return user


def credit_platform(amount, *, reference="", idempotency_key=None):
    """Credits the platform wallet with the commission taken from a payment."""
    if amount <= 0:
        return None
    return apply_transaction(
        get_platform_user(),
        amount,
        WalletTransaction.Kind.COMMISSION,
        reference=reference,
        idempotency_key=idempotency_key,
    )


def ledger_summary():
    """Numbers for the admin: total commission and the ledger balance check."""
    # Imported here to avoid a circular import (bookings imports payments).
    from apps.bookings.models import Booking

    def total(queryset, field):
        return queryset.aggregate(total=Sum(field))["total"] or 0

    Kind = WalletTransaction.Kind
    wallets_total = total(Wallet.objects.all(), "balance")
    topups_total = total(WalletTransaction.objects.filter(kind=Kind.TOPUP), "amount")
    commission_total = total(
        WalletTransaction.objects.filter(kind=Kind.COMMISSION), "amount"
    )

    # Money taken from renters that is not yet paid out or refunded:
    # rental + deposit of open bookings, and the deposit still held after a trip.
    held_total = total(
        Booking.objects.filter(
            status__in=[Booking.Status.CONFIRMED, Booking.Status.ACTIVE]
        ),
        "total_paid",
    )
    held_total += sum(
        booking.deposit_remaining
        for booking in Booking.objects.filter(
            status=Booking.Status.COMPLETED,
            deposit_status=Booking.DepositStatus.HELD,
        )
    )

    difference = wallets_total + held_total - topups_total
    return {
        "commission_total": commission_total,
        "wallets_total": wallets_total,
        "held_total": held_total,
        "topups_total": topups_total,
        "difference": difference,
        "balanced": difference == 0,
    }