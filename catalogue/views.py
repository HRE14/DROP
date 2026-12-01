from datetime import timedelta
from statistics import median

from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import JUST_DROPPED_DAYS, Interview, Maker, Release, ReleaseImage

KIND_BY_PATH = {path: kind for kind, path in Maker.KIND_PATHS.items()}


def _releases():
    return (
        Release.objects.public()
        .select_related("artist", "presented_by")
        .prefetch_related(Prefetch("images", queryset=ReleaseImage.objects.order_by("order", "id")))
    )


def record_stats(qs=None):
    """Big-number figures for the past-drops record."""
    now = timezone.now()
    past = list((qs if qs is not None else _releases()).filter(release_at__lte=now))
    total = len(past)
    sold = [r for r in past if r.sold_out]
    durations = [r.sold_out_after for r in sold if r.sold_out_after]
    return {
        "total": total,
        "sold_out_pct": round(100 * len(sold) / total) if total else 0,
        "fastest": min(durations) if durations else None,
        "median": timedelta(seconds=median(d.total_seconds() for d in durations)) if durations else None,
        "makers": len({r.artist_id for r in past}),
    }


def home(request):
    now = timezone.now()
    releases = _releases()
    upcoming = list(releases.filter(release_at__gt=now).order_by("release_at")[:8])
    just_dropped = list(
        releases.filter(release_at__lte=now, release_at__gte=now - timedelta(days=JUST_DROPPED_DAYS))
        .order_by("-release_at")[:6]
    )
    featured = list(
        releases.filter(featured=True, release_at__gte=now - timedelta(days=JUST_DROPPED_DAYS))
        .order_by("release_at")[:4]
    ) or upcoming[:4]
    interview = Interview.objects.public().select_related("maker").first()
    artists = list(Maker.objects.public().filter(kind=Maker.Kind.ARTIST).prefetch_related("releases__images")[:7])
    wall = []
    for artist in artists:
        rel = next((r for r in artist.releases.all() if r.review_status == "approved" and r.images.all()), None)
        if rel:
            wall.append({"artist": artist, "release": rel, "image": rel.images.all()[0]})
    from market.models import Listing

    listings = list(
        Listing.objects.public().filter(release__review_status="approved", state="available")
        .select_related("release", "release__artist").prefetch_related("release__images")
        .order_by("kind", "-listed_at")[:4]
    )
    return render(request, "catalogue/home.html", {
        "listings": listings,
        "featured": featured,
        "upcoming": upcoming,
        "just_dropped": just_dropped,
        "interview": interview,
        "wall": wall[:6],
        "stats": record_stats(),
    })


def release_detail(request, slug):
    release = get_object_or_404(_releases(), slug=slug)
    images = list(release.images.all())
    more = [r for r in release.artist.public_releases().prefetch_related("images").exclude(pk=release.pk).order_by("-release_at")[:3]]
    following = {}
    if request.user.is_authenticated:
        following = set(request.user.following.values_list("maker_id", flat=True))
    from market.models import Listing

    return render(request, "catalogue/release_detail.html", {
        "listings": Listing.objects.public().filter(release=release, state="available"),
        "release": release,
        "images": images,
        "lead": images[0] if images else None,
        "more": more,
        "following": following,
    })


def maker_detail(request, kind, slug):
    if kind not in KIND_BY_PATH:
        raise Http404
    maker = get_object_or_404(Maker.objects.public(), kind=KIND_BY_PATH[kind], slug=slug)
    now = timezone.now()
    releases = maker.public_releases().prefetch_related("images")
    current = list(releases.filter(release_at__gt=now - timedelta(days=JUST_DROPPED_DAYS)).order_by("release_at"))
    past = list(releases.filter(release_at__lte=now).order_by("-release_at"))
    interviews = Interview.objects.public().filter(maker=maker)
    is_following = request.user.is_authenticated and request.user.follows(maker)
    hero = next((r.lead_image for r in current + past if r.lead_image), None)
    return render(request, "catalogue/maker_detail.html", {
        "maker": maker,
        "current": current,
        "past": past,
        "interviews": interviews,
        "is_following": is_following,
        "hero": hero,
    })


def makers_index(request):
    kind = request.GET.get("kind", "")
    makers = Maker.objects.public().prefetch_related("releases__images", "presented_releases__images")
    if kind in Maker.Kind.values:
        makers = makers.filter(kind=kind)
    entries = []
    for m in makers:
        pool = m.releases.all() if m.kind == Maker.Kind.ARTIST else m.presented_releases.all()
        rel = next((r for r in pool if r.review_status == "approved" and r.images.all()), None)
        entries.append({"maker": m, "image": rel.images.all()[0] if rel else None, "release": rel})
    return render(request, "catalogue/makers_index.html", {
        "entries": entries,
        "kind": kind,
        "kinds": Maker.Kind.choices,
    })


def past_drops(request):
    now = timezone.now()
    qs = _releases().filter(release_at__lte=now)
    q = request.GET.get("q", "").strip()
    fmt = request.GET.get("format", "")
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(
            Q(title__icontains=q) | Q(artist__name__icontains=q)
            | Q(presented_by__name__icontains=q) | Q(medium__icontains=q)
        )
    if fmt in Release.Format.values:
        qs = qs.filter(format=fmt)
    if status == "sold_out":
        qs = qs.filter(sold_out=True)
    elif status == "available":
        qs = qs.filter(sold_out=False)
    qs = qs.order_by("-release_at")
    page = Paginator(qs, 30).get_page(request.GET.get("page"))
    return render(request, "catalogue/past_drops.html", {
        "page": page,
        "stats": record_stats(),
        "q": q,
        "fmt": fmt,
        "status": status,
        "formats": Release.Format.choices,
        "filtered": bool(q or fmt or status),
        "result_count": qs.count(),
    })


def interviews_index(request):
    interviews = Interview.objects.public().select_related("maker")
    return render(request, "catalogue/interviews_index.html", {"interviews": interviews})


def interview_detail(request, slug):
    interview = get_object_or_404(Interview.objects.public().select_related("maker"), slug=slug)
    releases = list(interview.maker.public_releases().prefetch_related("images").order_by("-release_at")[:3])
    return render(request, "catalogue/interview_detail.html", {"interview": interview, "releases": releases})


def about(request):
    return render(request, "catalogue/about.html", {"stats": record_stats()})
