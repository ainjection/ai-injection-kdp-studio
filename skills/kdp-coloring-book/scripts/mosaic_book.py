#!/usr/bin/env python
"""
mosaic_book.py v2 — KDP monochrome-mosaic interior, styled after the niche's top sellers
(white ground, gold accents, per-puzzle key + stats page).

Page order (8.5x11, 300 DPI, no bleed):
  1 title   2 how it works   3 warm-up (pen test + EXAMPLE)   4 stats for puzzle 1
  then puzzle N on a RIGHT page, stats for puzzle N+1 on its back (also stops bleed-through)
  then solutions 4-up, padded to an even count.

Usage:
  python mosaic_book.py --src DIR --out book.pdf --title "100 DOGS" --subtitle "Monochrome Mystery Mosaics"
      [--kicker "COLOR BY NUMBER  ·  ONE PEN ONLY"] [--author "Pen Name"] [--example 29] [--subject dog]
DIR holds <stem>-NUMBER.png / -SOLVED.png / -counts.json from make_mosaic.py, in natural order.
"""
import argparse, glob, io, json, os, re
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

GOLD = (184, 146, 40); INK = (40, 40, 40); GREY = (120, 120, 120); LINE = (205, 205, 205)
F = {"sans": "fonts/OpenSans-Regular.ttf", "bold": "fonts/OpenSans-Bold.ttf",  # OFL fonts from Google Fonts
     "serif": "fonts/Lora-Regular.ttf", "serifb": "fonts/Lora-Bold.ttf", "ital": "fonts/Lora-Italic.ttf"}
MARKS = ["blank", "dot", "slash", "backslash", "x", "asterisk", "filled"]
NAMES = ["blank", "dot", "slash", "backslash", "cross", "asterisk", "fill"]

def font(k, size):
    try: return ImageFont.truetype(F[k], size)
    except Exception: return ImageFont.load_default()

def natkey(p):
    m = re.findall(r"(\d+)", os.path.basename(p)); return (int(m[-1]) if m else 0, p)

def tw(d, txt, f, sp=0):
    return sum(d.textbbox((0, 0), ch, font=f)[2] for ch in txt) + sp * (len(txt) - 1) if sp else d.textbbox((0, 0), txt, font=f)[2]

def text(d, txt, y, f, W, fill=INK, sp=0, x=None):
    """centered (or left at x) text with optional letterspacing; returns bottom y"""
    w = tw(d, txt, f, sp); x0 = (W - w) / 2 if x is None else x
    if sp:
        for ch in txt:
            d.text((x0, y), ch, fill=fill, font=f); x0 += d.textbbox((0, 0), ch, font=f)[2] + sp
    else:
        d.text((x0, y), txt, fill=fill, font=f)
    return y + d.textbbox((0, 0), txt, font=f)[3]

def rule(d, y, W, w=None, fill=GOLD, lw=4):
    w = w or int(W * 0.18); d.line([((W - w) / 2, y), ((W + w) / 2, y)], fill=fill, width=lw)

def draw_mark(d, kind, x0, y0, c, ink=INK):
    p = c * 0.18; w = max(2, int(c * 0.09)); cx, cy = x0 + c / 2, y0 + c / 2
    if kind == "dot":
        r = c * 0.13; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    elif kind in ("slash", "x", "asterisk"):
        d.line([(x0 + p, y0 + c - p), (x0 + c - p, y0 + p)], fill=ink, width=w)
    if kind in ("backslash", "x", "asterisk"):
        d.line([(x0 + p, y0 + p), (x0 + c - p, y0 + c - p)], fill=ink, width=w)
    if kind == "asterisk":
        d.line([(cx, y0 + p * 0.8), (cx, y0 + c - p * 0.8)], fill=ink, width=w)
    if kind == "filled":
        m = max(1, int(c * 0.06)); d.rectangle([x0 + m, y0 + m, x0 + c - m, y0 + c - m], fill=ink)

