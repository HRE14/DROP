"""
Paints fictional sample artworks for local development, so DROP never needs
images copied from real websites. Each painter returns (image, description);
the description becomes the image's written description (alt text).
"""
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

PALETTES = {
    "ember": {"ground": ("warm cream", (240, 232, 216)), "a": ("deep oxblood", (92, 24, 32)), "b": ("burnt orange", (206, 98, 44)), "c": ("dusty pink", (222, 168, 160))},
    "tide": {"ground": ("pale grey", (228, 229, 224)), "a": ("ink blue", (24, 40, 82)), "b": ("sea green", (60, 130, 120)), "c": ("pale sand", (214, 196, 160))},
    "moss": {"ground": ("off-white", (238, 236, 226)), "a": ("moss green", (74, 92, 52)), "b": ("ochre", (196, 150, 52)), "c": ("charcoal", (44, 42, 40))},
    "dusk": {"ground": ("lilac grey", (214, 208, 220)), "a": ("violet", (88, 52, 120)), "b": ("coral", (238, 120, 96)), "c": ("midnight blue", (26, 28, 60))},
    "riso": {"ground": ("white paper", (246, 244, 238)), "a": ("fluorescent pink", (255, 72, 140)), "b": ("riso blue", (0, 120, 191)), "c": ("yellow", (255, 214, 0))},
    "clay": {"ground": ("stone", (226, 216, 200)), "a": ("terracotta", (176, 86, 58)), "b": ("bone white", (240, 236, 226)), "c": ("umber", (90, 62, 44))},
    "night": {"ground": ("near black", (22, 20, 22)), "a": ("acid green", (190, 236, 70)), "b": ("silver grey", (170, 172, 176)), "c": ("deep teal", (16, 76, 80))},
}


def _paper(img, rng, strength=10):
    """Add a fine paper grain."""
    noise = Image.effect_noise(img.size, strength).convert("RGB")
    return ImageChops.blend(img, ImageChops.multiply(img, noise.point(lambda v: 200 + v // 5)), 0.35)


def _sheet(size, ground, margin_ratio, rng):
    """A sheet of paper with a printed area inside a margin."""
    w, h = size
    m = int(min(w, h) * margin_ratio)
    return Image.new("RGB", size, ground), (m, m, w - m, h - m)


def colour_field(size, pal, rng):
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.09, rng)
    layer = Image.new("RGB", size, pal["ground"][1])
    d = ImageDraw.Draw(layer)
    keys = ["a", "b", "c"]
    rng.shuffle(keys)
    heights = [rng.uniform(0.25, 0.45) for _ in keys]
    total = sum(heights) + 0.12
    y = y0 + (y1 - y0) * 0.04
    for k, hgt in zip(keys, heights):
        band = (y1 - y0) * hgt / total
        d.rectangle([x0 + 18, y, x1 - 18, y + band], fill=pal[k][1])
        y += band + (y1 - y0) * 0.03
    layer = layer.filter(ImageFilter.GaussianBlur(min(size) * 0.012))
    img.paste(layer.crop((x0, y0, x1, y1)), (x0, y0))
    names = [pal[k][0] for k in keys]
    desc = (f"A colour-field print: three soft-edged rectangles stacked on a {pal['ground'][0]} sheet — "
            f"{names[0]} at the top, {names[1]} in the middle and {names[2]} below. Calm and glowing.")
    return _paper(img, rng), desc


def circles(size, pal, rng):
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.08, rng)
    cols, rows = rng.choice([(3, 4), (4, 5), (5, 6)])
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    first = Image.new("RGB", size, (255, 255, 255))
    second = Image.new("RGB", size, (255, 255, 255))
    d1, d2 = ImageDraw.Draw(first), ImageDraw.Draw(second)
    for i in range(cols):
        for j in range(rows):
            cx, cy = x0 + cw * (i + 0.5), y0 + ch * (j + 0.5)
            r = min(cw, ch) * rng.uniform(0.22, 0.46)
            d1.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pal["a"][1])
            off = r * 0.35
            r2 = r * rng.uniform(0.6, 1.0)
            d2.ellipse([cx - r2 + off, cy - r2 + off * 0.6, cx + r2 + off, cy + r2 + off * 0.6], fill=pal["b"][1])
    printed = ImageChops.multiply(ImageChops.multiply(img, first), second)
    desc = (f"A risograph-style grid of {cols * rows} circles in {pal['a'][0]}, each overlapped by a slightly offset "
            f"{pal['b'][0]} circle, so darker crescents form where the two inks cross. On {pal['ground'][0]} paper.")
    return _paper(printed, rng, 14), desc


