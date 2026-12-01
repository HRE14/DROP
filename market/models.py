"""
The DROP market (designed now; checkout is built next with Stripe Connect).

Two kinds of listing:
- NEW: an artist, gallery or publisher sells a new release on DROP.
- RESALE: a collector sells a piece they own.

Listings are curated like everything else: they wait in the review queue and
only appear once approved.
"""
from django.conf import settings
from django.db import models
from django.urls import reverse

from catalogue.models import Curated, Release


class Listing(Curated):
    class Kind(models.TextChoices):
        NEW = "new", "New release"
        RESALE = "resale", "Collector resale"

    class SellerKind(models.TextChoices):
        ARTIST = "artist", "Artist"
        GALLERY = "gallery", "Gallery"
        PUBLISHER = "publisher", "Publisher"
        COLLECTOR = "collector", "Collector"

    class Condition(models.TextChoices):
        NEW = "new", "New, from the publisher"
        MINT = "mint", "Mint"
        EXCELLENT = "excellent", "Excellent"
        GOOD = "good", "Good, light wear"

    class State(models.TextChoices):
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        SOLD = "sold", "Sold"

    release = models.ForeignKey(Release, on_delete=models.PROTECT, related_name="listings")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.RESALE)
    seller_kind = models.CharField(max_length=10, choices=SellerKind.choices, default=SellerKind.COLLECTOR)
    seller_name = models.CharField(max_length=120, help_text="Shown publicly, e.g. 'Private collector, Leeds'.")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="listings")
    edition_number = models.CharField(max_length=20, blank=True, help_text="e.g. 12/50, or AP 2/5")
    condition = models.CharField(max_length=10, choices=Condition.choices, default=Condition.MINT)
    framed = models.BooleanField(default=False)
    asking_price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="GBP")
    accepts_offers = models.BooleanField(default=True)
    provenance = models.TextField(blank=True, help_text="Where and when the seller bought it; certificates, receipts.")
    state = models.CharField(max_length=10, choices=State.choices, default=State.AVAILABLE)
    listed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-listed_at", "-created_at"]

    def __str__(self):
        return f"{self.release.title} {self.edition_number} — {self.seller_name}"

    def get_absolute_url(self):
        return reverse("market:listing", kwargs={"pk": self.pk, "slug": self.release.slug})

    @property
    def currency_symbol(self):
        return {"GBP": "£", "EUR": "€", "USD": "$"}.get(self.currency, self.currency + " ")

    @property
    def price_text(self):
        a = self.asking_price
        return f"{self.currency_symbol}{a:,.0f}" if a == a.to_integral() else f"{self.currency_symbol}{a:,.2f}"

    @property
    def change_from_original(self):
        """Asking price vs the original release price, as a whole percentage."""
        original = self.release.price
        if not original or self.currency != self.release.currency:
            return None
        return round((self.asking_price - original) / original * 100)

    def publish_problems(self):
        problems = []
        if self.release_id and self.release.review_status != "approved":
            problems.append("The release itself must be approved first.")
        if self.kind == self.Kind.RESALE and not self.provenance.strip():
            problems.append("Add the provenance (where the seller bought it).")
        if not self.asking_price:
            problems.append("Add an asking price.")
        return problems
