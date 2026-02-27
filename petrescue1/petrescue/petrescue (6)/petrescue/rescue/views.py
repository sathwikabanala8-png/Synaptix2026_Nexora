from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from .forms import LoginForm, RescueReportForm, SignUpForm
from .models import RescueReport, UserProfile, VolunteerEmailVerification, VolunteerNotification


def home(request):
    user_role = None
    if request.user.is_authenticated and hasattr(request.user, "profile"):
        user_role = request.user.profile.role
    return render(request, "rescue/home.html", {"user_role": user_role})


def send_verification_email(request, user):
    verification = VolunteerEmailVerification.create_or_refresh_for_user(user)
    verify_url = request.build_absolute_uri(f"/verify-email/{verification.token}/")
    send_mail(
        "Verify your PetRescue email",
        f"Hi {user.first_name or user.email}, verify your account: {verify_url}",
        "noreply@petrescue.local",
        [user.email],
        fail_silently=False,
    )


def citizen_signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data["full_name"].strip()
            email = form.cleaned_data["email"].lower()
            password = form.cleaned_data["password"]
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=full_name,
            )
            UserProfile.objects.create(user=user, role="citizen", volunteer_email_verified=False)
            send_verification_email(request, user)
            messages.success(
                request,
                "Citizen account created. Verify your email (console link) before login.",
            )
            return redirect("citizen_login")
    else:
        form = SignUpForm()
    return render(request, "rescue/auth_form.html", {"form": form, "role_label": "Citizen", "mode": "signup"})


def volunteer_signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data["full_name"].strip()
            email = form.cleaned_data["email"].lower()
            password = form.cleaned_data["password"]
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=full_name,
            )
            UserProfile.objects.create(user=user, role="volunteer", volunteer_email_verified=False)
            send_verification_email(request, user)
            messages.success(
                request,
                "Volunteer account created. Check your email/console output and verify before login.",
            )
            return redirect("volunteer_login")
    else:
        form = SignUpForm()
    return render(request, "rescue/auth_form.html", {"form": form, "role_label": "Volunteer", "mode": "signup"})


def citizen_login(request):
    return _role_login(request, "citizen", "citizen_dashboard")


def volunteer_login(request):
    return _role_login(request, "volunteer", "volunteer_dashboard")


def _role_login(request, role, redirect_name):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower()
            password = form.cleaned_data["password"]
            user = authenticate(request, username=email, password=password)
            if not user:
                messages.error(request, "Invalid credentials.")
            else:
                profile = getattr(user, "profile", None)
                if not profile or profile.role != role:
                    if profile and profile.role in {"citizen", "volunteer"}:
                        target = "citizen_login" if profile.role == "citizen" else "volunteer_login"
                        messages.error(
                            request,
                            f"This email is registered as {profile.role}. Please use {profile.role} login.",
                        )
                        return redirect(f"{reverse(target)}?email={email}")
                    messages.error(request, f"This account is not registered as {role}.")
                elif not profile.volunteer_email_verified:
                    send_verification_email(request, user)
                    messages.error(request, "Verify your email before login. New verification link sent.")
                else:
                    login(request, user)
                    return redirect(redirect_name)
    else:
        initial_email = request.GET.get("email", "")
        form = LoginForm(initial={"email": initial_email})
    return render(request, "rescue/auth_form.html", {"form": form, "role_label": role.title(), "mode": "login"})


def verify_email(request, token):
    verification = get_object_or_404(VolunteerEmailVerification, token=token)
    if not verification.is_valid():
        messages.error(request, "Verification link expired or already used.")
        return redirect("home")

    verification.used = True
    verification.save(update_fields=["used"])
    profile = verification.user.profile
    profile.volunteer_email_verified = True
    profile.save(update_fields=["volunteer_email_verified"])
    if profile.role == "volunteer":
        messages.success(request, "Volunteer email verified. You can login now.")
        return redirect("volunteer_login")
    messages.success(request, "Citizen email verified. You can login now.")
    return redirect("citizen_login")


