from django.contrib import admin

from .models import RescueReport, UserProfile, VolunteerEmailVerification


@admin.register(RescueReport)
class RescueReportAdmin(admin.ModelAdmin):
    list_display = ("id", "incident_type", "urgency", "status", "location", "assigned_volunteer", "created_at")
    list_filter = ("incident_type", "urgency", "status")
    search_fields = ("location", "description", "reporter_name", "phone_number")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "volunteer_email_verified")
    list_filter = ("role", "volunteer_email_verified")


@admin.register(VolunteerEmailVerification)
class VolunteerEmailVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "token", "expires_at", "used")
    list_filter = ("used",)
