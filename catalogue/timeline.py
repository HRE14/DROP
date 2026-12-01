"""
"Time is the page": where things sit on the home page.

The sky (above NOW): upcoming releases hang on wires. The sooner a release
goes live, the lower and larger it hangs. The browser recalculates this every
minute (static/js/drop.js), so the page slowly changes through the day.

The ground (below NOW): past drops settle into one layer of sediment per month,
coloured by the artworks inside it.
"""
import math
import random
from collections import OrderedDict

from django.utils import timezone

HORIZON_HOURS = 24 * 28  # anything further out hangs at the top
CHARCOAL = (31, 29, 26)


def hang(release_at, now=None):
    """Return (drop, scale): drop 0–1 is how far down the wire it hangs (1 = touching NOW)."""
    now = now or timezone.now()
    hours = (release_at - now).total_seconds() / 3600
    drop = drop_for_hours(hours)  # the power spreads the days out down the wall
    return drop, 1.0


TICKS = [(24, "1 day"), (72, "3 days"), (168, "1 week"), (336, "2 weeks"), (672, "4 weeks")]


def drop_for_hours(hours):
    t = min(1.0, math.log1p(max(0.0, hours)) / math.log1p(HORIZON_HOURS))
    return 1 - t ** 1.8


def sky(releases, now=None):
    """
    Lay out upcoming releases as one ordered hang: soonest on the left, hanging
    lowest; each later release a step to the right and a little higher.
    """
    releases = list(releases)
    n = len(releases)
    mobile_n = min(n, 6)
    out = []
    for i, r in enumerate(releases):
        drop, _ = hang(r.release_at, now)
        out.append({
            "release": r,
            "image": r.lead_image,
            "number": i + 1,
            "drop": round(drop, 4),
            "x": round(8 + (i / max(n - 1, 1)) * 73, 2),
            # Phones: two lanes, alternating, so neighbours in time never collide.
            "xm": (27 if i % 2 == 0 else 73) if i < mobile_n else None,
        })
    return out


def scale():
    """Guide lines for the time scale at the edge of the wall."""
    return [{"label": label, "drop": round(drop_for_hours(h), 4)} for h, label in TICKS]


def _mix(hex_colour, amount=0.32):
    """Blend an artwork colour into charcoal so light text stays readable (>= 4.5:1)."""
    if not hex_colour or len(hex_colour) != 7:
        return "#2a2622"
    rgb = tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    mixed = tuple(int(c * amount + k * (1 - amount)) for c, k in zip(rgb, CHARCOAL))
    return "#%02x%02x%02x" % mixed


def _wave(seed):
    """A wavy top edge for a layer, as a CSS clip-path polygon."""
    rng = random.Random(seed)
    phase, amp, freq = rng.uniform(0, math.tau), rng.uniform(5, 11), rng.uniform(0.8, 1.6)
    points = []
    for i in range(0, 41):
        x = i * 2.5
        y = amp + amp * math.sin(x / 100 * freq * math.tau + phase)
        points.append(f"{x:.1f}% {y:.0f}px")
    return "polygon(" + ", ".join(points) + ", 100% 100%, 0% 100%)"


def strata(past_releases, listings_by_release=None):
    """Group past drops by month into coloured layers, newest at the top."""
    listings_by_release = listings_by_release or {}
    months = OrderedDict()
    for r in past_releases:
        key = r.release_at.strftime("%Y-%m")
        months.setdefault(key, []).append(r)
    layers = []
    for n, (key, items) in enumerate(months.items()):
        colours = [i.lead_image.colour for i in items if i.lead_image and i.lead_image.colour]
        stops = [_mix(c) for c in colours] or ["#2a2622"]
        if len(stops) == 1:
            stops = stops * 2
        rng = random.Random(key)
        layers.append({
            "key": key,
            "month": items[0].release_at,
            "items": [{
                "release": r,
                "image": r.lead_image,
                "listing": listings_by_release.get(r.pk),
                "lift": round(rng.uniform(-14, 14), 1),
                "tilt": round(rng.uniform(-2.5, 2.5), 2),
            } for r in items],
            "count": len(items),
            "sold": sum(1 for r in items if r.sold_out),
            "gradient": f"linear-gradient(100deg, {', '.join(stops)})",
            "wave": _wave(key),
            "depth": n,
        })
    return layers
