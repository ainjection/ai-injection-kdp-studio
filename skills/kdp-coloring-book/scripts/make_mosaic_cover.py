#!/usr/bin/env python
"""
make_mosaic_cover.py — KDP paperback wrap cover for a monochrome-mosaic book, in the style of the
niche's top sellers: white ground, gold accents, a solved mosaic as the hero, a magnifier callout,
a gold ONE PEN ONLY badge; back = "FILL THE NUMBERS. REVEAL THE X." + before/after pairs + six marks.

Usage:
  python make_mosaic_cover.py --out cover.pdf --pages 228 --src MOSAIC_DIR --hero 78 --pairs 29 94 21
      --title "100 DOGS" --subtitle "MONOCHROME MYSTERY MOSAICS" --kicker "COLOR BY NUMBER  ·  ONE PEN ONLY"
      --subject DOG --author "Your Pen Name" [--blurb "..."] [--paper white] [--trim 8.5x11]
"""
import argparse, io, os, re, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

PAPER = {"white": 0.002252, "cream": 0.0025, "color": 0.002347}
GOLD = (184, 146, 40); INK = (35, 35, 35); GREY = (110, 110, 110); LINE = (210, 210, 210)
F = {"sans": "fonts/OpenSans-Regular.ttf", "bold": "fonts/OpenSans-Bold.ttf",  # OFL fonts from Google Fonts
     "serif": "fonts/Lora-Regular.ttf", "serifb": "fonts/Lora-Bold.ttf", "ital": "fonts/Lora-Italic.ttf"}
MARKS = ["blank", "dot", "slash", "backslash", "x", "asterisk", "filled"]

def font(k, size):
    try: return ImageFont.truetype(F[k], size)
    except Exception: return ImageFont.load_default()

def tw(d, t, f, sp=0): return sum(d.textbbox((0, 0), ch, font=f)[2] for ch in t) + sp * (len(t) - 1) if sp else d.textbbox((0, 0), t, font=f)[2]

def text(d, t, y, f, cx, fill=INK, sp=0):
    x = cx - tw(d, t, f, sp) / 2
    if sp:
        for ch in t: d.text((x, y), ch, fill=fill, font=f); x += d.textbbox((0, 0), ch, font=f)[2] + sp
    else: d.text((x, y), t, fill=fill, font=f)
    return y + d.textbbox((0, 0), t, font=f)[3]

def draw_mark(d, kind, x0, y0, c, ink=INK):
    p = c * 0.18; w = max(2, int(c * 0.09)); cx, cy = x0 + c / 2, y0 + c / 2
    if kind == "dot": r = c * 0.13; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    if kind in ("slash", "x", "asterisk"): d.line([(x0 + p, y0 + c - p), (x0 + c - p, y0 + p)], fill=ink, width=w)
    if kind in ("backslash", "x", "asterisk"): d.line([(x0 + p, y0 + p), (x0 + c - p, y0 + c - p)], fill=ink, width=w)
    if kind == "asterisk": d.line([(cx, y0 + p * 0.8), (cx, y0 + c - p * 0.8)], fill=ink, width=w)
    if kind == "filled": mm = max(1, int(c * 0.06)); d.rectangle([x0 + mm, y0 + mm, x0 + c - mm, y0 + c - mm], fill=ink)

def grid_crop(path):
    im = Image.open(path).convert("L"); W, H = im.size
    g = im.crop((int(W * 0.0588), int(H * 0.103), int(W * 0.941), int(H * 0.952)))
    bb = Image.eval(g, lambda v: 255 - v if v < 200 else 0).getbbox()
    return g.crop(bb) if bb else g