@login_required
def citizen_dashboard(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "citizen":
        messages.error(request, "Citizen access only.")
        return redirect("home")

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "delete_report":
            report_id = request.POST.get("report_id")
            if not report_id:
                messages.error(request, "Missing report id.")
                return redirect("citizen_dashboard")
            report = get_object_or_404(RescueReport, id=report_id, reported_by=request.user)
            report.delete()
            messages.success(request, f"Report #{report_id} deleted.")
            return redirect("citizen_dashboard")

        form = RescueReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.reported_by = request.user
            if not report.reporter_name:
                report.reporter_name = request.user.first_name or request.user.email
            report.save()
            notified_count = ensure_volunteer_notifications_for_report(report)
            messages.success(
                request,
                f"Emergency report submitted successfully. Notified {notified_count} volunteer(s).",
            )
            return redirect("citizen_dashboard")
    else:
        initial_name = request.user.first_name or request.user.email
        form = RescueReportForm(initial={"reporter_name": initial_name})

    user_reports_qs = RescueReport.objects.filter(reported_by=request.user)
    reports = user_reports_qs[:10]
    stats = get_stats_payload(user_reports_qs)
    context = {"form": form, "reports": reports, "stats": stats}
    return render(request, "rescue/citizen_dashboard.html", context)


@login_required
def volunteer_dashboard(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "volunteer":
        messages.error(request, "Volunteer access only.")
        return redirect("home")
    if not profile.volunteer_email_verified:
        messages.error(request, "Verify your email before accessing dashboard.")
        return redirect("volunteer_login")

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "mark_notifications_read":
            VolunteerNotification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
            messages.success(request, "Notifications marked as read.")
            return redirect("volunteer_dashboard")

        if action == "delete_notification":
            notification_id = request.POST.get("notification_id")
            if not notification_id:
                messages.error(request, "Missing notification id.")
                return redirect("volunteer_dashboard")
            notification = get_object_or_404(VolunteerNotification, id=notification_id, recipient=request.user)
            notification.delete()
            messages.success(request, "Notification deleted.")
            return redirect("volunteer_dashboard")

        report_id = request.POST.get("report_id")
        if not report_id:
            messages.error(request, "Missing case id.")
            return redirect("volunteer_dashboard")
        report = get_object_or_404(RescueReport, id=report_id)

        if action == "delete_case":
            report.delete()
            messages.success(request, f"Case #{report_id} deleted.")
            return redirect("volunteer_dashboard")

        if action == "accept":
            if report.status != "pending":
                messages.error(request, f"Case #{report.id} can only be accepted from Pending.")
            elif report.assigned_volunteer and report.assigned_volunteer != request.user:
                messages.error(request, f"Case #{report.id} is already assigned to another volunteer.")
            else:
                report.assigned_volunteer = request.user
                report.status = "accepted"
                report.save(update_fields=["assigned_volunteer", "status", "updated_at"])
                messages.success(request, f"Case #{report.id} accepted. Head to the reported location.")
            return redirect("volunteer_dashboard")

        if action in {"start", "inprogress", "in_progress"}:
            if report.assigned_volunteer != request.user:
                messages.error(request, f"You are not assigned to case #{report.id}.")
            elif report.status not in {"accepted", "delayed"}:
                messages.error(request, f"Case #{report.id} must be Accepted or Delayed before starting.")
            else:
                report.status = "in_progress"
                report.save(update_fields=["status", "updated_at"])
                messages.success(request, f"Case #{report.id} marked In Progress.")
            return redirect("volunteer_dashboard")

        if action == "delay":
            if report.assigned_volunteer != request.user:
                messages.error(request, f"You are not assigned to case #{report.id}.")
            elif report.status not in {"accepted", "in_progress"}:
                messages.error(request, f"Case #{report.id} can only be delayed from Accepted or In Progress.")
            else:
                report.status = "delayed"
                report.save(update_fields=["status", "updated_at"])
                messages.success(request, f"Case #{report.id} marked Delayed.")
            return redirect("volunteer_dashboard")

        if action in {"resolve", "resolved"}:
            if report.assigned_volunteer != request.user:
                messages.error(request, f"You are not assigned to case #{report.id}.")
            elif report.status != "in_progress":
                messages.error(request, f"Case #{report.id} must be In Progress before resolving.")
            else:
                cured_image = request.FILES.get("cured_image")
                if not cured_image:
                    messages.error(request, f"Upload cured animal image before resolving case #{report.id}.")
                else:
                    report.cured_image = cured_image
                    report.status = "resolved"
                    report.save()
                    messages.success(request, f"Case #{report.id} marked Resolved with treatment proof.")
            return redirect("volunteer_dashboard")

        messages.error(request, "Invalid action.")
        return redirect("volunteer_dashboard")

    reports = RescueReport.objects.all()[:30]
    notifications_qs = VolunteerNotification.objects.filter(
        recipient=request.user, report__reported_by__isnull=False
    ).select_related("report")
    unread_notifications = notifications_qs.filter(is_read=False).count()
    notifications = notifications_qs[:10]
    stats = get_stats_payload()
    context = {
        "reports": reports,
        "stats": stats,
        "notifications": notifications,
        "unread_notifications": unread_notifications,
    }
    return render(request, "rescue/volunteer_dashboard.html", context)


def logout_view(request):
    logout(request)
    return redirect("home")


def stats_api(request):
    return JsonResponse(get_stats_payload())


def get_stats_payload(base_qs=None):
    if base_qs is None:
        base_qs = RescueReport.objects.all()

    status_counts = {
        item["status"]: item["count"]
        for item in base_qs.order_by().values("status").annotate(count=Count("id"))
    }
    unresolved = base_qs.filter(status__in=["pending", "accepted", "in_progress", "delayed"]).count()
    quick_cases = base_qs.filter(
        status="resolved", updated_at__lte=timezone.now(), created_at__gte=timezone.now() - timedelta(days=7)
    ).count()
    return {
        "total": base_qs.count(),
        "pending": status_counts.get("pending", 0),
        "in_progress": status_counts.get("accepted", 0) + status_counts.get("in_progress", 0),
        "resolved": status_counts.get("resolved", 0),
        "open_cases": unresolved,
        "weekly_resolved": quick_cases,
    }


def ensure_volunteer_notifications_for_report(report):
    if not report.reported_by_id:
        return 0

    volunteer_ids = list(
        UserProfile.objects.filter(role="volunteer").values_list("user_id", flat=True)
    )
    if not volunteer_ids:
        return 0

    message = f"New case #{report.id}: {report.get_incident_type_display()} at {report.location}"
    for volunteer_id in volunteer_ids:
        notification, created = VolunteerNotification.objects.get_or_create(
            recipient_id=volunteer_id,
            report=report,
            defaults={"message": message},
        )
        if not created:
            notification.message = message
            notification.is_read = False
            notification.save(update_fields=["message", "is_read"])
    return len(volunteer_ids)
