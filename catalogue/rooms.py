"""
Stage DROP's sample artworks in real room photographs, as one consistent set.

The room photos live in static/rooms/ (free under the Unsplash Licence, see
static/rooms/CREDITS.md). Each room is cropped to the same 16:10 shape with the
artwork right of centre, given the same colour grade, vignette and grain, and
the artwork picks up the light of the frame it replaces.

If the photos aren't present, callers fall back to the drawn rooms in artgen.
"""
import random
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOM_DIR = Path(settings.BASE_DIR) / "static" / "rooms"
OUT_SIZE = (1920, 1200)  # 16:10, the shape of most laptop screens

# Coordinates are in the original 2400px-wide photos.
# "quad": the picture area to replace (TL, TR, BR, BL); "hang": a frame we add.
ROOMS = [
    {
        "file": "d-gallery-bench.jpg", "credit": "Sunguk Kim / Unsplash",
        "name": "a spotlit gallery wall above a low grey bench",
        "orientation": "portrait",
        "hang": (1410, 400, 1995, 1131),        # x0, y0, x1, y1 of the frame
        "crop": (0, 250, 2400, 1750), "mirror": False,
    },
    {
        "file": "b-concrete-wall.jpg", "credit": "@mahmoud_azmy / Unsplash",
        "name": "a polished concrete wall above a pale sofa",
        "orientation": "square",
        "quad": [(1598, 426), (2326, 426), (2330, 1142), (1602, 1142)],
        "fill": "canvas",
        "crop": (900, 300, 2400, 1238), "mirror": False,
    },
    {
        "file": "c-lit-wall.jpg", "credit": "@dawningon / Unsplash",
        "name": "a softly sunlit wall beside linen curtains",
        "orientation": "square",
        "quad": [(552, 128), (1394, 292), (1394, 1174), (542, 1190)],
        "fill": "canvas",
        "crop": (0, 0, 2400, 1500), "mirror": True,
    },
    {
        "file": "a-white-sofa.jpg", "credit": "@alextyson195 / Unsplash",
        "name": "a calm living room with a white sofa between two lamps",
        "orientation": "landscape",
        "quad": [(893, 179), (1569, 165), (1569, 617), (895, 623)],
        "fill": "mount",
        "crop": (300, 0, 1900, 1000), "mirror": False,
    },
]


def available():
    return all((ROOM_DIR / r["file"]).exists() for r in ROOMS)


