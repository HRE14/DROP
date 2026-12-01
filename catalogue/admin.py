"""
The curation desk at /curate/. Nothing reaches the public site until it is
approved here, and nothing can be approved while an image lacks a description.
"""
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from .models import Interview, Maker, Release, ReleaseImage, ReviewStatus


def _set_status(modeladmin, request, queryset, status):
    done, blocked = 0, []
    for obj in queryset:
        if status == ReviewStatus.APPROVED:
            problems = obj.publish_problems()
            if problems:
                blocked.append(f"{obj}: {' '.join(problems)}")
                continue
        obj.review_status = status
        obj.reviewed_at = timezone.now()
        obj.save(update_fields=["review_status", "reviewed_at", "updated_at"])
        done += 1
    label = dict(ReviewStatus.choices)[status].split(" (")[0].lower()
    if done:
        modeladmin.message_user(request, f"{done} item(s) marked {label}.", messages.SUCCESS)
    for b in blocked:
        modeladmin.message_user(request, f"Not approved — {b}", messages.ERROR)


@admin.action(description="Approve: publish on DROP")
def approve(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset, ReviewStatus.APPROVED)


@admin.action(description="Reject")
def reject(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset, ReviewStatus.REJECTED)


@admin.action(description="Send back to the review queue")
def back_to_queue(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset, ReviewStatus.PENDING)


class CuratedAdmin(admin.ModelAdmin):
    actions = [approve, reject, back_to_queue]
    list_filter = ["review_status", "origin"]
    readonly_fields = ["reviewed_at", "created_at", "updated_at"]
    save_on_top = True

    @admin.display(description="Status")
    def status_badge(self, obj):
        colours = {"pending": "#8a5a00", "approved": "#1d6b3a", "rejected": "#8f1d1d"}
        text = {"pending": "Waiting for review", "approved": "Live", "rejected": "Rejected"}[obj.review_status]
        return format_html('<strong style="color:{}">{}</strong>', colours[obj.review_status], text)

    @admin.display(description="Ready to publish?")
    def readiness(self, obj):
        problems = obj.publish_problems()
        if not problems:
            return format_html("<span>Ready</span>")
        return format_html("<ul style='margin:0;padding-left:1em'>{}</ul>", format_html_join("", "<li>{}</li>", ((p,) for p in problems)))

    def save_related(self, request, form, formsets, change):
        """After images are saved, refuse to publish anything that isn't ready."""
        super().save_related(request, form, formsets, change)
        obj = form.instance
        if obj.review_status == ReviewStatus.APPROVED:
            problems = obj.publish_problems()
            if problems:
                obj.review_status = ReviewStatus.PENDING
                obj.save(update_fields=["review_status"])
                self.message_user(
                    request, "Saved, but kept in the review queue: " + " ".join(problems), messages.WARNING
                )
            elif not obj.reviewed_at:
                obj.reviewed_at = timezone.now()
                obj.save(update_fields=["reviewed_at"])

    SOURCE_FIELDSET = ("Where it came from", {
        "fields": ["origin", "source_name", "source_url", "collected_at"],
        "classes": ["collapse"],
    })
    REVIEW_FIELDSET = ("Review", {"fields": ["review_status", "curator_note", "reviewed_at", "created_at", "updated_at"]})


@admin.register(Maker)
class MakerAdmin(CuratedAdmin):
    list_display = ["name", "kind", "status_badge", "readiness", "origin", "updated_at"]
    list_filter = ["review_status", "kind", "origin"]
    search_fields = ["name", "location"]
    prepopulated_fields = {"slug": ["name"]}
    fieldsets = [
        CuratedAdmin.REVIEW_FIELDSET,
        (None, {"fields": ["kind", "name", "slug", "location", "short_bio", "bio", "website", "instagram"]}),
        ("Portrait", {"fields": ["portrait", "portrait_alt"]}),
        CuratedAdmin.SOURCE_FIELDSET,
    ]


class ReleaseImageInline(admin.StackedInline):
    model = ReleaseImage
    extra = 0
    fields = ["preview", "image", "alt_text", "caption", "credit", "order"]
    readonly_fields = ["preview"]

    @admin.display(description="Preview")
    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" alt="" style="max-height:160px">', obj.image.url)
        return "—"


@admin.register(Release)
class ReleaseAdmin(CuratedAdmin):
    # search_fields above also powers the release picker on market listings.
    list_display = ["thumb", "title", "artist", "release_at", "status_badge", "readiness", "origin", "featured", "sold_out"]
    list_display_links = ["thumb", "title"]
    list_filter = ["review_status", "origin", "format", "featured", "sold_out"]
    search_fields = ["title", "artist__name", "presented_by__name"]
    date_hierarchy = "release_at"
    autocomplete_fields = ["artist", "presented_by"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [ReleaseImageInline]
    list_select_related = ["artist"]
    fieldsets = [
        CuratedAdmin.REVIEW_FIELDSET,
        (None, {"fields": ["title", "slug", "artist", "presented_by", "format", "summary", "description"]}),
        ("The work", {"fields": ["medium", "dimensions", "edition_size", "edition_note"]}),
        ("Release", {"fields": ["release_at", "price", "currency", "price_note", "shop_name", "shop_url", "featured"]}),
        ("After the drop", {"fields": ["sold_out", "sold_out_at"]}),
        CuratedAdmin.SOURCE_FIELDSET,
    ]

    @admin.display(description="")
    def thumb(self, obj):
        img = obj.lead_image
        if img:
            return format_html('<img src="{}" alt="" style="height:56px;width:auto">', img.image.url)
        return "—"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("images")


@admin.register(Interview)
class InterviewAdmin(CuratedAdmin):
    list_display = ["title", "maker", "published_on", "status_badge", "readiness"]
    search_fields = ["title", "maker__name"]
    prepopulated_fields = {"slug": ["title"]}
    autocomplete_fields = ["maker"]
    fieldsets = [
        CuratedAdmin.REVIEW_FIELDSET,
        (None, {"fields": ["title", "slug", "maker", "published_on", "standfirst", "pull_quote", "body"]}),
        ("Hero image", {"fields": ["hero", "hero_alt"]}),
        CuratedAdmin.SOURCE_FIELDSET,
    ]
