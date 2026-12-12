"""Views and API endpoints for AquaTrack - Smart Water Usage Tracker."""

import json
from datetime import date, timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import WaterGoalForm, WaterUsageForm
from .models import WaterGoal, WaterUsage
from .services import (
    get_analytics_data,
    get_dashboard_context,
    get_goal_status,
    get_water_saving_insights,
)


def _parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def dashboard(request):
    """Render the main AquaTrack overview dashboard."""
    context = get_dashboard_context()
    context["active_nav"] = "dashboard"
    context["charts_json"] = json.dumps(context["dashboard_charts"])
    return render(request, "tracker/dashboard.html", context)


def add_usage(request):
    """Create a new water usage record stored in the database."""
    today = timezone.localdate()
    goal = WaterGoal.get_active_goal()
    today_agg = WaterUsage.objects.filter(date=today).aggregate(total=Sum("amount_litres"))
    today_litres = round(float(today_agg["total"] or 0), 2)
    goal_status = get_goal_status(today_litres, goal)

    if request.method == "POST":
        form = WaterUsageForm(request.POST)
        if form.is_valid():
            record = form.save()
            messages.success(
                request,
                f"Water usage logged: {record.amount_litres} L for {record.category} on {record.date}.",
            )
            if request.POST.get("action") == "save_dashboard":
                return redirect("tracker:dashboard")
            return redirect("tracker:add_usage")
        messages.error(request, "Please correct the highlighted errors before saving.")
    else:
        form = WaterUsageForm(initial={"date": today})

    return render(
        request,
        "tracker/add_usage.html",
        {
            "active_nav": "add_usage",
            "form": form,
            "goal": goal,
            "goal_status": goal_status,
            "categories": WaterUsage.CATEGORY_CHOICES,
        },
    )


def usage_history(request):
    """Display, search, filter, edit, and delete water usage records."""
    queryset = WaterUsage.objects.all()

    search_query = (request.GET.get("q") or "").strip()
    selected_category = (request.GET.get("category") or "").strip()
    quick_range = (request.GET.get("range") or "").strip()
    start_date_str = (request.GET.get("start_date") or "").strip()
    end_date_str = (request.GET.get("end_date") or "").strip()

    today = timezone.localdate()
    if quick_range == "today":
        start_date_str = today.isoformat()
        end_date_str = today.isoformat()
    elif quick_range == "week":
        start_date_str = (today - timedelta(days=6)).isoformat()
        end_date_str = today.isoformat()
    elif quick_range == "month":
        start_date_str = today.replace(day=1).isoformat()
        end_date_str = today.isoformat()

    start_date = _parse_iso_date(start_date_str)
    end_date = _parse_iso_date(end_date_str)

    if start_date_str and start_date is None:
        messages.warning(request, "Invalid 'From Date' filter ignored.")
    if end_date_str and end_date is None:
        messages.warning(request, "Invalid 'To Date' filter ignored.")

    if search_query:
        queryset = queryset.filter(
            Q(description__icontains=search_query) | Q(category__icontains=search_query)
        )
    valid_categories = {key for key, _ in WaterUsage.CATEGORY_CHOICES}
    if selected_category in valid_categories:
        queryset = queryset.filter(category=selected_category)

    if start_date:
        queryset = queryset.filter(date__gte=start_date)
    if end_date:
        queryset = queryset.filter(date__lte=end_date)

    filtered_count = queryset.count()
    filtered_total = round(float(queryset.aggregate(total=Sum("amount_litres"))["total"] or 0), 2)

    paginator = Paginator(queryset, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "tracker/usage_history.html",
        {
            "active_nav": "history",
            "page_obj": page_obj,
            "records": page_obj.object_list,
            "filtered_count": filtered_count,
            "filtered_total": filtered_total,
            "categories": WaterUsage.CATEGORY_CHOICES,
            "filters": {
                "q": search_query,
                "category": selected_category,
                "start_date": start_date.isoformat() if start_date else "",
                "end_date": end_date.isoformat() if end_date else "",
                "range": quick_range,
            },
            "today_iso": today.isoformat(),
        },
    )


