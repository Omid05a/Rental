from unfold.admin import ModelAdmin, TabularInline

from django.contrib import admin

from .models import Wallet, WalletTransaction
from .services import ledger_summary


class TransactionInline(TabularInline):
    model = WalletTransaction
    extra = 0
    can_delete = False
    fields = ("created_at", "kind", "amount", "balance_after", "reference")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Wallet)
class WalletAdmin(ModelAdmin):
    list_display = ("user", "balance", "updated_at")
    search_fields = ("user__phone",)
    inlines = [TransactionInline]
    list_before_template = "payments/admin/commission_summary.html"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["ledger"] = ledger_summary()
        return super().changelist_view(request, extra_context=extra_context)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
