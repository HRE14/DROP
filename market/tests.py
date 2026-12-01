import tempfile
from decimal import Decimal
from pathlib import Path

from django.test import TestCase, override_settings

from catalogue.models import ReviewStatus
from catalogue.tests import make_release

from .models import Listing


@override_settings(MEDIA_ROOT=str(Path(tempfile.gettempdir()) / "drop-test-media"))
class MarketTests(TestCase):
    def listing(self, **kw):
        release = make_release(days=-30, sold_out=True)
        defaults = dict(release=release, kind=Listing.Kind.RESALE, seller_name="Private collector, Leeds",
                        edition_number="3/50", asking_price=Decimal("250"), provenance="Bought on release day.",
                        review_status=ReviewStatus.APPROVED)
        defaults.update(kw)
        return Listing.objects.create(**defaults)

    def test_market_pages_render_and_hide_unapproved(self):
        live = self.listing()
        Listing.objects.create(release=live.release, seller_name="Hidden seller", asking_price=Decimal("999"),
                               review_status=ReviewStatus.PENDING)
        page = self.client.get("/market/")
        self.assertContains(page, "Private collector, Leeds")
        self.assertNotContains(page, "Hidden seller")
        self.assertContains(page, "data-scribe")  # the write-your-own headline
        self.assertContains(page, '<h1 class="scribe__title" id="market-title">The market</h1>', html=False)
        detail = self.client.get(live.get_absolute_url())
        self.assertContains(detail, "+150% on the original")
        self.assertContains(detail, "Checkout opens soon")
        self.assertEqual(self.client.get("/market/sell/").status_code, 200)

    def test_resale_needs_provenance_before_approval(self):
        listing = self.listing(provenance="", review_status=ReviewStatus.PENDING)
        self.assertIn("Add the provenance (where the seller bought it).", listing.publish_problems())
