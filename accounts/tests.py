import tempfile
from pathlib import Path
import re
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from catalogue.tests import make_release

from .models import Follow, ReminderSent, User
from .reminders import send_due


@override_settings(MEDIA_ROOT=str(Path(tempfile.gettempdir()) / "drop-test-media"))
class SignInTests(TestCase):
    def test_email_link_signs_in_once(self):
        self.client.post("/account/sign-in/", {"email": "Collector@Example.com", "tz": "Europe/London"})
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"http://\S+/account/sign-in/\S+/", mail.outbox[0].body).group(0)
        path = link.split("8000", 1)[1]
        self.assertContains(self.client.get(path), "Sign in as collector@example.com")
        self.client.post(path)
        self.assertEqual(self.client.get("/account/").status_code, 200)
        user = User.objects.get(email="collector@example.com")
        self.assertEqual(user.timezone, "Europe/London")
        self.client.logout()
        self.assertEqual(self.client.get(path).status_code, 400)  # used up

    def test_follow_requires_sign_in_then_works(self):
        r = make_release()
        resp = self.client.post(f"/account/follow/{r.artist.pk}/", {"next": "/"})
        self.assertIn("/account/sign-in/", resp["Location"])
        user = User.objects.create_user(email="a@example.com")
        self.client.force_login(user)
        self.client.post(f"/account/follow/{r.artist.pk}/", {"next": "/"})
        self.assertTrue(user.follows(r.artist))
        self.client.post(f"/account/follow/{r.artist.pk}/", {"next": "/"})
        self.assertFalse(user.follows(r.artist))


@override_settings(MEDIA_ROOT=str(Path(tempfile.gettempdir()) / "drop-test-media"))
class ReminderTests(TestCase):
    def test_day_and_hour_reminders_send_once(self):
        r = make_release(days=0)
        r.release_at = timezone.now() + timedelta(hours=20)
        r.save()
        user = User.objects.create_user(email="fan@example.com", timezone="Asia/Tokyo")
        Follow.objects.create(user=user, maker=r.artist)
        self.assertEqual(send_due(), 1)
        self.assertEqual(send_due(), 0)
        self.assertIn("Tomorrow: Blue", mail.outbox[0].subject)
        self.assertIn("JST", mail.outbox[0].body)
        self.assertIn("Pause reminder emails", mail.outbox[0].body)
        later = timezone.now() + timedelta(hours=19, minutes=30)
        self.assertEqual(send_due(now=later), 1)
        self.assertEqual(ReminderSent.objects.count(), 2)

    def test_paused_users_get_nothing(self):
        r = make_release(days=0)
        r.release_at = timezone.now() + timedelta(minutes=30)
        r.save()
        user = User.objects.create_user(email="quiet@example.com", reminders_paused=True)
        Follow.objects.create(user=user, maker=r.artist)
        self.assertEqual(send_due(), 0)
