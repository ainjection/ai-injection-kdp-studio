#!/usr/bin/env python
"""
make_color_mosaic.py - turn ONE image into a KDP "colour by number mystery mosaic" set
on a BLACK page, the format that actually sells (verified 18 Sep 2026 against the
page-1 books: black backgrounds, small dot/hex cells, one master palette per page).

  <stem>-NUMBER.png   the puzzle: black page, numbered outline cells, palette strip
  <stem>-SOLVED.png   the reveal: same cells filled with their palette colour
  <stem>-preview.jpg  small view of the reveal - does the picture read at thumbnail size?

Background cells carry NO dot, so the black page shows through and the colourist only
fills the subject. Sized for 8.5x11 single-sided pages at 300 DPI.

Usage:
  python make_color_mosaic.py IMAGE [--out DIR] [--grid 40] [--shape circle|hex|square]
                              [--trim 8.5x11] [--margin 0.45] [--dpi 300] [--title "..."]

GUTTER: KDP wants 0.375 in up to 150 pages and 0.5 in for 151-300. With a bleed trim of
8.625 x 11.25, --margin 0.575 gives 0.45 in from the trim (fine to 150 pages) and
--margin 0.65 gives 0.525 in (use it for any book over 150 pages, e.g. the combined 100).
"""
import argparse, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# 15 marker-matchable colours. Index 0 is "no cell" (stays black page).
PALETTES = {
    "halloween": [
        ("orange",       (245, 124,  31)),
        ("dark orange",  (199,  91,  18)),
        ("yellow",       (255, 201,  60)),
        ("cream",        (242, 237, 227)),
        ("light grey",   (154, 160, 166)),
        ("dark grey",    ( 91, 100, 112)),
        ("purple",       (122,  79, 191)),
        ("dark purple",  ( 74,  42, 122)),
        ("light green",  (123, 192,  67)),
        ("dark green",   ( 60, 122,  46)),
        ("red",          (192,  57,  43)),
        ("pink",         (232, 111, 166)),
        ("brown",        (139,  90,  43)),
        ("navy",         ( 28,  34,  78)),
        ("black",        ( 12,  12,  12)),
    ],
    # same structure for the Christmas books: reds, greens, gold, snow, night blue
    "christmas": [
        ("red",          (200,  38,  46)),
        ("dark red",     (128,  20,  30)),
        ("green",        ( 46, 139,  70)),
        ("dark green",   ( 20,  78,  46)),
        ("gold",         (226, 176,  52)),
        ("yellow",       (255, 220,  90)),
        ("white",        (248, 248, 246)),
        ("light grey",   (170, 176, 184)),
        ("light blue",   (150, 200, 235)),
        ("blue",         ( 52, 110, 190)),
        ("navy",         ( 24,  36,  84)),
        ("brown",        (128,  84,  46)),
        ("pink",         (240, 150, 180)),
        ("orange",       (235, 130,  50)),
        ("black",        ( 12,  12,  12)),
    ],
}
PALETTE = PALETTES["halloween"]
LABELS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "A", "B", "C", "D", "E", "F"]


def label(i):
    """Palette index -> the single character printed in the cell. Two-digit numbers put
    visibly more ink in a cell and gave the picture away before colouring."""
    return LABELS[i]


PAGE_BG = (0, 0, 0)
OUTLINE = (150, 150, 150)
NUMBER_INK = (215, 215, 215)


def load_font(size, bold=True):
    for p in (("fonts/OpenSans-Bold.ttf",) if bold else ()) + ("fonts/OpenSans-Regular.ttf",):  # OFL fonts from Google Fonts
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _page_mask(white):
    """White pixels reachable from the border = the page the art was drawn on.
    White INSIDE the drawing (a ghost, a skull, bone) is paint and must keep its dots.
    Flood fill from the border with a scanline queue; no scipy needed."""
    h, w = white.shape
    page = np.zeros_like(white)
    stack = []
    for x in range(w):
        for y in (0, h - 1):
            if white[y, x]:
                stack.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if white[y, x]:
                stack.append((y, x))
    while stack:
        y, x = stack.pop()
        if page[y, x] or not white[y, x]:
            continue
        x0 = x
        while x0 > 0 and white[y, x0 - 1] and not page[y, x0 - 1]:
            x0 -= 1
        x1 = x
        while x1 < w - 1 and white[y, x1 + 1] and not page[y, x1 + 1]:
            x1 += 1
        page[y, x0:x1 + 1] = True
        for ny in (y - 1, y + 1):
            if 0 <= ny < h:
                row = white[ny, x0:x1 + 1] & ~page[ny, x0:x1 + 1]
                for dx in np.flatnonzero(row):
                    stack.append((ny, x0 + int(dx)))
    return page


