"""URL routing for the AquaTrack tracker application."""

from django.urls import path
from . import views

app_name = "tracker"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("add/", views.add_usage, name="add_usage"),
    path("history/", views.usage_history, name="usage_history"),
    path("history/<int:pk>/edit/", views.edit_usage, name="edit_usage"),
    path("history/<int:pk>/delete/", views.delete_usage, name="delete_usage"),
    path("analytics/", views.analytics, name="analytics"),
    path("api/analytics/", views.analytics_api, name="analytics_api"),
    path("tips/", views.tips, name="tips"),
    path("settings/", views.settings_view, name="settings"),
]
