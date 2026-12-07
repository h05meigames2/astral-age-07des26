#!/usr/bin/env python3
"""Astral Age — pilot video generator (make.fun bounty
u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

Renders a 60 s vertical (720x1280, 24 fps) 80s New Age space-magic fantasy
video, entirely procedurally: nebula skies, chrome geometry, glowing sigils,
synthwave sun, and one original hooded traveller who opens and closes the
pilot. No borrowed assets: every pixel is computed here with numpy + PIL.

Usage: python3 render.py | ffmpeg -f rawvideo -pix_fmt rgb24 -s 720x1280 \
  -r 24 -i - -i audio.wav -c:v libx264 -preset medium -crf 20 \
  -pix_fmt yuv420p -c:a aac -b:a 128k -shortest -movflags +faststart video.mp4
Frames are written as raw RGB24 to stdout.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 24
DUR = 60
N_SHOTS = 8
SHOT_LEN = DUR / N_SHOTS  # 7.5 s
N_FRAMES = DUR * FPS

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


# ---------------------------------------------------------------- helpers
def vgrad(w, h, stops):
    """Vertical gradient RGB image. stops: [(pos0-1, (r,g,b)), ...]."""
    ys = np.linspace(0, 1, h)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        xs = [s[0] for s in stops]
        vs = [s[1][c] for s in stops]
        arr[:, :, c] = np.interp(ys, xs, vs)[:, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def chrome_grad(w, h):
    """Horizontal-banded chrome gradient (cool metal)."""
    stops = [
        (0.00, (28, 34, 52)), (0.18, (210, 225, 245)), (0.32, (70, 84, 112)),
        (0.50, (245, 250, 255)), (0.64, (96, 110, 138)), (0.80, (225, 238, 252)),
        (1.00, (40, 48, 70)),
    ]
    return vgrad(w, h, stops)


def fill_poly(img, points, fill_img):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    img.paste(fill_img, (0, 0), mask)


def glow_layer(size, draw_fn, blur=8):
    """Draw shapes in bright colours on black, blur -> additive glow canvas."""
    layer = Image.new("RGB", size, (0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def nebula(seed, palette, dark=(6, 4, 16)):
    """Soft procedural nebula at half res, upscaled. palette: list of RGB 0-1."""
    rng = np.random.default_rng(seed)
    sw, sh = W // 2, H // 2
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    img = np.zeros((sh, sw, 3), dtype=np.float32)
    img += np.array(dark, dtype=np.float32)[None, None, :] / 255.0
    # deep vertical falloff
    img += (np.linspace(0.10, 0.0, sh)[:, None, None]
            * np.array([0.4, 0.3, 0.9], dtype=np.float32)[None, None, :])
    for _ in range(36):
        cx, cy = rng.uniform(0, sw), rng.uniform(0, sh)
        sig = rng.uniform(28, 150)
        amp = rng.uniform(0.06, 0.30)
        col = np.array(palette[rng.integers(len(palette))], dtype=np.float32)
        g = amp * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sig * sig)))
        img += g[:, :, None] * col[None, None, :]
    # diagonal milky band
    band = np.exp(-(((xx * 0.6 + yy * 0.8) - sh * 0.55) ** 2) / (2 * 90.0 ** 2))
    img += (band * 0.10)[:, :, None] * np.array([0.75, 0.6, 1.0], dtype=np.float32)
    # vignette
    dx = (xx / sw - 0.5) * 2
    dy = (yy / sh - 0.5) * 2
    vig = 1.0 - 0.42 * np.clip(dx * dx + dy * dy, 0, 1)
    img *= vig[:, :, None]
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")
    return out.resize((W, H), Image.BICUBIC)


def make_stars(seed, n=240):
    rng = np.random.default_rng(seed)
    stars = []
    for _ in range(n):
        stars.append((
            float(rng.uniform(0, W)), float(rng.uniform(0, H)),
            float(rng.uniform(0.6, 2.1)), float(rng.uniform(0.35, 1.0)),
            float(rng.uniform(0, 6.28)), float(rng.uniform(0.6, 2.4)),
            tuple(int(v) for v in rng.choice(
                [(255, 255, 255), (200, 220, 255), (255, 230, 200),
                 (230, 200, 255)])),
        ))
    return stars


def draw_stars(img, stars, t):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for (x, y, r, b, ph, sp, col) in stars:
        a = b * (0.55 + 0.45 * math.sin(t * sp + ph))
        if a < 0.12:
            continue
        ai = int(255 * min(1.0, a))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (ai,))
        if r > 1.5 and a > 0.75:  # cross sparkle on the brightest
            d.line([x - r * 3, y, x + r * 3, y], fill=col + (ai // 2,), width=1)
            d.line([x, y - r * 3, x, y + r * 3], fill=col + (ai // 2,), width=1)
    img.alpha_composite(layer)


def sigil_layer(size, color, seed, spokes=12):
    """Glowing magic circle: rings, spokes, triangles, runic ticks."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = size // 2
    r = size // 2 - 6
    d.ellipse([c - r, c - r, c + r, c + r], outline=color + (255,), width=5)
    d.ellipse([c - r * 0.82, c - r * 0.82, c + r * 0.82, c + r * 0.82],
              outline=color + (200,), width=3)
    d.ellipse([c - r * 0.45, c - r * 0.45, c + r * 0.45, c + r * 0.45],
              outline=color + (160,), width=2)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        x1 = c + math.cos(a) * r * 0.45
        y1 = c + math.sin(a) * r * 0.45
        x2 = c + math.cos(a) * r * 0.82
        y2 = c + math.sin(a) * r * 0.82
        d.line([x1, y1, x2, y2], fill=color + (220,), width=3)
        # small triangle at the outer end
        tx, ty = c + math.cos(a) * r * 0.92, c + math.sin(a) * r * 0.92
        s = 10
        d.polygon([(tx, ty - s), (tx - s * 0.8, ty + s * 0.6),
                   (tx + s * 0.8, ty + s * 0.6)], fill=color + (230,))
    # runic ticks on the outer ring
    for i in range(24):
        a = 2 * math.pi * i / 24 + 0.13
        x1 = c + math.cos(a) * r * 0.88
        y1 = c + math.sin(a) * r * 0.88
        ln = 8 + 10 * rng.random()
        x2 = c + math.cos(a) * (r * 0.88 + ln)
        y2 = c + math.sin(a) * (r * 0.88 + ln)
        d.line([x1, y1, x2, y2], fill=color + (180,), width=2)
    # centre star
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        x = c + math.cos(a) * r * 0.34
        y = c + math.sin(a) * r * 0.34
        a2 = -math.pi / 2 + (k + 2) * 2 * math.pi / 5
        x2 = c + math.cos(a2) * r * 0.34
        y2 = c + math.sin(a2) * r * 0.34
        d.line([x, y, x2, y2], fill=color + (255,), width=3)
    return layer


