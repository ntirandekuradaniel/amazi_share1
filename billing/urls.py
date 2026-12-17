from django.urls import path
from . import views

app_name = "billing"

urlpatterns = [
    path("", views.bill_list, name="list"),
    path("<int:bill_id>/receipt/", views.bill_receipt, name="receipt"),
    path("share/<int:share_id>/toggle-paid/", views.toggle_share_paid, name="toggle_share_paid"),
]