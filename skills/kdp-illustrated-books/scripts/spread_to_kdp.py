#!/usr/bin/env python
"""Convert an illustrator's spread-format PDF (2-page spreads) into a KDP-ready single-page book.

Usage: python spread_to_kdp.py SRC.pdf --out-dir DIR [--trim 8.25x6] [--cover-page 0] [--title-page 1] [--first-spread 2]
  --cover-page   index of the page holding back|front cover art side by side (-1 = none)
  --title-page   index of a single title page (-1 = none)
  --first-spread first index of the story spreads; each spread is split at the middle into left+right pages
Outputs DIR/KDP-INTERIOR.pdf (trim + bleed, even page count), DIR/KDP-COVER.pdf (spine from the page count,
colour paper), and two previews: _cover_preview.png and _spread_rejoin.png (check faces lost in the gutter).
"""
import argparse, os, fitz
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("--out-dir", required=True); ap.add_argument("--trim", default="8.25x6")
ap.add_argument("--cover-page", type=int, default=0); ap.add_argument("--title-page", type=int, default=1)
ap.add_argument("--first-spread", type=int, default=2)
a = ap.parse_args()
DPI = 300; tw, th = (float(v) for v in a.trim.split("x"))
PW, PH = round((tw + 0.125) * DPI), round((th + 0.25) * DPI)   # KDP bleed: +0.125 outer edge, +0.125 top and bottom
OUT = a.out_dir; os.makedirs(os.path.join(OUT, "pages"), exist_ok=True)

def render(page, dpi=DPI):
    pix = page.get_pixmap(dpi=dpi); return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

def cfit(im, W, H):
    s = max(W / im.width, H / im.height); n = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (n.width - W) // 2; y = (n.height - H) // 2
    return n.crop((x, y, x + W, y + H))

d = fitz.open(a.src)
pages = []
if a.title_page >= 0: pages.append(cfit(render(d[a.title_page]), PW, PH))
for i in range(a.first_spread, d.page_count):
    r = d[i].rect
    if round(r.width / r.height, 2) < 2.0:   # not a spread: keep as one page
        pages.append(cfit(render(d[i]), PW, PH)); continue
    full = render(d[i]); mid = full.width // 2
    pages.append(cfit(full.crop((0, 0, mid, full.height)), PW, PH))
    pages.append(cfit(full.crop((mid, 0, full.width, full.height)), PW, PH))
if len(pages) % 2: pages.append(Image.new("RGB", (PW, PH), (255, 255, 255)))

Wpt, Hpt = PW * 72 / DPI, PH * 72 / DPI
doc = fitz.open()
for idx, im in enumerate(pages):
    jp = os.path.join(OUT, "pages", f"p{idx:02d}.jpg"); im.save(jp, quality=88, optimize=True)
    doc.new_page(width=Wpt, height=Hpt).insert_image(fitz.Rect(0, 0, Wpt, Hpt), filename=jp)
out = os.path.join(OUT, "KDP-INTERIOR.pdf"); doc.save(out, deflate=True, garbage=4)
NP = doc.page_count
print("INTERIOR:", NP, "pp,", round(os.path.getsize(out) / 1024 / 1024, 1), "MB")
if NP < 24: print("WARNING: KDP paperbacks need at least 24 pages")

if a.cover_page >= 0:
    bleed = int(0.125 * DPI); TW = int(tw * DPI); TH = int(th * DPI); spine = round(NP * 0.002347 * DPI)
    W = bleed * 2 + TW * 2 + spine; H = bleed * 2 + TH
    c0 = render(d[a.cover_page]); mid = c0.width // 2
    back_art, front_art = c0.crop((0, 0, mid, c0.height)), c0.crop((mid, 0, c0.width, c0.height))
    sc = front_art.resize((10, 10)).getpixel((5, 1))   # spine colour sampled from the top of the front (usually sky)
    cov = Image.new("RGB", (W, H), sc)
    back_x1 = bleed + TW; spine_x1 = back_x1 + spine
    cov.paste(cfit(back_art, back_x1, H), (0, 0)); cov.paste(cfit(front_art, W - spine_x1, H), (spine_x1, 0))
    ImageDraw.Draw(cov).rectangle([back_x1, 0, spine_x1, H], fill=sc)
    covf = os.path.join(OUT, "KDP-COVER.pdf"); cov.save(covf, "PDF", resolution=DPI)
    cov.save(os.path.join(OUT, "_cover_preview.png"))
    print("COVER:", round(W / DPI, 3), "x", round(H / DPI, 3), "in, spine", round(spine / DPI, 4), "in. Check the barcode zone by eye.")

if len(pages) > 2:
    chk = Image.new("RGB", (PW * 2 + 10, PH), (255, 255, 255))
    chk.paste(pages[1], (0, 0)); chk.paste(pages[2], (PW + 10, 0))
    chk.thumbnail((900, 400)); chk.save(os.path.join(OUT, "_spread_rejoin.png"))
print("done")
