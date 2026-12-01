from django.core.management.base import BaseCommand

from accounts.reminders import send_due


class Command(BaseCommand):
    help = "Email followers a day and an hour before releases go live. Safe to run often."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Count reminders without sending.")

    def handle(self, *args, dry_run=False, **options):
        n = send_due(dry_run=dry_run)
        self.stdout.write(self.style.SUCCESS(f"{'Would send' if dry_run else 'Sent'} {n} reminder(s)."))