def key_row(d, y, W, cell, with_blank=True, names=True, dpi=300):
    """0..6 boxes centred on the page, number to the right, name below"""
    ks = list(range(0 if with_blank else 1, 7)); gap = int(cell * 1.9)
    x = (W - (len(ks) * gap - (gap - cell))) / 2; fn = font("bold", int(cell * 0.5)); fs = font("sans", int(cell * 0.3))
    for n in ks:
        d.rectangle([x, y, x + cell, y + cell], outline=INK, width=3)
        if n: draw_mark(d, MARKS[n], x, y, cell)
        d.text((x + cell + cell * 0.15, y + cell * 0.2), str(n), fill=INK, font=fn)
        if names: text(d, NAMES[n], y + cell + cell * 0.12, fs, 0, fill=GREY, x=x + (cell - tw(d, NAMES[n], fs)) / 2)
        x += gap
    return y + cell + (cell * 0.6 if names else 0)

def put(c, img, W_pt, H_pt):
    buf = io.BytesIO(); img.convert("L").save(buf, "JPEG", quality=90, dpi=(300, 300)); buf.seek(0)
    c.drawImage(ImageReader(buf), 0, 0, width=W_pt, height=H_pt); c.showPage()

def blank(W, H): return Image.new("RGB", (W, H), (255, 255, 255))

def footer(d, txt, W, H, dpi):
    text(d, txt, H - int(dpi * 0.55), font("ital", int(dpi * 0.1)), W, fill=GREY)

def page_no(d, n, W, H, dpi):
    text(d, str(n), H - int(dpi * 0.4), font("sans", int(dpi * 0.1)), W, fill=GREY)

