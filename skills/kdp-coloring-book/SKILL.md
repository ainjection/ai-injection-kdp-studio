---
name: kdp-coloring-book
description: End-to-end system to create and publish a KDP colouring book - validate a niche with live Amazon data, generate bold-and-easy line-art pages with Google Flow image models (no Flow credits) or a paid image model, assemble a KDP-ready interior PDF (300 DPI, blank backs, correct margins), generate the wrap COVER PDF (spine sized to page count), write the LISTING (title, subtitle, 7 keywords, categories, description, price), and optionally build a Kindle fixed-layout EPUB. Also builds monochrome and colour-by-number "mystery mosaic" books. Use when the user wants to "make a coloring book", "KDP coloring book", "color book for Amazon", "create coloring pages for a book", "coloring book cover", "coloring book listing", or a mosaic puzzle book, for any subject (animals, seasonal, mandalas, etc.).
---

> **Be honest about the market.** Plain colouring and other low-content books are crowded and usually
> earn little on their own. Only proceed if `kdp-niche-check` scores 70+ AND its two-part gate passes AND
> the user says go explicitly. Problem-solving non-fiction (`kdp-text-book`) is usually the better lane.

# KDP Colouring Book: full pipeline

Repeatable system with seven stages. The niche is the only hard part; the images are cheap.

## Stage 1: validate the niche (live Amazon)
A strong format is **"Bold & Easy Large Print"** (buyers: seniors, stress relief, beginners, gifting).
Generic mandalas and florals are saturated. Winners = bold-easy format + a SPECIFIC trending subject
(cute animals like capybara, highland cow, axolotl, sea otter, or cosy cottagecore scenes).

**Primary method: kdp-scout** (see the `kdp-niche-check` skill for setup and the full gates):
```bash
kdp-scout niche-score "bold and easy <SUBJECT> coloring book" "<variant>" --department books
kdp-scout category-finder "bold and easy <SUBJECT> coloring book" --department books
```
Run 3-6 subject variants; 70+ = go, 50-69 = needs an angle, under 50 = show the user the numbers and
recommend against. Then mine and score keywords for the winner (`mine`, `score`, `report keywords`);
Stage 6 pulls the 7 backend slots from this data.

Fallback if kdp-scout is blocked: read the Amazon search page by hand or with a scraper
(`https://www.amazon.com/s?k=bold+and+easy+<SUBJECT>+coloring+book&i=stripbooks`) for the results count
(saturation) and top-seller review counts (demand).

Sweet spot = proven demand, not yet swamped by entrenched giants. Watch for **hijacked keywords**
(e.g. "mushroom" is dominated by witchy "book of shadows" titles). Real books sell at **30-50 designs**.

## Stage 2: generate the pages
Google Flow's image models (Nano Banana) currently cost no Flow credits, which makes them the default.
Submit the prompts through your Flow automation of choice, or by hand in the Flow UI: one scene per
prompt, **1 image per prompt, 1:1 ratio**. Paid fallback: Higgsfield `nano_banana_pro` (credits per
image; confirm the prompt and cost with the user before any paid generation). Save pages into the book
folder, numbered by scene.

**Line-art prompt recipe** (one subject per page; reuse the suffix verbatim):
> "Bold and easy coloring book page. [cute subject + simple scene]. Black outline line art ONLY, thick
> bold clean even lines, NO shading, NO gray tones, NO color, pure solid white background, simple rounded
> shapes, minimal background detail, large open spaces to color, kawaii style, centered full-page composition."

Cosy and seasonal scenes read most giftable (hot spring, cafe, bubble bath, flower crown). Include
Halloween, Christmas, Easter and Valentine's pages so the book sells year-round.

