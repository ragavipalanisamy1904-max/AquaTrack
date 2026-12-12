"""Aggregation, analytics, goal tracking, and recommendation services for AquaTrack."""

import calendar
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import WaterGoal, WaterUsage

CATEGORY_META = {
    WaterUsage.CATEGORY_BATHING: {
        "color": "#0284C7",
        "bg": "#E0F2FE",
        "tip_title": "Optimize Bathing & Shower Time",
        "tips": [
            "Shorten showers by 2 minutes to save up to 18-24 litres per shower.",
            "Install a low-flow aerated showerhead to cut flow rate by 30-40% without losing pressure.",
            "Turn off the tap while lathering soap or shampooing hair.",
        ],
    },
    WaterUsage.CATEGORY_COOKING: {
        "color": "#0EA5E9",
        "bg": "#E0F7FA",
        "tip_title": "Smart Kitchen & Cooking Habits",
        "tips": [
            "Wash fruits and vegetables in a filled bowl rather than under a running tap.",
            "Reuse clean vegetable rinse water to nourish indoor or balcony plants.",
            "Use appropriately sized pots and steam vegetables to reduce water waste.",
        ],
    },
    WaterUsage.CATEGORY_WASHING: {
        "color": "#0369A1",
        "bg": "#DBEAFE",
        "tip_title": "Efficient Laundry & Dishwashing",
        "tips": [
            "Run washing machines and dishwashers only with full loads to maximize efficiency.",
            "Select eco or quick-wash cycles for lightly soiled clothes.",
            "Pre-soak heavily soiled dishes instead of rinsing continuously under hot water.",
        ],
    },
    WaterUsage.CATEGORY_CLEANING: {
        "color": "#38BDF8",
        "bg": "#F0F9FF",
        "tip_title": "Water-Wise Household Cleaning",
        "tips": [
            "Use a mop and bucket instead of hosing down floors, patios, or driveways.",
            "Sweep outdoor walkways with a broom before spot-cleaning with damp cloths.",
            "Fix dripping faucets promptly — a single slow drip wastes over 20 litres a day.",
        ],
    },
    WaterUsage.CATEGORY_GARDENING: {
        "color": "#10B981",
        "bg": "#D1FAE5",
        "tip_title": "Sustainable Garden Irrigation",
        "tips": [
            "Water plants early in the morning or after sunset to minimize evaporation loss.",
            "Apply mulch around plant roots to lock in soil moisture up to 50% longer.",
            "Use a watering can or drip irrigation rather than a high-pressure garden hose.",
        ],
    },
    WaterUsage.CATEGORY_OTHER: {
        "color": "#1E3A8A",
        "bg": "#E0E7FF",
        "tip_title": "General Conservation Practices",
        "tips": [
            "Check toilet cisterns and pipe joints monthly for silent leaks.",
            "Place a pitcher of drinking water in the fridge so you don't run the tap waiting for cold water.",
            "Track unusual spikes in daily logs to pinpoint hidden appliance or plumbing inefficiencies.",
        ],
    },
}

# Suggested benchmark share (%) for a balanced household water profile
CATEGORY_SHARE_BENCHMARK = {
    WaterUsage.CATEGORY_BATHING: 35.0,
    WaterUsage.CATEGORY_WASHING: 25.0,
    WaterUsage.CATEGORY_COOKING: 15.0,
    WaterUsage.CATEGORY_CLEANING: 12.0,
    WaterUsage.CATEGORY_GARDENING: 10.0,
    WaterUsage.CATEGORY_OTHER: 8.0,
}


def _to_float(val: Decimal | float | int | None) -> float:
    if val is None:
        return 0.0
    return round(float(val), 2)


def _sum_litres(queryset) -> float:
    agg = queryset.aggregate(total=Sum("amount_litres"))
    return _to_float(agg["total"])


def _previous_month_bounds(ref_date: date) -> tuple[date, date]:
    first_of_this_month = ref_date.replace(day=1)
    last_of_prev_month = first_of_this_month - timedelta(days=1)
    first_of_prev_month = last_of_prev_month.replace(day=1)
    return first_of_prev_month, last_of_prev_month


