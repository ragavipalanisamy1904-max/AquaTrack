"""Validated forms for water usage records and goal/settings management."""

from decimal import Decimal
from django import forms
from django.utils import timezone
from .models import WaterGoal, WaterUsage


class WaterUsageForm(forms.ModelForm):
    """Form for creating and editing water usage records."""

    class Meta:
        model = WaterUsage
        fields = ["amount_litres", "date", "category", "description"]
        widgets = {
            "amount_litres": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g., 45.5",
                    "step": "0.1",
                    "min": "0.1",
                    "max": "100000",
                    "required": True,
                }
            ),
            "date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-input",
                    "required": True,
                }
            ),
            "category": forms.Select(
                attrs={
                    "class": "form-input",
                    "required": True,
                }
            ),
            "description": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g., Morning shower, laundry load, garden watering...",
                    "maxlength": "255",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.initial.get("date"):
            self.initial["date"] = timezone.localdate()

    def clean_amount_litres(self):
        amount = self.cleaned_data.get("amount_litres")
        if amount is None or amount <= Decimal("0"):
            raise forms.ValidationError("Water usage amount must be greater than 0 litres.")
        if amount > Decimal("100000"):
            raise forms.ValidationError("Water usage amount cannot exceed 100,000 litres per entry.")
        return amount

    def clean_date(self):
        entry_date = self.cleaned_data.get("date")
        if entry_date and entry_date > timezone.localdate():
            raise forms.ValidationError("Usage date cannot be in the future.")
        return entry_date

    def clean_description(self):
        desc = (self.cleaned_data.get("description") or "").strip()
        return desc


class WaterGoalForm(forms.ModelForm):
    """Form for updating daily water usage target and household settings."""

    class Meta:
        model = WaterGoal
        fields = [
            "household_name",
            "daily_limit_litres",
            "household_members",
            "alert_threshold_percent",
        ]
        widgets = {
            "household_name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g., Green Villa Household",
                    "maxlength": "100",
                    "required": True,
                }
            ),
            "daily_limit_litres": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g., 150",
                    "step": "1",
                    "min": "10",
                    "max": "100000",
                    "required": True,
                }
            ),
            "household_members": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": "1",
                    "max": "50",
                    "required": True,
                }
            ),
            "alert_threshold_percent": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": "50",
                    "max": "100",
                    "required": True,
                }
            ),
        }

    def clean_household_name(self):
        name = (self.cleaned_data.get("household_name") or "").strip()
        if not name:
            raise forms.ValidationError("Please enter a household name.")
        return name

    def clean_daily_limit_litres(self):
        limit = self.cleaned_data.get("daily_limit_litres")
        if limit is None or limit < Decimal("10"):
            raise forms.ValidationError("Daily goal must be at least 10 litres.")
        return limit
