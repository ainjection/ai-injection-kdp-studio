---
name: kdp-text-book
description: Full pipeline for KDP TEXT books built with an HTML-to-PDF text engine - problem-solving non-fiction, kids' fact books, "101 Things" nostalgia gift books and quiz or word-search gift books. Validated niche, title, outline, written and fact-checked manuscript, paperback interior PDF, Kindle EPUB, wrap cover, listing and a numbered KDP-UPLOAD folder. Holds the margin preflight (scripts/preflight.py) and barcode check (scripts/cover_check.py) that every KDP interior and wrap must pass. Use when the user asks for a non-fiction book, a text book, a facts or trivia book, a born-in-year book, or says "write a book for KDP". Use kdp-coloring-book for colouring books and kdp-illustrated-books for picture books.
---

# KDP Text-Book Pipeline

Turn a topic into a KDP-ready **text non-fiction** book: validated niche, title, A-to-B outline, written
and fact-checked manuscript, **EPUB (Kindle) + paperback PDF + cover + 3D mockup + listing**. This is the
text counterpart to `kdp-coloring-book`. Claude writes the manuscript directly so every fact can be
grounded.

**Why text books:** colouring books, planners and journals are writable/low-content, so they are
paperback-only (a Kindle edition is an account risk). A text book is allowed on **Kindle too** (70%
royalty tier), which means a bigger market and faster title stacking.

## Stage 1: validate the niche (profit, not passion)
Pick a niche with real demand and a beatable gap, ideally one that supports a **title stack** (5+ related
books for one audience). **Validate with kdp-scout FIRST** (see the `kdp-niche-check` skill):
`kdp-scout niche-score "<phrase>" --department books` on 3-6 phrase variants (70+ go / 50-69 needs an
angle / under 50 recommend against, with the numbers), plus `category-finder`, then `mine`, `score`,
`report keywords` so Stage 2's title and Stage 5's keywords come from scored data. Web search supplements
for audience and pain research.

Look for: an urgent painful problem, a buyer who pays without hesitation, evergreen demand, and an
entrenched but *heavy, intimidating* market leader that leaves room for a "short, simple, do-this-first"
book. **Always stop at a CHECKPOINT** and get the user's sign-off on niche + title + outline BEFORE
writing; never burn a full draft on an unapproved concept.
Compliance: no major-brand subjects; for health, legal or money niches, frame it as practical support
(NOT advice) and include a "not medical/legal/financial advice" disclaimer.