def get_goal_status(today_litres: float, goal: WaterGoal) -> dict[str, Any]:
    """Evaluate today's usage against the configured daily goal."""
    limit = _to_float(goal.daily_limit_litres)
    if limit <= 0:
        limit = 150.0

    percent_used = round((today_litres / limit) * 100, 1)
    remaining = round(max(0.0, limit - today_litres), 2)
    exceeded_by = round(max(0.0, today_litres - limit), 2)
    saving_percent = round(max(0.0, ((limit - today_litres) / limit) * 100), 1)

    if today_litres > limit:
        status = "exceeded"
        alert_title = "Daily Water Goal Exceeded"
        alert_message = (
            f"Today's usage ({today_litres:.1f} L) has exceeded your daily target "
            f"of {limit:.1f} L by {exceeded_by:.1f} L."
        )
    elif percent_used >= goal.alert_threshold_percent:
        status = "warning"
        alert_title = "Approaching Daily Water Goal"
        alert_message = (
            f"You have used {percent_used:.1f}% of your {limit:.1f} L daily goal. "
            f"Only {remaining:.1f} L remaining for today."
        )
    else:
        status = "safe"
        alert_title = "On Track With Daily Goal"
        alert_message = (
            f"Great job! You have {remaining:.1f} L remaining within your {limit:.1f} L daily target."
        )

    return {
        "limit": limit,
        "today_litres": today_litres,
        "percent_used": percent_used,
        "bar_percent": min(100.0, percent_used),
        "remaining": remaining,
        "exceeded_by": exceeded_by,
        "saving_percent": saving_percent,
        "status": status,
        "alert_title": alert_title,
        "alert_message": alert_message,
    }


def _daily_totals_map(start_date: date, end_date: date) -> dict[date, float]:
    rows = (
        WaterUsage.objects.filter(date__gte=start_date, date__lte=end_date)
        .values("date")
        .annotate(total=Sum("amount_litres"))
    )
    return {row["date"]: _to_float(row["total"]) for row in rows}


def _category_breakdown(queryset) -> list[dict[str, Any]]:
    rows = (
        queryset.values("category")
        .annotate(total=Sum("amount_litres"))
        .order_by("-total")
    )
    totals_by_cat = {row["category"]: _to_float(row["total"]) for row in rows}
    grand_total = sum(totals_by_cat.values())

    items = []
    for cat_key, _label in WaterUsage.CATEGORY_CHOICES:
        total = totals_by_cat.get(cat_key, 0.0)
        share = round((total / grand_total) * 100, 1) if grand_total > 0 else 0.0
        meta = CATEGORY_META[cat_key]
        items.append(
            {
                "category": cat_key,
                "total": total,
                "share": share,
                "color": meta["color"],
                "bg": meta["bg"],
            }
        )
    items.sort(key=lambda item: item["total"], reverse=True)
    return items


