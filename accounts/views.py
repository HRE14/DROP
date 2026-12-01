from datetime import timedelta
from zoneinfo import available_timezones

from django import forms
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalogue.models import Maker, Release

from . import emails
from .models import Follow, SignInLink, User

MAX_LINKS_PER_HOUR = 5


def _safe_next(request, url, fallback="accounts:account"):
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return url
    return reverse(fallback)


def _valid_tz(name):
    return name if name in available_timezones() else None


class SignInForm(forms.Form):
    email = forms.EmailField(
        label="Your email",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "inputmode": "email", "autocapitalize": "off"}),
    )


def sign_in(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if request.user.is_authenticated:
        return redirect(_safe_next(request, next_url))
    form = SignInForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(email=email)
        tz = _valid_tz(request.POST.get("tz", ""))
        if tz and user.timezone == "UTC":
            user.timezone = tz
            user.save(update_fields=["timezone"])
        recent = user.sign_in_links.filter(created_at__gte=timezone.now() - timedelta(hours=1)).count()
        if user.is_active and recent < MAX_LINKS_PER_HOUR:
            token = SignInLink.issue(user, next_url=_safe_next(request, next_url) if next_url else "")
            emails.send_sign_in_link(user, token)
        request.session["sign_in_email"] = email
        return redirect("accounts:check_email")
    return render(request, "accounts/sign_in.html", {"form": form, "next": next_url})


def check_email(request):
    return render(request, "accounts/check_email.html", {"email": request.session.get("sign_in_email", "")})


def verify(request, token):
    # Showing a button first (rather than signing in on GET) stops email
    # security scanners from using up the link before the person clicks it.
    link = SignInLink.find_valid(token)
    if link is None:
        return render(request, "accounts/link_expired.html", status=400)
    if request.method == "POST":
        link.used_at = timezone.now()
        link.save(update_fields=["used_at"])
        login(request, link.user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "You're signed in.")
        return redirect(link.next_url or ("admin:index" if link.user.is_staff else "accounts:account"))
    return render(request, "accounts/verify.html", {"email": link.user.email})


@require_POST
def sign_out(request):
    logout(request)
    messages.info(request, "You're signed out.")
    return redirect("catalogue:home")


class ReminderForm(forms.ModelForm):
    timezone = forms.ChoiceField(label="Your time zone", choices=())

    class Meta:
        model = User
        fields = ["display_name", "timezone", "remind_day_before", "remind_hour_before", "reminders_paused"]
        labels = {
            "display_name": "Your name (optional)",
            "reminders_paused": "Pause all reminder emails",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["timezone"].choices = [(z, z.replace("_", " ")) for z in sorted(available_timezones())]


@login_required
def account(request):
    form = ReminderForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your reminder settings are saved.")
        return redirect("accounts:account")
    follows = list(request.user.following.select_related("maker"))
    maker_ids = [f.maker_id for f in follows]
    upcoming = (
        Release.objects.public()
        .filter(release_at__gt=timezone.now())
        .filter(Q(artist_id__in=maker_ids) | Q(presented_by_id__in=maker_ids))
        .select_related("artist", "presented_by")
        .prefetch_related("images")
        .order_by("release_at")[:12]
    )
    return render(request, "accounts/account.html", {"form": form, "follows": follows, "upcoming": upcoming})


@require_POST
def toggle_follow(request, maker_id):
    maker = get_object_or_404(Maker.objects.public(), pk=maker_id)
    next_url = _safe_next(request, request.POST.get("next"), fallback="catalogue:home")
    if not request.user.is_authenticated:
        messages.info(request, f"Sign in to follow {maker.name}. We'll email you a link — no password needed.")
        return redirect(f"{reverse('accounts:sign_in')}?next={maker.get_absolute_url()}")
    existing = Follow.objects.filter(user=request.user, maker=maker)
    if existing.exists():
        existing.delete()
        messages.info(request, f"You no longer follow {maker.name}.")
    else:
        Follow.objects.create(user=request.user, maker=maker)
        when = []
        if request.user.remind_day_before:
            when.append("a day")
        if request.user.remind_hour_before:
            when.append("an hour")
        note = f" We'll email you {' and '.join(when)} before each release." if when and not request.user.reminders_paused else ""
        messages.success(request, f"You follow {maker.name}.{note}")
    return redirect(next_url)


def pause_reminders(request, token):
    try:
        user_id = signing.loads(token, salt=emails.PAUSE_SALT)
    except signing.BadSignature:
        raise Http404
    user = get_object_or_404(User, pk=user_id)
    done = False
    if request.method == "POST":
        user.reminders_paused = True
        user.save(update_fields=["reminders_paused"])
        done = True
    return render(request, "accounts/pause.html", {"done": done, "email": user.email})
