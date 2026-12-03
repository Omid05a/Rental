from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="wallettransaction",
            name="kind",
            field=models.CharField(
                choices=[
                    ("topup", "Top-up"),
                    ("booking_charge", "Booking charge"),
                    ("deposit_hold", "Deposit hold"),
                    ("refund", "Refund"),
                    ("payout", "Payout"),
                    ("commission", "Commission"),
                ],
                max_length=20,
            ),
        ),
    ]
