"""
Export a view-only copy of DROP as plain files, for GitHub Pages.

    uv run python manage.py export_static <output folder> [--base /DROP]

Every public page is rendered with links under the base path (the site lives at
https://<user>.github.io/DROP/). Things that need a server — sign-in, following,
search and filters — are hidden with a short note (settings.STATIC_EXPORT).
Only the images and files the pages actually use are copied.
"""
import re
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test import Client, override_settings
from django.urls import get_script_prefix, set_script_prefix
from django.utils import timezone

from catalogue.models import Interview, Maker, Release
from market.models import Listing


class Command(BaseCommand):
    help = "Export a view-only copy of the public site as static files (for GitHub Pages)."

    def add_arguments(self, parser):
        parser.add_argument("out", help="Folder to write into (it is emptied first).")
        parser.add_argument("--base", default="/DROP", help="Path the site is served under.")

    def handle(self, out, base="/DROP", **opts):
        out = Path(out).resolve()
        project = Path(settings.BASE_DIR).resolve()
        if out.is_relative_to(project) or project.is_relative_to(out):
            raise CommandError("Choose an output folder outside the project (it is emptied first).")
        base = "/" + base.strip("/")
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)

        # path to fetch -> where it is saved (relative to out)
        pages = {"/": "", "/about/": "about/", "/makers/": "makers/", "/past-drops/": "past-drops/",
                 "/past-drops/?view=index": "past-drops/index/", "/interviews/": "interviews/",
                 "/market/": "market/", "/market/?kind=new": "market/new/",
                 "/market/?kind=resale": "market/resale/", "/market/sell/": "market/sell/"}
        for kind in Maker.Kind.values:
            pages[f"/makers/?kind={kind}"] = f"makers/{kind}/"
        for r in Release.objects.public():
            pages[r.get_absolute_url()] = r.get_absolute_url().lstrip("/")
        for m in Maker.objects.public():
            pages[m.get_absolute_url()] = m.get_absolute_url().lstrip("/")
        for i in Interview.objects.public():
            pages[i.get_absolute_url()] = i.get_absolute_url().lstrip("/")
        for listing in Listing.objects.public().filter(release__review_status="approved"):
            pages[listing.get_absolute_url()] = listing.get_absolute_url().lstrip("/")

        # Query-string links become real pages in the copy.
        rewrites = [
            ('href="?view=index"', f'href="{base}/past-drops/index/"'),
            ('href="?"', f'href="{base}/past-drops/"'),
            ('href="?kind=new"', f'href="{base}/market/new/"'),
            ('href="?kind=resale"', f'href="{base}/market/resale/"'),
        ] + [(f'href="?kind={k}"', f'href="{base}/makers/{k}/"') for k in Maker.Kind.values]

        assets = set()
        client = Client()
        with override_settings(FORCE_SCRIPT_NAME=base, STATIC_URL=f"{base}/static/", MEDIA_URL=f"{base}/media/",
                               STATIC_EXPORT=True, SAMPLE_CONTENT=True, ALLOWED_HOSTS=["testserver"]):
            previous = get_script_prefix()
            for path, target in pages.items():
                set_script_prefix(base + "/")   # so every {% url %} link starts with the base path
                resp = client.get(path)
                if resp.status_code != 200:
                    raise CommandError(f"{path} answered {resp.status_code}; nothing was published.")
                html = resp.content.decode()
                for old, new in rewrites:
                    html = html.replace(old, new)
                assets.update(re.findall(rf'{re.escape(base)}/((?:static|media)/[^"\'\s)?]+)', html))
                dest = out / target / "index.html"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(html)
            set_script_prefix(previous)

        copied = 0
        for rel in sorted(assets):
            area, _, sub = rel.partition("/")
            src = (Path(settings.BASE_DIR) / "static" / sub) if area == "static" else (Path(settings.MEDIA_ROOT) / sub)
            if src.is_file():
                dst = out / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1
            else:
                self.stderr.write(f"Missing file, skipped: {rel}")

        (out / ".nojekyll").write_text("")
        (out / "404.html").write_text(
            f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
            f'<title>Not found — DROP</title><link rel="stylesheet" href="{base}/static/css/drop.css">'
            f'<main class="wrap" style="padding:6rem 1.5rem"><p class="kicker">DROP preview</p>'
            f'<h1 class="display" style="font-size:4rem;margin:1rem 0">Not here</h1>'
            f'<p>This page isn\'t part of the preview. <a href="{base}/">Back to DROP</a></p></main>'
        )
        stamp = timezone.now().strftime("%-d %B %Y, %H:%M UTC")
        self.stdout.write(self.style.SUCCESS(
            f"Exported {len(pages)} pages and {copied} files to {out} (snapshot taken {stamp})."))