def get_dashboard_context() -> dict[str, Any]:
    """Compute live database metrics and charts for the Dashboard page."""
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    month_start = today.replace(day=1)
    prev_start, prev_end = _previous_month_bounds(today)

    goal = WaterGoal.get_active_goal()

    total_consumption = _sum_litres(WaterUsage.objects.all())
    today_usage = _sum_litres(WaterUsage.objects.filter(date=today))
    weekly_usage = _sum_litres(WaterUsage.objects.filter(date__gte=week_start, date__lte=today))
    monthly_usage = _sum_litres(WaterUsage.objects.filter(date__gte=month_start, date__lte=today))
    prev_month_usage = _sum_litres(WaterUsage.objects.filter(date__gte=prev_start, date__lte=prev_end))

    goal_status = get_goal_status(today_usage, goal)

    # Monthly saving progress vs expected monthly budget up to today
    daily_limit = _to_float(goal.daily_limit_litres)
    days_elapsed = today.day
    monthly_budget_to_date = round(daily_limit * days_elapsed, 2)
    monthly_saved_litres = round(monthly_budget_to_date - monthly_usage, 2)
    if monthly_budget_to_date > 0:
        monthly_saving_pct = round((monthly_saved_litres / monthly_budget_to_date) * 100, 1)
    else:
        monthly_saving_pct = 0.0

    # Last 7 days daily breakdown
    daily_map = _daily_totals_map(week_start, today)
    last_7_labels = []
    last_7_values = []
    goal_line = []
    days_within_goal = 0
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        val = daily_map.get(day, 0.0)
        if val <= daily_limit:
            days_within_goal += 1
        last_7_labels.append(day.strftime("%a %d"))
        last_7_values.append(val)
        goal_line.append(daily_limit)

    category_items = _category_breakdown(WaterUsage.objects.all())
    recent_records = list(WaterUsage.objects.all()[:7])
    total_records_count = WaterUsage.objects.count()

    return {
        "goal": goal,
        "goal_status": goal_status,
        "total_consumption": total_consumption,
        "today_usage": today_usage,
        "weekly_usage": weekly_usage,
        "monthly_usage": monthly_usage,
        "prev_month_usage": prev_month_usage,
        "monthly_budget_to_date": monthly_budget_to_date,
        "monthly_saved_litres": monthly_saved_litres,
        "monthly_saving_pct": monthly_saving_pct,
        "days_within_goal": days_within_goal,
        "recent_records": recent_records,
        "total_records_count": total_records_count,
        "category_items": category_items,
        "dashboard_charts": {
            "last7Days": {
                "labels": last_7_labels,
                "values": last_7_values,
                "goalLine": goal_line,
            },
            "categories": {
                "labels": [c["category"] for c in category_items if c["total"] > 0]
                or [c["category"] for c in category_items],
                "values": [c["total"] for c in category_items if c["total"] > 0]
                or [0 for _ in category_items],
                "colors": [c["color"] for c in category_items if c["total"] > 0]
                or [c["color"] for c in category_items],
            },
        },
    }


