from django.urls import path

from .views import TopUpView, WalletView, ZarinPalCallbackView

urlpatterns = [
    path("wallet/", WalletView.as_view(), name="wallet"),
    path("wallet/topup/", TopUpView.as_view(), name="wallet-topup"),
    path(
        "wallet/topup/callback/",
        ZarinPalCallbackView.as_view(),
        name="wallet-topup-callback",
    ),
]