def _shave_border(im, min_frac=0.05, cap_white=0.36, cap_colour=0.12, white=238, frac=0.85):
    """The illustrator keeps drawing a frame despite the prompt: usually white, sometimes a
    coloured bar, sometimes with the subject overflowing it. A row/column is frame when
    at least `frac` of its pixels are one colour. White frames may be shaved up to 36%
    per edge (some sources are letterboxed that deep); coloured ones up to 12%, so a big
    flat sky is never cut away."""
    w, h = im.size
    rgb = np.asarray(im.convert("RGB"))
    q = (rgb // 20)                                   # coarse colour bins
    def frame(line):                                  # line: (n, 3) quantised pixels
        vals, counts = np.unique(line, axis=0, return_counts=True)
        k = counts.argmax()
        if counts[k] / len(line) < frac:
            return None
        return bool((vals[k] * 20 + 10).min() >= white)
    def shave(get_line, limit_fn):
        n = int(min_frac * min(w, h))
        while True:
            f = frame(get_line(n))
            if f is None or n >= limit_fn(f):
                return n
            n += 1
    lim = lambda is_white: int((cap_white if is_white else cap_colour) * min(w, h))
    t = shave(lambda n: q[n], lim)
    b = shave(lambda n: q[h - 1 - n], lim)
    l = shave(lambda n: q[:, n], lim)
    r = shave(lambda n: q[:, w - 1 - n], lim)
    return im.crop((l, t, w - r, h - b))


INK_MIN_COVER = 0.34   # a cell needs this much colourable ink before it earns a dot
DARK = 70              # <= this luma is the drawing's black outline, not a colour
LIGHT = 236            # >= this on every channel is the white page behind the art


def subject_mask_and_colour(img, cols, rows, cell_px=14, fill=False):
    """Fit the image to a cols x rows grid. Returns (mask, idx).

    The art is bold flat vector with THICK BLACK OUTLINES. Those outlines are not a
    colour to fill - on a black page they are already the right colour - so they are
    excluded from both the mask and the cell average. Averaging them in was what turned
    every reveal into grey and white speckle.
    """
    im = img.convert("RGBA")
    if fill:
        im = _shave_border(im)
    a = np.asarray(im).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3]
    luma = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    white = (rgb.min(axis=2) >= LIGHT) | (alpha <= 20)
    page = _page_mask(white)                      # only white CONNECTED TO THE BORDER is the page;
    ink = (~page) & (luma > DARK)                 # a white ghost keeps its dots
    ys, xs = np.where(~page)                      # crop to the whole drawing, outline included
    if len(xs) > 50 and not fill:
        pad = int(0.02 * max(im.size))
        box = (max(0, xs.min() - pad), max(0, ys.min() - pad),
               min(im.size[0], xs.max() + pad), min(im.size[1], ys.max() + pad))
        im = im.crop(box)
        rgb = rgb[box[1]:box[3], box[0]:box[2]]
        ink = ink[box[1]:box[3], box[0]:box[2]]

    # resample onto the grid at cell_px per cell so each cell has real pixels to average
    tw, th = cols * cell_px, rows * cell_px
    h0, w0 = ink.shape
    s = (max if fill else min)(tw / w0, th / h0)   # fill: cover the grid and crop the overspill
    nw, nh = max(1, round(w0 * s)), max(1, round(h0 * s))
    rgb_s = np.asarray(Image.fromarray(rgb.astype(np.uint8)).resize((nw, nh), Image.LANCZOS)).astype(np.float32)
    ink_s = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS)) > 140
    big_rgb = np.zeros((th, tw, 3), np.float32)
    big_ink = np.zeros((th, tw), bool)
    if fill:
        oy, ox = (nh - th) // 2, (nw - tw) // 2
        big_rgb[:, :] = rgb_s[oy:oy + th, ox:ox + tw]
        big_ink[:, :] = ink_s[oy:oy + th, ox:ox + tw]
    else:
        oy, ox = (th - nh) // 2, (tw - nw) // 2
        big_rgb[oy:oy + nh, ox:ox + nw] = rgb_s
        big_ink[oy:oy + nh, ox:ox + nw] = ink_s

    pal = np.array([c for _, c in PALETTE], dtype=np.float32)
    mask = np.zeros((rows, cols), bool)
    idx = np.zeros((rows, cols), int)
    for j in range(rows):
        for i in range(cols):
            cell = big_rgb[j * cell_px:(j + 1) * cell_px, i * cell_px:(i + 1) * cell_px]
            m = big_ink[j * cell_px:(j + 1) * cell_px, i * cell_px:(i + 1) * cell_px]
            if fill:
                # every cell is a cell. Outline-heavy cells go to black, which is a colour in
                # the key, exactly as the printed mosaics that sell do it.
                med = np.median(cell.reshape(-1, 3), axis=0)
                mask[j, i] = True
            else:
                if m.mean() < INK_MIN_COVER:
                    continue
                med = np.median(cell[m], axis=0)
                mask[j, i] = True
            idx[j, i] = int(((med - pal) ** 2).sum(axis=1).argmin())
    return mask, idx


