from django.contrib import admin
from .models import WaterGoal, WaterUsage


@admin.register(WaterUsage)
class WaterUsageAdmin(admin.ModelAdmin):
    list_display = ("date", "category", "amount_litres", "description", "created_at")
    list_filter = ("category", "date")
    search_fields = ("description", "category")
    ordering = ("-date", "-created_at")


@admin.register(WaterGoal)
class WaterGoalAdmin(admin.ModelAdmin):
    list_display = (
        "household_name",
        "daily_limit_litres",
        "household_members",
        "alert_threshold_percent",
        "updated_at",
    )
