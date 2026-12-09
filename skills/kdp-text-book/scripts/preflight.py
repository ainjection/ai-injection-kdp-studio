"""KDP interior preflight: measure the ink on EVERY page and fail if anything sits inside KDP's margins.
Odd pages have the gutter (spine) on the LEFT, even pages on the RIGHT.
Usage: python preflight.py interior.pdf   -> exit 1 on any failure."""
import sys, fitz
from PIL import Image

def gutter_for(n):  # KDP no-bleed minimum inside margin by page count
    for lim, g in ((150, .375), (300, .5), (500, .625), (700, .75)):
        if n <= lim: return g
    return .875

def check(path, outside=0.25, buffer=0.05):  # buffer: KDP previewer flags text sitting ON the line, so demand clear space past it
    d = fitz.open(path); n = len(d); g = gutter_for(n); bad = []; worst = [9, 9]
    for i, pg in enumerate(d, 1):
        pix = pg.get_pixmap(dpi=150, colorspace=fitz.csGRAY)
        im = Image.frombytes('L', (pix.width, pix.height), pix.samples).point(lambda v: 255 if v < 245 else 0)
        bb = im.getbbox()
        if not bb: continue
        l, t, r, b = bb[0] / 150, bb[1] / 150, (pix.width - bb[2]) / 150, (pix.height - bb[3]) / 150
        inside, outer = (l, r) if i % 2 else (r, l)
        worst = [min(worst[0], inside), min(worst[1], min(outer, t, b))]
        if inside < g + buffer or min(outer, t, b) < outside + buffer:
            bad.append('p%d %s: spine-side %.2fin (need %.3f) outer %.2f top %.2f bottom %.2f' % (i, 'odd' if i % 2 else 'even', inside, g, outer, t, b))
    print('%s: %d pages, gutter needed %.3fin, worst spine-side %.2fin, worst outer %.2fin, %d failing pages'
          % (path, n, g, worst[0], worst[1], len(bad)))
    for x in bad[:15]: print('  FAIL', x)
    return not bad

if __name__ == '__main__':
    sys.exit(0 if all(check(p) for p in sys.argv[1:]) else 1)
