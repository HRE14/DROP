# DROP

A curated, editorial guide to new art releases, limited editions and collectible objects — with reminders before followed releases go live, a record of every past drop, and a market where collectors buy new releases and resell what they own.

The agreed specification is [PRD.md](PRD.md).

## What's here (first release)

- **Public site** (mobile-first): home feed with a full-screen "premiere" slider, *Coming up*, *Just dropped*, an interview feature, *The record* stats and *How it works*; release pages; artist, gallery and publisher pages; the past-drops archive with search; interviews; about.
- **Accounts**: sign in with an emailed one-time link (no passwords). Follow artists, galleries and publishers; choose reminders a day and/or an hour before; pause them at any time.
- **Reminders**: `manage.py send_reminders` emails followers before releases go live, in each person's own time zone, never twice.
- **Curation desk** at `/curate/`: the home page is the review queue. Nothing is public until approved, and nothing can be approved while an image is missing its written description. The curator signs in with the same emailed link.
- **Market** at `/market/` (designed; checkout comes next with Stripe Connect): new releases sold by artists, galleries and publishers, and collector resales — each listing curated, with provenance and the original price from the record.
- **Imports**: `manage.py import_feed <file.json>` puts releases from a permitted source feed into the review queue, keeping the source link and collection date. Images are never downloaded automatically.

## Running it on your Mac

You need [uv](https://docs.astral.sh/uv/) (installed in `~/.local/bin`). From this folder:

```bash
~/.local/bin/uv run python manage.py migrate
~/.local/bin/uv run python manage.py seed_demo
~/.local/bin/uv run python manage.py runserver
```

Then open http://127.0.0.1:8000. `seed_demo` adds **fictional** sample content (invented artists, releases and prices, with generated artwork images) and a local curator account, `curator@drop.test`. Until an email service is connected, sign-in links and reminders are printed in the terminal instead of being sent.

Other useful commands:

```bash
~/.local/bin/uv run python manage.py test
~/.local/bin/uv run python manage.py import_feed curation/sample_feeds/salt-room.json
~/.local/bin/uv run python manage.py send_reminders --dry-run
```

## Settings and secrets

Secrets never go in this repository. Copy `.env.example` to `.env` (git ignores it) and fill in real values there — for example the Postmark server token, once you have a Postmark account.

## Built with

Django 5.2 (Python 3.13), SQLite locally (PostgreSQL when hosted), plain CSS and a small script for motion. All motion is switched off for people whose device asks for reduced motion.

## Putting it online (Render)

`render.yaml` describes the live setup: the website, a PostgreSQL database and a
1 GB disk for uploaded images (about $7 + $6 + $0.25 a month). On Render:
**New → Blueprint → pick this repository**, then fill in the two private values it
asks for: `DROP_CURATOR_EMAIL` (your own email, the curator account) and, later,
`POSTMARK_SERVER_TOKEN`. Render generates the secret key itself. The first start fills
the site with the fictional sample content and shows a "Preview" notice; set
`DROP_SAMPLE_CONTENT=false` once real content replaces it.

Until Postmark is connected, sign-in links are printed in Render's **Logs** tab
instead of being emailed.