def geometry(trim_in, margin_in, dpi, cols, strip_in):
    W, H = int(round(trim_in[0] * dpi)), int(round(trim_in[1] * dpi))
    m = int(round(margin_in * dpi))
    strip = int(round(strip_in * dpi))
    pw = W - 2 * m
    ph = H - 2 * m - strip - int(round(0.32 * dpi))   # 0.32 in foot band for the puzzle number
    c = pw / cols
    rows = int(ph // c)
    gx = m
    gy = m + strip + int((ph - rows * c) / 2)   # the palette strip owns the band under the top margin
    return (W, H), m, strip, c, rows, gx, gy


def draw_cell(d, shape, x0, y0, c, fill, outline, width):
    pad = c * 0.08
    box = [x0 + pad, y0 + pad, x0 + c - pad, y0 + c - pad]
    if shape == "square":
        d.rectangle(box, fill=fill, outline=outline, width=width)
    elif shape == "hex":
        cx, cy = x0 + c / 2, y0 + c / 2
        r = (c / 2 - pad)
        pts = [(cx + r * np.cos(np.pi / 6 + k * np.pi / 3), cy + r * np.sin(np.pi / 6 + k * np.pi / 3)) for k in range(6)]
        d.polygon(pts, fill=fill, outline=outline)
    else:
        d.ellipse(box, fill=fill, outline=outline, width=width)


def draw_mono_key(d, W, m, strip, font):
    """Two rows of  (n) name  with an empty circle to self-swatch. No colour ink anywhere,
    which is what lets the whole interior print as black and white."""
    n = len(PALETTE)
    per_row = 5
    rowh = strip // 3
    r = int(rowh * 0.30)
    colw = (W - 2 * m) // per_row
    for i, (name, _) in enumerate(PALETTE):
        row, col = divmod(i, per_row)
        x = m + col * colw
        cy = m + row * rowh + rowh // 2
        d.ellipse([x, cy - r, x + 2 * r, cy + r], outline=(200, 200, 200), width=3)
        t = label(i)
        d.text((x + r, cy), t, fill=NUMBER_INK, font=font, anchor="mm")
        d.text((x + 2 * r + int(r * 0.6), cy), name, fill=(190, 190, 190), font=font, anchor="lm")


def draw_palette_strip(im, d, W, m, strip, font):
    """15 swatches with their numbers, on every page.
    The strip starts at the full margin, not half of it: at half margin its top edge landed
    0.16 in from the trim, inside KDP's 0.25 in safe zone, on all 50 pages."""
    y = m
    n = len(PALETTE)
    gap = int(strip * 0.18)
    sw = min(int((W - 2 * m - (n - 1) * gap) / n), int(strip * 0.62))
    total = n * sw + (n - 1) * gap
    x = (W - total) // 2
    for i, (_, rgb) in enumerate(PALETTE):
        bx = x + i * (sw + gap)
        d.rounded_rectangle([bx, y, bx + sw, y + sw], radius=int(sw * 0.22), fill=rgb, outline=(90, 90, 90), width=2)
        t = label(i)
        bb = d.textbbox((0, 0), t, font=font)
        d.text((bx + (sw - (bb[2] - bb[0])) / 2 - bb[0], y + sw + int(sw * 0.12)), t, fill=NUMBER_INK, font=font)


STRIP_IN = {"swatches": 0.75, "mono": 1.15}


def render(mask, idx, stem, trim_in, margin_in, dpi, cols, rows, shape, title, key="swatches"):
    (W, H), m, strip, c, _, gx, gy = geometry(trim_in, margin_in, dpi, cols, STRIP_IN[key])
    f_num = load_font(max(8, int(c * 0.44)))
    f_pal = load_font(int(dpi * 0.11))
    f_ttl = load_font(int(dpi * 0.17))

    for solved in (False, True):
        im = Image.new("RGB", (W, H), PAGE_BG)
        d = ImageDraw.Draw(im)
        if key == "mono":
            draw_mono_key(d, W, m, strip, load_font(int(dpi * 0.115), False))
        else:
            draw_palette_strip(im, d, W, m, strip, f_pal)
        for j in range(rows):
            for i in range(cols):
                if not mask[j, i]:
                    continue
                v = int(idx[j, i])
                x0, y0 = gx + i * c, gy + j * c
                if solved:
                    draw_cell(d, shape, x0, y0, c, PALETTE[v][1], None, 0)
                else:
                    draw_cell(d, shape, x0, y0, c, None, OUTLINE, max(2, int(c * 0.10)))   # heavy ring: ink is ring-dominated, glyph weight matters less
                    t = label(v)
                    bb = d.textbbox((0, 0), t, font=f_num)
                    d.text((x0 + (c - (bb[2] - bb[0])) / 2 - bb[0], y0 + (c - (bb[3] - bb[1])) / 2 - bb[1]),
                           t, fill=NUMBER_INK, font=f_num)
        if title:
            # the puzzle's number: the reveals gallery and the tracker at the back are
            # useless without it, since a mystery mosaic has no other label
            bb = d.textbbox((0, 0), title, font=f_ttl)
            d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], H - m - (bb[3] - bb[1]) - int(dpi * 0.05)),
                   title, fill=(175, 175, 175), font=f_ttl)
        im.save(f"{stem}-{'SOLVED' if solved else 'NUMBER'}.png", dpi=(dpi, dpi))
        if solved:
            prev = im.crop((gx, gy, int(gx + cols * c), int(gy + rows * c)))
            prev.thumbnail((420, 420), Image.LANCZOS)
            prev.save(stem + "-preview.jpg", quality=88)
    return c / dpi


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--out", default=None)
    ap.add_argument("--grid", type=int, default=40, help="cells across the printable width")
    ap.add_argument("--shape", default="circle", choices=("circle", "hex", "square"))
    ap.add_argument("--trim", default="8.5x11")
    ap.add_argument("--margin", type=float, default=0.45)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--title", default="")
    ap.add_argument("--fill", action="store_true", help="number every cell, background too: the real mystery format")
    ap.add_argument("--palette", default="halloween", choices=tuple(PALETTES))
    ap.add_argument("--key", default="swatches", choices=("swatches", "mono"),
                    help="mono = numbers, empty circles and colour names only, so the page prints black and white")
    a = ap.parse_args()
    PALETTE[:] = PALETTES[a.palette]      # module-level list, so every helper sees the chosen set
    tw, th = (float(v) for v in a.trim.lower().split("x"))
    out = a.out or os.path.dirname(os.path.abspath(a.image))
    os.makedirs(out, exist_ok=True)
    stem = os.path.join(out, os.path.splitext(os.path.basename(a.image))[0])
    _, _, _, _, rows, _, _ = geometry((tw, th), a.margin, a.dpi, a.grid, STRIP_IN[a.key])
    mask, idx = subject_mask_and_colour(Image.open(a.image), a.grid, rows, fill=a.fill)
    cell_in = render(mask, idx, stem, (tw, th), a.margin, a.dpi, a.grid, rows, a.shape, a.title, a.key)
    cells = int(mask.sum())
    used = sorted(set((idx[mask] + 1).tolist()))
    json.dump({"grid": [a.grid, rows], "cells": cells, "colours_used": used},
              open(stem + "-counts.json", "w"))
    print(f"{os.path.basename(a.image)}: grid {a.grid}x{rows}, cell {cell_in:.3f} in, "
          f"{cells} cells to colour, colours used {used}")


def demo():
    """Self-check: a two-colour blob must produce cells, and only palette indices."""
    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([20, 20, 180, 180], fill=(245, 124, 31, 255))
    d.rectangle([80, 30, 120, 60], fill=(60, 122, 46, 255))
    mask, idx = subject_mask_and_colour(img, 40, 50)
    assert mask.sum() > 200, mask.sum()
    assert idx[mask].min() >= 0 and idx[mask].max() < len(PALETTE)
    assert not mask[0, 0], "corner should be background"
    print("demo ok:", int(mask.sum()), "cells")
