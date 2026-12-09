"""KDP cover + listing check. Hard FAILs exit 1. Run on every book before anything goes to the user.

python check.py --sidecar front.textlog.json --sidecar back.textlog.json \
                --front front.png --back back.png --listing listing.json --out phone-preview.png

listing.json = {"title": "...", "subtitle": "...", "description": "...", "keywords": ["slot1", ... 7]}
"""
import argparse, json, re, sys
from itertools import combinations
from pathlib import Path
from PIL import Image

PHONE_W = 160          # px width of a search-result cover on the Amazon phone app
MIN_PHONE_PX = 6.5     # text shorter than this on the phone is a smudge (font size ~ cap height * 1.4)
STOP = {"a", "an", "and", "the", "for", "of", "to", "with", "in", "on", "from", "by", "at", "or"}
fails, warns = [], []

def stem(w): return re.sub(r"(ies|es|s)$", "", w.lower())

# Brand names and health claims: cover text + metadata only (KDP has blocked books for brand names on the cover
# and in metadata). Interior wording is fine.
# ponytail: hand-kept word list, not a trademark database. Add a word the day it bites you.
BRANDS = "barbie, mattel, disney, disneyland, pixar, marvel, mickey, minnie, hasbro, kenner, madame alexander, ginny doll, betsy wetsy, tiny tears, saucy walker, chatty cathy, raggedy ann, hula hoop, wham-o, frisbee, slinky, play-doh, playdoh, lincoln logs, tinkertoy, erector set, mr. potato head, potato head, etch a sketch, easy-bake, spirograph, lite-brite, view-master, viewmaster, crayola, golden books, little golden, nancy drew, bobbsey, hardy boys, dick and jane, dr. seuss, seuss, girl scouts, girl scout, camp fire girls, jell-o, jello, swanson, tupperware, pyrex, corningware, coca-cola, coke, pepsi, kool-aid, pop-tarts, velveeta, wonder bread, campbell's, betty crocker, pillsbury, hershey, m&m, s&h, green stamps, sears, woolworth, montgomery ward, penney, a&p, howard johnson, mcdonald's, breck, revlon, max factor, avon, maybelline, noxzema, aqua net, ford, chevrolet, chevy, buick, oldsmobile, pontiac, plymouth, studebaker, cadillac, rambler, volkswagen, rca, zenith, philco, motorola, general electric, westinghouse, kodak, polaroid, amana, frigidaire, maytag, motown, capitol records, columbia records, seventeen magazine, life magazine, look magazine, tiger beat, keds, weejuns, levi's, maidenform, playtex, samsonite, schwinn, radio flyer, greyhound, pan am, twa, paint by number, paint-by-number, craft master, bell telephone, at&t, western union, bankamericard, mastercard, mtv, nbc, cbs, rubik's, rubik, super bowl, shrinky dinks, pet rock, schoolhouse rock, wonder woman, jordache, big wheel, lego, pokemon, minecraft, nintendo, star wars, harry potter, grinch, bluey, peppa, paddington, elf on the shelf"
_B = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(w.strip()) for w in sorted(BRANDS.split(","), key=len, reverse=True)) + r")(?![A-Za-z])", re.I)
_COND = r"(?:adhd|autism|autistic|dementia|alzheimer'?s?|anxiety|depression|arthritis|sciatica|insomnia|ptsd|ocd)"
_H = re.compile(r"\b(?:help|treat|reliev|cur|heal|reduc|eas)(?:s|es|e|ed|ing)?\b(?:\s+[\w'-]+){0,3}?\s+" + _COND + r"\b|\b" + _COND + r"\s+(?:aid|relief|treatment|cure|therapy|remedy)\b", re.I)

def claims(text, where):
    for b in sorted({m.group(1).lower() for m in _B.finditer(text)}):
        fails.append(f"{where}: brand name '{b}' (KDP blocks brand names on covers and in metadata; describe it generically)")
    for m in _H.finditer(text):
        fails.append(f"{where}: health claim '{m.group(0)}' (say who the book is for, never that it helps, treats or relieves a condition)")
    if re.search(r"\bfree\b", text, re.I):
        fails.append(f"{where}: the word 'free' (keep it out of KDP titles, descriptions and keywords)")

def demo():
    n = len(fails)
    claims("for teens with ADHD who love a tangle of ribbon and a label", "demo"); assert len(fails) == n
    claims("her first Barbie. Helps teens with ADHD focus. dementia aid", "demo"); assert len(fails) == n + 3, fails[n:]
    claims("a free gift", "demo"); assert len(fails) == n + 4, fails[n:]
    del fails[n:]