def solved_crop(path):
    """the grid area of a SOLVED page, cropped to the picture"""
    im = Image.open(path).convert("L"); W, H = im.size
    g = im.crop((int(W * 0.0588), int(H * 0.103), int(W * 0.941), int(H * 0.952)))  # inside the key band
    bb = Image.eval(g, lambda v: 255 - v if v < 200 else 0).getbbox()
    return g.crop(bb) if bb else g

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--title", required=True); ap.add_argument("--subtitle", default="Monochrome Mystery Mosaics")
    ap.add_argument("--kicker", default="COLOR BY NUMBER   ·   ONE PEN ONLY"); ap.add_argument("--author", default="")
    ap.add_argument("--subject", default="picture"); ap.add_argument("--example", type=int, default=1)
    ap.add_argument("--trim", default="8.5x11"); ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--copyright", default=""); ap.add_argument("--sec-per-square", type=float, default=0.5)
    a = ap.parse_args()
    tw_, th_ = (float(v) for v in a.trim.lower().split("x")); dpi = a.dpi
    W, H = int(round(tw_ * dpi)), int(round(th_ * dpi)); W_pt, H_pt = tw_ * 72, th_ * 72; m = int(dpi * 0.75)
    nums = sorted(glob.glob(os.path.join(a.src, "*-NUMBER.png")), key=natkey)
    sols = [p.replace("-NUMBER.png", "-SOLVED.png") for p in nums]
    cnts = [json.load(open(p.replace("-NUMBER.png", "-counts.json")))["counts"] for p in nums]
    n = len(nums); per = 4
    front = 3; puzzle_pages = 2 * n; sol_pages = (n + per - 1) // per
    total = front + puzzle_pages + sol_pages; total += total % 2
    sol_start = front + puzzle_pages + 1
    c = canvas.Canvas(a.out, pagesize=(W_pt, H_pt)); c.setTitle(a.title)

    # 1 TITLE
    p = blank(W, H); d = ImageDraw.Draw(p)
    y = text(d, a.kicker, int(H * 0.16), font("serif", int(dpi * 0.13)), W, fill=GOLD, sp=6) + int(dpi * 0.35)
    for line in a.title.split("|"): y = text(d, line, y, font("bold", int(dpi * 0.62)), W) + int(dpi * 0.06)
    y += int(dpi * 0.15); rule(d, y, W); y += int(dpi * 0.25)
    y = text(d, a.subtitle.upper(), y, font("serif", int(dpi * 0.17)), W, fill=INK, sp=5)
    ex = solved_crop(sols[min(n, max(1, a.example)) - 1]); ex.thumbnail((int(W * 0.5), int(H * 0.36)))
    p.paste(ex, ((W - ex.width) // 2, int(H * 0.5)))
    if a.author: text(d, a.author.upper(), int(H * 0.9), font("serif", int(dpi * 0.13)), W, fill=INK, sp=6)
    if a.copyright: text(d, a.copyright, int(H * 0.945), font("sans", int(dpi * 0.08)), W, fill=GREY)
    put(c, p, W_pt, H_pt)

    # 2 HOW IT WORKS
    p = blank(W, H); d = ImageDraw.Draw(p)
    y = text(d, "HOW IT WORKS", int(H * 0.1), font("bold", int(dpi * 0.32)), W) + int(dpi * 0.12); rule(d, y, W); y += int(dpi * 0.3)
    for line in ("Every square holds a number from 1 to 6.", "Every number is one simple pen mark.",
                 "Fill each square with the mark for its number.", "Leave the empty squares empty.",
                 f"Square by square, a {a.subject} appears."):
        y = text(d, line, y, font("sans", int(dpi * 0.15)), W) + int(dpi * 0.1)
    y += int(dpi * 0.3); y = text(d, "THE SIX MARKS", y, font("serif", int(dpi * 0.13)), W, fill=GOLD, sp=5) + int(dpi * 0.25)
    y = key_row(d, y, W, int(dpi * 0.45)) + int(dpi * 0.4)
    for line in ("A darker mark means a darker area of the picture.", "Use one pen - a fine black felt tip or gel pen works best.",
                 "Work row by row, or hunt the 6s first to see the shape early.", "The key is printed beside every puzzle, so there is nothing to remember."):
        y = text(d, line, y, font("sans", int(dpi * 0.13)), W, fill=GREY) + int(dpi * 0.08)
    footer(d, "One pen  -  six simple marks  -  denser mark = darker area", W, H, dpi); page_no(d, 2, W, H, dpi)
    put(c, p, W_pt, H_pt)

    # 3 WARM-UP
    p = blank(W, H); d = ImageDraw.Draw(p)
    y = text(d, "WARM UP", int(H * 0.06), font("bold", int(dpi * 0.3)), W) + int(dpi * 0.08)
    y = text(d, "Test your pen for smooth ink and bleed-through, and get comfortable with the six marks.", y, font("sans", int(dpi * 0.11)), W, fill=GREY) + int(dpi * 0.25)
    cell = int(dpi * 0.32); cols = 8; x0 = (W - (cols + 1) * int(cell * 1.15)) / 2 + int(cell * 1.15)
    for k in range(1, 7):
        yy = y + (k - 1) * int(cell * 1.3)
        d.text((x0 - cell * 1.0, yy + cell * 0.2), str(k), fill=INK, font=font("bold", int(cell * 0.5)))
        for i in range(cols):
            bx = x0 + i * int(cell * 1.15); d.rectangle([bx, yy, bx + cell, yy + cell], outline=INK if i == 0 else LINE, width=3)
            if i == 0: draw_mark(d, MARKS[k], bx, yy, cell)
    y += 6 * int(cell * 1.3) + int(dpi * 0.35)
    y = text(d, "EXAMPLE", y, font("serif", int(dpi * 0.13)), W, fill=GOLD, sp=5) + int(dpi * 0.15)
    ex = solved_crop(sols[min(n, max(1, a.example)) - 1]); ex.thumbnail((int(W * 0.5), H - y - int(dpi * 0.8)))
    bx = (W - ex.width) // 2; d.rectangle([bx - 30, y - 30, bx + ex.width + 30, y + ex.height + 30], outline=LINE, width=3); p.paste(ex, (bx, y))
    page_no(d, 3, W, H, dpi); put(c, p, W_pt, H_pt)

    # PUZZLES: stats page (verso) then puzzle page (recto)
    def stats_page(i):
        counts = cnts[i]; active = sum(counts[1:]); pg = blank(W, H); d = ImageDraw.Draw(pg)
        y = text(d, f"Puzzle {i + 1}", int(H * 0.16), font("bold", int(dpi * 0.3)), W) + int(dpi * 0.1); rule(d, y, W); y += int(dpi * 0.35)
        y = text(d, "THE KEY", y, font("serif", int(dpi * 0.13)), W, fill=GOLD, sp=5) + int(dpi * 0.2)
        y = key_row(d, y, W, int(dpi * 0.38)) + int(dpi * 0.4)
        y = text(d, "THIS PUZZLE", y, font("serif", int(dpi * 0.13)), W, fill=GOLD, sp=5) + int(dpi * 0.25)
        fh = font("bold", int(dpi * 0.12)); fb = font("sans", int(dpi * 0.12)); cx = [W * 0.27, W * 0.44, W * 0.6, W * 0.76]
        for x, t in zip(cx, ("Number", "Mark", "Squares", "Share")): d.text((x, y), t, fill=INK, font=fh)
        y += int(dpi * 0.25); cell = int(dpi * 0.16)
        for k in range(1, 7):
            d.text((cx[0] + 10, y), str(k), fill=INK, font=fb)
            d.rectangle([cx[1] + 10, y - 2, cx[1] + 10 + cell, y - 2 + cell], outline=INK, width=2); draw_mark(d, MARKS[k], cx[1] + 10, y - 2, cell)
            d.text((cx[2], y), f"{counts[k]:,}", fill=INK, font=fb)
            d.text((cx[3], y), f"{100 * counts[k] / max(1, active):.1f}%", fill=INK, font=fb); y += int(dpi * 0.2)
        y += int(dpi * 0.15)
        text(d, f"Active squares: {active:,}      Approx. time: {max(1, round(active * a.sec_per_square / 60))} min", y, fh, W)
        text(d, f"Solution on page {sol_start + i // per}", int(H * 0.8), font("ital", int(dpi * 0.11)), W, fill=GREY)
        footer(d, "One pen  -  six simple marks  -  denser mark = darker area", W, H, dpi); page_no(d, front + 2 * i + 1, W, H, dpi)
        return pg
    for i in range(n):
        put(c, stats_page(i), W_pt, H_pt)
        pg = Image.open(nums[i]).convert("RGB"); d = ImageDraw.Draw(pg)
        f = font("bold", int(dpi * 0.16)); t = f"Puzzle {i + 1}"; d.text((W - int(dpi * 0.5) - tw(d, t, f), int(dpi * 0.5)), t, fill=INK, font=f)
        page_no(d, front + 2 * i + 2, W, H, dpi); put(c, pg, W_pt, H_pt)

    # SOLUTIONS 4-up
    g = 2; gap = int(dpi * 0.35); top = int(dpi * 0.9)
    cw = (W - 2 * m - gap) // g; ch = (H - top - int(dpi * 0.7) - gap) // g
    for s in range(sol_pages):
        pg = blank(W, H); d = ImageDraw.Draw(pg)
        y = text(d, "SOLUTIONS", int(dpi * 0.35), font("bold", int(dpi * 0.2)), W); rule(d, y + int(dpi * 0.08), W, w=int(W * 0.1), lw=3)
        for k in range(per):
            idx = s * per + k
            if idx >= n: break
            im = solved_crop(sols[idx]); im.thumbnail((cw - 20, ch - int(dpi * 0.25)))
            x = m + (k % g) * (cw + gap); y = top + (k // g) * (ch + gap)
            pg.paste(im, (x + (cw - im.width) // 2, y))
            text(d, f"Puzzle {idx + 1}", y + im.height + int(dpi * 0.03), font("sans", int(dpi * 0.1)), 0, fill=GREY, x=x + (cw - tw(d, f"Puzzle {idx + 1}", font("sans", int(dpi * 0.1)))) / 2)
        page_no(d, sol_start + s, W, H, dpi); put(c, pg, W_pt, H_pt)
    while c.getPageNumber() - 1 < total: put(c, blank(W, H), W_pt, H_pt)
    c.save()
    print(f"{a.out}: {total} pages ({n} puzzles, first puzzle p{front + 2}, solutions from p{sol_start})")
