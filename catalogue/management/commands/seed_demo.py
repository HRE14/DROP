"""
Fill a local DROP with FICTIONAL sample content: invented artists, galleries,
publishers, releases, prices and interviews, with generated artwork images.

    uv run python manage.py seed_demo            # add sample content
    uv run python manage.py seed_demo --reset    # wipe catalogue first

Dates are relative to today, so there is always something "coming up".
"""
import io
import random
from decimal import Decimal
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import User
from catalogue import rooms
from catalogue.artgen import detail, in_room, paint, pencil_marks, portrait
from catalogue.models import Interview, Maker, Origin, Release, ReleaseImage, ReviewStatus
from market.models import Listing

ARTISTS = [
    ("Ilse Marrow", "Margate", "aura", "ember",
     "Airbrushed colour fields that glow like late light, editioned as screenprints with up to twelve layers.",
     "Ilse Marrow trained as a textile printer before turning to painting. Her colour fields are built from thin, translucent layers, and her editions are printed by hand with the same patience.\n\nShe works from a former sail loft on the Kent coast."),
    ("Tomasz Weyl", "Łódź", "arcs", "tide",
     "Geometric prints built from quarter-circles and hard edges, somewhere between Bauhaus and harbour signage.",
     "Tomasz Weyl draws every composition on graph paper first. His prints borrow from maritime flags, municipal signage and the Bauhaus weaving workshop."),
    ("Ada Fenwick-Oto", "Glasgow", "sculpture", "clay",
     "Glossy, swelling ceramic sculptures made in small numbered runs, glazed in warm earth tones.",
     "Ada Fenwick-Oto makes coil-built vessels in a shared studio on the Clyde. Each run is fired together, so no two pieces glaze quite alike."),
    ("Juno Abara", "Lagos and London", "halftone", "riso",
     "Risograph editions built from cut-paper shapes, graded halftone screens and overprinted inks.",
     "Juno Abara cuts shapes freehand from painted paper and rearranges them for weeks before fixing a composition. The risograph editions keep the slightly imperfect registration of the originals."),
    ("Sorrel Quist", "Bergen", "line", "dusk",
     "Single-line drawings of faces and figures, editioned as screenprints over flat fields of colour.",
     "Sorrel Quist draws each portrait in one continuous line without lifting the pen, then sets it against simple shapes of colour. The editions are screenprinted in Oslo."),
    ("Halvard Nyman", "Gothenburg", "text", "moss",
     "Text-based screenprints: short phrases set in heavy type and bold, flat colour.",
     "Halvard Nyman collects overheard phrases in a notebook and prints the ones that stay with him, stacked edge to edge in heavy capitals."),
    ("Mira Castellane", "Lisbon", "circles", "riso",
     "Playful grids of overprinted circles, made on a 1990s risograph machine called Bruno.",
     "Mira Castellane runs a small print room and prints all her own editions. Overlap and misregistration are part of the work."),
    ("Obi Lanthorn", "Bristol", "sculpture", "night",
     "Sculptural objects in acid-bright glazes, shown against black.",
     "Obi Lanthorn makes objects that sit between sculpture and tableware, in black stoneware with glazes developed from industrial paint charts."),
    ("Wren Takahara", "Kyoto and Brighton", "gestural", "tide",
     "Loose, gestural paintings in ink and acrylic, editioned as pigment prints on handmade paper.",
     "Wren Takahara paints in watercolour and ink, then works with a printer to edition the paintings on paper made in a village outside Kyoto."),
]

PRESENTERS = [
    ("Hollow Lane Gallery", "gallery", "Folkestone", "A small seaside gallery publishing editions by artists it represents.", "hollowlane"),
    ("Salt Room", "gallery", "Edinburgh", "A project space and shop for prints, ceramics and objects.", "saltroom"),
    ("Gallery Nine Wells", "gallery", "Bath", "Contemporary painting, works on paper and small sculpture.", "ninewells"),
    ("Paper Tide Editions", "publisher", "London", "An independent publisher of screenprints and risographs.", "papertide"),
    ("Kiln & Press", "publisher", "Manchester", "Publishes small runs of ceramics, books and prints.", "kilnandpress"),
]

TITLES = [
    "Low Tide, Late Light", "Harbour Signal", "Vessel for Rain", "Market Day", "Evening at Fjære",
    "Score for Four Greens", "Bruno's Garden", "Black Glaze No. 7", "Morning Fog Study", "The Long Field",
    "Semaphore II", "Pour", "Carnival Shapes", "After Midsummer", "Weft", "Overprint Polka", "Acid Moss Jar",
    "Paper Lantern", "Ember Hour", "North Window", "Cobalt Bowl", "Leaf Dance", "Sea Lane", "Three Bars",
    "Quiet Harbour", "Small Sun", "Ochre Interval", "Second Light",
]

