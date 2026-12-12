"""Automated tests for AquaTrack views, forms, analytics, and goal tracking."""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import WaterGoal, WaterUsage


class AquaTrackTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.goal = WaterGoal.objects.create(
            daily_limit_litres=Decimal("100.00"),
            household_name="Test Household",
            household_members=2,
            alert_threshold_percent=80,
        )
        self.rec_today = WaterUsage.objects.create(
            amount_litres=Decimal("60.00"),
            date=self.today,
            category=WaterUsage.CATEGORY_BATHING,
            description="Morning shower",
        )
        self.rec_yesterday = WaterUsage.objects.create(
            amount_litres=Decimal("40.00"),
            date=self.today - timedelta(days=1),
            category=WaterUsage.CATEGORY_WASHING,
            description="Laundry load",
        )

    def test_dashboard_metrics_and_alert(self):
        response = self.client.get(reverse("tracker:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Household")
        self.assertEqual(response.context["today_usage"], 60.0)
        self.assertEqual(response.context["total_consumption"], 100.0)
        self.assertEqual(response.context["goal_status"]["status"], "safe")

        # Exceed daily limit (100 L)
        WaterUsage.objects.create(
            amount_litres=Decimal("55.00"),
            date=self.today,
            category=WaterUsage.CATEGORY_GARDENING,
            description="Lawn watering",
        )
        response = self.client.get(reverse("tracker:dashboard"))
        self.assertEqual(response.context["goal_status"]["status"], "exceeded")
        self.assertContains(response, "Daily Water Goal Exceeded")

    def test_add_usage_valid_and_invalid(self):
        # Valid submission
        response = self.client.post(
            reverse("tracker:add_usage"),
            {
                "amount_litres": "25.5",
                "date": self.today.isoformat(),
                "category": WaterUsage.CATEGORY_COOKING,
                "description": "Dinner prep",
                "action": "save_dashboard",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(WaterUsage.objects.filter(description="Dinner prep").exists())

        # Invalid negative amount and future date
        future_date = (self.today + timedelta(days=2)).isoformat()
        bad_resp = self.client.post(
            reverse("tracker:add_usage"),
            {
                "amount_litres": "-10",
                "date": future_date,
                "category": WaterUsage.CATEGORY_CLEANING,
                "description": "Invalid entry",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(WaterUsage.objects.filter(description="Invalid entry").exists())

    def test_usage_history_search_filter_edit_delete(self):
        # Filter by category
        resp = self.client.get(reverse("tracker:usage_history"), {"category": "Bathing"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["filtered_count"], 1)

        # Search by description
        resp = self.client.get(reverse("tracker:usage_history"), {"q": "Laundry"})
        self.assertEqual(resp.context["filtered_count"], 1)

        # Edit existing record
        edit_resp = self.client.post(
            reverse("tracker:edit_usage", args=[self.rec_today.pk]),
            {
                "amount_litres": "75.00",
                "date": self.today.isoformat(),
                "category": WaterUsage.CATEGORY_BATHING,
                "description": "Updated shower",
            },
            follow=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.rec_today.refresh_from_db()
        self.assertEqual(self.rec_today.amount_litres, Decimal("75.00"))
        self.assertEqual(self.rec_today.description, "Updated shower")

        # Delete record
        del_resp = self.client.post(
            reverse("tracker:delete_usage", args=[self.rec_yesterday.pk]),
            follow=True,
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(WaterUsage.objects.filter(pk=self.rec_yesterday.pk).exists())

    def test_analytics_page_and_api(self):
        resp = self.client.get(reverse("tracker:analytics"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Monthly Comparison")

        api_resp = self.client.get(reverse("tracker:analytics_api"), {"days": "30"})
        self.assertEqual(api_resp.status_code, 200)
        payload = api_resp.json()
        self.assertEqual(len(payload["daily"]["values"]), 30)
        self.assertIn("month_comparison", payload)
        self.assertIn("categories", payload)

    def test_tips_and_settings(self):
        tips_resp = self.client.get(reverse("tracker:tips"))
        self.assertEqual(tips_resp.status_code, 200)
        self.assertTrue(tips_resp.context["insights"]["has_data"])
        self.assertEqual(tips_resp.context["insights"]["top_category"]["category"], "Bathing")

        settings_resp = self.client.post(
            reverse("tracker:settings"),
            {
                "household_name": "Updated Home",
                "daily_limit_litres": "180.00",
                "household_members": "4",
                "alert_threshold_percent": "90",
            },
            follow=True,
        )
        self.assertEqual(settings_resp.status_code, 200)
        self.goal.refresh_from_db()
        self.assertEqual(self.goal.daily_limit_litres, Decimal("180.00"))
        self.assertEqual(self.goal.household_members, 4)
