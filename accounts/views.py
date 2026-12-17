from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.shortcuts import redirect, render
from .models import UserProfile


def get_or_create_profile(user):
    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={"role": "LANDLORD" if user.is_staff else "TENANT"},
    )
    return profile


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            get_or_create_profile(user)
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get("next") or "dashboard_home"
            return redirect(next_url)
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()

    return render(request, "accounts/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        role = request.POST.get("role", "TENANT")
        phone_number = request.POST.get("phone_number", "").strip()
        if role not in ("LANDLORD", "TENANT"):
            role = "TENANT"

        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(
                user=user,
                role=role,
                phone_number=phone_number,
            )
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("dashboard_home")
        messages.error(request, "Please fix the errors below.")
    else:
        form = UserCreationForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("accounts:login")