FORMAT_BY_STYLE = {"vessel": "object", "sculpture": "sculpture"}
MEDIUM_BY_STYLE = {
    "colour_field": "Twelve-colour screenprint on Somerset Satin 410gsm",
    "arcs": "Four-colour screenprint on Munken Pure 300gsm",
    "vessel": "Coil-built stoneware, glazed",
    "cutouts": "Three-colour risograph on Munken Print Cream",
    "horizon": "Five-block linocut on Japanese kozo paper",
    "stripes": "Screenprint with hand-applied varnish",
    "circles": "Two-colour risograph on Arcoset 170gsm",
    "aura": "Twelve-colour screenprint with airbrushed gradients on Somerset Satin 410gsm",
    "gestural": "Archival pigment print on handmade kozo paper",
    "halftone": "Two-colour risograph on Munken Print Cream 150gsm",
    "line": "Three-colour screenprint on Colorplan 270gsm",
    "text": "Three-colour screenprint on Somerset 300gsm",
    "sculpture": "Glazed stoneware",
}

INTERVIEWS = [
    ("Ilse Marrow", "Twelve layers of patience",
     "Ilse Marrow on slow colour, sail lofts, and why she prints every edition herself.",
     "I want a print to feel like the hour before sunset — you notice it only when it's nearly gone.",
     ["Q: Your prints have up to twelve layers. Why so many?",
      "Because colour gets richer when it's built up thinly. One flat layer of red is just red. Twelve thin layers of slightly different reds start to glow, the way a sky does.",
      "Q: You still print everything by hand.",
      "I tried working with a print studio once and the results were perfect, which was the problem. I like seeing the small differences between number 3 and number 30.",
      "Q: What do you hope a collector feels when they unwrap one?",
      "I want a print to feel like the hour before sunset — you notice it only when it's nearly gone. If they stop for a minute, that's enough."]),
    ("Ada Fenwick-Oto", "Clay remembers everything",
     "The Glasgow ceramicist on firing in batches, accidents in the kiln and making objects that are meant to be used.",
     "Every run is fired together, so the pieces are siblings, not twins.",
     ["Q: Why release work in numbered runs?",
      "Every run is fired together, so the pieces are siblings, not twins. Numbering them tells people they came out of the same fire.",
      "Q: Do you mind when people use your vessels?",
      "I'd mind if they didn't. A vase with flowers in it is finished. A vase on a shelf is waiting."]),
    ("Juno Abara", "Cutting it fine",
     "Juno Abara on scissors, risograph misregistration and the joy of a slightly wonky edge.",
     "The machine never lines up perfectly, and I've stopped wanting it to.",
     ["Q: Where does a piece start?",
      "With a big pile of painted paper and a pair of scissors I've had for fifteen years. I cut without drawing first.",
      "Q: Risograph printing is famously imperfect.",
      "The machine never lines up perfectly, and I've stopped wanting it to. That little shift between the pink and the blue is where the movement comes from."]),
]