def get_analytics_data(days_range: int = 14) -> dict[str, Any]:
    """Compute real-time analytics series for Chart.js visualizations."""
    today = timezone.localdate()
    goal = WaterGoal.get_active_goal()
    daily_limit = _to_float(goal.daily_limit_litres)

    # 1. Daily series (last N days, default 14)
    start_daily = today - timedelta(days=days_range - 1)
    daily_map = _daily_totals_map(start_daily, today)
    daily_labels = []
    daily_values = []
    for offset in range(days_range):
        day = start_daily + timedelta(days=offset)
        daily_labels.append(day.strftime("%b %d"))
        daily_values.append(daily_map.get(day, 0.0))

    # 2. Weekly series (last 8 weeks, Mon-Sun blocks ending this week)
    current_week_start = today - timedelta(days=today.weekday())
    oldest_week_start = current_week_start - timedelta(weeks=7)
    weekly_map = _daily_totals_map(oldest_week_start, today)
    weekly_labels = []
    weekly_values = []
    for w in range(8):
        w_start = oldest_week_start + timedelta(weeks=w)
        w_end = min(today, w_start + timedelta(days=6))
        w_sum = 0.0
        cur = w_start
        while cur <= w_end:
            w_sum += weekly_map.get(cur, 0.0)
            cur += timedelta(days=1)
        weekly_labels.append(f"{w_start.strftime('%b %d')}")
        weekly_values.append(round(w_sum, 2))

    # 3. Monthly series (last 6 calendar months including current)
    months_meta = []
    y, m = today.year, today.month
    for _ in range(6):
        months_meta.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    months_meta.reverse()

    first_month_date = date(months_meta[0][0], months_meta[0][1], 1)
    monthly_qs = (
        WaterUsage.objects.filter(date__gte=first_month_date, date__lte=today)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount_litres"))
    )
    monthly_lookup = {
        (row["month"].year, row["month"].month): _to_float(row["total"])
        for row in monthly_qs
        if row["month"] is not None
    }
    monthly_labels = [date(yr, mo, 1).strftime("%b %Y") for yr, mo in months_meta]
    monthly_values = [monthly_lookup.get((yr, mo), 0.0) for yr, mo in months_meta]

    # 4. Current month vs previous month comparison
    curr_month_start = today.replace(day=1)
    prev_month_start, prev_month_end = _previous_month_bounds(today)

    curr_month_total = _sum_litres(
        WaterUsage.objects.filter(date__gte=curr_month_start, date__lte=today)
    )
    prev_month_total = _sum_litres(
        WaterUsage.objects.filter(date__gte=prev_month_start, date__lte=prev_month_end)
    )
    diff_litres = round(curr_month_total - prev_month_total, 2)
    if prev_month_total > 0:
        pct_change = round((diff_litres / prev_month_total) * 100, 1)
    elif curr_month_total > 0:
        pct_change = 100.0
    else:
        pct_change = 0.0

    trend_direction = "down" if diff_litres < 0 else ("up" if diff_litres > 0 else "flat")

    # Day-of-month comparison (1..max days in either month)
    curr_days_map = _daily_totals_map(curr_month_start, today)
    prev_days_map = _daily_totals_map(prev_month_start, prev_month_end)
    max_days = max(today.day, calendar.monthrange(prev_month_start.year, prev_month_start.month)[1])
    comparison_days = [str(d) for d in range(1, max_days + 1)]
    curr_month_daily = [
        curr_days_map.get(curr_month_start.replace(day=d), 0.0) if d <= today.day else None
        for d in range(1, max_days + 1)
    ]
    prev_days_in_month = calendar.monthrange(prev_month_start.year, prev_month_start.month)[1]
    prev_month_daily = [
        prev_days_map.get(prev_month_start.replace(day=d), 0.0) if d <= prev_days_in_month else None
        for d in range(1, max_days + 1)
    ]

    # 5. Category breakdown (all records)
    category_items = _category_breakdown(WaterUsage.objects.all())

    # 6. Usage trends (last 30 days)
    start_30 = today - timedelta(days=29)
    map_30 = _daily_totals_map(start_30, today)
    active_days_30 = [v for v in map_30.values() if v > 0]
    total_30 = sum(active_days_30)
    avg_daily_30 = round(total_30 / len(active_days_30), 2) if active_days_30 else 0.0

    # Peak day overall
    peak_row = (
        WaterUsage.objects.values("date")
        .annotate(total=Sum("amount_litres"))
        .order_by("-total")
        .first()
    )
    peak_day_date = peak_row["date"].strftime("%b %d, %Y") if peak_row else "No records yet"
    peak_day_litres = _to_float(peak_row["total"]) if peak_row else 0.0

    # 7-day average vs prior 7-day average
    last_7_total = sum(map_30.get(today - timedelta(days=i), 0.0) for i in range(7))
    prior_7_total = sum(map_30.get(today - timedelta(days=i), 0.0) for i in range(7, 14))
    weekly_trend_diff = round(last_7_total - prior_7_total, 2)
    weekly_trend_pct = (
        round((weekly_trend_diff / prior_7_total) * 100, 1)
        if prior_7_total > 0
        else (100.0 if last_7_total > 0 else 0.0)
    )

    per_capita_daily = (
        round(avg_daily_30 / goal.household_members, 2) if goal.household_members > 0 else avg_daily_30
    )

    return {
        "goal_limit": daily_limit,
        "daily": {
            "labels": daily_labels,
            "values": daily_values,
            "goalLine": [daily_limit] * len(daily_labels),
        },
        "weekly": {
            "labels": weekly_labels,
            "values": weekly_values,
        },
        "monthly": {
            "labels": monthly_labels,
            "values": monthly_values,
        },
        "categories": {
            "labels": [c["category"] for c in category_items],
            "values": [c["total"] for c in category_items],
            "shares": [c["share"] for c in category_items],
            "colors": [c["color"] for c in category_items],
            "items": category_items,
        },
        "month_comparison": {
            "current_month_label": today.strftime("%B %Y"),
            "previous_month_label": prev_month_start.strftime("%B %Y"),
            "current_total": curr_month_total,
            "previous_total": prev_month_total,
            "difference": diff_litres,
            "abs_difference": abs(diff_litres),
            "percent_change": pct_change,
            "abs_percent_change": abs(pct_change),
            "trend_direction": trend_direction,
            "days": comparison_days,
            "current_daily": curr_month_daily,
            "previous_daily": prev_month_daily,
        },
        "trends": {
            "avg_daily_30": avg_daily_30,
            "days_logged_30": len(active_days_30),
            "peak_day_date": peak_day_date,
            "peak_day_litres": peak_day_litres,
            "last_7_total": round(last_7_total, 2),
            "prior_7_total": round(prior_7_total, 2),
            "weekly_trend_diff": weekly_trend_diff,
            "weekly_trend_pct": weekly_trend_pct,
            "per_capita_daily": per_capita_daily,
        },
    }


