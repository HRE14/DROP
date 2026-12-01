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
    hours = max(0.0, (release_at - now).total_seconds() / 3600)
    t = min(1.0, math.log1p(hours) / math.log1p(HORIZON_HOURS))
    drop = 1 - t ** 1.8  # spreads the days out down the wall
    return drop, 0.55 + drop * 0.6


def sky(releases, now=None):
    """Lay out upcoming releases. Horizontal slots are shuffled so the hang isn't a staircase."""
    releases = list(releases)
    n = len(releases)
    slots = list(range(n))
    random.Random(7).shuffle(slots)
    mobile_n = min(n, 6)
    out = []
    for i, r in enumerate(releases):
        drop, scale = hang(r.release_at, now)
        jitter = random.Random(r.pk).uniform(-1.5, 1.5)
        out.append({
            "release": r,
            "image": r.lead_image,
            "drop": round(drop, 4),
            "scale": round(scale, 3),
            "x": round(6 + (slots[i] + 0.5) / max(n, 1) * 84 + jitter, 2),
            # Phones: two alternating lanes, so neighbours in time never collide.
            "xm": round((29 if i % 2 == 0 else 71) + jitter, 2) if i < mobile_n else None,
            "sway": round(random.Random(r.pk * 3).uniform(5.5, 8.5), 2),
        })
    return out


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
    phase, amp, freq = rng.uniform(0, math.tau), rng.uniform(10, 26), rng.uniform(1.2, 2.6)
    points = []
    for i in range(0, 41):
        x = i * 2.5
        y = amp + amp * math.sin(x / 100 * freq * math.tau + phase) + rng.uniform(-2, 2)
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