def traveller(scale=1.0, pose="stand", staff=True, crown=False, wings=False):
    """Original hooded traveller silhouette, drawn from scratch.
    Returns RGBA layer ~ (360*scale x 820*scale). Face is a dark void with
    two glowing eyes: no real person, no borrowed character."""
    sw, sh = int(360 * scale), int(820 * scale)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    cx = sw // 2
    u = scale  # unit
    cloak = [(cx - 52 * u, 210 * u), (cx + 52 * u, 210 * u),
             (cx + 118 * u, 800 * u), (cx + 88 * u, 806 * u),
             (cx + 40 * u, 782 * u), (cx, 800 * u), (cx - 40 * u, 782 * u),
             (cx - 88 * u, 806 * u), (cx - 118 * u, 800 * u)]
    hood = [(cx - 46 * u, 60 * u), (cx, 26 * u), (cx + 46 * u, 60 * u),
            (cx + 58 * u, 150 * u), (cx + 40 * u, 220 * u),
            (cx - 40 * u, 220 * u), (cx - 58 * u, 150 * u)]
    # --- rim light: same silhouette shifted a few px, cyan, underneath ---
    rim = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    off = 5 * u
    rd.polygon([(x - off, y) for (x, y) in cloak], fill=(90, 220, 255, 120))
    rd.polygon([(x - off, y) for (x, y) in hood], fill=(90, 220, 255, 120))
    layer = Image.alpha_composite(layer, rim)
    d = ImageDraw.Draw(layer)
    # --- cloak body ---
    d.polygon(cloak, fill=(12, 9, 26, 255))
    # cloak folds (subtle lighter lines)
    for fx in (-70, -30, 10, 55):
        d.line([(cx + fx * u, 260 * u), (cx + fx * u * 1.35, 780 * u)],
               fill=(34, 26, 62, 255), width=max(2, int(5 * u)))
    # --- hood ---
    d.polygon(hood, fill=(14, 10, 30, 255))
    d.ellipse([cx - 34 * u, 96 * u, cx + 34 * u, 168 * u], fill=(4, 3, 10, 255))
    # glowing eyes in the void
    ey, eo, er = 132 * u, 13 * u, max(2, int(4.5 * u))
    d.ellipse([cx - eo - er, ey - er, cx - eo + er, ey + er],
              fill=(150, 240, 255, 255))
    d.ellipse([cx + eo - er, ey - er, cx + eo + er, ey + er],
              fill=(150, 240, 255, 255))
    # --- arms by pose ---
    if pose == "reach":
        d.polygon([(cx + 30 * u, 240 * u), (cx + 150 * u, 90 * u),
                   (cx + 162 * u, 108 * u), (cx + 52 * u, 270 * u)],
                  fill=(12, 9, 26, 255))
    elif pose == "float":
        d.polygon([(cx - 40 * u, 240 * u), (cx - 165 * u, 170 * u),
                   (cx - 158 * u, 196 * u), (cx - 30 * u, 280 * u)],
                  fill=(12, 9, 26, 255))
        d.polygon([(cx + 40 * u, 240 * u), (cx + 165 * u, 170 * u),
                   (cx + 158 * u, 196 * u), (cx + 30 * u, 280 * u)],
                  fill=(12, 9, 26, 255))
    elif pose == "orb":
        d.polygon([(cx - 30 * u, 250 * u), (cx - 95 * u, 360 * u),
                   (cx - 78 * u, 378 * u), (cx - 10 * u, 290 * u)],
                  fill=(12, 9, 26, 255))
        d.polygon([(cx + 30 * u, 250 * u), (cx + 95 * u, 360 * u),
                   (cx + 78 * u, 378 * u), (cx + 10 * u, 290 * u)],
                  fill=(12, 9, 26, 255))
    # --- staff --- (kept below the title cards' subtitle line)
    if staff:
        sx = cx + 132 * u
        d.line([sx, 130 * u, sx, 800 * u], fill=(16, 12, 34, 255),
               width=max(3, int(7 * u)))
        # glowing orb on the staff's tip
        orr = max(4, int(13 * u))
        d.ellipse([sx - orr, 122 * u - orr, sx + orr, 122 * u + orr],
                  fill=(255, 220, 140, 255))
        d.ellipse([sx - orr // 2, 122 * u - orr // 2, sx + orr // 2,
                   122 * u + orr // 2], fill=(255, 255, 255, 255))
    # --- crown of stars ---
    if crown:
        for k in range(-2, 3):
            a = -math.pi / 2 + k * 0.42
            sx = cx + math.cos(a) * 62 * u
            sy = 62 * u + math.sin(a) * 42 * u
            r = max(2, int((6 - abs(k)) * u))
            d.ellipse([sx - r, sy - r, sx + r, sy + r],
                      fill=(255, 230, 150, 255))
    # --- wings of light ---
    if wings:
        wing = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wing)
        for side in (-1, 1):
            wd.polygon([(cx + side * 40 * u, 260 * u),
                        (cx + side * 175 * u, 120 * u),
                        (cx + side * 150 * u, 300 * u),
                        (cx + side * 165 * u, 420 * u),
                        (cx + side * 90 * u, 380 * u)],
                       fill=(150, 220, 255, 70))
        layer = Image.alpha_composite(layer, wing)
    return layer


def chrome_text(text, font_path, size, tracking=6):
    """Chrome-gradient text with glow, letterspaced, auto-fit to 660 px."""
    while True:
        font = ImageFont.truetype(font_path, size)
        widths = [font.getbbox(ch)[2] for ch in text]
        tw = sum(widths) + tracking * (len(text) - 1)
        if tw <= 660 or size <= 40:
            break
        size = int(size * 660 / tw)
    th = font.getbbox(text)[3] + 10
    mask = Image.new("L", (tw + 20, th + 20), 0)
    md = ImageDraw.Draw(mask)
    x = 10
    for ch, wch in zip(text, widths):
        md.text((x, 10), ch, font=font, fill=255)
        x += wch + tracking
    grad = chrome_grad(mask.width, mask.height)
    layer = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    layer.paste(grad, (0, 0), mask)
    # dark outline
    ol = mask.filter(ImageFilter.MaxFilter(3))
    outline = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(outline)
    outline.paste(Image.new("RGBA", mask.size, (10, 8, 30, 255)), (0, 0), ol)
    out = Image.alpha_composite(outline, layer)
    glow = out.filter(ImageFilter.GaussianBlur(6))
    return Image.alpha_composite(glow, out)


def plain_text_layer(text, font_path, size, color, tracking=2):
    font = ImageFont.truetype(font_path, size)
    widths = [font.getbbox(ch)[2] for ch in text]
    tw = sum(widths) + tracking * (len(text) - 1)
    th = font.getbbox(text)[3] + 8
    layer = Image.new("RGBA", (tw + 16, th + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = 8
    for ch, wch in zip(text, widths):
        d.text((x, 4), ch, font=font, fill=color + (255,))
        x += wch + tracking
    return layer


def fade(layer, alpha):
    a = layer.split()[3].point(lambda v: int(v * alpha))
    layer.putalpha(a)
    return layer


def orb_glow(img, cx, cy, r, color, t, pulse=0.15):
    """Additive radial glow with smooth falloff + small bright core."""
    pr = r * (1 + pulse * math.sin(t * 2.2))
    glow = _radial_glow(cx, cy, pr, color)
    core = _radial_glow(cx, cy, pr * 0.22, (255, 255, 255))
    return ImageChops.add(ImageChops.add(img, glow.convert("RGBA")),
                          core.convert("RGBA"))


_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)


def _radial_glow(cx, cy, r, color):
    d2 = ((_XX - cx) ** 2 + (_YY - cy) ** 2) / (r * r)
    g = np.exp(-d2 * 2.0)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = g * color[c]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

# ---------------------------------------------------------------- shots
PALETTES = [
    [(0.55, 0.25, 0.85), (0.95, 0.35, 0.65), (0.15, 0.55, 0.95)],  # 1 violet/magenta
    [(0.45, 0.2, 0.8), (0.2, 0.75, 0.85), (0.95, 0.55, 0.3)],     # 2 violet/teal/amber
    [(0.2, 0.5, 0.95), (0.7, 0.35, 0.95), (0.95, 0.4, 0.55)],     # 3 blue/purple/pink
    [(0.85, 0.3, 0.75), (0.25, 0.6, 1.0), (1.0, 0.75, 0.35)],      # 4 magenta/blue/gold
    [(0.35, 0.2, 0.75), (0.15, 0.7, 0.9), (0.95, 0.45, 0.7)],      # 5 deep space
    [(0.9, 0.35, 0.15), (0.95, 0.25, 0.6), (0.3, 0.2, 0.7)],       # 6 synthwave sunset
    [(0.5, 0.25, 0.85), (0.2, 0.8, 0.8), (1.0, 0.8, 0.4)],         # 7 violet/teal/gold
    [(0.6, 0.3, 0.95), (1.0, 0.45, 0.6), (0.2, 0.7, 1.0)],         # 8 finale
]

NEBULAE = [nebula(100 + i, PALETTES[i]) for i in range(N_SHOTS)]
STARFIELDS = [make_stars(500 + i) for i in range(N_SHOTS)]
SIGIL_BIG = sigil_layer(560, (140, 220, 255), 7)
SIGIL_SMALL = sigil_layer(260, (255, 190, 120), 11)
SIGIL_PINK = sigil_layer(300, (255, 120, 220), 13)
TRAV_STAND = traveller(1.0, "stand", staff=True)
TRAV_REACH = traveller(1.0, "reach", staff=False)
TRAV_FLOAT = traveller(1.05, "float", staff=False)
TRAV_ORB = traveller(1.55, "orb", staff=False)
TRAV_FINAL = traveller(1.0, "stand", staff=True, crown=True, wings=True)
TITLE = chrome_text("ASTRAL AGE", FONT_BOLD, 92, tracking=10)
SUB1 = plain_text_layer("A  P I L O T  I N  S T A R  M A G I C", FONT_REG, 30,
                        (210, 225, 255))
SUB8 = plain_text_layer("T H E  J O U R N E Y  B E G I N S", FONT_REG, 30,
                        (255, 230, 170))
CHROME = chrome_grad(W, H)


def ridge(img, y_base=1080, color=(8, 6, 18)):
    d = ImageDraw.Draw(img, "RGBA")
    pts = [(0, H), (0, y_base + 40)]
    x = 0
    import random as _r
    rnd = _r.Random(42)
    while x < W:
        pts.append((x, y_base - rnd.uniform(0, 90)))
        x += rnd.uniform(50, 110)
    pts.append((W, y_base + 30))
    pts.append((W, H))
    d.polygon(pts, fill=color + (255,))


def planet(img, t, cy=470):
    """Ringed chrome planet, top right."""
    cx, r = 545, 150
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    # chrome sphere
    img.paste(CHROME, (0, 0), mask)
    # shadow crescent
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(6, 4, 18, 150))
    sd.ellipse([cx - r - 70, cy - r - 40, cx + r - 70, cy + r - 40],
               fill=(0, 0, 0, 0))
    img.alpha_composite(sh)
    # ring
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([cx - 300, cy - 60, cx + 300, cy + 60],
               outline=(190, 220, 255, 220), width=10)
    rd.ellipse([cx - 300, cy - 60, cx + 300, cy + 60],
               outline=(255, 255, 255, 160), width=3)
    ring = ring.rotate(-18, center=(cx, cy), resample=Image.BICUBIC)
    img.alpha_composite(ring)
    # glow
    g = glow_layer((W, H), lambda d: d.ellipse(
        [cx - r, cy - r, cx + r, cy + r], outline=(150, 200, 255), width=6),
        blur=10)
    return ImageChops.add(img, g.convert("RGBA"))


def crystals(img, t):
    """Glowing crystal cluster along the bottom."""
    base_y = 1120
    specs = [(90, 300, 90, (150, 90, 255)), (210, 420, 110, (90, 220, 255)),
             (360, 260, 80, (255, 120, 220)), (480, 380, 100, (120, 255, 220)),
             (600, 300, 85, (255, 190, 90)), (660, 200, 60, (180, 140, 255))]
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for (x, hgt, wdt, col) in specs:
        sway = math.sin(t * 0.8 + x) * 4
        pts = [(x - wdt // 2, base_y), (x + sway, base_y - hgt),
               (x + wdt // 2, base_y)]
        gd.polygon(pts, fill=col)
        gd.line([(x + sway, base_y - hgt), (x - wdt // 2, base_y)],
                fill=(255, 255, 255), width=2)
    glow = glow.filter(ImageFilter.GaussianBlur(3))
    out = ImageChops.add(img, glow.convert("RGBA"))
    d = ImageDraw.Draw(out, "RGBA")
    for (x, hgt, wdt, col) in specs:
        sway = math.sin(t * 0.8 + x) * 4
        pts = [(x - wdt // 2, base_y), (x + sway, base_y - hgt),
               (x + wdt // 2, base_y)]
        fill_poly(out, pts, CHROME)
        d.polygon(pts, outline=(255, 255, 255, 180))
    return out


def pyramids(img, t):
    """Floating chrome pyramids + orbit rings."""
    specs = [(200, 700, 260, 300), (470, 560, 330, 380), (620, 820, 180, 220)]
    for (cx, cy, wdt, hgt) in specs:
        bob = math.sin(t * 0.7 + cx) * 12
        cy += bob
        left = [(cx - wdt // 2, cy + hgt // 2), (cx, cy - hgt // 2),
                (cx, cy + hgt // 2)]
        right = [(cx, cy - hgt // 2), (cx + wdt // 2, cy + hgt // 2),
                 (cx, cy + hgt // 2)]
        fill_poly(img, left, vgrad(W, H, [(0, (30, 40, 70)), (1, (200, 220, 250))]))
        fill_poly(img, right, CHROME)
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon(left + right, outline=(255, 255, 255, 200))
    # orbit rings
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([110, 620, 610, 700], outline=(160, 220, 255, 170), width=4)
    rd.ellipse([180, 480, 560, 560], outline=(255, 160, 220, 140), width=3)
    img.alpha_composite(ring.rotate(-8, resample=Image.BICUBIC))
    return img


def synthwave_sun(img, t):
    """Striped gradient sun over a neon perspective grid."""
    cx, cy, r = 360, 620, 250
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad = vgrad(W, H, [(0, (255, 240, 120)), (0.45, (255, 110, 90)),
                        (0.75, (255, 60, 180)), (1, (150, 60, 220))])
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    sun.paste(grad, (0, 0), mask)
    sd = ImageDraw.Draw(sun)
    gap = 10
    y = cy + 10
    while y < cy + r:
        sd.rectangle([cx - r, y, cx + r, y + gap], fill=(0, 0, 0, 255))
        y += gap + 26
        gap += 5
    img.alpha_composite(sun)
    img = orb_glow(img, cx, cy, r, (255, 90, 160), t, pulse=0.08)
    # neon grid
    d = ImageDraw.Draw(img, "RGBA")
    horizon = 880
    for i in range(-8, 9):
        x_bottom = 360 + i * 130
        d.line([(360 + i * 22, horizon), (x_bottom, H)],
               fill=(255, 60, 200, 130), width=2)
    for k in range(9):
        yy = horizon + int((H - horizon) * (k / 8) ** 1.7)
        d.line([(0, yy), (W, yy)], fill=(80, 220, 255, 110), width=2)
    d.line([(0, horizon), (W, horizon)], fill=(255, 120, 220, 200), width=3)
    return img


def render_frame(shot, tl, t_global):
    """tl: seconds inside the shot (0..7.5). Returns RGB PIL image."""
    base = NEBULAE[shot]
    # slow push-in zoom 1.00 -> 1.06 (shot 6 pulls out instead)
    z = 1.0 + 0.06 * (tl / SHOT_LEN)
    if shot == 5:
        z = 1.06 - 0.06 * (tl / SHOT_LEN)
    cw, ch = int(W / z), int(H / z)
    x0, y0 = (W - cw) // 2, (H - ch) // 2
    frame = base.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)
    frame = frame.convert("RGBA")
    draw_stars(frame, STARFIELDS[shot], t_global)

    if shot == 0:  # OPENING: traveller on ridge, ringed planet, title
        frame = planet(frame, t_global)
        ridge(frame, 1080)
        bob = math.sin(t_global * 1.1) * 4
        frame.alpha_composite(TRAV_STAND, (int(360 - 180), int(1080 - 800 + bob)))
        a = min(1.0, max(0.0, (tl - 1.0) / 1.5))
        if a > 0:
            frame.alpha_composite(fade(TITLE.copy(), a),
                                  (int((W - TITLE.width) / 2), 150))
            frame.alpha_composite(fade(SUB1.copy(), a), (int((W - SUB1.width) / 2), 300))
    elif shot == 1:  # crystal valley
        frame = crystals(frame, t_global)
        x = int(120 + tl * 22)  # slow walk right
        bob = abs(math.sin(t_global * 3.0)) * -6
        frame.alpha_composite(TRAV_STAND, (x, int(1120 - 800 + bob)))
        sig = SIGIL_SMALL.rotate(t_global * 18, resample=Image.BICUBIC,
                                 center=(130, 130))
        frame.alpha_composite(sig, (480, 180))
        frame = orb_glow(frame, 480 + 130, 180 + 130, 26, (255, 190, 120),
                         t_global)
    elif shot == 2:  # chrome temple
        frame = pyramids(frame, t_global)
        frame.alpha_composite(TRAV_STAND, (int(360 - 180), int(1150 - 800)))
        sig = SIGIL_PINK.rotate(-t_global * 12, resample=Image.BICUBIC,
                                center=(150, 150))
        frame.alpha_composite(sig, (60, 120))
        frame.alpha_composite(sig, (400, 90))
    elif shot == 3:  # portal
        sig = SIGIL_BIG.rotate(t_global * 10, resample=Image.BICUBIC,
                               center=(280, 280))
        frame.alpha_composite(sig, (80, 300))
        frame = orb_glow(frame, 360, 580, 120, (140, 220, 255), t_global)
        frame = orb_glow(frame, 360, 580, 45, (255, 255, 255), t_global, pulse=0.3)
        frame.alpha_composite(TRAV_REACH, (int(360 - 180), int(1180 - 800)))
        # light rays from the portal
        rays = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rays)
        for k in range(-3, 4):
            a = -math.pi / 2 + k * 0.22
            rd.line([(360, 580), (360 + math.cos(a) * 700, 580 + math.sin(a) * 700)],
                    fill=(160, 220, 255, 36), width=10)
        frame.alpha_composite(rays)
    elif shot == 4:  # drifting among stars
        bob = math.sin(t_global * 0.9) * 18
        tilt = math.sin(t_global * 0.5) * 4
        tr = TRAV_FLOAT.rotate(tilt, resample=Image.BICUBIC, center=(189, 410))
        frame.alpha_composite(tr, (int(360 - 189), int(560 - 410 + bob)))
        frame = orb_glow(frame, 360, 560 + bob, 60, (140, 220, 255), t_global)
        for k, (sx, sy) in enumerate([(150, 300), (560, 900), (520, 240)]):
            s = SIGIL_SMALL.rotate(t_global * (14 + k * 6), resample=Image.BICUBIC,
                                   center=(130, 130))
            frame.alpha_composite(s, (sx, sy))
        # shooting star
        st = (tl - 2.5) / 1.2
        if 0 < st < 1:
            streak = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(streak)
            x1, y1 = 80 + st * 420, 180 + st * 260
            sd.line([(x1, y1), (x1 - 90, y1 - 55)], fill=(255, 255, 255, 220),
                    width=3)
            frame.alpha_composite(streak)
    elif shot == 5:  # synthwave grid + sun
        frame = synthwave_sun(frame, t_global)
        frame.alpha_composite(TRAV_STAND, (int(360 - 180), int(1150 - 800)))
    elif shot == 6:  # orb close-up
        frame.alpha_composite(TRAV_ORB, (int(360 - 279), int(1180 - 1271 + 30)))
        # glowing orb held in both hands (hands at layer y 360*1.55 - 61 = 497)
        ox, oy = 360, 497
        frame = orb_glow(frame, ox, oy, 70, (255, 210, 120), t_global, pulse=0.25)
        d = ImageDraw.Draw(frame, "RGBA")
        d.ellipse([ox - 34, oy - 34, ox + 34, oy + 34],
                  fill=(255, 246, 220, 255))
        d.ellipse([ox - 20, oy - 26, ox + 6, oy - 2],
                  fill=(255, 255, 255, 255))
        sig = SIGIL_SMALL.rotate(t_global * 8, resample=Image.BICUBIC,
                                 center=(130, 130))
        frame.alpha_composite(sig, (470, 850))
    else:  # shot 7: FINALE — same ridge, traveller crowned, wings of light
        frame = planet(frame, t_global)
        ridge(frame, 1080)
        bob = math.sin(t_global * 1.1) * 4
        frame.alpha_composite(TRAV_FINAL, (int(360 - 180), int(1080 - 800 + bob)))
        frame = orb_glow(frame, 360, 1080 - 800 + 130 + bob, 40,
                         (255, 230, 150), t_global)
        a = min(1.0, max(0.0, (tl - 0.8) / 1.5))
        if a > 0:
            frame.alpha_composite(fade(TITLE.copy(), a),
                                  (int((W - TITLE.width) / 2), 150))
            frame.alpha_composite(fade(SUB8.copy(), a), (int((W - SUB8.width) / 2), 300))
    return frame.convert("RGB")


def main():
    out = sys.stdout.buffer
    import time
    t0 = time.time()
    for fi in range(N_FRAMES):
        t = fi / FPS
        shot = min(N_SHOTS - 1, int(t / SHOT_LEN))
        tl = t - shot * SHOT_LEN
        frame = render_frame(shot, tl, t)
        out.write(frame.tobytes())
        if fi % 240 == 0:
            print(f"frame {fi}/{N_FRAMES} {time.time() - t0:.1f}s",
                  file=sys.stderr, flush=True)
    print(f"done {N_FRAMES} frames in {time.time() - t0:.1f}s",
          file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
