# Generated manually to add citizen notifications and tighten constraints
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("rescue", "0006_volunteernotification"),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name="volunteernotification",
            unique_together={('recipient', 'report')},
        ),
        migrations.CreateModel(
            name="CitizenNotification",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("message", models.CharField(max_length=255)),
                ("is_read", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "recipient",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="citizen_notifications",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "report",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="citizen_notifications",
                        to="rescue.rescuereport",
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "unique_together": {("recipient", "report" )},
            },
        ),
    ]
