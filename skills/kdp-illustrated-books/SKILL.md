---
name: kdp-illustrated-books
description: >
  Full pipeline for KDP illustrated books - children's picture STORY books, multi-story
  anthologies, comic books and graphic novels, plus Kindle fixed-layout ebooks and converting
  illustrator spread-art to KDP. Covers character consistency, page typesetting and lettering,
  print covers, and exact KDP format specs. Complements kdp-coloring-book (use that for
  colouring and activity books).
---

# KDP Illustrated Books (Story Books + Comics + Kindle)

Repeatable system for full-colour illustrated books on Amazon KDP. The two hard parts,
**character consistency** and **text/lettering**, are both handled here.

## KDP FORMAT FACTS
- **Upload pace:** go slowly with a new account. A couple of new titles a week is safer than a flood.
- **Trim sizes that matter** (KDP standard list):
  - Landscape kids picture book = **8.25 x 6 in** (the only standard landscape; fits 4:3 art).
  - Comic / graphic novel = **7 x 10** (kids/all-ages), 6x9 (manga), 8.5x11 (big).
  - Square kids = 8.25x8.25 / 8.5x8.5.
  - **10x8 is NOT allowed**: custom paperback max is 8.5 in wide x 11.69 in tall.
- **Page count: multiple of 4 for comics; minimum 24 pages for ANY paperback.** A single 10-page story
  cannot publish alone; bundle stories into an anthology or add front and back matter.
- **Interior PDF = trim + bleed.** KDP bleed = +0.125 in on the OUTER edges only: page size =
  **(trim_w + 0.125) x (trim_h + 0.25)**. E.g. 8.25x6 -> **8.375 x 6.25 in = 2512 x 1875 px @300dpi**.
  Symmetric +0.125 on all sides (8.5x6.25) FAILS KDP's trim check.
- **Colour ink: decide Standard vs Premium, and CAP THE PAGE COUNT, before drawing a page.** Colour print
  cost scales per page and eats the royalty; a long Standard-Colour kids book can pay only ~$2.50 a copy.
  Run KDP's print-cost calculator for the planned trim, pages and ink FIRST and put the royalty in the
  plan; if it is under ~$3.50, cut pages or raise the price. Premium Colour only when the art needs it
  (photographic or painterly); Standard Colour is fine for flat cartoon art.
- **Premium Colour**, white paper, 300 DPI, glossy cover for kids. Print cost roughly $4.50-8.50 a copy.
- **Price:** no fixed price. Set it per book from the page-1 competitor prices and the KDP print cost for
  that trim and page count; show the user 2-3 options with the royalty for each; the user picks.
- **Cover = wraparound PDF** = (2 x trim_w + spine + 2 x 0.125) x (trim_h + 0.25). Spine = pages x
  **0.002347** (colour paper). Plain spine colour, no spine text.
  **Barcode zone (mandatory check):** nothing in KDP's 2 x 1.2 in box, bottom-right of the BACK panel,
  0.25 in from the spine side and the bottom trim. Open the PDF at full size and check the box by eye. No
  white barcode box drawn. All cover words are set in code, never AI-rendered, and sit 0.25 in or more
  inside the trim.
- **Margins (mandatory, every interior, every rebuild):** on no-bleed and text pages
  `python ~/.claude/skills/kdp-text-book/scripts/preflight.py <interior.pdf>` must exit 0. It measures ALL
  ink, so full-bleed art pages fail it by design; on those, check the TEXT: every word 0.375 in or more
  from the trim, and clear of the gutter for the page count (0.375 in to 150 pages, 0.5 in for 151-300).
- **Fonts:** open-licence (SIL OFL) only, TTFs kept in `<book>/fonts`. The scripts default to
  `fonts/Baloo2.ttf`: download Baloo 2 from Google Fonts (https://fonts.google.com/specimen/Baloo+2,
  SIL Open Font License) and save `Baloo2-VariableFont_wght.ttf` as `<book>/fonts/Baloo2.ttf` (the
  scripts pick weights from the variable font). For comic SFX use an OFL display face such as Bangers
  (`fonts/Bangers-Regular.ttf`). Never ship on a system font you have no embedding licence for.
