#!/usr/bin/env python
"""Build a KDP picture-book interior PDF from a book.json (example builder; adapt freely).

Usage: python build_picture_book.py <book_dir>

<book_dir>/book.json:
{
  "title": "Pip the Little Tugboat", "subtitle": "Five Bedtime Stories", "author": "Your Pen Name",
  "trim": "8.25x6",                      # landscape picture book; interior = trim + bleed
  "font": "fonts/Baloo2.ttf",            # OFL font (Baloo 2 from Google Fonts), relative to book_dir
  "title_art": "art/hero.png",           # optional art on the title page
  "copyright": ["Text copyright (c) 2026 Your Pen Name. All rights reserved.",
                "Illustrations created with the assistance of AI tools."],
  "pages": [
    {"divider": "Pip Goes to Sea", "art": "art/pip.png", "color": [42, 86, 160]},
    {"art": "art/p01.png", "text": "Pip woke up early. The harbour was quiet... [TOOT! TOOT!]"}
  ]
}
Words in [brackets] print bigger and in red (sound words). Story text sits at the top of each page with
a white outline, so generate art that leaves calm space up there. Output: <book_dir>/build/*.jpg and
<book_dir>/<slug>-INTERIOR.pdf (even page count; KDP needs 24+ pages).
"""
import json, os, re, sys
import fitz
from PIL import Image, ImageDraw, ImageFont

NAVY = (26, 48, 92); RED = (214, 40, 40); WHITE = (255, 255, 255); BLUE = (42, 86, 160)
CREAM = (251, 246, 236); GOLD = (240, 190, 60); DPI = 300

def main(book_dir):
    os.chdir(book_dir)
    m = json.load(open("book.json", encoding="utf-8"))
    tw, th = (float(v) for v in m.get("trim", "8.25x6").split("x"))
    PW, PH = round((tw + 0.125) * DPI), round((th + 0.25) * DPI)   # KDP bleed: +0.125 outer edge, +0.125 top and bottom

    def F(sz, v="ExtraBold"):
        f = ImageFont.truetype(m.get("font", "fonts/Baloo2.ttf"), sz)
        try: f.set_variation_by_name(v)
        except Exception: pass
        return f

    def cfit(im):
        s = max(PW / im.width, PH / im.height); n = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        return n.crop(((n.width - PW) // 2, (n.height - PH) // 2, (n.width - PW) // 2 + PW, (n.height - PH) // 2 + PH))

    def fit(p, path, box):
        img = Image.open(path).convert("RGB"); x0, y0, x1, y1 = box; s = min((x1 - x0) / img.width, (y1 - y0) / img.height)
        n = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
        p.paste(n, (x0 + (x1 - x0 - n.width) // 2, y0 + (y1 - y0 - n.height) // 2))

    def wrapc(d, y, txt, fnt, fill, maxw):
        cur, lines = "", []
        for w in txt.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=fnt) <= maxw: cur = t
            else: lines.append(cur); cur = w
        if cur: lines.append(cur)
        for ln in lines:
            d.text((PW / 2 - d.textlength(ln, font=fnt) / 2, y), ln, font=fnt, fill=fill); y += int(fnt.size * 1.34)
        return y

    def story(art, text):
        p = cfit(Image.open(art).convert("RGB")); d = ImageDraw.Draw(p)
        fs = int(PW * 0.032); body, emph = F(fs), F(int(fs * 1.22))
        words = []
        for w in text.split():
            e = w.startswith("[") or w.endswith("]"); t = w.strip("[]"); f = emph if e else body
            words.append((t, f, RED if e else NAVY, d.textlength(t, font=f)))
        margin = int(0.55 * DPI); maxw = PW - 2 * margin; space = d.textlength(" ", font=body)
        lines, cur, cw = [], [], 0
        for wd in words:
            if cur and cw + space + wd[3] > maxw: lines.append(cur); cur, cw = [], 0
            if cur: cw += space
            cur.append(wd); cw += wd[3]
        if cur: lines.append(cur)
        y = int(0.4 * DPI); stroke = max(9, int(fs * 0.135))   # 0.4in from the top: clear of the 0.375in safe line
        for line in lines:
            x = (PW - (sum(t[3] for t in line) + space * (len(line) - 1))) // 2
            for t, f, c, w in line:
                d.text((x, y), t, font=f, fill=c, stroke_width=stroke, stroke_fill=WHITE); x += w + space
            y += int(fs * 1.36)
        return p

    pages = []
    p = Image.new("RGB", (PW, PH), BLUE); d = ImageDraw.Draw(p)
    y = wrapc(d, int(PH * 0.10), m["title"], F(int(PW * 0.08)), WHITE, int(PW * 0.86))
    if m.get("subtitle"): wrapc(d, y, m["subtitle"], F(int(PW * 0.04)), GOLD, int(PW * 0.86))
    if m.get("title_art"): fit(p, m["title_art"], (int(PW * 0.24), int(PH * 0.42), int(PW * 0.76), int(PH * 0.86)))
    if m.get("author"): wrapc(ImageDraw.Draw(p), int(PH * 0.88), m["author"], F(int(PW * 0.03), "SemiBold"), WHITE, int(PW * 0.86))
    pages.append(p)
    p = Image.new("RGB", (PW, PH), CREAM); d = ImageDraw.Draw(p); y = int(PH * 0.28)
    for line in [m["title"], ""] + m.get("copyright", []):
        y = wrapc(d, y, line, F(int(PW * 0.024), "Medium"), (80, 80, 80), int(PW * 0.84)) if line else y + int(PW * 0.03)
    pages.append(p)
    for pg in m["pages"]:
        if "divider" in pg:
            p = Image.new("RGB", (PW, PH), tuple(pg.get("color", BLUE)))
            if pg.get("art"): fit(p, pg["art"], (int(PW * 0.30), int(PH * 0.12), int(PW * 0.70), int(PH * 0.56)))
            wrapc(ImageDraw.Draw(p), int(PH * 0.62), pg["divider"], F(int(PW * 0.066)), WHITE, int(PW * 0.86))
            pages.append(p)
        else:
            pages.append(story(pg["art"], pg.get("text", "")))
    if len(pages) % 2: pages.append(Image.new("RGB", (PW, PH), CREAM))
    if len(pages) < 24: print(f"WARNING: {len(pages)} pages; KDP paperbacks need at least 24")

    os.makedirs("build", exist_ok=True)
    doc = fitz.open(); wpt, hpt = PW * 72 / DPI, PH * 72 / DPI
    for i, im in enumerate(pages):
        jp = f"build/p{i:03d}.jpg"; im.save(jp, quality=86)   # JPEG q86 keeps the PDF small
        doc.new_page(width=wpt, height=hpt).insert_image(fitz.Rect(0, 0, wpt, hpt), filename=jp)
    slug = re.sub(r"[^A-Za-z0-9]+", "-", m["title"]).strip("-")
    out = os.path.join(book_dir, f"{slug}-INTERIOR.pdf"); doc.save(out, deflate=True, garbage=4)
    print(f"INTERIOR: {out} | {doc.page_count} pages | {tw + 0.125}x{th + 0.25}in | {os.path.getsize(out) / 1e6:.1f} MB")

if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
