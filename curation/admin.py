"""
Turns the admin home page into the review queue, and makes the curator sign
in with the same emailed link as everyone else (no passwords).
"""
from django.contrib import admin
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import urlencode

from catalogue.models import Interview, Maker, Release
from market.models import Listing

_original_index = admin.site.index


def queue_index(request, extra_context=None):
    queue = {
        "releases": Release.objects.waiting().select_related("artist").prefetch_related("images").order_by("release_at"),
        "makers": Maker.objects.waiting(),
        "interviews": Interview.objects.waiting().select_related("maker"),
        "listings": Listing.objects.waiting().select_related("release"),
    }
    queue["count"] = sum(q.count() for q in queue.values())
    return _original_index(request, {**(extra_context or {}), "queue": queue})


def email_link_login(request, extra_context=None):
    if request.user.is_authenticated and not request.user.is_staff:
        return render(request, "curation/not_curator.html", status=403)
    next_url = request.GET.get("next") or reverse("admin:index")
    return redirect(f"{reverse('accounts:sign_in')}?{urlencode({'next': next_url})}")


admin.site.index = queue_index
admin.site.login = email_link_login

# DROP doesn't use permission groups; keep the desk uncluttered.
from django.contrib.auth.models import Group  # noqa: E402

admin.site.unregister(Group)
