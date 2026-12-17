from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.analytics_overview, name="overview"),
    path("alert/<int:alert_id>/resolve/", views.resolve_alert, name="resolve_alert"),
]