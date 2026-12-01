"""
Reminder emails: a day and an hour before a followed release goes live.

Run `python manage.py send_reminders` every 10–15 minutes (the host's
scheduler does this once DROP is online). It never sends the same
reminder twice.
"""
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db import IntegrityError
from django.utils import timezone

from catalogue.models import Release
from catalogue.templatetags.drop import money

from . import emails
from .models import Follow, ReminderSent

WINDOWS = {
    ReminderSent.Kind.DAY: (timedelta(hours=24), "remind_day_before"),
    ReminderSent.Kind.HOUR: (timedelta(hours=1), "remind_hour_before"),
}


def _when_text(release, user):
    try:
        tz = ZoneInfo(user.timezone)
    except Exception:  # noqa: BLE001
        tz = ZoneInfo("UTC")
    local = release.release_at.astimezone(tz)
    return local.strftime("%A %-d %B at %H:%M ") + (local.tzname() or user.timezone)


def due(now=None):
    """Yield (user, release, kind, followed_makers) for reminders that should go out now."""
    now = now or timezone.now()
    for kind, (ahead, pref) in WINDOWS.items():
        releases = (
            Release.objects.public()
            .filter(release_at__gt=now, release_at__lte=now + ahead)
            .select_related("artist", "presented_by")
            .prefetch_related("images")
        )
        for release in releases:
            makers = [m for m in (release.artist_id, release.presented_by_id) if m]
            # Skip the day-before email if the hour-before one is about to go anyway.
            if kind == ReminderSent.Kind.DAY and release.release_at <= now + timedelta(hours=1):
                continue
            already = set(ReminderSent.objects.filter(release=release, kind=kind).values_list("user_id", flat=True))
            follows = Follow.objects.filter(
                maker_id__in=makers, user__is_active=True, user__reminders_paused=False, **{f"user__{pref}": True}
            ).select_related("user", "maker")
            by_user = {}
            for f in follows:
                if f.user_id not in already:
                    by_user.setdefault(f.user, []).append(f.maker)
            for user, followed in by_user.items():
                yield user, release, kind, followed


def send_due(now=None, dry_run=False):
    sent = 0
    for user, release, kind, followed in due(now):
        if dry_run:
            sent += 1
            continue
        try:
            ReminderSent.objects.create(user=user, release=release, kind=kind)
        except IntegrityError:
            continue  # someone else already sent it
        image = release.lead_image
        emails.send(
            user.email,
            f"{'Tomorrow' if kind == ReminderSent.Kind.DAY else 'In an hour'}: {release.title} by {release.artist.name}",
            "reminder",
            {
                "release": release,
                "when_text": _when_text(release, user),
                "price": money(release),
                "release_link": emails.absolute(release.get_absolute_url()),
                "image_url": emails.absolute(image.image.url) if image else "",
                "image_alt": image.alt_text if image else "",
                "followed_names": " and ".join(m.name for m in followed),
                "pause_link": emails.pause_link(user),
            },
            headers={"List-Unsubscribe": f"<{emails.pause_link(user)}>"},
        )
        sent += 1
    return sent
