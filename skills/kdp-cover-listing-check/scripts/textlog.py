"""Import this in any PIL cover builder BEFORE drawing. It records every ImageDraw.text call (text, font size, position)
and every box() you register (sample pages, badges), then dump(path, width, height) writes the sidecar check.py reads.

    sys.path.insert(0, os.path.expanduser("~/.claude/skills/kdp-cover-listing-check/scripts")); import textlog
    ... draw as normal ...  textlog.box("tile", (x0, y0, x1, y1))  ...  textlog.dump("front.textlog.json", W, H)
"""
import json
from PIL import ImageDraw

ITEMS, BOXES = [], []
_orig = ImageDraw.ImageDraw.text

def _text(self, xy, text, fill=None, font=None, *a, **k):
    size = getattr(font, "size", 10)
    if str(text).strip():
        ITEMS.append({"text": str(text), "size": int(size), "x": int(xy[0]), "y": int(xy[1]), "canvas": list(self.im.size)})
    return _orig(self, xy, text, fill, font, *a, **k)

ImageDraw.ImageDraw.text = _text

def box(label, rect):
    BOXES.append({"label": label, "rect": [int(v) for v in rect]})

def reset():
    ITEMS.clear(); BOXES.clear()

def dump(path, width, height, region=None):
    """region = (x0, x1) to keep only items whose x falls inside it (e.g. the back panel of a wrap)."""
    keep = [t for t in ITEMS if region is None or region[0] <= t["x"] < region[1]]
    json.dump({"width": width, "height": height, "region": region, "text": keep, "boxes": BOXES}, open(path, "w"), indent=1)