## Stage 2: title FIRST, then outline
The title sets the scope, never the other way round. It competes head-on with the other titles on the
results page, so build it to beat a NAMED competitor: pull the top 5 titles and subtitles for the phrase,
then title = the **exact topic phrase** (so it indexes) + a subtitle that out-values them with **a
number** ("50+ stories", "28-day plan"), **a demographic** ("for women over 50", "ages 8-12"), **an
outcome** ("to feel younger", "without the gym") and, where true, **a format claim** ("fully
illustrated", "large print", "10 minutes a day"). One thing for one person, more of it, easier.
Example pattern: "Chair Tai Chi Made Easy for Senior Women: Gentle 10-Minute Seated Workouts to Tone Up
and Feel Stronger". Only THEN outline to that title: Intro, 5-7 step chapters, "getting more help",
Conclusion, Resources. Every chapter moves the reader one step towards the promised outcome. Read the
top 5 competitors' critical reviews ("what's missing, what annoyed people") and put the fix in the outline.

## Stage 3: write and GROUND
Write in this order, never all at once: table of contents, one outline per chapter (points, example,
exercise, takeaway), one chapter at a time from its outline, a de-AI editing pass on every chapter
(clichés, em-dash runs, redundancies; the public stop-slop skill works well if you have it), then
compare final to first draft and cut what still reads machine-made.
Write the manuscript as `source/manuscript.md` in the markdown subset documented at the top of
`scripts/build_text_book.py` (chapters, sections, pull-quotes, checklists, fill-in fields, tables, cards,
quizzes, word searches, answer pages). Warm, plain, concrete; full paragraphs, not bullet soup. Length:
a proof ~5-7k words (24+ pages at 5x8 to clear KDP's minimum); real books 15-25k.
**Grounding pass (non-negotiable for how-to):** verify every hard fact (helpline numbers, statistics,
organisation names, prices, procedures) by web search before shipping. AI how-to hallucinates, and a
wrong instruction means returns.
**Facts, trivia, quizzes and puzzles go through kdp-critic-pass GATE 5 before any proof reaches the
user:** an independent agent web-verifies EVERY item with a source logged per item, and every puzzle is
re-solved from the printed page.

## Stage 3.5: make it a TOOL, not a passive read
A warm prose-only book can still feel thin; buyers want something they USE. Default modules (they can
roughly double a short guide and justify a higher price; the toolkit can double as a standalone
printable or email lead magnet):
- **"Read This First" quick-start page** up front + an urgent **red-flags callout** (`> ...`): people in
  a crisis do not read linearly.
- **"A Note From Me"** author note (warmth and trust).
- **A "Common Hard Moments: What to Say" scenario chapter**: 12-15 specific situations, each with a *Try:*
  script + *Why:* reason.
- **A fill-in TOOLKIT in the back matter** using the workbook blocks: `- [ ] task` (checkbox), `:: Label`
  (writable field; `::` alone = blank rule), `| a | b |` pipe tables with a `|---|` header row (empty cells =
  writable), and `---` page breaks. E.g. emergency info sheet, logs, question checklists, safety
  checklists, self-check pages.
- **"Before You Go"** page: a review request + an optional printable offer (placeholder `[your website]`,
  flagged in the LISTING for the user to set).

**KIDS NON-FICTION variant (fact books, "X for kids", ages 5-12):** the adult toolkit does not fit; use
these instead. They answer the most common competitor complaints ("wall of facts", "nothing to do", "no
pictures", "outdated"):
- **6-8 themed chapters** with a coloured divider page each (near to far, easy to weird), never a flat
  list. Two facts per page with an illustration.
- **A quiz at the end of every chapter** (`??` blocks), 4-6 questions only about that chapter, answers at the back.
- **A certificate page** at the end ("Space Explorer certificate, name + date").
- **Visual appendix**: 2-4 reference spreads.
- **Sources page** listing the reputable sources behind the facts; fact-check every fact against them.
  Dated facts go stale and earn 1-star "outdated" reviews.
- Say "full colour" and "with quizzes" on the cover and in the first two lines of the description, when true.
- **A recurring host character** on the cover, dividers and fact pages sets up a series.
GOTCHA: write `&`, not `&amp;`, in the manuscript; the engine HTML-escapes, so `&amp;` prints literally.
Verify by rasterising pages with PyMuPDF and Reading them.

## Mandatory print checks
**BARCODE PREFLIGHT (every wrap cover):**
`cp ~/.claude/skills/kdp-text-book/scripts/cover_check.py "<book_dir>/" && python "<book_dir>/cover_check.py"`
must exit 0. It reads book.json and print/cover-wrap.html from the folder it sits in (so it only works on
this skill's HTML wraps; needs `pip install playwright && playwright install chromium`), renders
print/cover-wrap.pdf, and exits 1 if any back-cover element enters KDP's 2 x 1.2 in barcode box
(bottom-right of the back panel, 0.25 in from the spine side and bottom, +0.1 in buffer). For any other
wrap, open the PDF at full size and check the box by eye.

**MARGIN PREFLIGHT (every interior, every rebuild):** `python scripts/preflight.py <interior.pdf>` must
exit 0 before ANY interior goes to the user. It measures the ink on every page; spine side = LEFT on odd
pages, RIGHT on even pages; it needs KDP's gutter for the page count + 0.05 in, and outer/top/bottom
0.25 in + 0.05 in. Skipping it is how even-page text ends up on the gutter line.

**FONTS (from the FIRST draft, never swapped in late):** open-licence fonts only (SIL OFL, e.g. from
Google Fonts), with the TTF files kept in `<book_dir>/fonts` and loaded with `@font-face` via book.json
`extra_css`. Never build on a system font you have no embedding licence for (Georgia, Verdana, Arial,
Comic Sans); the engine's CSS default is Georgia, so set the book's font before the first proof. Two
ReportLab gotchas if a builder uses it: (1) registering a font under a name already registered does
nothing, silently, so give every font a new name; (2) two TTF files with the same internal name (static
instances cut from one variable font) collide, so rename the name table in each. Check with
`page.get_fonts()` that every font is embedded.

**LARGE PRINT (set in the brief, before layout):** any book for over-50s or seniors has 16pt body text or
more on every element. Only then say "large print" in the title, subtitle, keywords or the KDP tick box.
Bumping the size on a finished layout overflows pages; rebuild the layout. Check the built PDF with fitz span sizes.

**DEAD-PAGE QA ("one word on a page looks terrible"):** chapters force a page break, so tails can leave
near-empty pages. After building, audit every page with fitz: count non-whitespace characters AND
`len(page.get_drawings())`; flag pages with `chars<160 AND draws<8`. Table and checkbox pages have many
drawings (fine); the book's final page is meant to be short. For 1-2 line widows, trim a redundant
sentence or two from that section to pull the tail back; iterate. For sparse worksheet tails, balance with
`---` page breaks, more useful items and a `::` notes area. Do NOT add an automatic end-of-chapter
ornament: if a chapter fills a page exactly, the ornament spills onto a blank page. Tightening that helps:
line-height 1.46, paragraph margin 0.42em, no half-title page, the TOC on one page. Re-audit until no
non-final sparse pages remain.

## Stage 4: build files (scripts in `scripts/`)
All driven by `book.json` (title, subtitle, author, slug, trim e.g. "5x8", paper, year, disclaimer,
font_size, margins, extra_css; cover keys: cover_tag, short_subtitle, back_blurb, back_bullets,
back_closer, back_foot). Requires Python 3 with `pymupdf`, `pypdf`, `Pillow`, and Chrome or Chromium.
```
# interior HTML (-> Chrome PDF) + EPUB:
python scripts/build_text_book.py "<book_dir>"
chrome --headless=new --no-pdf-header-footer --print-to-pdf="<dir>/print/interior.pdf" "file:///<dir>/print/interior.html"
# page count (needed for the cover spine):
python -c "from pypdf import PdfReader; print(len(PdfReader(r'<dir>/print/interior.pdf').pages))"
# COVER GATE (never design blind): look at the top ~20 competitor covers for the niche phrase, save notes
# to <dir>/cover-comps.md, and design to beat them at thumbnail size (saturated bg, huge type, badges).
# cover wrap PDF + front ebook cover HTML (pass the page count):
python scripts/build_cover.py "<book_dir>" <pages>
chrome ... --print-to-pdf="<dir>/print/cover.pdf" "file:///<dir>/print/cover-wrap.html"
# ebook cover JPEG 1600x2560 (render front HTML to PDF, then raster at dpi=320 with PyMuPDF):
chrome ... --print-to-pdf="<dir>/images/_front.pdf" "file:///<dir>/images/cover-front.html"
python -c "import fitz; fitz.open(r'<dir>/images/_front.pdf')[0].get_pixmap(dpi=320).save(r'<dir>/images/cover-front.jpg')"
# 3D marketing mockup:
python scripts/make_mockup.py "<dir>/images/cover-front.jpg" "<dir>/images/mockup-3d.jpg"
```
**Engine notes:** HTML to Chrome PDF (vector). Interior = serif, justified, 5x8 default, mirrored margins
(gutter side larger), chapters break to a new page, automatic front matter (title page, copyright +
disclaimer, TOC; the book opens on the full title page, no half-title and no blank opening page) + body.
**Warmth is built in:** every chapter opens with a soft stroke-only line-art badge (sunrise, teacup,
book, talk, house, folder, candle, hands, path, sprig; picked from the chapter title), an eyebrow
("CHAPTER N", parsed from a "Chapter N: Title" heading), a centred title, an ornament divider and a
drop-cap first letter. `> text` lines render as centred italic **pull-quotes**; add 4-6 at emotional
beats. Do NOT use photos in a B&W paperback (they print muddy); line art, drop caps and pull-quotes are how
premium self-help books feel warm. Offer AI-generated chapter illustrations (paid image models) only as an
upgrade the user approves. EPUB = valid EPUB3 (nav + toc.ncx, mimetype stored first). Cover engine: spine =
pages x paper thickness (white .002252 / cream .0025 / colour .002347); plain spine colour, no spine text.
**Always rasterise a few interior pages and the cover with PyMuPDF and Read them** before handing over;
render the front via PDF, not a window screenshot, or the 5x8 layout sits in a corner.

## Stage 5: listing and package
`LISTING.md` MUST open with a **PRINT SETUP, copy exactly** block (ink and paper, trim exactly as the KDP
dropdown prints it, Bleed vs No Bleed matching the build, Matte vs Glossy cover with the reason,
KDP-assigned ISBN, series + ordering, honest AI-content answer) so nothing is guessed mid-upload.
Then: title + subtitle + **description in PLAIN TEXT ONLY** (no HTML, bullets, headings, symbols,
ampersands, dollar signs or emojis; paragraphs split by a blank line): one hook line, five short
selling-point lines, the detail and objections, a call to action as the last line.
**7 keyword phrases** drafted from `kdp-scout export backend`. Put title, subtitle, description and
keywords in `listing.json` and run the kdp-cover-listing-check `scripts/check.py --listing listing.json`
until PASS (each slot 50 characters or under, no title words, no brand names, no health claims, no
"free"); never trust `validate-keywords` on length (it allows 500 bytes).
**Categories** (same rule in every KDP skill): 3 paperback + 3 Kindle, each the full path from the top
level with the ASIN it came from, read live from competitor product pages; category-finder only suggests
shelves; never write a path from memory.
**Author:** a person's pen name, never a company or brand-style name (Amazon flags those as confusing).
**Series:** if the book has sister books, the description names the series and the other titles, the last
page lists them, and the KDP series page is created or updated at upload.
**Price:** no fixed price. Set it per book from the page-1 competitor prices and the KDP print cost for
that trim and page count; show the user 2-3 options with the royalty for each (paperback royalty = 60% of
list minus print cost); the user picks. Then a **title-stack roadmap** (the next 4+ books for the same buyer).

**Handover = ONE folder.** Make `<book_dir>/KDP-UPLOAD/` holding ONLY the final files, numbered in upload
order with the spec in the name: `1-INTERIOR-6x9-143pp-NO-BLEED.pdf`,
`2-COVER-WRAP-12.572x9.25-spine-0.322.pdf`, `3-KINDLE-<NAME>.epub` + `4-KINDLE-COVER-1600x2560.jpg` (only
if there is a Kindle edition), `5-<NAME>-LISTING.md`. Verify each by script (page count, page size, pixel
size) so the names are true, hand them over together, and say what is not in the folder yet. Working files
stay in `print/`, `ebook/`, `images/`, `source/`.

## Stage 6: launch (a book that sits there unlaunched does not rank)
Amazon ranks on performance. Every book gets a 30-day launch plan in LISTING.md:
1. **Launch price**: a lower price for the first 2-4 weeks is an option, not a rule. Offer it as one of
   the 2-3 price options; raise once ranking holds.
2. **Reviews**: aim for 20-50 honest reviews in the first month. Use legitimate review-copy routes (ARC
   reader lists, your own community or newsletter). Never incentivised or fake reviews.
3. **Ads**: only as a small test the user approves, on a book, budget and markets they name. Send the
   keywords, bid and budget first. Ads are the lever to get seen, not the business.
4. **Cover at thumbnail**: before launch, check the cover at 120 px wide: the 3-5 selling points (plan
   length, minutes a day, large print, illustrated) must read. If they don't, redo the cover.
5. **Review at day 30**: BSR trend, reviews, sales. Keep, fix the cover or title, or move on.

## Critic pass
Before any title, cover, listing or print package goes to the user, run the kdp-critic-pass skill (plus
gate 5 for any book with facts, trivia, quizzes or puzzles). Send only what survives, with one line on
what was caught.

## Review-request pages (optional, every new book)
Each new interior can carry 3 short pages (end of the intro, halfway, back) with 2 QR codes (US + UK)
that go STRAIGHT to the book's Amazon write-a-review page
(`https://www.amazon.com/review/create-review?asin=<ASIN>`, and the same path on amazon.co.uk). Generate
them with the `qrcode` Python package and decode every code with OpenCV to confirm it holds the right ASIN.
Never use a form, an email capture or anything off Amazon, and never offer anything in return for a
review. The paperback ASIN only exists after publishing, so plan a day-1 interior swap before the first
sale. Do not retrofit live, selling books: re-uploading takes them offline.