def horizon(size, pal, rng):
    w, h = size
    img = Image.new("RGB", size, pal["ground"][1])
    d = ImageDraw.Draw(img)
    top, bottom = pal["c"][1], pal["ground"][1]
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[k] * (1 - t) + bottom[k] * t) for k in range(3)))
    sun_r = w * rng.uniform(0.12, 0.2)
    sx, sy = w * rng.uniform(0.3, 0.7), h * rng.uniform(0.28, 0.42)
    d.ellipse([sx - sun_r, sy - sun_r, sx + sun_r, sy + sun_r], fill=pal["b"][1])
    layers = rng.randint(3, 5)
    for n in range(layers):
        base = h * (0.55 + n * 0.1)
        amp = h * rng.uniform(0.02, 0.06)
        freq = rng.uniform(1.0, 2.6)
        phase = rng.uniform(0, math.tau)
        pts = [(x, base + amp * math.sin(freq * x / w * math.tau + phase)) for x in range(0, w + 20, 20)]
        shade = tuple(int(pal["a"][1][k] * (0.6 + 0.4 * (1 - n / layers))) for k in range(3))
        d.polygon(pts + [(w, h), (0, h)], fill=shade)
    desc = (f"A layered landscape print: a {pal['b'][0]} sun low in a sky fading from {pal['c'][0]} to "
            f"{pal['ground'][0]}, above {layers} rolling bands of {pal['a'][0]} hills that darken toward the foreground.")
    return _paper(img, rng, 8), desc


def arcs(size, pal, rng):
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.1, rng)
    d = ImageDraw.Draw(img)
    cells = 2
    cw, ch = (x1 - x0) / cells, (y1 - y0) / cells
    keys = ["a", "b", "c"]
    for i in range(cells):
        for j in range(cells):
            bx, by = x0 + i * cw, y0 + j * ch
            corner = rng.choice([(bx, by), (bx + cw, by), (bx, by + ch), (bx + cw, by + ch)])
            d.rectangle([bx, by, bx + cw, by + ch], fill=pal[rng.choice(keys)][1])
            for n, r in enumerate(sorted([cw * f for f in (1.0, 0.72, 0.44)], reverse=True)):
                d.ellipse([corner[0] - r, corner[1] - r, corner[0] + r, corner[1] + r], fill=pal[keys[(n + i + j) % 3]][1])
            # Re-clip to the cell
            cell = img.crop((int(bx), int(by), int(bx + cw), int(by + ch)))
            img.paste(cell, (int(bx), int(by)))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rectangle([x0, y0, x1, y1], fill=255)
    sheet = Image.new("RGB", img.size, pal["ground"][1])
    sheet.paste(img, (0, 0), mask)
    desc = (f"A geometric print in four squares, each holding concentric quarter-circles that sweep in from a corner, "
            f"in {pal['a'][0]}, {pal['b'][0]} and {pal['c'][0]}, framed by a wide {pal['ground'][0]} margin.")
    return _paper(sheet, rng), desc


