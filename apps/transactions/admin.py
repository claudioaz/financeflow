from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("description", "amount", "type", "category", "wallet", "date", "user")
    list_filter = ("type", "date")
    search_fields = ("description", "user__email")
    date_hierarchy = "date"