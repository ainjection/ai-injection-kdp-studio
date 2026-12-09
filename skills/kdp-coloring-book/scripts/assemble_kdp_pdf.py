#!/usr/bin/env python
"""
assemble_kdp_pdf.py — turn a folder of square line-art images into a KDP-ready
coloring-book interior PDF.

KDP coloring-book rules baked in (verified against kdp.amazon.com help):
  * No-bleed interior. Margins: outside >= 0.25", inside/gutter >= 0.375"
    (24-150 pages). We center each image with symmetric margins (default 0.5")
    which clears both minimums.
  * BLANK BACKS: every coloring image is followed by a blank page so marker
    bleed-through can't ruin the next design. KDP counts blanks in the page total.
  * Front matter: a title/welcome page (recto) + its blank back, so the first
    image lands on a recto (right-hand) page. Final page count is always even.
  * 300 DPI. Default square trim 8.5x8.5 in. Images upscaled (Lanczos) and the
    near-white background cleaned to pure white.

Usage:
  python assemble_kdp_pdf.py --images DIR [DIR2 ...] --out book.pdf \
      --title "Capybara Bold & Easy Coloring Book" \
      --welcome "50 cute, simple scenes to color and relax..." \
      --owner            # adds a "This book belongs to: ____" line
      [--pattern scene_*.jpg] [--trim 8.5] [--dpi 300] [--margin 0.5]
      [--font fonts/Baloo2.ttf] [--no-blank-backs]
      [--copyright "Copyright ... All rights reserved."]
"""
import argparse, glob, os, re, sys, textwrap
from PIL import Image, ImageDraw, ImageFont

def natkey(p):
    m = re.findall(r'(\d+)', os.path.basename(p))
    return (int(m[-1]) if m else 0, p)

def gather(dirs, pattern):
    files = []
    for d in dirs:
        if os.path.isfile(d):
            files.append(d)
        else:
            files += glob.glob(os.path.join(d, pattern))
    files = sorted(set(files), key=natkey)
    return files

def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def text_block(draw, lines_with_fonts, cx, top, page_w, line_gap):
    """Draw a list of (text, font) center-aligned starting at y=top. Returns next y."""
    y = top
    for text, font in lines_with_fonts:
        if text == "__RULE__":
            draw.line([(cx-700, y+20),(cx+700, y+20)], fill=0, width=6)
            y += 60
            continue
        bbox = draw.textbbox((0,0), text, font=font)
        w = bbox[2]-bbox[0]; h = bbox[3]-bbox[1]
        draw.text((cx - w/2, y), text, fill=0, font=font)
        y += h + line_gap
    return y

def make_title_page(page_px, title, welcome, owner, font_path):
    img = Image.new("L", (page_px, page_px), 255)
    d = ImageDraw.Draw(img)
    cx = page_px // 2
    f_title = load_font(font_path, int(page_px*0.075))
    f_body  = load_font(font_path, int(page_px*0.034))
    f_owner = load_font(font_path, int(page_px*0.040))
    # title (wrapped)
    lines = []
    for chunk in textwrap.wrap(title, width=20):
        lines.append((chunk, f_title))
    lines.append(("__RULE__", f_body))
    if welcome:
        for chunk in textwrap.wrap(welcome, width=42):
            lines.append((chunk, f_body))
    y = text_block(d, lines, cx, int(page_px*0.18), page_px, int(page_px*0.012))
    if owner:
        y += int(page_px*0.06)
        text_block(d, [("This book belongs to:", f_owner),
                       ("______________________", f_owner)],
                   cx, y, page_px, int(page_px*0.02))
    return img

def make_blank(page_px):
    return Image.new("L", (page_px, page_px), 255)

def process_image(path, page_px, img_px):
    lut = [255 if v >= 236 else v for v in range(256)]  # whiten bg speckle, keep lines
    im = Image.open(path).convert("L").resize((img_px, img_px), Image.LANCZOS).point(lut)
    canvas = Image.new("L", (page_px, page_px), 255)
    off = (page_px - img_px) // 2
    canvas.paste(im, (off, off))
    return canvas

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="Coloring Book")
    ap.add_argument("--welcome", default="")
    ap.add_argument("--owner", action="store_true")
    ap.add_argument("--copyright", default="")
    ap.add_argument("--pattern", default="scene_*.jpg")
    ap.add_argument("--trim", type=float, default=8.5)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--margin", type=float, default=0.5)
    ap.add_argument("--font", default="fonts/Baloo2.ttf")
    ap.add_argument("--no-blank-backs", dest="blank_backs", action="store_false")
    args = ap.parse_args()

    page_px = int(round(args.trim * args.dpi))
    img_px  = int(round((args.trim - 2*args.margin) * args.dpi))
    files = gather(args.images, args.pattern)
    if not files:
        print("No images found for pattern", args.pattern, "in", args.images); sys.exit(1)

    pages = []
    # front matter: title/welcome (recto) + blank back
    pages.append(make_title_page(page_px, args.title, args.welcome, args.owner, args.font))
    if args.copyright:
        cp = Image.new("L", (page_px, page_px), 255)
        d = ImageDraw.Draw(cp); f = load_font(args.font, int(page_px*0.028))
        text_block(d, [(l, f) for l in textwrap.wrap(args.copyright, 50)],
                   page_px//2, int(page_px*0.80), page_px, int(page_px*0.012))
        pages.append(cp)
    else:
        pages.append(make_blank(page_px))

    for p in files:
        pages.append(process_image(p, page_px, img_px))
        if args.blank_backs:
            pages.append(make_blank(page_px))

    if len(pages) % 2 != 0:           # KDP needs even page count
        pages.append(make_blank(page_px))

    rgb = [p.convert("RGB") for p in pages]
    rgb[0].save(args.out, save_all=True, append_images=rgb[1:], resolution=float(args.dpi))
    print(f"OK: {args.out}")
    print(f"  images: {len(files)}  total pages: {len(pages)}  "
          f"trim: {args.trim}x{args.trim}in  dpi: {args.dpi}  blank_backs: {args.blank_backs}")

if __name__ == "__main__":
    main()
