"""
What DROP records: makers (artists, galleries, publishers), their releases,
the images of each release, and interviews.

Every one of these is *curated*: it starts as "waiting for review" and only
appears on the public site once the curator approves it.
"""
from datetime import timedelta

from django.db import models
from django.urls import reverse
from django.utils import timezone

JUST_DROPPED_DAYS = 14


class ReviewStatus(models.TextChoices):
    PENDING = "pending", "Waiting for review"
    APPROVED = "approved", "Approved (live on DROP)"
    REJECTED = "rejected", "Rejected"


class Origin(models.TextChoices):
    MANUAL = "manual", "Added by hand"
    IMPORTED = "imported", "Imported from a source"


class CuratedQuerySet(models.QuerySet):
    def public(self):
        return self.filter(review_status=ReviewStatus.APPROVED)

    def waiting(self):
        return self.filter(review_status=ReviewStatus.PENDING)


class Curated(models.Model):
    review_status = models.CharField(
        max_length=12, choices=ReviewStatus.choices, default=ReviewStatus.PENDING, db_index=True
    )
    origin = models.CharField(max_length=12, choices=Origin.choices, default=Origin.MANUAL)
    source_name = models.CharField(
        max_length=120, blank=True, help_text="Where this came from, e.g. the gallery's release feed."
    )
    source_url = models.URLField(blank=True, help_text="Link to the page or feed it was collected from.")
    collected_at = models.DateTimeField(null=True, blank=True, help_text="When it was collected.")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    curator_note = models.TextField(blank=True, help_text="Private. Never shown on the site.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CuratedQuerySet.as_manager()

    class Meta:
        abstract = True

    def publish_problems(self) -> list[str]:
        """Reasons this item can't go live yet. Empty list means it's ready."""
        return []


class Maker(Curated):
    class Kind(models.TextChoices):
        ARTIST = "artist", "Artist"
        GALLERY = "gallery", "Gallery"
        PUBLISHER = "publisher", "Publisher"

    KIND_PATHS = {"artist": "artists", "gallery": "galleries", "publisher": "publishers"}

    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.ARTIST)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    location = models.CharField(max_length=120, blank=True)
    short_bio = models.CharField(max_length=240, blank=True, help_text="One or two sentences.")
    bio = models.TextField(blank=True, help_text="Longer biography. Blank lines start new paragraphs.")
    website = models.URLField(blank=True)
    instagram = models.CharField(max_length=60, blank=True, help_text="Handle without the @.")
    portrait = models.ImageField(upload_to="makers/", blank=True)
    portrait_alt = models.CharField(
        "portrait description", max_length=300, blank=True,
        help_text="Describe the image for people who can't see it. Required if there is a portrait.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"

    @property
    def kind_path(self):
        return self.KIND_PATHS[self.kind]

    def get_absolute_url(self):
        return reverse("catalogue:maker", kwargs={"kind": self.kind_path, "slug": self.slug})

    def public_releases(self):
        field = "artist" if self.kind == self.Kind.ARTIST else "presented_by"
        return Release.objects.public().filter(**{field: self}).select_related("artist", "presented_by")

    def publish_problems(self):
        problems = []
        if self.portrait and not self.portrait_alt.strip():
            problems.append("The portrait needs an image description.")
        if not self.short_bio.strip():
            problems.append("Add a short bio.")
        return problems


class Release(Curated):
    class Format(models.TextChoices):
        PRINT = "print", "Print"
        EDITION = "edition", "Limited edition"
        OBJECT = "object", "Object"
        SCULPTURE = "sculpture", "Sculpture"
        BOOK = "book", "Book"
        ORIGINAL = "original", "Original work"

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    artist = models.ForeignKey(
        Maker, on_delete=models.PROTECT, related_name="releases",
        limit_choices_to={"kind": Maker.Kind.ARTIST},
    )
    presented_by = models.ForeignKey(
        Maker, on_delete=models.SET_NULL, null=True, blank=True, related_name="presented_releases",
        limit_choices_to={"kind__in": [Maker.Kind.GALLERY, Maker.Kind.PUBLISHER]},
        help_text="The gallery or publisher releasing it, if any.",
    )
    format = models.CharField(max_length=12, choices=Format.choices, default=Format.PRINT)
    summary = models.CharField(max_length=300, blank=True, help_text="One or two sentences for the feed.")
    description = models.TextField(blank=True)
    medium = models.CharField(max_length=200, blank=True, help_text="e.g. Six-colour screenprint on Somerset paper")
    dimensions = models.CharField(max_length=120, blank=True)
    edition_size = models.PositiveIntegerField(null=True, blank=True, help_text="Leave blank for an open or unique work.")
    edition_note = models.CharField(max_length=120, blank=True, help_text="e.g. Plus 5 artist's proofs")
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="GBP")
    price_note = models.CharField(max_length=120, blank=True, help_text="e.g. Framed, or Price on request")
    release_at = models.DateTimeField(help_text="When it goes on sale (stored in UTC).")
    shop_name = models.CharField(max_length=120, blank=True, help_text="Who sells it, e.g. the gallery's online shop.")
    shop_url = models.URLField(blank=True, help_text="Where collectors buy it.")
    featured = models.BooleanField(default=False, help_text="Stage it in the premiere slider on the home page.")
    sold_out = models.BooleanField(default=False)
    sold_out_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["release_at"]

    def __str__(self):
        return f"{self.title} — {self.artist.name}"

    def get_absolute_url(self):
        return reverse("catalogue:release", kwargs={"slug": self.slug})

    # --- timing -------------------------------------------------------------
    @property
    def is_upcoming(self):
        return self.release_at > timezone.now()

    @property
    def is_just_dropped(self):
        now = timezone.now()
        return now - timedelta(days=JUST_DROPPED_DAYS) <= self.release_at <= now

    @property
    def stage(self):
        if self.is_upcoming:
            return "upcoming"
        if self.sold_out:
            return "sold_out"
        return "on_sale"

    @property
    def sold_out_after(self):
        if self.sold_out and self.sold_out_at and self.sold_out_at >= self.release_at:
            return self.sold_out_at - self.release_at
        return None

    @property
    def lead_image(self):
        images = list(self.images.all())
        return images[0] if images else None

    @property
    def scene_image(self):
        """The work shown in a room, if there is one; otherwise the lead image."""
        images = list(self.images.all())
        room = next((i for i in images if i.caption.lower().startswith("in the room")), None)
        return room or (images[0] if images else None)

    @property
    def currency_symbol(self):
        return {"GBP": "£", "EUR": "€", "USD": "$", "JPY": "¥"}.get(self.currency, self.currency + " ")

    def publish_problems(self):
        problems = []
        images = list(self.images.all()) if self.pk else []
        if not images:
            problems.append("Add at least one image.")
        missing = [i for i in images if not i.alt_text.strip()]
        if missing:
            problems.append(f"{len(missing)} image(s) still need an image description.")
        if not self.shop_url:
            problems.append("Add the link to where it's sold.")
        if self.artist_id and self.artist.review_status != ReviewStatus.APPROVED:
            problems.append(f"Approve the artist ({self.artist.name}) first.")
        if self.presented_by_id and self.presented_by.review_status != ReviewStatus.APPROVED:
            problems.append(f"Approve {self.presented_by.name} first.")
        return problems


