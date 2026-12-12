"""Database models for AquaTrack - Smart Water Usage Tracker."""

from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WaterUsage(models.Model):
    """Represents a single household water consumption entry."""

    CATEGORY_BATHING = "Bathing"
    CATEGORY_COOKING = "Cooking"
    CATEGORY_WASHING = "Washing"
    CATEGORY_CLEANING = "Cleaning"
    CATEGORY_GARDENING = "Gardening"
    CATEGORY_OTHER = "Other"

    CATEGORY_CHOICES = [
        (CATEGORY_BATHING, "Bathing"),
        (CATEGORY_COOKING, "Cooking"),
        (CATEGORY_WASHING, "Washing"),
        (CATEGORY_CLEANING, "Cleaning"),
        (CATEGORY_GARDENING, "Gardening"),
        (CATEGORY_OTHER, "Other"),
    ]

    amount_litres = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.10")),
            MaxValueValidator(Decimal("100000.00")),
        ],
        help_text="Water consumed in litres (must be greater than 0).",
    )
    date = models.DateField(db_index=True)
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        db_index=True,
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Optional note about this water usage activity.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Water Usage Record"
        verbose_name_plural = "Water Usage Records"

    def __str__(self) -> str:
        return f"{self.date} | {self.category} | {self.amount_litres} L"


class WaterGoal(models.Model):
    """Stores household daily water usage targets and alert settings."""

    daily_limit_litres = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("150.00"),
        validators=[
            MinValueValidator(Decimal("10.00")),
            MaxValueValidator(Decimal("100000.00")),
        ],
        help_text="Target maximum daily household water usage in litres.",
    )
    household_name = models.CharField(
        max_length=100,
        default="My Household",
    )
    household_members = models.PositiveIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(50)],
    )
    alert_threshold_percent = models.PositiveIntegerField(
        default=85,
        validators=[MinValueValidator(50), MaxValueValidator(100)],
        help_text="Show warning alert once daily usage reaches this % of the daily goal.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Water Usage Goal"
        verbose_name_plural = "Water Usage Goals"

    def __str__(self) -> str:
        return f"{self.household_name} - {self.daily_limit_litres} L/day"

    @classmethod
    def get_active_goal(cls) -> "WaterGoal":
        """Return the active household goal, creating a default record if none exists."""
        goal = cls.objects.order_by("id").first()
        if goal is None:
            goal = cls.objects.create(
                daily_limit_litres=Decimal("150.00"),
                household_name="My Household",
                household_members=3,
                alert_threshold_percent=85,
            )
        return goal
