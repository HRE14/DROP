"""
Collector accounts. People sign in with a one-time link sent to their email,
so DROP never stores passwords.
"""
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, **extra):
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra)
        user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True)
        return self._create(email, **extra)


class User(AbstractUser):
    username = None
    first_name = None
    last_name = None
    email = models.EmailField("email address", unique=True)
    display_name = models.CharField(max_length=80, blank=True)
    timezone = models.CharField(
        max_length=64, default="UTC",
        help_text="Used to show release times in reminder emails.",
    )
    remind_day_before = models.BooleanField("remind me a day before", default=True)
    remind_hour_before = models.BooleanField("remind me an hour before", default=True)
    reminders_paused = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    def __str__(self):
        return self.email

    def follows(self, maker) -> bool:
        return self.following.filter(maker=maker).exists()


class SignInLink(models.Model):
    """A single-use sign-in link. Only a hash of the secret is stored."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sign_in_links")
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)
    next_url = models.CharField(max_length=300, blank=True)

    @staticmethod
    def hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    def issue(cls, user, next_url=""):
        token = secrets.token_urlsafe(32)
        cls.objects.create(user=user, token_hash=cls.hash(token), next_url=next_url)
        return token

    @classmethod
    def find_valid(cls, token: str):
        cutoff = timezone.now() - timedelta(minutes=settings.SIGN_IN_LINK_MINUTES)
        return (
            cls.objects.select_related("user")
            .filter(token_hash=cls.hash(token), used_at__isnull=True, created_at__gte=cutoff)
            .first()
        )


class Follow(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="following")
    maker = models.ForeignKey("catalogue.Maker", on_delete=models.CASCADE, related_name="followers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "maker"], name="unique_follow")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} follows {self.maker.name}"


class ReminderSent(models.Model):
    """Record of each reminder email, so nobody is reminded twice."""

    class Kind(models.TextChoices):
        DAY = "day", "A day before"
        HOUR = "hour", "An hour before"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reminders_sent")
    release = models.ForeignKey("catalogue.Release", on_delete=models.CASCADE, related_name="reminders_sent")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "release", "kind"], name="unique_reminder")]