# --- geometry ---------------------------------------------------------------
def _solve(a, b):
    """Solve a small linear system (Gaussian elimination, no numpy needed)."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def _perspective_coeffs(dst, src):
    """Coefficients for Image.transform: maps output (dst quad) back to input (src)."""
    a, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return _solve(a, b)


def _fit(art, size, fill):
    """Place the artwork on a panel of `size` without cropping it."""
    w, h = size
    corner = art.getpixel((4, art.height - 4))
    bg = (247, 245, 240) if fill == "mount" else corner
    panel = Image.new("RGB", size, bg)
    margin = 0.1 if fill == "mount" else 0.0
    box_w, box_h = int(w * (1 - 2 * margin)), int(h * (1 - 2 * margin))
    scale = min(box_w / art.width, box_h / art.height)
    a = art.resize((max(1, int(art.width * scale)), max(1, int(art.height * scale))), Image.LANCZOS)
    panel.paste(a, ((w - a.width) // 2, (h - a.height) // 2))
    if fill == "mount":  # the thin bevel of a window mount
        d = ImageDraw.Draw(panel)
        x0, y0 = (w - a.width) // 2, (h - a.height) // 2
        d.rectangle([x0 - 3, y0 - 3, x0 + a.width + 2, y0 + a.height + 2], outline=(226, 222, 214), width=3)
    return panel


def _light_map(room, quad, blur=45):
    """The light falling on the original picture, smoothed, as a 0–255 multiplier."""
    g = room.convert("L").filter(ImageFilter.GaussianBlur(blur))
    mask = Image.new("L", room.size, 0)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    lo, hi = ImageChops.multiply(g, mask).getextrema()
    hi = max(hi, 1)
    return g.point(lambda v: max(0, min(255, int(110 + 145 * v / hi))))


def _place_in_quad(room, art, quad, fill):
    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
    w = int(max(xs) - min(xs)); h = int(max(ys) - min(ys))
    panel = _fit(art, (w * 2, h * 2), fill)           # render large, warp down
    src = [(0, 0), (panel.width, 0), (panel.width, panel.height), (0, panel.height)]
    warped = panel.transform(room.size, Image.PERSPECTIVE, _perspective_coeffs(quad, src), Image.BICUBIC)
    light = _light_map(room, quad)
    lit = ImageChops.multiply(warped, Image.merge("RGB", [light] * 3))
    lit = Image.blend(warped, lit, 0.75)
    mask = Image.new("L", room.size, 0)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    room.paste(lit, (0, 0), mask.filter(ImageFilter.GaussianBlur(0.8)))
    return room


def _hang(room, art, box):
    """Hang a framed work on a bare wall, lit by the wall's own spotlights."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    frame, inner = 12, _fit(art, (bw - 24, bh - 24), "canvas")
    shadow = Image.new("L", room.size, 0)
    ImageDraw.Draw(shadow).rectangle([x0 + 8, y0 + 30, x1 + 8, y1 + 34], fill=170)
    room.paste((0, 0, 0), (0, 0), shadow.filter(ImageFilter.GaussianBlur(28)))
    piece = Image.new("RGB", (bw, bh), (24, 22, 21))
    piece.paste(inner, (frame, frame))
    quad = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    light = _light_map(room, quad, blur=60).crop(box)
    lit = Image.blend(piece, ImageChops.multiply(piece, Image.merge("RGB", [light] * 3)), 0.7)
    room.paste(lit, (x0, y0))
    return room


# --- the shared grade ---------------------------------------------------------
def _grade(img, seed):
    img = ImageEnhance.Color(img).enhance(0.78)
    img = ImageEnhance.Contrast(img).enhance(1.06)
    r, g, b = img.split()
    img = Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.04 + 5))), g.point(lambda v: min(255, int(v * 1.01 + 1))), b.point(lambda v: int(v * 0.93))))
    # Match overall brightness across the set.
    mean = sum(ImageOps.grayscale(img).resize((64, 32)).getdata()) / (64 * 32)
    img = ImageEnhance.Brightness(img).enhance(max(0.75, min(1.25, 150 / max(mean, 1))))
    # Soft vignette.
    w, h = img.size
    v = Image.new("L", (w // 4, h // 4), 0)
    ImageDraw.Draw(v).ellipse([-w // 16, -h // 10, w // 4 + w // 16, h // 4 + h // 10], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(w // 24)).resize((w, h))
    img = Image.composite(img, ImageEnhance.Brightness(img).enhance(0.62), v)
    # Fine, even grain.
    noise = Image.effect_noise((w, h), 9).point(lambda n: 128 + (n - 128) // 2)
    img = ImageChops.add(img, Image.merge("RGB", [noise] * 3), scale=1.0, offset=-128)
    return img


def stage(art, index, seed=0):
    """Return (scene, description, credit) with `art` staged in room number `index`."""
    room_def = ROOMS[index % len(ROOMS)]
    room = Image.open(ROOM_DIR / room_def["file"]).convert("RGB")
    art = art.convert("RGB")
    if room_def["mirror"]:
        art = ImageOps.mirror(art)  # so it reads the right way round once the room is flipped
    if "quad" in room_def:
        room = _place_in_quad(room, art, room_def["quad"], room_def["fill"])
    else:
        room = _hang(room, art, room_def["hang"])
    room = room.crop(room_def["crop"])
    if room_def["mirror"]:
        room = ImageOps.mirror(room)
    room = room.resize(OUT_SIZE, Image.LANCZOS)
    scene = _grade(room, seed)
    desc = f"The work shown on {room_def['name']}."
    return scene, desc, room_def["credit"]


def orientation_for(index):
    return ROOMS[index % len(ROOMS)]["orientation"]