def get_water_saving_insights() -> dict[str, Any]:
    """Analyze recorded usage to identify high-consumption areas and generate tailored tips."""
    today = timezone.localdate()
    start_30 = today - timedelta(days=29)
    goal = WaterGoal.get_active_goal()
    daily_limit = _to_float(goal.daily_limit_litres)

    recent_qs = WaterUsage.objects.filter(date__gte=start_30, date__lte=today)
    analysis_scope = "Last 30 Days"
    if not recent_qs.exists():
        recent_qs = WaterUsage.objects.all()
        analysis_scope = "All Recorded Data"

    total_analysed = _sum_litres(recent_qs)
    category_items = _category_breakdown(recent_qs)
    active_categories = [c for c in category_items if c["total"] > 0]

    high_consumption_categories = []
    personalized_suggestions = []

    for idx, cat in enumerate(active_categories):
        cat_name = cat["category"]
        benchmark = CATEGORY_SHARE_BENCHMARK.get(cat_name, 15.0)
        is_high = idx == 0 or cat["share"] > benchmark
        potential_save = round(cat["total"] * 0.20, 1)  # Realistic 20% reduction estimate

        if is_high:
            high_consumption_categories.append(
                {
                    **cat,
                    "benchmark": benchmark,
                    "potential_save": potential_save,
                }
            )
            meta = CATEGORY_META[cat_name]
            personalized_suggestions.append(
                {
                    "category": cat_name,
                    "color": cat["color"],
                    "bg": cat["bg"],
                    "share": cat["share"],
                    "total": cat["total"],
                    "potential_save": potential_save,
                    "headline": meta["tip_title"],
                    "reason": (
                        f"{cat_name} accounts for {cat['share']}% ({cat['total']:.1f} L) of your "
                        f"water consumption in {analysis_scope.lower()}."
                    ),
                    "recommendation": meta["tips"][0],
                }
            )

    # Check today's goal insight
    today_usage = _sum_litres(WaterUsage.objects.filter(date=today))
    goal_status = get_goal_status(today_usage, goal)

    # Compute overall potential monthly savings (20% of top 2 categories)
    estimated_monthly_savings = round(
        sum(item["potential_save"] for item in high_consumption_categories[:2]), 1
    )

    # Order curated tips so user's highest-consuming categories appear first
    ordered_cat_names = [c["category"] for c in category_items]
    curated_tips = []
    for cat_name in ordered_cat_names:
        meta = CATEGORY_META[cat_name]
        cat_stats = next((c for c in category_items if c["category"] == cat_name), None)
        curated_tips.append(
            {
                "category": cat_name,
                "title": meta["tip_title"],
                "color": meta["color"],
                "bg": meta["bg"],
                "tips": meta["tips"],
                "total": cat_stats["total"] if cat_stats else 0.0,
                "share": cat_stats["share"] if cat_stats else 0.0,
                "is_priority": any(h["category"] == cat_name for h in high_consumption_categories),
            }
        )

    top_category = active_categories[0] if active_categories else None

    return {
        "analysis_scope": analysis_scope,
        "total_analysed": total_analysed,
        "has_data": total_analysed > 0,
        "top_category": top_category,
        "high_consumption_categories": high_consumption_categories,
        "personalized_suggestions": personalized_suggestions,
        "estimated_monthly_savings": estimated_monthly_savings,
        "goal_status": goal_status,
        "daily_limit": daily_limit,
        "curated_tips": curated_tips,
    }
