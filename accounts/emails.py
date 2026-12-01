from django.conf import settings
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

PAUSE_SALT = "drop.pause-reminders"


def absolute(path: str) -> str:
    return settings.SITE_URL + path


def pause_link(user) -> str:
    token = signing.dumps(user.pk, salt=PAUSE_SALT)
    return absolute(reverse("accounts:pause_reminders", kwargs={"token": token}))


def send(to, subject, template, context, headers=None):
    text = render_to_string(f"emails/{template}.txt", context)
    html = render_to_string(f"emails/{template}.html", context)
    msg = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [to], headers=headers or {})
    msg.attach_alternative(html, "text/html")
    msg.send()


def send_sign_in_link(user, token):
    link = absolute(reverse("accounts:verify", kwargs={"token": token}))
    send(user.email, "Your DROP sign-in link", "sign_in", {
        "link": link, "minutes": settings.SIGN_IN_LINK_MINUTES,
    })
