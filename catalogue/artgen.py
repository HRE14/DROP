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