def main_colour(field_file):
    """The most characteristic colour of an image, ignoring paper-white margins."""
    try:
        from PIL import Image

        field_file.open("rb")
        img = Image.open(field_file).convert("RGB")
        img.thumbnail((80, 80))
        w, h = img.size
        img = img.crop((int(w * 0.15), int(h * 0.15), int(w * 0.85), int(h * 0.85)))
        pixels = [p for p in img.getdata() if not (min(p) > 205 and max(p) - min(p) < 30)] or list(img.getdata())
        # Prefer saturated pixels: they carry the work's character.
        pixels.sort(key=lambda p: max(p) - min(p), reverse=True)
        top = pixels[: max(1, len(pixels) // 3)]
        r, g, b = (sum(c[i] for c in top) // len(top) for i in range(3))
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:  # noqa: BLE001
        return ""


class ReleaseImage(models.Model):
    release = models.ForeignKey(Release, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="releases/")
    alt_text = models.CharField(
        "image description", max_length=400,
        help_text="Required. Describe the artwork for people who can't see it: what it shows, colours, mood.",
    )
    caption = models.CharField(max_length=200, blank=True, help_text="e.g. Detail, or Installation view")
    credit = models.CharField(max_length=200, blank=True, help_text="Photo credit, if any.")
    order = models.PositiveSmallIntegerField(default=0)
    width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    colour = models.CharField(max_length=7, blank=True, editable=False, help_text="The artwork's main colour, worked out automatically.")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Image {self.order} of {self.release}"

    def save(self, *args, **kwargs):
        if self.image and not (self.width and self.height):
            try:
                self.width, self.height = self.image.width, self.image.height
            except Exception:  # noqa: BLE001 — a missing file shouldn't block saving
                pass
        if self.image and not self.colour:
            self.colour = main_colour(self.image)
        super().save(*args, **kwargs)

    @property
    def orientation(self):
        if not (self.width and self.height):
            return "portrait"
        ratio = self.width / self.height
        if ratio > 1.15:
            return "landscape"
        if ratio < 0.87:
            return "portrait"
        return "square"


class Interview(Curated):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    maker = models.ForeignKey(Maker, on_delete=models.PROTECT, related_name="interviews")
    standfirst = models.CharField(max_length=300, help_text="The short introduction under the title.")
    pull_quote = models.CharField(max_length=240, blank=True)
    body = models.TextField(
        help_text="Lines starting with 'Q:' become questions. Blank lines separate paragraphs."
    )
    hero = models.ImageField(upload_to="interviews/", blank=True)
    hero_alt = models.CharField("hero image description", max_length=400, blank=True)
    published_on = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-published_on"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("catalogue:interview", kwargs={"slug": self.slug})

    def blocks(self):
        """Split the body into question and answer paragraphs."""
        out = []
        for para in [p.strip() for p in self.body.replace("\r\n", "\n").split("\n\n") if p.strip()]:
            if para.startswith("Q:"):
                out.append({"kind": "q", "text": para[2:].strip()})
            else:
                out.append({"kind": "a", "text": para})
        return out

    def publish_problems(self):
        problems = []
        if self.hero and not self.hero_alt.strip():
            problems.append("The hero image needs an image description.")
        if self.maker_id and self.maker.review_status != ReviewStatus.APPROVED:
            problems.append(f"Approve {self.maker.name} first.")
        return problems