def _jpeg(img, quality=82):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Add fictional sample content (artists, releases, interviews) for local development."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing catalogue content first.")
        parser.add_argument("--curator", default="curator@drop.test", help="Email for a curator account (signs in by emailed link).")
        parser.add_argument("--if-empty", action="store_true", help="Do nothing if there are already releases (used on the live site).")

    @transaction.atomic
    def handle(self, *args, reset=False, curator="curator@drop.test", if_empty=False, **opts):
        if if_empty and Release.objects.exists():
            self.stdout.write("Sample content already present; nothing to do.")
            if curator and not User.objects.filter(email=curator.lower()).exists():
                User.objects.create_superuser(email=curator.lower())
                self.stdout.write("Created the curator account.")
            return
        rng = random.Random(14)
        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        if reset:
            Listing.objects.all().delete()
            ReleaseImage.objects.all().delete()
            Interview.objects.all().delete()
            Release.objects.all().delete()
            Maker.objects.all().delete()

        approved = dict(review_status=ReviewStatus.APPROVED, reviewed_at=now)
        artists = []
        for name, loc, style, palette, short, bio in ARTISTS:
            slug = slugify(name)
            m, _ = Maker.objects.update_or_create(slug=slug, defaults=dict(
                kind=Maker.Kind.ARTIST, name=name, location=loc, short_bio=short, bio=bio,
                website=f"https://{slug.replace('-', '')}.example", instagram=slug.replace("-", "."), **approved))
            if not m.portrait:
                face, face_desc = portrait(palette, seed=300 + len(artists))
                m.portrait.save(f"{slug}.jpg", _jpeg(face), save=False)
                m.portrait_alt = f"{name}: {face_desc}"
                m.save()
            artists.append((m, style, palette))
        presenters = []
        for name, kind, loc, short, domain in PRESENTERS:
            m, _ = Maker.objects.update_or_create(slug=slugify(name), defaults=dict(
                kind=kind, name=name, location=loc, short_bio=short, website=f"https://{domain}.example", **approved))
            presenters.append((m, domain))

        # Release schedule (days from now): upcoming, just dropped, and the archive.
        offsets = [2, 4, 6, 9, 12, 16, 21, 27, -1, -3, -6, -10, -13,
                   -24, -41, -63, -88, -120, -150, -185, -220, -260, -300, -345, -390, -430, -470, -520]
        featured_idx = [0, 1, 3, 4]  # staged in the room photographs, in this order
        self.stdout.write("Painting sample artworks…")
        for i, days in enumerate(offsets):
            artist, style, palette = artists[i % len(artists)]
            presenter, domain = presenters[i % len(presenters)] if i % 4 != 3 else (None, "studio")
            title = TITLES[i % len(TITLES)]
            slug = slugify(f"{title}-{artist.name}")
            hour = rng.choice([10, 12, 17, 18])
            release_at = (now + timedelta(days=days)).replace(hour=hour)
            if i == 0:  # something about to drop, so the wall shows the full effect
                release_at = now + timedelta(hours=5)
            elif i == 1:
                release_at = now + timedelta(hours=26)
            fmt = FORMAT_BY_STYLE.get(style, rng.choice(["print", "print", "edition"]))
            if fmt in ("object", "sculpture"):
                edition, price = rng.choice([12, 20, 30]), rng.choice([280, 420, 650, 1200])
                dims = f"{rng.randint(22, 48)} cm high"
            else:
                edition, price = rng.choice([25, 40, 50, 75, 100, 150]), rng.choice([95, 140, 180, 240, 320, 450, 600])
                dims = rng.choice(["50 × 70 cm", "42 × 59.4 cm", "60 × 80 cm", "30 × 40 cm"])
            past = days < 0
            sold_out = past and rng.random() < 0.72
            sold_out_at = release_at + timedelta(minutes=rng.choice([3, 6, 9, 14, 22, 38, 75, 190, 600, 2900])) if sold_out else None
            shop = presenter.name if presenter else f"{artist.name} studio shop"
            release, created = Release.objects.update_or_create(slug=slug, defaults=dict(
                title=title, artist=artist, presented_by=presenter, format=fmt,
                summary=f"A new {'run of objects' if fmt == 'object' else 'edition'} from {artist.name}: {artist.short_bio.split(',')[0].lower()}.",
                description=f"{title} is {artist.name}'s {'latest' if not past else 'a'} release{' with ' + presenter.name if presenter else ''}. "
                            f"{artist.short_bio}\n\nEach piece is signed and numbered by the artist.",
                medium=MEDIUM_BY_STYLE[style], dimensions=dims, edition_size=edition,
                edition_note=rng.choice(["", "Plus 5 artist's proofs", "Signed and numbered", ""]),
                price=price, currency="GBP", release_at=release_at,
                shop_name=shop, shop_url=f"https://{domain}.example/shop/{slug}",
                featured=i in featured_idx, sold_out=sold_out, sold_out_at=sold_out_at, **approved))
            if created or not release.images.exists():
                release.images.all().delete()
                orientation = "square" if fmt in ("object", "sculpture") and rng.random() < 0.3 else rng.choice(["portrait", "portrait", "landscape", "square"])
                if i in featured_idx:
                    orientation = rooms.orientation_for(featured_idx.index(i))
                img, desc = paint(style, palette, orientation, seed=1000 + i)
                if fmt not in ("object", "sculpture"):
                    img = pencil_marks(img, rng, f"{rng.randint(1, edition)}/{edition}")
                    desc += " Pencilled edition number at bottom left and the artist's signature at bottom right."
                ri = ReleaseImage(release=release, alt_text=desc, order=0)
                ri.image.save(f"{slug}.jpg", _jpeg(img), save=False)
                ri.width, ri.height = img.size
                ri.save()
                if i in featured_idx:
                    n = featured_idx.index(i)
                    if rooms.available():
                        scene, scene_desc, credit = rooms.stage(img, n)
                    else:
                        scene, scene_desc = in_room(img, random.Random(2000 + i))
                        credit = ""
                    ri3 = ReleaseImage(release=release, order=5, caption="In the room", credit=credit,
                                       alt_text=f"{title} by {artist.name}. {scene_desc}")
                    ri3.image.save(f"{slug}-room.jpg", _jpeg(scene, 86), save=False)
                    ri3.width, ri3.height = scene.size
                    ri3.save()
                if i % 3 == 0:
                    d = detail(img, rng)
                    ri2 = ReleaseImage(release=release, order=1, caption="Detail",
                                       alt_text="Close-up detail of the same work, showing the texture of the ink and paper.")
                    ri2.image.save(f"{slug}-detail.jpg", _jpeg(d), save=False)
                    ri2.width, ri2.height = d.size
                    ri2.save()

        for name, title, standfirst, quote, body in INTERVIEWS:
            maker = Maker.objects.get(name=name)
            interview, created = Interview.objects.update_or_create(slug=slugify(title), defaults=dict(
                title=title, maker=maker, standfirst=standfirst, pull_quote=quote, body="\n\n".join(body),
                published_on=(now - timedelta(days=rng.randint(3, 40))).date(), **approved))
            if created or not interview.hero:
                style, palette = next((s, p) for m, s, p in artists if m == maker)
                img, desc = paint(style, palette, "landscape", seed=5000 + len(title))
                interview.hero.save(f"{interview.slug}.jpg", _jpeg(img), save=False)
                interview.hero_alt = f"Artwork by {maker.name}: {desc}"
                interview.save()

        # Something for the review queue: a manually added release with no image
        # description yet, so the curator can see the check in action.
        pending_artist, created = Maker.objects.update_or_create(slug="cosmo-ardent", defaults=dict(
            kind=Maker.Kind.ARTIST, name="Cosmo Ardent", location="Cardiff",
            short_bio="", review_status=ReviewStatus.PENDING, curator_note="Met at the Cardiff print fair. Needs a short bio."))
        pending, _ = Release.objects.update_or_create(slug="first-light-cosmo-ardent", defaults=dict(
            title="First Light", artist=pending_artist, format="print", medium="Three-colour screenprint",
            edition_size=30, price=150, release_at=now + timedelta(days=18, hours=6),
            shop_name="Cosmo Ardent studio", shop_url="https://cosmoardent.example/shop/first-light",
            review_status=ReviewStatus.PENDING, origin=Origin.MANUAL))
        if not pending.images.exists():
            img, _ = paint("arcs", "ember", "portrait", seed=99)
            ri = ReleaseImage(release=pending, alt_text="", order=0)
            ri.image.save("first-light.jpg", _jpeg(img), save=False)
            ri.width, ri.height = img.size
            ri.save()

        # Market: new releases sold on DROP, and collector resales of past drops.
        Listing.objects.all().delete()
        upcoming = list(Release.objects.public().filter(release_at__gt=now).order_by("release_at")[:3])
        for r in upcoming:
            seller = r.presented_by
            Listing.objects.create(
                release=r, kind=Listing.Kind.NEW,
                seller_kind=seller.kind if seller else Listing.SellerKind.ARTIST,
                seller_name=seller.name if seller else r.artist.name,
                condition=Listing.Condition.NEW, asking_price=r.price, edition_number="",
                accepts_offers=False, listed_at=now, **approved)
        sold = list(Release.objects.public().filter(release_at__lte=now, sold_out=True).order_by("-release_at")[:7])
        towns = ["Leeds", "Bristol", "Glasgow", "Lisbon", "Brooklyn", "Hastings", "Copenhagen"]
        for n, r in enumerate(sold):
            markup = Decimal(str(rng.choice([1.4, 1.8, 2.2, 2.6, 3.1])))
            Listing.objects.create(
                release=r, kind=Listing.Kind.RESALE, seller_kind=Listing.SellerKind.COLLECTOR,
                seller_name=f"Private collector, {towns[n % len(towns)]}",
                edition_number=f"{rng.randint(1, r.edition_size or 10)}/{r.edition_size}" if r.edition_size else "Unique",
                condition=rng.choice([Listing.Condition.MINT, Listing.Condition.EXCELLENT, Listing.Condition.GOOD]),
                framed=rng.random() < 0.4, asking_price=(r.price * markup).quantize(Decimal("10")),
                provenance=f"Bought on release day from {r.shop_name}. Original receipt and signed certificate included.",
                listed_at=now - timedelta(days=rng.randint(1, 30)), **approved)

        if curator and not User.objects.filter(email=curator.lower()).exists():
            User.objects.create_superuser(email=curator.lower())
            self.stdout.write("Created the curator account (signs in by emailed link).")

        self.stdout.write(self.style.SUCCESS(
            f"Sample content ready: {Maker.objects.count()} makers, {Release.objects.count()} releases, "
            f"{Interview.objects.count()} interviews, {Release.objects.waiting().count()} release(s) waiting for review."))