def stem(src, n):  # n = 1-based position of the puzzle in natural filename order
    return sorted((os.path.join(src, f[:-11]) for f in os.listdir(src) if f.endswith("-SOLVED.png")),
                  key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p)])[n - 1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--pages", type=int, required=True); ap.add_argument("--src", required=True)
    ap.add_argument("--hero", type=int, required=True); ap.add_argument("--pairs", type=int, nargs=3, required=True)
    ap.add_argument("--title", required=True); ap.add_argument("--subtitle", default="MONOCHROME MYSTERY MOSAICS")
    ap.add_argument("--kicker", default="COLOR BY NUMBER   ·   ONE PEN ONLY"); ap.add_argument("--subject", default="PICTURE")
    ap.add_argument("--author", default=""); ap.add_argument("--blurb", default="")
    ap.add_argument("--count", default="100"); ap.add_argument("--paper", choices=list(PAPER), default="white")
    ap.add_argument("--trim", default="8.5x11"); ap.add_argument("--dpi", type=int, default=300)
    a = ap.parse_args()
    tw_, th_ = (float(v) for v in a.trim.lower().split("x")); dpi = a.dpi; bleed = 0.125
    spine_in = a.pages * PAPER[a.paper]
    W = int(round((2 * bleed + 2 * tw_ + spine_in) * dpi)); H = int(round((th_ + 2 * bleed) * dpi))
    TW, B, SP = int(tw_ * dpi), int(bleed * dpi), int(spine_in * dpi)
    cv = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(cv)
    fx0 = B + TW + SP; fcx = fx0 + TW / 2; bcx = B + TW / 2          # front origin / centres
    # subtle gold hairline frame on both panels (inside safe area)
    for x0 in (B, fx0):
        d.rectangle([x0 + int(dpi * 0.4), B + int(dpi * 0.4), x0 + TW - int(dpi * 0.4), H - B - int(dpi * 0.4)], outline=(225, 210, 165), width=3)

    # ---- FRONT ----
    y = B + int(dpi * 0.75)
    y = text(d, a.kicker, y, font("serif", int(dpi * 0.15)), fcx, fill=GOLD, sp=8) + int(dpi * 0.3)
    for line in a.title.split("|"): y = text(d, line, y, font("bold", int(dpi * 0.9)), fcx) + int(dpi * 0.02)
    y += int(dpi * 0.18); d.line([(fcx - dpi * 0.9, y), (fcx + dpi * 0.9, y)], fill=GOLD, width=5); y += int(dpi * 0.22)
    y = text(d, a.subtitle.upper(), y, font("serif", int(dpi * 0.22)), fcx, fill=INK, sp=8) + int(dpi * 0.35)
    hero = grid_crop(stem(a.src, a.hero) + "-SOLVED.png"); hero_h = H - B - int(dpi * 1.1) - y
    hero.thumbnail((int(TW * 0.72), hero_h)); hx, hy = int(fcx - hero.width / 2), y
    cv.paste(hero.convert("RGB"), (hx, hy))
    # magnifier: zoomed circle of the hero, gold ring, bottom-right of the hero
    R = int(dpi * 0.85); zoom = 3
    sx, sy = hero.width // 2 - R // zoom, hero.height // 2 - R // zoom
    z = hero.crop((sx, sy, sx + 2 * R // zoom, sy + 2 * R // zoom)).resize((2 * R, 2 * R), Image.NEAREST).convert("RGB")
    mask = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(mask).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
    mx, my = hx + hero.width - 2 * R + int(dpi * 0.15), hy + hero.height - 2 * R + int(dpi * 0.15)
    sh = Image.new("RGB", (2 * R, 2 * R), (255, 255, 255)); shm = mask.filter(ImageFilter.GaussianBlur(25))
    cv.paste(Image.new("RGB", (2 * R, 2 * R), (200, 200, 200)), (mx + 15, my + 25), shm)
    cv.paste(z, (mx, my), mask); d.ellipse([mx, my, mx + 2 * R, my + 2 * R], outline=GOLD, width=14)
    d.line([(mx + 2 * R - int(R * 0.25), my + 2 * R - int(R * 0.25)), (mx + 2 * R + int(R * 0.35), my + 2 * R + int(R * 0.35))], fill=GOLD, width=40)
    # badge
    br = int(dpi * 0.62); bx, by = fx0 + TW - B - br - int(dpi * 0.45), B + int(dpi * 0.5) + br
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=GOLD)
    fb = font("bold", int(dpi * 0.15)); ff = font("bold", int(dpi * 0.13))
    text(d, "ONE PEN", by - int(dpi * 0.16), fb, bx, fill=(255, 255, 255)); text(d, "ONLY", by + int(dpi * 0.02), ff, bx, fill=(255, 255, 255))
    if a.author: text(d, a.author.upper(), H - B - int(dpi * 0.75), font("serif", int(dpi * 0.16)), fcx, fill=INK, sp=8)

    # ---- SPINE: plain, NO text at any page count ----

    # ---- BACK ----
    y = B + int(dpi * 0.75)
    y = text(d, "FILL THE NUMBERS.", y, font("bold", int(dpi * 0.4)), bcx) + int(dpi * 0.02)
    y = text(d, f"REVEAL THE {a.subject.upper()}.", y, font("bold", int(dpi * 0.4)), bcx, fill=GOLD) + int(dpi * 0.25)
    blurb = a.blurb or (f"Inside are {a.count} hidden {a.subject.lower()}s. No colours to choose and no mess - just fill each numbered "
                        f"square with one of six simple pen marks and watch a charming monochrome {a.subject.lower()} slowly appear. "
                        "A soothing, screen-free way to relax for adults and teens.")
    for line in textwrap.wrap(blurb, 78): y = text(d, line, y, font("sans", int(dpi * 0.12)), bcx, fill=INK) + int(dpi * 0.04)
    y += int(dpi * 0.3)
    ph = int(dpi * 1.6); names = []
    for k, n in enumerate(a.pairs):
        st = stem(a.src, n); before = grid_crop(st + "-NUMBER.png"); after = grid_crop(st + "-SOLVED.png")
        for im, cx in ((before, bcx - dpi * 1.7), (after, bcx + dpi * 1.7)):
            im = im.convert("RGB"); im.thumbnail((int(dpi * 1.6), ph)); cv.paste(im, (int(cx - im.width / 2), y + (ph - im.height) // 2))
        ax = bcx; ay = y + ph // 2
        d.line([(ax - dpi * 0.3, ay), (ax + dpi * 0.3, ay)], fill=GOLD, width=10)
        d.polygon([(ax + dpi * 0.3, ay - dpi * 0.12), (ax + dpi * 0.45, ay), (ax + dpi * 0.3, ay + dpi * 0.12)], fill=GOLD)
        y += ph + int(dpi * 0.08)
    y += int(dpi * 0.15); y = text(d, "ONE PEN   ·   SIX SIMPLE MARKS", y, font("serif", int(dpi * 0.13)), bcx, fill=INK, sp=6) + int(dpi * 0.18)
    cell = int(dpi * 0.3); gap = int(cell * 1.9); x = bcx - (6 * gap - (gap - cell)) / 2
    for k in range(1, 7):
        d.rectangle([x, y, x + cell, y + cell], outline=INK, width=3); draw_mark(d, MARKS[k], x, y, cell)
        text(d, str(k), y + cell + 6, font("sans", int(dpi * 0.1)), x + cell / 2, fill=GREY); x += gap
    if a.author: text(d, f"{a.subtitle.upper()}   ·   {a.author.upper()}", H - B - int(dpi * 1.7), font("serif", int(dpi * 0.13)), bcx, fill=INK, sp=6)
    # KDP barcode zone: 2 x 1.2 in, 0.25 in from the bottom-right trim edges of the BACK - force it pure white
    bz = (B + TW - int(dpi * 2.25), H - B - int(dpi * 1.45), B + TW - int(dpi * 0.25), H - B - int(dpi * 0.25))
    d.rectangle(bz, fill=(255, 255, 255))
    assert cv.crop(bz).convert("L").getextrema() == (255, 255), "barcode zone not clean"

    prev = cv.resize((W // 4, H // 4), Image.LANCZOS); prev.save(a.out.replace(".pdf", ".preview.png"))
    c = canvas.Canvas(a.out, pagesize=(W / dpi * 72, H / dpi * 72))
    buf = io.BytesIO(); cv.save(buf, "JPEG", quality=95, dpi=(dpi, dpi)); buf.seek(0)
    c.drawImage(ImageReader(buf), 0, 0, width=W / dpi * 72, height=H / dpi * 72); c.showPage(); c.save()
    print(f"{a.out}: {W / dpi:.2f}x{H / dpi:.2f}in, spine {spine_in:.3f}in, hero {a.hero}, pairs {a.pairs}")
