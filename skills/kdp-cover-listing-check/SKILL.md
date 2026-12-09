---
model: sonnet
name: kdp-cover-listing-check
description: Mandatory phone-readability and listing check for every KDP book. Fails any cover text too small to read on the Amazon phone app, overlapping or paragraph-heavy back covers, title+subtitle over 2 lines or with repeated words, keyword slots over 50 characters or repeating title words, brand names, health claims, the word "free", and descriptions that do not sell before Read More. Run it on every front, back and listing before anything goes to the user, alongside kdp-critic-pass.
---

# KDP cover and listing check

Why: most Amazon shoppers browse on a phone, where a search-result cover is about 160 px wide. Text
nobody can read at that size is pointless and should not be on the cover.

## The rules

**Front cover**
- Every word must read at 160 px wide. That means a font size of at least cover width / 24 (106 px on a
  2550 px front). Anything smaller comes off. Subtitle sentences, "+ hints" small print and spaced-out
  author lines are the usual offenders.
- Header pattern for puzzle books: the main word huge. Under it, a ruled block with a giant count and the
  two-line book type beside it ("61" + MURDER MYSTERY / LOGIC PUZZLES). Under that, one strip naming the book.
- One title font family plus at most one support font. Centre everything. Nothing slightly off-centre.
- The art style matches the niche best sellers.
- No brand names, characters, logos or look-alike branded objects (a colour-twist cube, a famous doll) in
  the cover words or the cover art, front or back, including the sample pages shown on the back. KDP
  blocks books for this. Brand names inside the book are fine.
- No health claims. "For teens with ADHD" is fine. "Helps", "treats" or "relieves" ADHD, anxiety,
  dementia and the like is a FAIL.

**Back cover**
- A big headline, then 4 to 6 real interior pages laid out side by side in a grid. Never fan or overlap them.
- No paragraphs. At most one big strip (e.g. HINTS + FULL SOLUTIONS) and the publisher name.
- Same size rule as the front. Leave the barcode zone empty (2 x 1.2 in, bottom-right of the back panel).

**Listing**
- Title + subtitle at or under 150 characters (two lines on Amazon). No repeated words between them. It
  must contain one real buyer phrase from Amazon autocomplete.
- The description is written for the part shown before Read More:
  1. One hook line.
  2. Five short selling-point lines, one fact each, as separate paragraphs.
  3. The detail.
  4. A call to action as the very last line.
  Plain text only (letters, numbers, spaces, commas, full stops): no HTML, bullets, symbols, ampersands,
  dollar signs or emojis.
- 7 keyword slots, each at or under 50 CHARACTERS. No slot repeats a word from the title or subtitle.
  Only the one money phrase may repeat a word across slots. Never trust `kdp-scout validate-keywords` on
  length: it allows 500 bytes.
- Never the word "free" in the title, subtitle, description or keywords.
- The same brand and health-claim rule as the cover applies to the title, subtitle, description and all
  7 keyword slots.
- Author name: a person's name (your pen name), never a company or brand-style name; Amazon flags those
  as confusing. Use one house spelling everywhere.
- Series: any book in a series or with sister books names the series and the other titles in the
  description (plain text); the last interior page names the exact Amazon series name and lists the
  others; create or update the KDP series page at upload; update older books' descriptions when a new
  one joins.

**A+ content (if used)**
- A person holding the book.
- Interior pages shown straight, never sideways.
- A comparison chart that links your other books. Pictures of other covers cannot be clicked.
- The same fonts as the cover.

## How to run it

1. In every PIL cover builder, import the logger before drawing, register sample pages, and dump at the end:
   ```python
   import os, sys
   sys.path.insert(0, os.path.expanduser("~/.claude/skills/kdp-cover-listing-check/scripts")); import textlog
   textlog.box("tile", (x0, y0, x1, y1))                 # each sample page on the back
   textlog.dump("front.textlog.json", W, H)              # front
   textlog.dump("back.textlog.json", W, H, region=(0, BL + TW))   # back panel of a wrap
   ```
2. Write `listing.json`: `{"title", "subtitle", "description", "keywords": [7 slots]}`.
3. Run:
   ```
   python scripts/check.py --sidecar front.textlog.json --sidecar back.textlog.json --listing listing.json --front front.png --back back.png --out phone-preview.png
   ```
   It FAILs brand names, health claims and the word "free" in the listing fields and in the cover text
   from the sidecars (word list at the top of check.py; add a word the day it bites you). It cannot see
   pictures, so check the cover ART for branded objects by eye.
4. Exit 1 means fix and re-run. Then Read `phone-preview.png` yourself; it shows each cover at 160 and
   320 px. If you have to squint at a word, it fails even if the script passed. Text inside pictures
   (board labels, interior page samples) is art, not copy, and is exempt.

Covers built outside these scripts (hand-made, AI images) have no sidecar. Run with `--front/--back`
only, and judge the phone preview by eye against the same rules.

Run this before kdp-critic-pass gate 2 (cover) and gate 3 (listing). The critic then attacks whatever survives.
