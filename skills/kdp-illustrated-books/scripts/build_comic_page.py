#!/usr/bin/env python
"""Compose 6 panel images into a lettered comic page (panel grid + gutters + bubbles + captions + SFX).

Usage: python build_comic_page.py --panels DIR --script lettering.json --out page.png
           [--font fonts/Baloo2.ttf] [--sfx-font fonts/Bangers-Regular.ttf]
DIR holds panel1.png .. panel6.png. Layout: row 1 = panel 1, row 2 = panels 2|3, row 3 = panel 4, row 4 = panels 5|6.
lettering.json is a list of items, each placed in a panel ("at" = x,y fractions of the panel):
  {"panel": 1, "type": "caption", "text": "THE CITY. MIDNIGHT.", "corner": "tl"}       # tl / tr / bl / br
  {"panel": 3, "type": "sfx", "text": "BRRRING!", "at": [0.62, 0.18], "color": [230, 60, 60]}
  {"panel": 4, "type": "bubble", "text": "GOING SOMEWHERE?", "tail": "up", "at": [0.62, 0.30]}
Fonts: open-licence only. Baloo 2 and Bangers are SIL OFL on Google Fonts; save them under fonts/.
"""
import argparse, json, os
from PIL import Image, ImageDraw, ImageFont

W, H = 1500, 2100
MARGIN = 34; GUT = 22
BLACK = (15, 15, 18); CREAM = (255, 243, 196); ORANGE = (240, 120, 30); WHITE = (255, 255, 255)

ap = argparse.ArgumentParser()
ap.add_argument("--panels", required=True); ap.add_argument("--script", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--font", default="fonts/Baloo2.ttf"); ap.add_argument("--sfx-font", default="fonts/Bangers-Regular.ttf")
a = ap.parse_args()

def fB(sz, v="ExtraBold"):
    f = ImageFont.truetype(a.font, sz)
    try: f.set_variation_by_name(v)
    except Exception: pass
    return f

def cfit(im, w, h):
    s = max(w / im.width, h / im.height); n = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return n.crop(((n.width - w) // 2, (n.height - h) // 2, (n.width - w) // 2 + w, (n.height - h) // 2 + h))

page = Image.new("RGB", (W, H), BLACK)
cw = W - 2 * MARGIN; ch = H - 2 * MARGIN
x0 = MARGIN; y = MARGIN
rows = [0.17, 0.275, 0.265, 0.29]   # row heights as fractions of the content height
rects = {}
h1 = int(ch * rows[0]); rects[1] = (x0, y, x0 + cw, y + h1); y += h1 + GUT
h2 = int(ch * rows[1]); halfw = (cw - GUT) // 2
rects[2] = (x0, y, x0 + halfw, y + h2); rects[3] = (x0 + halfw + GUT, y, x0 + cw, y + h2); y += h2 + GUT
h3 = int(ch * rows[2]); rects[4] = (x0, y, x0 + cw, y + h3); y += h3 + GUT
h4 = int(ch * rows[3]); rects[5] = (x0, y, x0 + halfw, y + h4); rects[6] = (x0 + halfw + GUT, y, x0 + cw, y + h4)

d = ImageDraw.Draw(page)
for n, (rx0, ry0, rx1, ry1) in rects.items():
    p = os.path.join(a.panels, f"panel{n}.png")
    if os.path.exists(p):
        page.paste(cfit(Image.open(p).convert("RGB"), rx1 - rx0, ry1 - ry0), (rx0, ry0))
    d.rectangle([rx0, ry0, rx1 - 1, ry1 - 1], outline=BLACK, width=6)

def wrap(txt, f, maxw):
    lines, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def caption(rect, txt, corner="tl"):
    rx0, ry0, rx1, ry1 = rect; f = fB(31, "Bold"); pad = 14
    lines = wrap(txt, f, int((rx1 - rx0) * 0.62))
    lh = int(f.size * 1.18); bw = max(d.textlength(l, font=f) for l in lines) + 2 * pad; bh = lh * len(lines) + 2 * pad
    bx = rx0 + 12 if "l" in corner else rx1 - 12 - bw
    by = ry0 + 12 if "t" in corner else ry1 - 12 - bh
    d.rectangle([bx, by, bx + bw, by + bh], fill=CREAM, outline=BLACK, width=4)
    ty = by + pad
    for l in lines: d.text((bx + pad, ty), l, font=f, fill=(40, 30, 10)); ty += lh

def bubble(rect, txt, tail="down", rel=(0.5, 0.5)):
    rx0, ry0, rx1, ry1 = rect; f = fB(32, "Bold"); pad = 18
    lines = wrap(txt, f, int((rx1 - rx0) * 0.5))
    lh = int(f.size * 1.16); bw = max(d.textlength(l, font=f) for l in lines) + 2 * pad; bh = lh * len(lines) + 2 * pad
    cx = rx0 + int((rx1 - rx0) * rel[0]); cy = ry0 + int((ry1 - ry0) * rel[1])
    bx0, by0 = cx - bw // 2, cy - bh // 2
    d.ellipse([bx0 - 10, by0 - 6, bx0 + bw + 10, by0 + bh + 6], fill=WHITE, outline=BLACK, width=4)
    if tail == "down": d.polygon([(cx - 16, by0 + bh), (cx + 16, by0 + bh), (cx, by0 + bh + 40)], fill=WHITE, outline=BLACK)
    else: d.polygon([(cx - 16, by0), (cx + 16, by0), (cx, by0 - 40)], fill=WHITE, outline=BLACK)
    ty = by0 + pad
    for l in lines:
        d.text((cx - d.textlength(l, font=f) / 2, ty), l, font=f, fill=(20, 20, 30)); ty += lh

def sfx(rect, txt, rel=(0.5, 0.3), col=ORANGE):
    rx0, ry0, rx1, ry1 = rect; f = ImageFont.truetype(a.sfx_font, 84)
    cx = rx0 + int((rx1 - rx0) * rel[0]); cy = ry0 + int((ry1 - ry0) * rel[1])
    lw = d.textlength(txt, font=f)
    for dx in range(-5, 6, 2):
        for dy in range(-5, 6, 2): d.text((cx - lw / 2 + dx, cy + dy), txt, font=f, fill=BLACK)
    d.text((cx - lw / 2, cy), txt, font=f, fill=col)

for it in json.load(open(a.script, encoding="utf-8")):
    r = rects[it["panel"]]; at = tuple(it.get("at", (0.5, 0.3)))
    if it["type"] == "caption": caption(r, it["text"], it.get("corner", "tl"))
    elif it["type"] == "bubble": bubble(r, it["text"], it.get("tail", "down"), at)
    elif it["type"] == "sfx": sfx(r, it["text"], at, tuple(it.get("color", ORANGE)))

page.save(a.out, quality=95)
print("comic page saved", a.out, page.size)