def edit_usage(request, pk: int):
    """Edit an existing water usage record via modal POST or standalone form."""
    record = get_object_or_404(WaterUsage, pk=pk)
    next_url = request.POST.get("next") or request.GET.get("next") or reverse("tracker:usage_history")

    if request.method == "POST":
        form = WaterUsageForm(request.POST, instance=record)
        if form.is_valid():
            updated = form.save()
            messages.success(
                request,
                f"Updated record: {updated.amount_litres} L ({updated.category} on {updated.date}).",
            )
            return redirect(next_url)

        error_text = "; ".join(
            f"{field}: {', '.join(errs)}" for field, errs in form.errors.items()
        )
        messages.error(request, f"Could not update record — {error_text}")
        if request.POST.get("from_modal") == "1":
            return redirect(next_url)
    else:
        form = WaterUsageForm(instance=record)

    return render(
        request,
        "tracker/edit_usage.html",
        {
            "active_nav": "history",
            "form": form,
            "record": record,
            "next_url": next_url,
        },
    )


@require_POST
def delete_usage(request, pk: int):
    """Delete an existing water usage record from the database."""
    record = get_object_or_404(WaterUsage, pk=pk)
    summary = f"{record.amount_litres} L ({record.category} on {record.date})"
    record.delete()
    messages.success(request, f"Deleted water usage record: {summary}.")
    next_url = request.POST.get("next") or reverse("tracker:usage_history")
    return redirect(next_url)


def analytics(request):
    """Render interactive Chart.js analytics and monthly comparisons."""
    try:
        days_range = int(request.GET.get("days", 14))
    except ValueError:
        days_range = 14
    if days_range not in (7, 14, 30):
        days_range = 14

    data = get_analytics_data(days_range=days_range)
    return render(
        request,
        "tracker/analytics.html",
        {
            "active_nav": "analytics",
            "days_range": days_range,
            "analytics": data,
            "analytics_json": json.dumps(data),
        },
    )


@require_GET
def analytics_api(request):
    """JSON endpoint returning real-time analytics data for dynamic chart updates."""
    try:
        days_range = int(request.GET.get("days", 14))
    except ValueError:
        days_range = 14
    if days_range not in (7, 14, 30):
        days_range = 14

    return JsonResponse(get_analytics_data(days_range=days_range))


def tips(request):
    """Render data-driven water-saving insights and household conservation tips."""
    insights = get_water_saving_insights()
    return render(
        request,
        "tracker/tips.html",
        {
            "active_nav": "tips",
            "insights": insights,
        },
    )


def settings_view(request):
    """Manage daily water usage goals, alert thresholds, and household settings."""
    goal = WaterGoal.get_active_goal()

    if request.method == "POST":
        form = WaterGoalForm(request.POST, instance=goal)
        if form.is_valid():
            saved_goal = form.save()
            messages.success(
                request,
                f"Settings saved! Daily usage goal updated to {saved_goal.daily_limit_litres} L/day.",
            )
            return redirect("tracker:settings")
        messages.error(request, "Please fix the errors in your goal settings.")
    else:
        form = WaterGoalForm(instance=goal)

    today = timezone.localdate()
    today_total = round(
        float(WaterUsage.objects.filter(date=today).aggregate(total=Sum("amount_litres"))["total"] or 0),
        2,
    )
    goal_status = get_goal_status(today_total, goal)

    # Calculate 7-day goal adherence
    week_start = today - timedelta(days=6)
    daily_rows = (
        WaterUsage.objects.filter(date__gte=week_start, date__lte=today)
        .values("date")
        .annotate(total=Sum("amount_litres"))
    )
    daily_map = {r["date"]: float(r["total"] or 0) for r in daily_rows}
    limit_float = float(goal.daily_limit_litres)
    days_on_target = sum(
        1 for offset in range(7) if daily_map.get(week_start + timedelta(days=offset), 0.0) <= limit_float
    )
    per_person_goal = round(limit_float / goal.household_members, 1) if goal.household_members else limit_float

    return render(
        request,
        "tracker/settings.html",
        {
            "active_nav": "settings",
            "form": form,
            "goal": goal,
            "goal_status": goal_status,
            "days_on_target": days_on_target,
            "per_person_goal": per_person_goal,
        },
    )