def vessel(size, pal, rng):
    """A studio photograph of a ceramic object on a plinth."""
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    wall, floor = pal["ground"][1], tuple(max(0, c - 28) for c in pal["ground"][1])
    horizon_y = int(h * 0.68)
    for y in range(h):
        t = y / h
        col = wall if y < horizon_y else floor
        k = 1 - 0.18 * abs(t - 0.45)
        d.line([(0, y), (w, y)], fill=tuple(int(c * k) for c in col))
    cx = w / 2
    body_h = h * rng.uniform(0.36, 0.46)
    base_y = horizon_y + h * 0.04
    top_y = base_y - body_h
    belly = w * rng.uniform(0.17, 0.24)
    neck = belly * rng.uniform(0.3, 0.55)
    pts_r = []
    for i in range(61):
        t = i / 60
        prof = neck + (belly - neck) * math.sin(math.pi * min(1, t * 1.15)) ** 1.4
        if t > 0.9:
            prof *= 0.85 + (1 - t) * 1.5
        pts_r.append((cx + prof, top_y + body_h * t))
    pts_l = [(2 * cx - x, y) for x, y in reversed(pts_r)]
    shadow = Image.new("L", size, 0)
    ImageDraw.Draw(shadow).ellipse([cx - belly * 1.3, base_y - h * 0.015, cx + belly * 1.6, base_y + h * 0.03], fill=120)
    shadow = shadow.filter(ImageFilter.GaussianBlur(w * 0.02))
    img.paste((0, 0, 0), (0, 0), shadow)
    body = Image.new("RGB", size, pal["a"][1])
    shade = Image.new("L", size, 0)
    sd = ImageDraw.Draw(shade)
    for x in range(int(cx - belly), int(cx + belly)):
        t = (x - (cx - belly)) / (2 * belly)
        sd.line([(x, 0), (x, h)], fill=int(255 * (0.35 + 0.65 * math.sin(math.pi * min(1, max(0, t * 0.95 + 0.08))))))
    body = Image.composite(body, Image.new("RGB", size, tuple(int(c * 0.35) for c in pal["a"][1])), shade)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(pts_l + pts_r, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    img.paste(body, (0, 0), mask)
    glaze = Image.new("L", size, 0)
    gy = top_y + body_h * rng.uniform(0.25, 0.4)
    ImageDraw.Draw(glaze).rectangle([0, top_y, w, gy], fill=255)
    glaze = ImageChops.multiply(glaze, mask)
    img.paste(Image.new("RGB", size, pal["b"][1]), (0, 0), glaze.point(lambda v: int(v * 0.8)))
    desc = (f"A studio photograph of a hand-built ceramic vessel with a narrow neck and full belly, glazed {pal['a'][0]} "
            f"with a band of {pal['b'][0]} dripping from the rim. It stands on a {pal['ground'][0]} surface against a plain wall, "
            "lit softly from the left.")
    return _paper(img, rng, 6), desc


def cutouts(size, pal, rng):
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.07, rng)
    keys = ["a", "b", "c"]
    count = rng.randint(4, 7)
    for n in range(count):
        blob = Image.new("L", img.size, 0)
        bd = ImageDraw.Draw(blob)
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        for _ in range(7):
            r = (x1 - x0) * rng.uniform(0.05, 0.12)
            ox, oy = rng.uniform(-r, r) * 1.4, rng.uniform(-r, r) * 1.4
            bd.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=255)
        blob = blob.filter(ImageFilter.GaussianBlur(14)).point(lambda v: 255 if v > 128 else 0)
        clip = Image.new("L", img.size, 0)
        ImageDraw.Draw(clip).rectangle([x0, y0, x1, y1], fill=255)
        img.paste(pal[keys[n % 3]][1], (0, 0), ImageChops.multiply(blob, clip))
    desc = (f"Paper cut-out shapes: {count} rounded, leaf-like forms in {pal['a'][0]}, {pal['b'][0]} and {pal['c'][0]} "
            f"scattered and overlapping across a {pal['ground'][0]} sheet, with a playful, hand-cut feel.")
    return _paper(img, rng, 9), desc


def stripes(size, pal, rng):
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.09, rng)
    d = ImageDraw.Draw(img)
    x = x0
    keys = ["a", "b", "c", "ground"]
    n = 0
    while x < x1:
        wdt = (x1 - x0) * rng.choice([0.02, 0.035, 0.06, 0.11])
        d.rectangle([x, y0, min(x + wdt, x1), y1], fill=pal[keys[n % 4]][1])
        x += wdt
        n += 1
    desc = (f"A hard-edged print of {n} vertical stripes of varying widths, alternating {pal['a'][0]}, {pal['b'][0]}, "
            f"{pal['c'][0]} and {pal['ground'][0]}, like a woven textile seen up close.")
    return _paper(img, rng), desc


def detail(img, rng):
    """A close crop, used as a second 'detail' image."""
    w, h = img.size
    cw, ch = int(w * 0.45), int(h * 0.45)
    x, y = rng.randint(int(w * 0.1), w - cw - int(w * 0.1)), rng.randint(int(h * 0.1), h - ch - int(h * 0.1))
    return img.crop((x, y, x + cw, y + ch)).resize((int(w * 0.8), int(w * 0.8 * ch / cw)), Image.LANCZOS)


PAINTERS = {
    "colour_field": colour_field,
    "circles": circles,
    "horizon": horizon,
    "arcs": arcs,
    "vessel": vessel,
    "cutouts": cutouts,
    "stripes": stripes,
}

SIZES = {"portrait": (1200, 1500), "landscape": (1500, 1100), "square": (1300, 1300)}


def paint(style, palette, orientation, seed):
    rng = random.Random(seed)
    return PAINTERS[style](SIZES[orientation], PALETTES[palette], rng)


