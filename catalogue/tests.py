import tempfile
from pathlib import Path
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Maker, Release, ReleaseImage, ReviewStatus

GIF = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00\x00\x00\x00\x00,"
       b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")


def make_release(status=ReviewStatus.APPROVED, alt="A blue square.", days=3, **kw):
    artist, _ = Maker.objects.get_or_create(
        slug="test-artist", defaults=dict(name="Test Artist", short_bio="Makes things.", review_status=ReviewStatus.APPROVED))
    r = Release.objects.create(
        title=kw.pop("title", "Blue"), slug=kw.pop("slug", "blue"), artist=artist, release_at=timezone.now() + timedelta(days=days),
        shop_url="https://seller.example/blue", price=100, edition_size=50, review_status=status, **kw)
    ReleaseImage.objects.create(release=r, image=SimpleUploadedFile("a.gif", GIF, "image/gif"), alt_text=alt)
    return r


@override_settings(MEDIA_ROOT=str(Path(tempfile.gettempdir()) / "drop-test-media"))
class PublicSiteTests(TestCase):
    def test_only_approved_releases_are_public(self):
        live = make_release()
        hidden = make_release(status=ReviewStatus.PENDING, slug="hidden", title="Hidden")
        home = self.client.get("/")
        self.assertContains(home, live.title)
        self.assertNotContains(home, "Hidden")
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(live.get_absolute_url()).status_code, 200)

    def test_pages_render(self):
        r = make_release(days=-5, sold_out=True)
        r.sold_out_at = r.release_at + timedelta(minutes=14)
        r.save()
        for url in ["/", "/past-drops/", "/past-drops/?q=blue", "/makers/", "/interviews/", "/about/",
                    r.get_absolute_url(), r.artist.get_absolute_url()]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get("/past-drops/"), "Sold out in 14 minutes")

    def test_times_are_marked_for_local_time_zone(self):
        r = make_release()
        self.assertContains(self.client.get(r.get_absolute_url()), 'data-local="full"')


@override_settings(MEDIA_ROOT=str(Path(tempfile.gettempdir()) / "drop-test-media"))
class CurationTests(TestCase):
    def setUp(self):
        self.curator = get_user_model().objects.create_superuser(email="curator@drop.test")
        self.client.force_login(self.curator)

    def test_cannot_approve_without_image_description(self):
        r = make_release(status=ReviewStatus.PENDING, alt="")
        self.assertIn("1 image(s) still need an image description.", r.publish_problems())
        self.client.post(reverse("admin:catalogue_release_changelist"),
                         {"action": "approve", "_selected_action": [r.pk]})
        r.refresh_from_db()
        self.assertEqual(r.review_status, ReviewStatus.PENDING)

    def test_approve_action_publishes_ready_item(self):
        r = make_release(status=ReviewStatus.PENDING)
        self.client.post(reverse("admin:catalogue_release_changelist"),
                         {"action": "approve", "_selected_action": [r.pk]})
        r.refresh_from_db()
        self.assertEqual(r.review_status, ReviewStatus.APPROVED)

    def test_queue_lists_waiting_items(self):
        make_release(status=ReviewStatus.PENDING, title="Waiting One", alt="")
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, "Waiting for review (1)")
        self.assertContains(page, "Waiting One")

    def test_admin_login_uses_email_link(self):
        self.client.logout()
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 302)
        follow = self.client.get(resp["Location"])
        self.assertRedirects(follow, reverse("accounts:sign_in") + "?next=%2Fcurate%2F", fetch_redirect_response=False)
