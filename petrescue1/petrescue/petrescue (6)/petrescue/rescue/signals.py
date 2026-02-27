from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import RescueReport, UserProfile, VolunteerNotification


@receiver(post_save, sender=RescueReport)
def create_volunteer_notifications(sender, instance, created, **kwargs):
    if not created:
        return
    if not instance.reported_by_id:
        return

    volunteer_ids = list(
        UserProfile.objects.filter(role="volunteer").values_list("user_id", flat=True)
    )
    if not volunteer_ids:
        return

    message = f"New case #{instance.id}: {instance.get_incident_type_display()} at {instance.location}"
    for volunteer_id in volunteer_ids:
        notification, created_row = VolunteerNotification.objects.get_or_create(
            recipient_id=volunteer_id,
            report=instance,
            defaults={"message": message},
        )
        if not created_row:
            notification.message = message
            notification.is_read = False
            notification.save(update_fields=["message", "is_read"])
