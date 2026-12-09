"""Render print/cover-wrap.html to PDF and FAIL if any back-cover element enters KDP's barcode box
(2 x 1.2in, bottom-right of the back panel, 0.25in in from the spine side and the bottom trim; +0.1in buffer).
Usage: python cover_check.py  -> exit 1 on overlap"""
import sys, json, os
from playwright.sync_api import sync_playwright
D = os.path.dirname(os.path.abspath(__file__)); m = json.load(open(os.path.join(D, 'book.json'), encoding='utf-8'))
tw, th = [float(x) for x in m['trim'].split('x')]; bl = 0.125; B = 0.1
zx0, zx1 = bl + tw - 0.25 - 2.0 - B, bl + tw - 0.25 + B
zy0, zy1 = bl + th - 0.25 - 1.2 - B, bl + th - 0.25 + B
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1400, 'height': 1000})
    pg.goto('file:///' + os.path.join(D, 'print', 'cover-wrap.html').replace(os.sep, '/'))
    rects = pg.evaluate("""() => [...document.querySelectorAll('.back *')].filter(e => e.children.length == 0 || e.classList.contains('seal') || e.classList.contains('card'))
        .map(e => { const r = e.getBoundingClientRect(); return [e.className || e.tagName, r.left/96, r.top/96, r.right/96, r.bottom/96]; })""")
    pg.pdf(path=os.path.join(D, 'print', 'cover-wrap.pdf'), prefer_css_page_size=True, print_background=True)
    b.close()
bad = [r for r in rects if r[1] < zx1 and r[3] > zx0 and r[2] < zy1 and r[4] > zy0]
low = max(r[4] for r in rects if r[0] in ('seal', 'card') or 'seal' in r[0])
print('barcode box x %.2f-%.2f y %.2f-%.2f in | lowest card/seal bottom %.2f in' % (zx0, zx1, zy0, zy1, low))
for r in bad: print('  OVERLAP', r[0], 'x %.2f-%.2f y %.2f-%.2f' % tuple(r[1:]))
sys.exit(1 if bad else 0)
