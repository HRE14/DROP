from django.contrib import admin

from catalogue.admin import CuratedAdmin

from .models import Listing


@admin.register(Listing)
class ListingAdmin(CuratedAdmin):
    list_display = ["release", "edition_number", "kind", "seller_name", "asking_price", "state", "status_badge", "readiness"]
    list_filter = ["review_status", "kind", "seller_kind", "state"]
    search_fields = ["release__title", "release__artist__name", "seller_name"]
    autocomplete_fields = ["release"]
    raw_id_fields = ["seller"]
    fieldsets = [
        CuratedAdmin.REVIEW_FIELDSET,
        (None, {"fields": ["release", "kind", "seller_kind", "seller_name", "seller", "listed_at"]}),
        ("The piece", {"fields": ["edition_number", "condition", "framed", "provenance"]}),
        ("Price", {"fields": ["asking_price", "currency", "accepts_offers", "state"]}),
    ]
