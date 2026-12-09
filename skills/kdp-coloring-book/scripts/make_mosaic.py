#!/usr/bin/env python
"""
make_mosaic.py — turn ONE image into a KDP "monochrome mystery mosaic" set:
  <stem>-NUMBER.png   the puzzle: numbered grid (blank cell = leave white)
  <stem>-SOLVED.png   the reveal: same grid drawn with the marks
  <stem>-KEY.png      the mark key / how-it-works page (once per book)
  <stem>-preview.jpg  small view of the solved page — does the picture read?
All at 300 DPI on the chosen KDP trim, same margins as assemble_kdp_pdf.py, so the PNGs
drop straight into that assembler (NUMBER pages as the "images", SOLVED pages at the back).

Format (read from the selling books, 30 Aug 2026): SIX marks = six darkness levels —
1 dot · 2 slash · 3 backslash · 4 X · 5 asterisk · 6 filled — plus 0 = blank.

Usage:
  python make_mosaic.py IMAGE [--out DIR] [--trim 8.5x11] [--margin 0.5] [--dpi 300]
                        [--grid medium|simple|detailed|<cells across>] [--levels 6]
                        [--bg-clean] [--stretch 2,98] [--no-key]
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MARKS = ["blank", "dot", "slash", "backslash", "x", "asterisk", "filled"]
GRID_PRESETS = {"simple": 30, "medium": 45, "detailed": 60}
GAMMA = 0.75   # cells across the printable width


def load_font(size):
    for p in ("fonts/OpenSans-Bold.ttf", "fonts/OpenSans-Regular.ttf"):  # OFL fonts from Google Fonts
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()


def quantise(img, cols, rows, levels, stretch, bg_clean):
    """image -> (rows, cols) array of ints 0..levels (0 = blank/white)."""
    g = img.convert("L")
    if bg_clean:  # near-white background -> pure white so it quantises to blank
        a = np.asarray(g).astype(np.float32); a[a > 235] = 255; g = Image.fromarray(a.astype(np.uint8))
    # v2: auto-crop to the subject (drop the white margins) so it fills the grid
    a0 = np.asarray(g); ys, xs = np.where(a0 < 235)
    if len(xs) > 50:
        pad = int(0.02 * max(g.size))
        g = g.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(g.size[0], xs.max() + pad), min(g.size[1], ys.max() + pad)))
    # fit the picture into the grid keeping aspect, white padding
    w, h = g.size; s = min(cols / w, rows / h)
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    small = g.resize((tw, th), Image.LANCZOS)          # area-average -> honest cell darkness
    canvas = Image.new("L", (cols, rows), 255); canvas.paste(small, ((cols - tw) // 2, (rows - th) // 2))
    a = 255 - np.asarray(canvas).astype(np.float32)     # darkness 0..255
    lo, hi = np.percentile(a[a > 8], stretch) if (a > 8).any() else (0, 255)
    a = np.clip((a - lo) / max(1, hi - lo), 0, 1)       # stretch so the subject uses all levels
    a = a ** GAMMA                                       # <1 pushes mid-greys darker = bolder reveal
    q = np.rint(a * levels).astype(int)                 # 0..levels
    return q


def draw_mark(d, kind, x0, y0, c, ink=0):
    """draw one mark inside the cell whose top-left is (x0,y0), size c."""
    p = c * 0.18; w = max(2, int(c * 0.09)); cx, cy = x0 + c / 2, y0 + c / 2
    if kind == "dot":
        r = c * 0.13; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    elif kind == "slash":
        d.line([(x0 + p, y0 + c - p), (x0 + c - p, y0 + p)], fill=ink, width=w)
    elif kind == "backslash":
        d.line([(x0 + p, y0 + p), (x0 + c - p, y0 + c - p)], fill=ink, width=w)
    elif kind == "x":
        d.line([(x0 + p, y0 + c - p), (x0 + c - p, y0 + p)], fill=ink, width=w)
        d.line([(x0 + p, y0 + p), (x0 + c - p, y0 + c - p)], fill=ink, width=w)
    elif kind == "asterisk":
        d.line([(x0 + p, y0 + c - p), (x0 + c - p, y0 + p)], fill=ink, width=w)
        d.line([(x0 + p, y0 + p), (x0 + c - p, y0 + c - p)], fill=ink, width=w)
        d.line([(cx, y0 + p * 0.8), (cx, y0 + c - p * 0.8)], fill=ink, width=w)
    elif kind == "filled":
        m = max(1, int(c * 0.06)); d.rectangle([x0 + m, y0 + m, x0 + c - m, y0 + c - m], fill=ink)


def page(trim_px):
    return Image.new("L", trim_px, 255)


def grid_geometry(trim_in, margin_in, dpi, cols, key_band_in):
    W, H = int(round(trim_in[0] * dpi)), int(round(trim_in[1] * dpi))
    m = int(round(margin_in * dpi)); band = int(round(key_band_in * dpi))
    pw = W - 2 * m; ph = H - 2 * m - band
    c = pw / cols; rows = int(ph // c)
    gx = m; gy = m + band + int((ph - rows * c) / 2)
    return (W, H), m, band, c, rows, gx, gy


def draw_grid(d, gx, gy, cols, rows, c, line=190, lw=2):
    for i in range(cols + 1):
        x = gx + i * c; d.line([(x, gy), (x, gy + rows * c)], fill=line, width=lw)
    for j in range(rows + 1):
        y = gy + j * c; d.line([(gx, y), (gx + cols * c, y)], fill=line, width=lw)
    d.rectangle([gx, gy, gx + cols * c, gy + rows * c], outline=0, width=lw * 2)


def draw_key_row(d, x, y, cell, levels, font):
    """the six marks with their numbers in one row (top of the number page)."""
    gap = cell * 0.5
    for n in range(1, levels + 1):
        x0 = x + (n - 1) * (cell * 2 + gap)
        d.text((x0, y + cell * 0.15), str(n), fill=0, font=font)
        bx = x0 + cell * 0.8
        d.rectangle([bx, y, bx + cell, y + cell], outline=0, width=2)
        draw_mark(d, MARKS[n], bx, y, cell)


def render(q, out_stem, trim_in, margin_in, dpi, levels, make_key):
    rows, cols = q.shape
    key_band_in = 0.6
    (W, H), m, band, c, _, gx, gy = grid_geometry(trim_in, margin_in, dpi, cols, key_band_in)
    gy = m + band + int(((H - 2 * m - band) - rows * c) / 2)
    f_num = load_font(int(c * 0.55)); f_key = load_font(int(dpi * 0.16))

    # NUMBER page
    im = page((W, H)); d = ImageDraw.Draw(im)
    draw_key_row(d, gx, m, int(dpi * 0.28), levels, f_key)
    draw_grid(d, gx, gy, cols, rows, c)
    for j in range(rows):
        for i in range(cols):
            v = int(q[j, i])
            if v == 0: continue
            t = str(v); bb = d.textbbox((0, 0), t, font=f_num)
            d.text((gx + i * c + (c - (bb[2] - bb[0])) / 2 - bb[0], gy + j * c + (c - (bb[3] - bb[1])) / 2 - bb[1]), t, fill=0, font=f_num)
    im.save(out_stem + "-NUMBER.png", dpi=(dpi, dpi))

    # SOLVED page
    im2 = page((W, H)); d2 = ImageDraw.Draw(im2)
    draw_key_row(d2, gx, m, int(dpi * 0.28), levels, f_key)
    draw_grid(d2, gx, gy, cols, rows, c, line=215)
    for j in range(rows):
        for i in range(cols):
            v = int(q[j, i])
            if v: draw_mark(d2, MARKS[v], gx + i * c, gy + j * c, c)
    im2.save(out_stem + "-SOLVED.png", dpi=(dpi, dpi))
    prev = im2.crop((gx, gy, int(gx + cols * c), int(gy + rows * c))).resize((360, int(360 * rows / cols)), Image.LANCZOS)
    prev.save(out_stem + "-preview.jpg", quality=88)

    if make_key:
        k = page((W, H)); dk = ImageDraw.Draw(k)
        f_t = load_font(int(dpi * 0.32)); f_b = load_font(int(dpi * 0.15))
        y = m
        for txt, f in (("HOW IT WORKS", f_t), ("", f_b),
                       ("Every number is a mark. Every mark is a shade,", f_b),
                       ("from light to fully filled. Use ONE pen.", f_b),
                       ("Fill each square with the mark for its number.", f_b),
                       ("Leave empty squares empty. The picture reveals itself.", f_b), ("", f_b)):
            bb = dk.textbbox((0, 0), txt, font=f); dk.text(((W - (bb[2] - bb[0])) / 2, y), txt, fill=0, font=f); y += (bb[3] - bb[1]) + int(dpi * 0.12)
        cell = int(dpi * 0.6); names = ["dot", "slash", "backslash", "cross", "asterisk", "filled"]
        for n in range(1, levels + 1):
            yy = y + (n - 1) * int(cell * 1.5); x0 = int(W * 0.25)
            dk.text((x0, yy + cell * 0.2), str(n), fill=0, font=f_t)
            bx = x0 + int(dpi * 0.6); dk.rectangle([bx, yy, bx + cell, yy + cell], outline=0, width=3)
            draw_mark(dk, MARKS[n], bx, yy, cell)
            dk.text((bx + cell + int(dpi * 0.3), yy + cell * 0.25), names[n - 1], fill=0, font=f_b)
        yy = y + levels * int(cell * 1.5) + int(dpi * 0.3)
        dk.text((int(W * 0.25), yy), "Practice each mark here:", fill=0, font=f_b)
        pc = int(dpi * 0.3)
        for n in range(1, levels + 1):
            for i in range(6):
                bx = int(W * 0.25) + i * int(pc * 1.3); by = yy + int(dpi * 0.3) + (n - 1) * int(pc * 1.3)
                dk.rectangle([bx, by, bx + pc, by + pc], outline=120, width=2)
                if i == 0: draw_mark(dk, MARKS[n], bx, by, pc)
        k.save(out_stem + "-KEY.png", dpi=(dpi, dpi))
    return cols, rows, c / dpi


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image"); ap.add_argument("--out", default=None)
    ap.add_argument("--trim", default="8.5x11"); ap.add_argument("--margin", type=float, default=0.5)
    ap.add_argument("--dpi", type=int, default=300); ap.add_argument("--grid", default="medium")
    ap.add_argument("--levels", type=int, default=6); ap.add_argument("--bg-clean", action="store_true")
    ap.add_argument("--stretch", default="4,92"); ap.add_argument("--no-key", action="store_true")
    a = ap.parse_args()
    tw, th = (float(v) for v in a.trim.lower().split("x"))
    cols = GRID_PRESETS.get(a.grid, None) or int(a.grid)
    out = a.out or os.path.dirname(os.path.abspath(a.image))
    os.makedirs(out, exist_ok=True)
    stem = os.path.join(out, os.path.splitext(os.path.basename(a.image))[0])
    # rows from the geometry, then quantise to exactly that grid
    _, _, _, c, rows, _, _ = grid_geometry((tw, th), a.margin, a.dpi, cols, 0.6)
    q = quantise(Image.open(a.image), cols, rows, a.levels, tuple(float(v) for v in a.stretch.split(",")), a.bg_clean)
    cols, rows, cell_in = render(q, stem, (tw, th), a.margin, a.dpi, a.levels, not a.no_key)
    hist = np.bincount(q.ravel(), minlength=a.levels + 1)
    import json; json.dump({"cols": cols, "rows": rows, "counts": hist.tolist()}, open(stem + "-counts.json", "w"))
    print(f"{os.path.basename(a.image)}: grid {cols}x{rows}, cell {cell_in:.3f} in, levels used {hist.tolist()}")
    print("->", stem + "-NUMBER.png / -SOLVED.png / -preview.jpg" + ("" if a.no_key else " / -KEY.png"))
