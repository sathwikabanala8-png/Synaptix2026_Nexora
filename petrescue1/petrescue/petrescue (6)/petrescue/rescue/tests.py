from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import RescueReport, UserProfile, VolunteerNotification, CitizenNotification


class NotificationTests(TestCase):
    def setUp(self):
        # create one citizen and two volunteers
        self.citizen = User.objects.create_user(username="c@test.com", email="c@test.com", password="pass")
        UserProfile.objects.create(user=self.citizen, role="citizen", volunteer_email_verified=True)

        self.vol1 = User.objects.create_user(username="v1@test.com", email="v1@test.com", password="pass")
        UserProfile.objects.create(user=self.vol1, role="volunteer", volunteer_email_verified=True)
        self.vol2 = User.objects.create_user(username="v2@test.com", email="v2@test.com", password="pass")
        UserProfile.objects.create(user=self.vol2, role="volunteer", volunteer_email_verified=True)

    def test_volunteers_get_notify_on_new_report(self):
        self.client.login(username="c@test.com", password="pass")
        resp = self.client.post(reverse("citizen_dashboard"), data={
            "action": "",
            "reporter_name": "Reporter",
            "phone_number": "123",
            "incident_type": "injury",
            "description": "desc",
            "location": "here",
        })
        self.assertEqual(resp.status_code, 302)

        # each volunteer should have a notification
        self.assertEqual(VolunteerNotification.objects.filter(recipient=self.vol1).count(), 1)
        self.assertEqual(VolunteerNotification.objects.filter(recipient=self.vol2).count(), 1)

    def test_citizen_receives_updates_from_volunteer(self):
        report = RescueReport.objects.create(
            reported_by=self.citizen,
            reporter_name="Reporter",
            phone_number="123",
            incident_type="injury",
            description="desc",
            location="here",
        )

        # volunteer accepts
        self.client.login(username="v1@test.com", password="pass")
        resp = self.client.post(reverse("volunteer_dashboard"), data={
            "action": "accept",
            "report_id": report.id,
        })
        self.assertEqual(resp.status_code, 302)
        # a citizen notification should be created
        notif = CitizenNotification.objects.filter(recipient=self.citizen, report=report).first()
        self.assertIsNotNone(notif)
        self.assertIn("accepted", notif.message)

        # mark read
        self.client.login(username="c@test.com", password="pass")
        resp = self.client.post(reverse("citizen_dashboard"), data={
            "action": "mark_notifications_read",
        })
        self.assertEqual(resp.status_code, 302)
        notif.refresh_from_db()
        self.assertTrue(notif.is_read)

        # delete notification
        resp = self.client.post(reverse("citizen_dashboard"), data={
            "action": "delete_notification",
            "notification_id": notif.id,
        })
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(CitizenNotification.objects.filter(id=notif.id).exists())