- **AI disclosure:** answer YES if AI-illustrated, NO if human-illustrated.

## THE TWO HARD PARTS
1. **Character consistency.** Build a **character reference card** once, then pass it as a reference
   into EVERY page or panel generation. Examples with the Higgsfield MCP (paid, credits per image;
   confirm the prompt and cost with the user first): `nano_banana_pro` for soft kids art, `gpt_image_2`
   for comics and anything needing in-image text, with `medias:[{role:"image", value:"<reference id or
   url>"}]`. Google Flow's image models (Nano Banana) also take references and currently cost no Flow
   credits. Iterate the card to approval FIRST (expect several rounds), then lock one style string and
   reuse it verbatim.
2. **Text / lettering.** NEVER bake story text or dialogue into the AI image (it mangles letters, and a
   blurred halo "double-prints"). Generate clean art that leaves negative space, then add text in the
   compositor: a clean white OUTLINE on the text (no halo), sound words big and coloured. For comics:
   speech bubbles, caption boxes and SFX. gpt_image_2 can do in-image SFX and signs if you want.

## PIPELINES (scripts in ./scripts/)
- **Picture story book / anthology:** `scripts/build_picture_book.py <book_dir>` (an example builder
  driven by `book.json`; the format is in the script header). Typesets each story page (cover-fit art +
  outlined text, `[SOUND]` words bigger and red), builds a title page, a copyright page and coloured story
  dividers, pads to an even count, and assembles the interior PDF at trim + bleed, saving pages as JPEG
  q86 to keep the PDF small. Build the wrap cover separately (front = a story illustration + title; back
  = blurb panel).
- **Comic page:** `scripts/build_comic_page.py --panels DIR --script lettering.json --out page.png`. Panel
  grid with black gutters and frames, speech bubbles with tails, cream caption boxes, outlined SFX. Feed
  it 6 clean panel images (`panel1..6.png`). Vary each panel's prompt with a SHOT TYPE (wide establishing
  / mid / close / reaction) for sequential flow. For print, generate panels bigger than 1k.
- **Kindle fixed-layout EPUB:** `scripts/build_kindle.py --pages DIR --cover cover.jpg --title "..."
  --author "..." --out book.epub [--orientation landscape|portrait]` (or import `build_epub(...)`).
  Picture books on Kindle must be **fixed-layout** (reflowable wrecks them). Each composited page = one
  EPUB page. Downscale pages to ~1500 px q80 to stay small. Portrait cover 1600x2560. **Use the 35% royalty
  tier** (no per-MB delivery fee). Picture books are not a Kindle account risk (only colouring, activity
  and write-in books are). Kindle categories use the "Kindle Store > Kindle eBooks > Children's eBooks"
  tree.
- **Spread art to KDP:** `scripts/spread_to_kdp.py SRC.pdf --out-dir DIR [--trim 8.25x6]`. Illustrators
  often hand over 2-page SPREADS; KDP needs SINGLE pages. It renders each spread at 300 dpi, splits it at
  the middle into left and right, cover-fits each to trim + bleed, and rebuilds the cover with a spine.
  CAVEAT: the spread centre tucks into the gutter; check the Previewer (and `_spread_rejoin.png`) for
  faces lost on the fold.

## WORKFLOW
0. VALIDATE the niche before any art is made (see the `kdp-niche-check` skill):
   `kdp-scout niche-score "<niche phrase>" --department books` on 3-6 variants (70+ go / 50-69 needs an
   angle / under 50 show the user the numbers), plus `category-finder`; then `mine` and `score` so step
   7's keywords come from scored data. A GO also needs real BSR: at least 3 of the top 5 product pages
   under BSR 100,000. Character art is the expensive stage; never spend it on an unvalidated niche.
