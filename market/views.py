from django.shortcuts import get_object_or_404, render

from .models import Listing


def _listings():
    return (
        Listing.objects.public()
        .filter(release__review_status="approved")
        .select_related("release", "release__artist", "release__presented_by")
        .prefetch_related("release__images")
    )


def index(request):
    kind = request.GET.get("kind", "")
    listings = _listings()
    if kind in Listing.Kind.values:
        listings = listings.filter(kind=kind)
    return render(request, "market/index.html", {
        "listings": listings,
        "kind": kind,
        "kinds": Listing.Kind.choices,
        "counts": {k: _listings().filter(kind=k).count() for k in Listing.Kind.values},
    })


def listing_detail(request, pk, slug):
    listing = get_object_or_404(_listings(), pk=pk, release__slug=slug)
    others = _listings().filter(release=listing.release).exclude(pk=listing.pk)
    return render(request, "market/listing_detail.html", {
        "listing": listing,
        "release": listing.release,
        "images": list(listing.release.images.all()),
        "others": others,
        "is_following": request.user.is_authenticated and request.user.follows(listing.release.artist),
    })


def sell(request):
    return render(request, "market/sell.html")