**Anti-mockup negatives.** Image models sometimes (~10-15% of pages) render a colouring page as a PHOTO
MOCKUP: the page on a desk, framed by pencils, at an open-book angle, or with stray TEXT or a lamp GLOW.
Those print as garbage. Add to every prompt: "flat 2D line art that fills the entire frame edge to edge, NO
text or words or letters, NO border or frame, NO colored pencils or markers, NO yellow glow or light rays,
NOT a photograph, NOT a book on a desk, NOT a mockup, only the clean line drawing." After generation, QA
with a saturation scan (HSV-saturated-pixel %): pages over ~3% colour are usually mockups; regenerate
those and drop them back in by scene number. Batches can land in separate folders; consolidate by scene number.

## Stage 3: QA before assembling
Read a few generated images yourself. Confirm: bold outlines, NO shading, white bg, recognisable subject,
1024x1024. The subject drifts a little across pages without a character lock; fine for colouring books.

## Stage 4: assemble the KDP-ready interior PDF
```
python scripts/assemble_kdp_pdf.py --images "<folder1>" "<folder2>" \
  --out "<book>/NAME-interior.pdf" --font "<book>/fonts/Baloo2.ttf" \
  --title "Subject Bold & Easy Coloring Book" \
  --welcome "50 cute, simple scenes to color and relax. One design per page; the back of each page is left blank so your colors won't bleed through." \
  --owner
```
What it enforces (checked against KDP help):
- **No bleed**, default trim **8.5x8.5** (square; 1:1 images fit; never force 1:1 into 8.5x11).
- **300 DPI** (upscales 1024 to 2250 px Lanczos, whitens background speckle, centres on a 2550 px page =
  0.5 in margins, clearing KDP's 0.25 in outside / 0.375 in gutter minimums for 24-150 pages).
- **Blank back behind every image** (marker bleed-through protection; KDP counts blanks in the page total).
- Title/welcome page (recto) + blank back so images land on rectos; final page count forced **even**.
- Flags: `--copyright "..."`, `--no-blank-backs`, `--trim 8.5`, `--margin 0.5`, `--font <ttf>`.
- **Fonts:** open-licence (SIL OFL) only, TTFs kept in `<book>/fonts/`. The scripts default to
  `fonts/Baloo2.ttf` relative to where you run them: download Baloo 2 from Google Fonts
  (https://fonts.google.com/specimen/Baloo+2, SIL Open Font License), and save
  `Baloo2-VariableFont_wght.ttf` as `<book>/fonts/Baloo2.ttf`. Never ship on a system font you have no
  licence to embed (Arial, Georgia, Segoe, Comic Sans).
- **Margin preflight (mandatory, every interior, every rebuild):**
  `python ~/.claude/skills/kdp-text-book/scripts/preflight.py "<NAME-interior.pdf>"` must exit 0. Over
  150 pages the gutter minimum rises to 0.5 in: raise `--margin`.
- Books for over-50s or sold as large print: any body text is 16pt or more.

## Stage 5: the cover (wrap PDF)
**Never design blind.** Before generating anything, look at the covers of the top ~20 sellers for the
niche phrase (Amazon search page) and note what they share: palette saturation, type size and stroke,
badges ("Large Print", page count), interior previews on the back, warmth of the imagery. Save notes to
`cover-comps.md`. The cover must beat that wall of thumbnails at postage-stamp size; check the draft
against the comps before showing the user.

A colouring-book cover does NOT use the interior line art. Best sellers do three things: (1) **coloured**
character art, (2) a **huge chunky title with a thick contrasting stroke** that reads as a thumbnail,
(3) a warm patterned background with characters around the title.

**Preferred: image mode.** Generate ONE bold, colourful, full-bleed scene (Flow, or Higgsfield
`nano_banana_pro` at 4k, paid), e.g. "Cute kawaii [subject] coloring book cover, several adorable chibi
[subject]s on a bold bright background of rainbow polka dots / confetti / pastel blocks, professional flat
vector, thick clean outlines, full frame edge to edge, NO text". Then:
```
python scripts/make_kdp_cover.py --out "<NAME-COVER.pdf>" --pages <N> \
  --title "Capybara" --subtitle "Bold & Easy Coloring Book" \
  --tagline "50 Cute & Simple Designs" --audience "For Kids, Teens & Adults" \
  --blurb "<back paragraph>" --front-image scene.png --back-image scene.png [--band R,G,B] \
  --title-font "<book>/fonts/Baloo2.ttf" --body-font "<book>/fonts/Baloo2.ttf"
```
The script cover-fits the art full-bleed across front and back, draws a chunky stroked title plus
subtitle/tagline/audience in ONE white rounded card up top (front) and a "What's Inside" card with the
blurb (back), all inside the safe margin. **No barcode box** is drawn; KDP adds its own.

**Alt: character-scatter mode** (less premium): generate 6 coloured characters on WHITE and pass
`--characters c1..c6`; the script keys out the white and scatters them around the title.

**Barcode zone check (mandatory):** nothing may sit in KDP's 2 x 1.2 in barcode area, bottom-right of the
back panel, 0.25 in in from the spine side and the bottom trim. Open the `.preview.png` at full size and
check the box by eye.

Spine width derives from the FINAL interior page count (build the interior first; regenerate if it
changes). Outputs PDF + a `.preview.png` with red (trim) and green (safe) guide lines: **always Read it and
confirm every text element sits inside the green line.** Baked in: bleed 0.125 in, spine = pages x paper
thickness (white .002252 / cream .0025 / colour .002347), plain spine colour with no spine text.

## Stage 6: the listing
Every `NAME-LISTING.md` opens with a **PRINT SETUP, copy exactly** block so nothing is guessed during
upload: ink and paper (B&W + white paper unless the book says otherwise), trim size, **Bleed vs No Bleed**
(must match the interior build), **cover finish Matte vs Glossy** (glossy for kids/workbooks, matte for
premium/moody covers; say why), KDP-assigned ISBN, series name + ordered/unordered, and the honest
AI-content answer.

Then: Title, Subtitle (the strongest search phrases), Description, and **7 keywords drafted from
kdp-scout's scored slots** (`kdp-scout export backend`, never by feel). Run the kdp-cover-listing-check
`scripts/check.py --listing listing.json` until it prints PASS (each slot 50 characters or under, no title
words, no brand names, no health claims, no "free"). Never trust `validate-keywords` on length.
**Categories** (same rule in every KDP skill): 3 paperback (+ 3 Kindle only if a Kindle edition exists),
each the full path from the top level with the ASIN it came from, read live from competitor product pages;
category-finder only suggests shelves. "Stress relief" as a use is fine; "helps / treats / relieves" a
condition is not. Set an **age range** in the description AND in KDP's Reading age field.

Description: **plain text only** (no emojis, HTML, bullets, symbols, ampersands or dollar signs), a real
age range in the copy, ~1,800-2,800 characters of the 4,000 limit (hook, who it is for, what is inside,
great for, call to action), keywords woven in. Past ~2,800 characters sits below the Read More fold.

End with a pre-publish checklist (upload interior + cover, run **KDP Print Previewer**, enter metadata, set price).

## Stage 7: Kindle eBook edition (optional, and an account risk for colouring books)
Publishing a Kindle version of **writable-space content** (colouring, activity, journals, workbooks) is a
common reason KDP accounts get suspended. For colouring books the default is **PAPERBACK ONLY**. Only
consider a Kindle edition if it is unambiguously view-only / print-at-home (no "write in your Kindle"
framing), and confirm with the user before building or publishing one.

If the user opts in: build it as a cheap fixed-layout companion. Fixed-layout, not reflowable; no blank
backs; no bleed/trim/spine; cover = front-only 1600x2560 JPEG; source the line-art images, not the print
PDF; sRGB, flattened, non-transparent.
```
python scripts/make_kdp_ebook.py --images "<line-art folder>" --hero <cover-hero.png> \
  --out "<NAME-EBOOK.epub>" --cover-out "<NAME-EBOOK-COVER.jpg>" --font "<book>/fonts/Baloo2.ttf" \
  --title "Cozy Critter Days" --subtitle "Bold & Easy Coloring Book" \
  --tagline "50 Cozy Designs" --audience "For Ages 6 to Adult" --author "<your-pen-name>"
```
It upscales each page to 2048 px, strips blank backs, writes a valid fixed-layout EPUB (mimetype stored
first, `rendition:layout=pre-paginated`, one image per page) and renders the 1600x2560 cover. Check it in
**Kindle Previewer 3** on a greyscale profile; if KDP rejects the EPUB, use Kindle Create and export KPF.

## Mosaic puzzle books (optional formats)
- **Monochrome mystery mosaic** (one pen, six marks): `scripts/make_mosaic.py IMAGE` turns one image into
  `-NUMBER.png` / `-SOLVED.png` / `-counts.json`; `scripts/mosaic_book.py --src DIR --out book.pdf
  --title "..."` builds the interior (title, how-it-works, warm-up, stats + puzzle pages, solutions 4-up);
  `scripts/make_mosaic_cover.py --src DIR --pages N --hero 1 --pairs 2 3 4 --title "..."` builds the wrap
  with the barcode zone forced white.
- **Colour-by-number mosaic** on a black page: `scripts/make_color_mosaic.py IMAGE --palette halloween|christmas
  [--fill] [--key mono]`.
- The mosaic scripts look for OFL fonts in `fonts/` (Open Sans and Lora from Google Fonts, static files:
  `OpenSans-Regular.ttf`, `OpenSans-Bold.ttf`, `Lora-Regular.ttf`, `Lora-Bold.ttf`, `Lora-Italic.ttf`).
  Every puzzle book goes through kdp-critic-pass gate 5.

## Pricing (always confirm the live print cost in KDP's calculator)
**Paperback** royalty = 60% x list price - print cost. There is no fixed price: set it per book from the
page-1 competitor prices and the KDP print cost for that trim and page count, show the user 2-3 options
with the royalty for each, and let them pick. Enable Expanded Distribution only if KDP still accepts the
target price with it ticked.
**eBook:** the 70% tier charges a delivery fee per MB; the 35% tier charges none. A fixed-layout image
ebook is large, so compress it under ~5 MB (`--res 1600`, lower JPEG quality) for the 70% tier, or use 35%.

## Deliverables per book: ONE folder, ONE handover
Make `<book>/KDP-UPLOAD/` holding ONLY the final files, numbered in upload order with the spec in the name:
`1-INTERIOR-8.5x8.5-102pp-NO-BLEED.pdf`, `2-COVER-WRAP-<W>x<H>-spine-<S>.pdf`, `3-<NAME>-LISTING.md`.
Verify each by script (page count, page size, pixel size) so the names are true, hand them over together,
and say what is not in the folder yet. Kindle files are added only if the user opted in at Stage 7. The
user does the actual KDP upload and clicks.

## Critic pass
Before any title, cover, listing or print package goes to the user, run the kdp-critic-pass skill. Send
only what survives, with one line on what was caught.

## Review-request pages (optional, every new book)
Each new interior can carry 3 short pages (end of the intro, halfway, back) with 2 QR codes (US + UK)
that go STRAIGHT to the book's Amazon write-a-review page
(`https://www.amazon.com/review/create-review?asin=<ASIN>`, and the same path on amazon.co.uk). Generate
them with the `qrcode` Python package and decode every code with OpenCV to confirm it holds the right ASIN.
Never use a form, an email capture or anything off Amazon, and never offer anything in return for a
review. The paperback ASIN only exists after publishing, so plan a day-1 interior swap before the first
sale. Do not retrofit live, selling books: re-uploading takes them offline.
