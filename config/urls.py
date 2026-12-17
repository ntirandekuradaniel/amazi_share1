from django.contrib import admin
from django.urls import include, path
from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard_home, name="dashboard_home"),
    path("accounts/", include("accounts.urls")),
    path("compounds/", include("compounds.urls")),
    path("billing/", include("billing.urls")),
    path("analytics/", include("analytics.urls")),
]