"""Small helpers for showing DROP's data editorially."""
from decimal import Decimal

from django import template
from django.utils import timezone
from django.utils.html import format_html

register = template.Library()


@register.filter
def pad2(value):
    """1 -> '01'."""
    try:
        return f"{int(value):02d}"
    except (TypeError, ValueError):
        return value


@register.filter
def money(release):
    """Quiet price, e.g. '£240' or '£1,250.50'."""
    if release.price is None:
        return release.price_note or "Price to be announced"
    amount = release.price
    text = f"{amount:,.0f}" if amount == amount.to_integral() else f"{amount:,.2f}"
    return f"{release.currency_symbol}{text}"


@register.filter
def duration_words(delta):
    """timedelta -> '14 minutes', '2 hours', '3 days'."""
    if delta is None:
        return ""
    minutes = int(delta.total_seconds() // 60)
    if minutes < 1:
        return "under a minute"
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    hours = minutes // 60
    if hours < 48:
        rest = minutes % 60
        base = f"{hours} hour{'s' if hours != 1 else ''}"
        return f"{base} {rest} min" if rest and hours < 3 else base
    days = hours // 24
    return f"{days} days"


@register.simple_tag
def when(dt, style="full"):
    """
    A <time> element. The server writes the time in UTC; a tiny script then
    rewrites it in the visitor's own time zone (PRD §8).
    """
    if dt is None:
        return ""
    from datetime import timezone as dt_tz

    utc = dt.astimezone(dt_tz.utc)
    formats = {
        "full": "%a %-d %b %Y, %H:%M UTC",
        "date": "%-d %b %Y",
        "day": "%-d %b",
        "time": "%H:%M UTC",
        "month": "%b %Y",
    }
    return format_html(
        '<time datetime="{}" data-local="{}">{}</time>',
        utc.isoformat().replace("+00:00", "Z"),
        style,
        utc.strftime(formats.get(style, formats["full"])),
    )


@register.filter
def split_name(name):
    """'Ilse Marrow' -> ('Ilse', 'Marrow') for solid + outlined type."""
    parts = name.split(" ", 1)
    return (parts[0], parts[1] if len(parts) > 1 else "")


@register.filter
def first_item(value):
    return value[0] if value else ""


@register.filter
def second_item(value):
    return value[1] if value and len(value) > 1 else ""


@register.filter
def until(dt):
    """'in 40 minutes', 'in 5 hours', 'in 3 days' — calm, no ticking seconds."""
    if dt is None:
        return ""
    minutes = int((dt - timezone.now()).total_seconds() // 60)
    if minutes <= 0:
        return "now"
    if minutes < 60:
        return f"in {minutes} minute{'s' if minutes != 1 else ''}"
    hours = minutes // 60
    if hours < 48:
        return f"in {hours} hour{'s' if hours != 1 else ''}"
    return f"in {hours // 24} days"


@register.filter
def pct(value):
    """0.734 -> '73.4' for use in CSS custom properties."""
    try:
        return f"{float(value) * 100:.2f}"
    except (TypeError, ValueError):
        return "0"
