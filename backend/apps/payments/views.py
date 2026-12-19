from urllib.parse import urlencode

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import TopUpPayment, Wallet, WalletTransaction
from .serializers import TopUpSerializer, TransactionSerializer
from .services import apply_transaction, get_or_create_wallet
from .utils import get_idempotency_key
from .zarinpal import ZarinPalError, request_payment, verify_payment


def _wallet_redirect(**params):
    query = urlencode({k: v for k, v in params.items() if v is not None and v != ""})
    url = f"{settings.FRONTEND_URL}/wallet"
    return HttpResponseRedirect(f"{url}?{query}" if query else url)


class WalletView(APIView):
    """Balance and the latest ledger entries of the current user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None})
    def get(self, request):
        wallet = get_or_create_wallet(request.user)
        transactions = wallet.transactions.all()[:20]
        return Response(
            {
                "balance": wallet.balance,
                "transactions": TransactionSerializer(transactions, many=True).data,
            }
        )


class TopUpView(APIView):
    """Starts a wallet top-up via either the simulated gateway or ZarinPal sandbox."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=TopUpSerializer, responses={200: None})
    def post(self, request):
        serializer = TopUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]
        idempotency_key = get_idempotency_key(request)

        if settings.PAYMENT_GATEWAY == "simulated":
            if not settings.SIMULATED_PAYMENTS:
                raise Http404()
            wallet_tx = apply_transaction(
                request.user,
                amount,
                WalletTransaction.Kind.TOPUP,
                reference="simulated-gateway",
                idempotency_key=idempotency_key,
            )
            balance = Wallet.objects.get(pk=wallet_tx.wallet_id).balance
            return Response(
                {
                    "balance": balance,
                    "transaction": TransactionSerializer(wallet_tx).data,
                }
            )

        if idempotency_key:
            existing = TopUpPayment.objects.filter(
                user=request.user,
                idempotency_key=idempotency_key,
                status=TopUpPayment.Status.PENDING,
            ).first()
            if existing:
                payment_url = (
                    f"{settings.ZARINPAL_BASE_URL}/pg/StartPay/{existing.authority}"
                )
                return Response(
                    {
                        "payment_url": payment_url,
                        "authority": existing.authority,
                    }
                )

        try:
            authority, payment_url = request_payment(
                amount,
                description=f"شارژ کیف پول رنتال - کاربر {request.user.id}",
            )
        except ZarinPalError:
            return Response(
                {
                    "detail": "اتصال به درگاه پرداخت برقرار نشد. لطفاً دوباره تلاش کنید."
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            TopUpPayment.objects.create(
                user=request.user,
                amount=amount,
                authority=authority,
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            existing = TopUpPayment.objects.filter(
                user=request.user, idempotency_key=idempotency_key
            ).first()
            if existing:
                payment_url = (
                    f"{settings.ZARINPAL_BASE_URL}/pg/StartPay/{existing.authority}"
                )
                return Response(
                    {
                        "payment_url": payment_url,
                        "authority": existing.authority,
                    }
                )
            raise

        return Response(
            {
                "payment_url": payment_url,
                "authority": authority,
            }
        )


class ZarinPalCallbackView(APIView):
    """Handles browser redirect back from ZarinPal and verifies the payment."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(exclude=True)
    def get(self, request):
        authority = request.GET.get("Authority", "").strip()
        gateway_status = request.GET.get("Status", "").strip()

        if not authority:
            return _wallet_redirect(payment="failed")

        payment = TopUpPayment.objects.filter(authority=authority).first()
        if not payment:
            return _wallet_redirect(payment="failed")

        if payment.status == TopUpPayment.Status.PAID:
            return _wallet_redirect(
                payment="success",
                amount=payment.amount,
                ref_id=payment.ref_id,
            )

        if payment.status == TopUpPayment.Status.FAILED:
            return _wallet_redirect(payment="failed")

        if gateway_status != "OK":
            TopUpPayment.objects.filter(
                pk=payment.pk, status=TopUpPayment.Status.PENDING
            ).update(status=TopUpPayment.Status.FAILED)
            return _wallet_redirect(payment="cancelled")

        # Call the gateway outside the DB transaction so no row locks are held.
        try:
            ref_id, _ = verify_payment(payment.authority, payment.amount)
        except ZarinPalError:
            TopUpPayment.objects.filter(
                pk=payment.pk, status=TopUpPayment.Status.PENDING
            ).update(status=TopUpPayment.Status.FAILED)
            return _wallet_redirect(payment="failed")

        with transaction.atomic():
            payment = TopUpPayment.objects.select_for_update().get(pk=payment.pk)
            if payment.status == TopUpPayment.Status.PAID:
                return _wallet_redirect(
                    payment="success",
                    amount=payment.amount,
                    ref_id=payment.ref_id,
                )

            wallet_tx = apply_transaction(
                payment.user,
                payment.amount,
                WalletTransaction.Kind.TOPUP,
                reference=f"zarinpal:{ref_id or payment.authority}"[:60],
                idempotency_key=f"zarinpal:{payment.authority}",
            )
            payment.status = TopUpPayment.Status.PAID
            payment.ref_id = ref_id
            payment.wallet_transaction = wallet_tx
            payment.save(update_fields=["status", "ref_id", "wallet_transaction", "updated_at"])

        return _wallet_redirect(
            payment="success",
            amount=payment.amount,
            ref_id=ref_id,
        )