# --- Staging: show a work framed in a room, like a gallery photograph -----------
ROOMS = [
    {"name": "a warm limewashed wall", "wall": (214, 202, 182), "floor": (120, 92, 66), "frame": (36, 32, 28)},
    {"name": "a pale grey wall", "wall": (226, 225, 221), "floor": (164, 150, 132), "frame": (198, 172, 132)},
    {"name": "a deep charcoal wall", "wall": (58, 55, 52), "floor": (96, 80, 64), "frame": (20, 18, 17)},
    {"name": "a soft sand wall", "wall": (201, 188, 158), "floor": (70, 58, 48), "frame": (240, 236, 228)},
]


def in_room(art, rng, size=(1800, 1200)):
    """Return (scene, description) with `art` framed on a lit wall above a sideboard."""
    w, h = size
    room = rng.choice(ROOMS)
    scene = Image.new("RGB", size, room["wall"])
    d = ImageDraw.Draw(scene)
    # Wall falls off into shadow at the edges.
    for x in range(w):
        k = 0.78 + 0.22 * math.sin(math.pi * x / w)
        d.line([(x, 0), (x, h)], fill=tuple(int(c * k) for c in room["wall"]))
    # Window light: a soft diagonal shaft across the wall.
    light = Image.new("L", size, 0)
    x0 = rng.uniform(0.05, 0.35) * w
    ImageDraw.Draw(light).polygon([(x0, 0), (x0 + w * 0.32, 0), (x0 + w * 0.62, h), (x0 + w * 0.3, h)], fill=70)
    light = light.filter(ImageFilter.GaussianBlur(w * 0.05))
    scene.paste((255, 246, 228), (0, 0), light)
    # Sideboard and floor.
    board_top = int(h * 0.78)
    d = ImageDraw.Draw(scene)
    d.rectangle([0, int(h * 0.93), w, h], fill=tuple(int(c * 0.8) for c in room["floor"]))
    bx0, bx1 = int(w * 0.18), int(w * 0.82)
    d.rectangle([bx0, board_top, bx1, int(h * 0.93)], fill=room["floor"])
    d.rectangle([bx0, board_top, bx1, board_top + 10], fill=tuple(min(255, int(c * 1.25)) for c in room["floor"]))
    # The framed work, scaled to sit above the sideboard.
    max_h, max_w = h * 0.56, w * 0.42
    scale = min(max_h / art.height, max_w / art.width)
    aw, ah = int(art.width * scale), int(art.height * scale)
    mat, frame = int(min(aw, ah) * 0.07), 14
    fw, fh = aw + 2 * (mat + frame), ah + 2 * (mat + frame)
    fx, fy = (w - fw) // 2, int(board_top - fh - h * 0.07)
    shadow = Image.new("L", size, 0)
    ImageDraw.Draw(shadow).rectangle([fx + 18, fy + 26, fx + fw + 18, fy + fh + 26], fill=150)
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    scene.paste((0, 0, 0), (0, 0), shadow)
    d = ImageDraw.Draw(scene)
    d.rectangle([fx, fy, fx + fw, fy + fh], fill=room["frame"])
    d.rectangle([fx + frame, fy + frame, fx + fw - frame, fy + fh - frame], fill=(246, 244, 238))
    scene.paste(art.resize((aw, ah), Image.LANCZOS), (fx + frame + mat, fy + frame + mat))
    # A couple of objects on the sideboard.
    vx = int(bx1 - w * 0.09)
    vh, vw = int(h * 0.15), int(w * 0.03)
    d.ellipse([vx - vw, board_top - vh * 0.75, vx + vw, board_top], fill=(70, 60, 52))
    d.rectangle([vx - vw * 0.35, board_top - vh, vx + vw * 0.35, board_top - vh * 0.6], fill=(70, 60, 52))
    stack_x = int(bx0 + w * 0.05)
    for n, col in enumerate([(160, 64, 48), (226, 220, 206), (44, 60, 84)]):
        d.rectangle([stack_x - n * 6, board_top - 22 * (n + 1), stack_x + 170 - n * 10, board_top - 22 * n], fill=col)
    scene = _paper(scene, rng, 6)
    desc = (f"The work shown framed, with a white mount, on {room['name']}, lit by soft window light, "
            "above a low wooden sideboard with a stack of books and a dark ceramic vase.")
    return scene, desc


