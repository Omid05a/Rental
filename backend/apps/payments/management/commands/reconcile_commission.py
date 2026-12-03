from django.core.management.base import BaseCommand
from django.db.models import Sum

from apps.bookings.models import Booking
from apps.payments.models import WalletTransaction
from apps.payments.services import credit_platform


class Command(BaseCommand):
    help = (
        "Credits the platform wallet with commission that was recorded on "
        "bookings but never credited. Safe to run more than once."
    )

    def handle(self, *args, **options):
        recorded = Booking.objects.aggregate(total=Sum("platform_fee"))["total"] or 0
        credited = (
            WalletTransaction.objects.filter(
                kind=WalletTransaction.Kind.COMMISSION
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )
        missing = recorded - credited

        if missing > 0:
            credit_platform(missing, reference="reconcile")
            self.stdout.write(
                self.style.SUCCESS(f"Credited {missing} Toman to the platform wallet.")
            )
        elif missing < 0:
            self.stdout.write(
                self.style.WARNING(
                    f"The platform wallet holds {-missing} Toman more than the bookings record."
                )
            )
        else:
            self.stdout.write("The platform wallet is already up to date.")
