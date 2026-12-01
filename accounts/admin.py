from django.contrib import admin

from .models import Follow, ReminderSent, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["email", "display_name", "is_staff", "date_joined", "reminders_paused"]
    search_fields = ["email", "display_name"]
    list_filter = ["is_staff", "reminders_paused"]
    fields = ["email", "display_name", "timezone", "remind_day_before", "remind_hour_before",
              "reminders_paused", "is_active", "is_staff", "is_superuser", "date_joined", "last_login"]
    readonly_fields = ["date_joined", "last_login"]


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ["user", "maker", "created_at"]
    list_select_related = ["user", "maker"]


@admin.register(ReminderSent)
class ReminderSentAdmin(admin.ModelAdmin):
    list_display = ["user", "release", "kind", "sent_at"]
    list_select_related = ["user", "release"]
