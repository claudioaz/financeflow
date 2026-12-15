from django.contrib import admin

from .models import Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "user", "initial_balance", "is_active")
    list_filter = ("type", "is_active")
    search_fields = ("name", "user__email")