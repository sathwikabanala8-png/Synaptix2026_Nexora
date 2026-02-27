from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator
from datetime import timedelta
import uuid


class RescueReport(models.Model):
    INCIDENT_CHOICES = [
        ("accident", "Road Accident"),
        ("injury", "Injury"),
        ("disease", "Disease"),
        ("abuse", "Abuse"),
        ("other", "Other"),
    ]

    URGENCY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("in_progress", "In Progress"),
        ("delayed", "Delayed"),
        ("resolved", "Resolved"),
    ]

    reported_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="citizen_reports"
    )
    assigned_volunteer = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_reports"
    )
    reporter_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    incident_type = models.CharField(max_length=20, choices=INCIDENT_CHOICES)
    description = models.TextField()
    location = models.CharField(max_length=255)
    landmark = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    gps_accuracy_m = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    injury_image = models.FileField(
        upload_to="report_images/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )
    cured_image = models.FileField(
        upload_to="resolved_images/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_incident_type_display()} - {self.location}"


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("citizen", "Citizen"),
        ("volunteer", "Volunteer"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    volunteer_email_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.email} ({self.role})"


class VolunteerEmailVerification(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="volunteer_verification")
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    @classmethod
    def create_for_user(cls, user, hours=24):
        return cls.objects.create(user=user, expires_at=timezone.now() + timedelta(hours=hours))

    @classmethod
    def create_or_refresh_for_user(cls, user, hours=24):
        token_obj, _ = cls.objects.update_or_create(
            user=user,
            defaults={
                "token": uuid.uuid4(),
                "expires_at": timezone.now() + timedelta(hours=hours),
                "used": False,
            },
        )
        return token_obj

    def is_valid(self):
        return (not self.used) and timezone.now() <= self.expires_at


class VolunteerNotification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="volunteer_notifications")
    report = models.ForeignKey(RescueReport, on_delete=models.CASCADE, related_name="volunteer_notifications")
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient.email}: {self.message}"

# Create your models here.
