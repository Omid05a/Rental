from collections import defaultdict

from django.core.management.base import BaseCommand

from apps.bookings.models import Booking, DamageReport
from apps.payments.models import WalletTransaction
from apps.payments.services import ledger_summary


def held_amount(booking):
    """Money taken from the renter that is still held for this booking."""
    if booking.status in (Booking.Status.CONFIRMED, Booking.Status.ACTIVE):
        return booking.total_paid
    if (
        booking.status == Booking.Status.COMPLETED
        and booking.deposit_status == Booking.DepositStatus.HELD
    ):
        return booking.deposit_remaining
    return 0


class Command(BaseCommand):
    help = "Finds bookings whose wallet transactions do not add up."

    def handle(self, *args, **options):
        nets = defaultdict(int)
        rows = WalletTransaction.objects.exclude(reference="").values_list(
            "reference", "amount"
        )
        for reference, amount in rows:
            nets[reference] += amount

        report_by_booking = dict(DamageReport.objects.values_list("booking_id", "pk"))
        seen = set()
        total_diff = 0

        for booking in Booking.objects.all():
            refs = [f"booking:{booking.pk}"]
            if booking.pk in report_by_booking:
                refs.append(f"damage:{report_by_booking[booking.pk]}")
            seen.update(refs)

            net = sum(nets.get(ref, 0) for ref in refs)
            expected = -held_amount(booking)
            if net != expected:
                total_diff += net - expected
                self.stdout.write(
                    f"Booking {booking.pk} ({booking.status}): "
                    f"net {net}, expected {expected}, diff {net - expected}"
                )

        orphan_diff = 0
        for reference, net in nets.items():
            if reference.startswith(("booking:", "damage:")) and reference not in seen:
                if net != 0:
                    orphan_diff += net
                    self.stdout.write(f"Deleted booking {reference}: net {net}")

        self.stdout.write(f"Sum over bookings: {total_diff}")
        self.stdout.write(f"Sum over deleted bookings: {orphan_diff}")
        self.stdout.write(f"Ledger summary: {ledger_summary()}")