from django.contrib import admin

from .models import Contribution, Goal


class ContributionInline(admin.TabularInline):
    model = Contribution
    extra = 0


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "target_amount", "deadline", "status")
    list_filter = ("status",)
    search_fields = ("name", "user__email")
    inlines = [ContributionInline]