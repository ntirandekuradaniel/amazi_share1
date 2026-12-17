from django.urls import path
from . import views

app_name = "compounds"

urlpatterns = [
    path("", views.compound_list, name="list"),
    path("<int:compound_id>/", views.compound_detail, name="detail"),
    path("simulate/", views.simulate_session, name="simulate_session"),
    path("api/esp32/session/", views.esp32_ingest_session, name="esp32_ingest_session"),
]