"""
Bring releases from a source feed into the REVIEW QUEUE. Nothing imported is
published: every item waits for the curator to approve, edit or reject it.

    uv run python manage.py import_feed curation/sample_feeds/salt-room.json

Only use feeds DROP is allowed to use (official feeds, partner agreements, or
public pages whose terms allow collecting). FairArt's terms forbid it.

Feed format: see curation/sample_feeds/salt-room.json. `release_at` is an ISO
date-time, or "+10d 18:00" (10 days from now at 18:00 UTC) for samples.
Images are NOT downloaded: the image link is saved in the curator note so the
curator can check rights and upload an image with a description.
"""
import json
import re
from datetime import timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.text import slugify

from catalogue.models import Maker, Origin, Release, ReviewStatus

BLOCKED_DOMAINS = ("fairart.com",)


def parse_when(value):
    m = re.fullmatch(r"\+(\d+)d (\d{1,2}):(\d{2})", value or "")
    if m:
        day = timezone.now() + timedelta(days=int(m.group(1)))
        return day.replace(hour=int(m.group(2)), minute=int(m.group(3)), second=0, microsecond=0)
    dt = parse_datetime(value or "")
    if dt is None:
        raise ValueError(f"Can't read release time {value!r}")
    return dt if timezone.is_aware(dt) else dt.replace(tzinfo=dt_timezone.utc)


def unique_slug(model, base):
    slug, n = base, 2
    while model.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class Command(BaseCommand):
    help = "Import releases from a JSON feed into the review queue (nothing is published)."

    def add_arguments(self, parser):
        parser.add_argument("feed", help="Path to a JSON feed file.")

    @transaction.atomic
    def handle(self, feed, **opts):
        path = Path(feed)
        if not path.exists():
            raise CommandError(f"No such file: {feed}")
        data = json.loads(path.read_text())
        source = data.get("source", {})
        if any(d in (source.get("url") or "") for d in BLOCKED_DOMAINS):
            raise CommandError("This source's terms don't allow collecting its data. Not imported.")
        now = timezone.now()
        common = dict(origin=Origin.IMPORTED, source_name=source.get("name", path.name), collected_at=now,
                      review_status=ReviewStatus.PENDING)
        added = skipped = 0
        for item in data.get("releases", []):
            source_url = item.get("source_url", "")
            if source_url and Release.objects.filter(source_url=source_url).exists():
                skipped += 1
                continue
            artist = Maker.objects.filter(kind=Maker.Kind.ARTIST, name__iexact=item["artist"]).first()
            if artist is None:
                artist = Maker.objects.create(
                    kind=Maker.Kind.ARTIST, name=item["artist"], slug=unique_slug(Maker, slugify(item["artist"])),
                    location=item.get("artist_location", ""), source_url=source_url,
                    curator_note="Created by import. Add a short bio before approving.", **common)
            presenter = None
            if item.get("presented_by"):
                presenter = Maker.objects.filter(name__iexact=item["presented_by"]).exclude(kind=Maker.Kind.ARTIST).first()
            notes = []
            if item.get("image_url"):
                notes.append(f"Image offered by the source: {item['image_url']} — check you have permission, then upload it with a description.")
            Release.objects.create(
                title=item["title"], slug=unique_slug(Release, slugify(f"{item['title']}-{item['artist']}")),
                artist=artist, presented_by=presenter, format=item.get("format", "print"),
                summary=item.get("summary", ""), medium=item.get("medium", ""), dimensions=item.get("dimensions", ""),
                edition_size=item.get("edition_size"),
                price=Decimal(str(item["price"])) if item.get("price") is not None else None,
                currency=item.get("currency", "GBP"), release_at=parse_when(item["release_at"]),
                shop_name=item.get("shop_name", ""), shop_url=item.get("shop_url", ""),
                source_url=source_url, curator_note="\n".join(notes), **common)
            added += 1
        self.stdout.write(self.style.SUCCESS(
            f"Added {added} release(s) to the review queue; skipped {skipped} already imported. Nothing has been published."))