def cover(path):
    d = json.load(open(path)); W = (d["region"][1] - d["region"][0]) if d.get("region") else d["width"]
    claims("\n".join(t["text"] for t in d["text"]), Path(path).name)
    for t in d["text"]:
        phone = t["size"] * PHONE_W / W
        if phone < MIN_PHONE_PX:
            fails.append(f"{Path(path).name}: '{t['text'][:60]}' is {t['size']}px = {phone:.1f}px on a phone (need {MIN_PHONE_PX}); make it at least {int(MIN_PHONE_PX * W / PHONE_W) + 1}px or remove it")
    tiles = [b["rect"] for b in d["boxes"] if b["label"] == "tile"]
    for (i, a), (j, b) in combinations(enumerate(tiles), 2):
        if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
            fails.append(f"{Path(path).name}: sample pages {i + 1} and {j + 1} overlap; lay them side by side")
    small_lines = [t for t in d["text"] if t["size"] * PHONE_W / W < MIN_PHONE_PX]
    if len(small_lines) >= 3:
        fails.append(f"{Path(path).name}: {len(small_lines)} lines of small text = a paragraph block nobody can read")

def listing(path):
    L = json.load(open(path, encoding="utf-8"))
    ts = f"{L['title']}: {L['subtitle']}"
    if len(ts) > 150: fails.append(f"title + subtitle is {len(ts)} chars, over 2 lines on Amazon (keep it at or under 150)")
    words = [stem(w) for w in re.findall(r"[A-Za-z]+", ts) if w.lower() not in STOP]
    rep = sorted({w for w in words if words.count(w) > 1})
    if rep: fails.append(f"title + subtitle repeats: {', '.join(rep)}")
    desc = L["description"].strip()
    bad = sorted(set(re.findall(r"[^A-Za-z0-9 ,.\n]", desc)))
    if bad: fails.append(f"description has non plain-text characters: {bad}")
    if len(desc) > 4000: fails.append(f"description {len(desc)} chars, KDP max 4000")
    paras = [p.strip() for p in re.split(r"\n\s*\n", desc) if p.strip()]
    if len(paras[0]) > 200: fails.append(f"description opens with a {len(paras[0])}-char paragraph; open with one hook line under 200")
    pts = paras[1:6]
    if len(pts) < 5 or any(len(p) > 160 for p in pts):
        fails.append("description needs 5 short selling-point lines (each under 160 chars) straight after the hook, before Read More")
    if not re.search(r"\b(grab|get|buy|order|add|pick up|gift)\b", paras[-1], re.I):
        warns.append("last paragraph has no call to action")
    kw = L.get("keywords", [])
    for name, text in (("title + subtitle", ts), ("description", desc), ("keywords", "\n".join(kw))): claims(text, name)
    if len(kw) != 7: warns.append(f"{len(kw)} keyword slots, KDP has 7")
    for i, k in enumerate(kw, 1):
        if len(k) > 50: fails.append(f"keyword slot {i} is {len(k)} chars (max 50)")
    tw = set(words)
    for i, k in enumerate(kw, 1):
        dup = sorted({w for w in re.findall(r"[a-z]+", k.lower()) if w not in STOP and stem(w) in tw})
        if dup: fails.append(f"keyword slot {i} repeats title/subtitle words: {', '.join(dup)} (Amazon already indexes them)")
    kws = [w for k in kw for w in k.lower().split() if w not in STOP]
    rk = sorted({w for w in kws if kws.count(w) > 1})
    if rk: warns.append(f"keyword words used in more than one slot: {', '.join(rk)} (fine only for the one money phrase)")

def phone_preview(front, back, out):
    ims = []
    for p in (front, back):
        if p:
            im = Image.open(p).convert("RGB")
            for w in (PHONE_W, PHONE_W * 2):
                ims.append(im.resize((w, int(im.height * w / im.width)), Image.LANCZOS))
    H = max(i.height for i in ims); sheet = Image.new("RGB", (sum(i.width for i in ims) + 20 * len(ims), H), (255, 255, 255))
    x = 0
    for i in ims: sheet.paste(i, (x, 0)); x += i.width + 20
    sheet.save(out); print("phone preview:", out, "(Read it: if you squint to read a word, it fails)")

ap = argparse.ArgumentParser()
ap.add_argument("--sidecar", action="append", default=[]); ap.add_argument("--listing")
ap.add_argument("--front"); ap.add_argument("--back"); ap.add_argument("--out", default="phone-preview.png")
a = ap.parse_args()
demo()
for s in a.sidecar: cover(s)
if a.listing: listing(a.listing)
if a.front or a.back: phone_preview(a.front, a.back, a.out)
for w in warns: print("WARN", w)
for f in fails: print("FAIL", f)
print("PASS" if not fails else f"{len(fails)} FAIL(S)")
sys.exit(1 if fails else 0)