1. Pick the niche and story. Original IP only: no real brands or famous characters. No owned
   characters, look-alike designs, logos or brand names on the cover or in the title, subtitle,
   description or keywords, and no health claims ("for kids with ADHD" is fine, "helps / treats /
   relieves" is not): this is the brand and health gate in `kdp-critic-pass` gates 2 and 3. Search
   Amazon for the exact title before locking it.
2. Design and LOCK the character(s); get the user's approval.
3. Build ONE full sample unit first (one story or chapter: text, page plan, art) and get the user's yes
   on length and format. Then generate the rest on the locked reference (leaving text space).
4. Typeset and letter in the compositor.
5. Wrap cover + interior PDF (correct trim + bleed). COVER GATE first (never design blind): look at the
   top ~20 competitor covers for the niche, save notes (`cover-comps.md`), design to beat them at
   thumbnail size (saturated background, huge stroked type, badges, warm imagery), and check the draft
   against the comps before showing the user.
6. Optional Kindle fixed-layout EPUB + portrait cover.
7. Write LISTING.md. It opens with the print setup the user types in (ink and paper, trim exactly as the
   KDP dropdown prints it, Bleed for these full-bleed interiors, cover finish, KDP-assigned ISBN, AI
   answer), then title, subtitle, age, price options and:
   - **Description: PLAIN TEXT ONLY** (no HTML, bullets, symbols, ampersands, dollar signs or emojis;
     paragraphs split by a blank line): one hook line, five short selling-point lines, the detail, a call
     to action last.
   - **Keyword rule (same in every KDP skill):** draft the 7 slots from `kdp-scout export backend` (never
     by feel), then run the kdp-cover-listing-check `scripts/check.py --listing listing.json` until PASS
     (each slot 50 characters or under, no title words, no brand names, no health claims, no "free").
     Never trust `validate-keywords` on length (it allows 500 bytes). Run the same check on the cover.
   - **Category rule (same in every KDP skill):** 3 paperback + 3 Kindle (Kindle only if there is a
     Kindle edition), each the full path from the top level with the ASIN it came from, read live from
     competitor product pages (Best Sellers Rank block). category-finder only suggests shelves; never
     write a path from memory.
8. Keep a record of every generated image with its prompt, so styles can be reproduced.
9. Handover = ONE folder. Make `<book>/KDP-UPLOAD/` holding ONLY the final files, numbered in upload order
   with the spec in the name (`1-INTERIOR-8.25x6-48pp-BLEED.pdf`, `2-COVER-WRAP-<W>x<H>-spine-<S>.pdf`,
   `3-KINDLE-<NAME>.epub` + `4-KINDLE-COVER-1600x2560.jpg` if there is a Kindle edition,
   `5-<NAME>-LISTING.md`), each verified by script, handed over together, saying what is not in the
   folder yet. Large PDFs go via a cloud drive link.

## GOTCHAS
- gpt_image_2 is SLOW (~3-5 min per image with a reference) and throws transient errors; resubmit the
  lost ones and wait with a timer rather than polling constantly.
- `show_generations(size=N)` (Higgsfield MCP) grabs many recent result URLs in one call. Output URLs vary
  in extension and carry a timestamp, so read the URL; do not construct it.
- MCP image generation can drop under load (502); fire batches of ~10 and resubmit failures.
- Verify every render yourself; eyeball character consistency, do not trust that the prompt held.

## Critic pass
Before any title, cover, listing or print package goes to the user, run the kdp-critic-pass skill (plus
gate 5 for any book that prints facts, quizzes or puzzles). Send only what survives, with one line on what
was caught.

## Review-request pages (optional, every new book)
Each new interior can carry 3 short pages (end of the intro, halfway, back) with 2 QR codes (US + UK)
that go STRAIGHT to the book's Amazon write-a-review page
(`https://www.amazon.com/review/create-review?asin=<ASIN>`, and the same path on amazon.co.uk). Generate
them with the `qrcode` Python package and decode every code with OpenCV to confirm it holds the right ASIN.
Never use a form, an email capture or anything off Amazon, and never offer anything in return for a
review. The paperback ASIN only exists after publishing, so plan a day-1 interior swap before the first
sale. Do not retrofit live, selling books: re-uploading takes them offline.