def pencil_marks(img, rng, edition_text):
    """Add a pencilled edition number (left) and signature (right) in the bottom margin."""
    from PIL import ImageFont

    w, h = img.size
    corner = img.getpixel((int(w * 0.5), int(h * 0.975)))
    if not (min(corner) > 200 and max(corner) - min(corner) < 40):
        # Full-bleed image: print it on a sheet with a deeper bottom margin.
        m = int(w * 0.07)
        sheet = Image.new("RGB", (w + 2 * m, h + m + int(m * 1.6)), (244, 241, 233))
        sheet.paste(img, (m, m))
        img = _paper(sheet.resize((w, int(w * sheet.height / sheet.width))), rng, 6)
        w, h = img.size
    else:
        img = img.copy()
    d = ImageDraw.Draw(img)
    pencil = (118, 112, 104)
    y = int(h * 0.955)
    try:
        font = ImageFont.load_default(size=max(14, w // 60))
    except TypeError:  # older Pillow
        font = ImageFont.load_default()
    d.text((int(w * 0.1), y - w // 90), edition_text, fill=pencil, font=font)
    # A loose, looping signature.
    x = w * rng.uniform(0.66, 0.72)
    pts = []
    fx, fy = rng.uniform(5, 8), rng.uniform(3, 5)
    for i in range(120):
        t = i / 119
        pts.append((x + t * w * 0.18 + math.sin(t * math.tau * fx) * w * 0.008,
                    y + math.cos(t * math.tau * fy) * h * 0.006 - t * h * 0.004))
    d.line(pts, fill=pencil, width=max(2, w // 600), joint="curve")
    d.line([(x + w * 0.02, y + h * 0.012), (x + w * 0.21, y + h * 0.008)], fill=pencil, width=1)
    return img


# --- Placeholder portraits for FICTIONAL artists -----------------------------
# Stylised, featureless head-and-shoulders silhouettes lit like a studio shot.
# They are clearly illustrations, never imitations of real people. Replace with
# real headshots (supplied by the artist, with permission) before launch.
HAIR_STYLES = ["bun", "long", "short", "curls", "crop", "ponytail"]


def _spline(points, steps=14):
    """Catmull-Rom curve through closed points, for smooth paper-cut outlines."""
    out = []
    n = len(points)
    for i in range(n):
        p0, p1, p2, p3 = points[i - 1], points[i], points[(i + 1) % n], points[(i + 2) % n]
        for t in (j / steps for j in range(steps)):
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    return out


def portrait(palette, seed, size=(1000, 1250)):
    """A cut-paper profile silhouette (the classic portrait form) on the artist's colour."""
    rng = random.Random(seed)
    pal = PALETTES[palette]
    w, h = size
    bg = max((pal[k][1] for k in ("a", "b", "c")), key=lambda c: (max(c) - min(c)) + sum(c) / 6)
    img = Image.new("RGB", size, bg)
    glow = Image.new("L", size, 0)
    ImageDraw.Draw(glow).ellipse([w * 0.05, h * 0.02, w * 1.05, h * 0.8], fill=105)
    img.paste(tuple(min(255, c + 45) for c in bg), (0, 0), glow.filter(ImageFilter.GaussianBlur(w * 0.14)))

    j = lambda a=0.025: rng.uniform(-a, a)  # noqa: E731 — small feature variations
    nose = rng.uniform(0.03, 0.09)
    # The profile, facing right, in head-height units (0,0 = top of head).
    pts = [
        (-0.47, 0.86), (-0.56, 0.48 + j()), (-0.42, 0.10), (-0.08, -0.03), (0.24, 0.06 + j()),
        (0.37 + j(0.02), 0.27), (0.39, 0.36), (0.40 + nose * 0.4, 0.45), (0.44 + nose, 0.56 + j(0.015)),
        (0.39, 0.61), (0.41 + j(0.015), 0.68), (0.37, 0.72), (0.40 + j(0.015), 0.76), (0.34, 0.82),
        (0.36 + j(0.02), 0.90), (0.17, 0.98), (0.11, 1.12), (0.14, 1.36), (0.62, 1.62), (0.95, 2.4),
        (-1.25, 2.4), (-0.92, 1.66), (-0.36, 1.32), (-0.40, 1.02),
    ]
    H = h * 0.36
    ox, oy = w * rng.uniform(0.46, 0.52), h * 0.16
    outline = _spline([(ox + x * H, oy + y * H) for x, y in pts])
    mask = Image.new("L", size, 0)
    m = ImageDraw.Draw(mask)
    m.polygon(outline, fill=255)
    style = rng.choice(HAIR_STYLES)
    hx, hy = ox - 0.2 * H, oy + 0.35 * H
    if style == "bun":
        m.ellipse([ox - 0.78 * H, oy + 0.02 * H, ox - 0.36 * H, oy + 0.42 * H], fill=255)
    elif style == "ponytail":
        tail = _spline([(ox - 0.5 * H, oy + 0.3 * H), (ox - 0.9 * H, oy + 0.55 * H), (ox - 0.85 * H, oy + 1.2 * H),
                        (ox - 0.62 * H, oy + 0.75 * H), (ox - 0.45 * H, oy + 0.5 * H)], 10)
        m.polygon(tail, fill=255)
    elif style == "long":
        m.polygon(_spline([(ox - 0.1 * H, oy - 0.04 * H), (ox - 0.62 * H, oy + 0.25 * H), (ox - 0.7 * H, oy + 1.2 * H),
                           (ox - 0.3 * H, oy + 1.45 * H), (ox - 0.2 * H, oy + 0.6 * H)], 10), fill=255)
    elif style == "curls":
        for _ in range(30):
            r = H * rng.uniform(0.1, 0.16)
            a = rng.uniform(math.pi * 0.85, math.pi * 1.95)
            rx, ry = hx + math.cos(a) * H * 0.42, hy + math.sin(a) * H * 0.42
            m.ellipse([rx - r, ry - r, rx + r, ry + r], fill=255)
    elif style == "short":
        m.ellipse([ox - 0.6 * H, oy - 0.07 * H, ox + 0.3 * H, oy + 0.62 * H], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    img.paste((22, 20, 19), (0, 0), mask)
    # A thin rim of light along the face, as if lit from the front.
    edge = ImageChops.subtract(mask, ImageChops.offset(mask, -7, 2)).filter(ImageFilter.GaussianBlur(4))
    img.paste(tuple(min(255, c + 60) for c in bg), (0, 0), edge.point(lambda v: int(v * 0.7)))
    img = _paper(img, rng, 7)
    hair_word = {"short": "short", "bun": "a bun", "long": "long", "curls": "curly", "crop": "close-cropped", "ponytail": "a ponytail"}[style]
    colour = next(pal[k][0] for k in ("a", "b", "c") if pal[k][1] == bg)
    hair_phrase = f"with {hair_word} hair" if style not in ("bun", "ponytail") else f"with hair in {hair_word}"
    desc = (f"Illustrated placeholder portrait: a cut-paper style profile silhouette facing right, {hair_phrase}, "
            f"in near-black against a {colour} backdrop.")
    return img, desc


# --- Contemporary styles ------------------------------------------------------
def _font(size):
    from PIL import ImageFont

    for path in ("/System/Library/Fonts/Supplemental/Arial Black.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def aura(size, pal, rng):
    """Soft airbrushed colour field: large blurred blooms melting into each other."""
    w, h = size
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.075, rng)
    field = Image.new("RGB", (x1 - x0, y1 - y0), pal["c"][1])
    fw, fh = field.size
    for key in ("a", "b", "c", "a", "b"):
        layer = Image.new("L", field.size, 0)
        cx, cy = rng.uniform(0, fw), rng.uniform(0, fh)
        r = rng.uniform(0.35, 0.6) * max(fw, fh)
        ImageDraw.Draw(layer).ellipse([cx - r, cy - r, cx + r, cy + r], fill=rng.randint(150, 230))
        layer = layer.filter(ImageFilter.GaussianBlur(r * 0.45))
        field.paste(pal[key][1], (0, 0), layer)
    field = field.filter(ImageFilter.GaussianBlur(6))
    img.paste(field, (x0, y0))
    desc = (f"An airbrushed colour field: soft, glowing blooms of {pal['a'][0]}, {pal['b'][0]} and {pal['c'][0]} "
            f"melting into one another, printed with a narrow {pal['ground'][0]} border.")
    return _paper(img, rng, 12), desc


def gestural(size, pal, rng):
    """Loose, layered brushstrokes with visible bristle marks."""
    w, h = size
    img = Image.new("RGB", size, pal["ground"][1])
    keys = ["a", "b", "c", "a"]
    for n in range(rng.randint(26, 40)):
        col = pal[rng.choice(keys)][1]
        layer = Image.new("L", size, 0)
        d = ImageDraw.Draw(layer)
        x, y = rng.uniform(-0.1, 1.0) * w, rng.uniform(0.05, 0.95) * h
        ang = rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.3 else 0)
        length, width = rng.uniform(0.25, 0.7) * w, rng.uniform(0.03, 0.09) * w
        steps = 40
        bend = rng.uniform(-0.8, 0.8)
        for s in range(steps):
            t = s / steps
            a = ang + bend * t
            px, py = x + math.cos(a) * length * t, y + math.sin(a) * length * t
            r = width * (0.6 + 0.4 * math.sin(math.pi * t))
            d.ellipse([px - r, py - r * 0.7, px + r, py + r * 0.7], fill=rng.randint(170, 235))
        # bristle texture: streaks that thin the paint
        tex = Image.effect_noise(size, 60).filter(ImageFilter.BoxBlur(1)).rotate(math.degrees(-ang), expand=False)
        layer = ImageChops.multiply(layer, tex.point(lambda v: 120 + v // 2))
        img.paste(col, (0, 0), layer.filter(ImageFilter.GaussianBlur(1.2)))
    names = f"{pal['a'][0]}, {pal['b'][0]} and {pal['c'][0]}"
    desc = (f"A gestural painting: loose, overlapping brushstrokes of {names} sweep across a {pal['ground'][0]} ground, "
            "with dry-brush streaks where the paint thins.")
    return _paper(img, rng, 10), desc


def halftone(size, pal, rng):
    """Risograph halftone: two overprinted inks in graded dot screens."""
    w, h = size
    img, (x0, y0, x1, y1) = _sheet(size, (246, 244, 238), 0.08, rng)
    for key, off in (("a", (0, 0)), ("b", (rng.randint(6, 14), rng.randint(-8, 8)))):
        ink = Image.new("RGB", size, (255, 255, 255))
        d = ImageDraw.Draw(ink)
        cell = rng.choice([16, 20, 24])
        shape = rng.choice(["circle", "arch", "slab"])
        cx, cy = rng.uniform(x0 + (x1 - x0) * 0.25, x1 - (x1 - x0) * 0.25), rng.uniform(y0 + (y1 - y0) * 0.3, y1 - (y1 - y0) * 0.3)
        R = (x1 - x0) * rng.uniform(0.32, 0.45)
        for gy in range(y0, y1, cell):
            for gx in range(x0, x1, cell):
                px, py = gx + cell / 2 + off[0], gy + cell / 2 + off[1]
                if shape == "circle":
                    inside = math.hypot(px - cx, py - cy) < R
                    t = 1 - math.hypot(px - cx, py - cy) / R
                elif shape == "arch":
                    inside = abs(px - cx) < R * 0.7 and (py > cy or math.hypot(px - cx, py - cy) < R * 0.7) and py < y1 - cell
                    t = (py - (cy - R * 0.7)) / (y1 - (cy - R * 0.7))
                else:
                    inside = (y0 + (y1 - y0) * 0.15) < py < (y0 + (y1 - y0) * 0.85) and abs(px - cx) < R * 0.6
                    t = (px - (cx - R * 0.6)) / (R * 1.2)
                if inside:
                    rr = cell * 0.5 * max(0.12, min(1.0, 0.2 + t))
                    d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=pal[key][1])
        img = ImageChops.multiply(img, ink)
    desc = (f"A two-colour risograph print: graded halftone dots in {pal['a'][0]} and {pal['b'][0]} form overlapping shapes, "
            "slightly out of register, so a darker third colour appears where the inks cross.")
    return _paper(img, rng, 14), desc


def line_drawing(size, pal, rng):
    """A continuous single-line drawing of a face in profile, over flat colour shapes."""
    w, h = size
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.09, rng)
    d = ImageDraw.Draw(img)
    for key in ("b", "c"):
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = (x1 - x0) * rng.uniform(0.18, 0.3)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pal[key][1])
    # a looping profile line, drawn as one smooth path
    cxx, cyy, s = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 0.32
    face = [(-0.2, -1.0), (0.35, -0.85), (0.55, -0.35), (0.48, -0.1), (0.72, 0.1), (0.5, 0.22), (0.55, 0.38),
            (0.42, 0.5), (0.5, 0.62), (0.3, 0.85), (-0.05, 0.95), (-0.3, 1.3), (-0.5, 0.6), (-0.7, 0.0),
            (-0.55, -0.6), (-0.1, -0.35), (0.1, -0.5), (-0.15, -0.7)]
    pts = [(cxx + (x + rng.uniform(-0.03, 0.03)) * s, cyy + (y + rng.uniform(-0.03, 0.03)) * s) for x, y in face]
    path = _spline(pts, 18)
    d.line(path + [path[0]], fill=pal["a"][1], width=max(5, w // 160), joint="curve")
    desc = (f"A continuous single-line drawing of a face in profile in {pal['a'][0]}, looping over two flat circles "
            f"of {pal['b'][0]} and {pal['c'][0]} on {pal['ground'][0]} paper.")
    return _paper(img, rng, 9), desc


PHRASES = [("STAY", "WITH", "THE", "LIGHT"), ("NOT", "YET", "GONE"), ("SLOW", "LOOKING"), ("HERE", "FOR", "NOW"),
           ("EVERY", "THING", "AT", "ONCE"), ("KEEP", "THIS")]


def text_print(size, pal, rng):
    """A bold text-based screenprint: a short phrase stacked edge to edge."""
    w, h = size
    img, (x0, y0, x1, y1) = _sheet(size, pal["ground"][1], 0.08, rng)
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y1], fill=pal["a"][1])
    words = rng.choice(PHRASES)
    lh = (y1 - y0) / len(words)
    for n, word in enumerate(words):
        fs = int(lh * 0.92)
        f = _font(fs)
        while d.textlength(word, font=f) > (x1 - x0) * 0.9 and fs > 20:
            fs -= 6
            f = _font(fs)
        tw = d.textlength(word, font=f)
        tx, ty = x0 + ((x1 - x0) - tw) / 2, y0 + n * lh + (lh - fs) / 2 - fs * 0.08
        off = rng.randint(3, 9)
        d.text((tx + off, ty + off), word, font=f, fill=pal["c"][1])
        d.text((tx, ty), word, font=f, fill=pal["b"][1])
    desc = (f"A text-based screenprint: the words “{' '.join(words)}” stacked in heavy capitals in {pal['b'][0]}, "
            f"with a slightly offset {pal['c'][0]} shadow, on a solid {pal['a'][0]} ground.")
    return _paper(img, rng, 10), desc


def sculpture(size, pal, rng):
    """A glossy, organic sculptural object on a plinth, studio-lit."""
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    wall = pal["ground"][1]
    for y in range(h):
        k = 0.82 + 0.18 * (1 - abs(y / h - 0.4))
        d.line([(0, y), (w, y)], fill=tuple(int(c * k) for c in wall))
    plinth_top = int(h * 0.7)
    d.rectangle([w * 0.2, plinth_top, w * 0.8, h], fill=tuple(int(c * 0.9) for c in wall))
    d.rectangle([w * 0.2, plinth_top, w * 0.8, plinth_top + 6], fill=tuple(min(255, int(c * 1.05)) for c in wall))
    # the form: a few merged blobs
    mask = Image.new("L", size, 0)
    m = ImageDraw.Draw(mask)
    cx, base = w * 0.5, plinth_top
    for _ in range(rng.randint(4, 6)):
        r = w * rng.uniform(0.08, 0.16)
        bx, by = cx + rng.uniform(-0.12, 0.12) * w, base - r - rng.uniform(0, 0.32) * h
        m.ellipse([bx - r, by - r, bx + r, by + r], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(w * 0.03)).point(lambda v: 255 if v > 110 else 0)
    shadow = mask.filter(ImageFilter.GaussianBlur(w * 0.03)).point(lambda v: int(v * 0.5))
    img.paste((0, 0, 0), (int(w * 0.03), int(h * 0.01)), shadow)
    body = Image.new("RGB", size, pal["a"][1])
    shade = Image.new("L", size, 0)
    sd = ImageDraw.Draw(shade)
    for x in range(w):
        t = x / w
        sd.line([(x, 0), (x, h)], fill=int(255 * (0.45 + 0.55 * math.cos((t - 0.38) * math.pi * 1.3) ** 2)))
    dark = tuple(int(c * 0.35) for c in pal["a"][1])
    img.paste(Image.composite(body, Image.new("RGB", size, dark), shade), (0, 0), mask)
    # specular highlight
    hl = Image.new("L", size, 0)
    hx, hy = cx - w * 0.07, base - h * 0.32
    ImageDraw.Draw(hl).ellipse([hx - w * 0.03, hy - h * 0.06, hx + w * 0.03, hy + h * 0.06], fill=200)
    hl = ImageChops.multiply(hl.filter(ImageFilter.GaussianBlur(w * 0.015)), mask)
    img.paste((255, 255, 255), (0, 0), hl)
    desc = (f"A studio photograph of a glossy, organic sculpture in {pal['a'][0]}: swelling, rounded forms that "
            f"merge into one another, standing on a plinth against a {pal['ground'][0]} wall, with a bright highlight on its surface.")
    return _paper(img, rng, 5), desc


PAINTERS.update({
    "aura": aura, "gestural": gestural, "halftone": halftone,
    "line": line_drawing, "text": text_print, "sculpture": sculpture,
})
