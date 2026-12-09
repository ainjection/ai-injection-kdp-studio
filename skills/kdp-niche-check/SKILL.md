---
name: kdp-niche-check
description: Data-driven KDP niche validation and keyword selection using the open-source kdp-scout tool (Amazon autocomplete mining, niche opportunity scoring, backend keyword slots, beatable categories). Use BEFORE starting any KDP book (colouring, illustrated, text, puzzle) and whenever picking a title, subtitle or the 7 backend keywords. Triggers: "check this niche", "validate niche", "kdp keywords", "is this niche worth it", or as Stage 1 called by the kdp-coloring-book / kdp-illustrated-books / kdp-text-book skills.
---

# KDP Niche Check (kdp-scout wiring)

Every KDP book starts here. No book goes into production on gut feel: the niche and the keywords
come from data, or the decision to override the data is the user's, made explicitly.

## The engine

kdp-scout is an open-source (MIT) CLI by rxpelle: https://github.com/rxpelle/kdp-scout
```bash
git clone https://github.com/rxpelle/kdp-scout.git
cd kdp-scout && python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e . && kdp-scout config init
```
Run every command below from that folder with the venv active (`kdp-scout <cmd>` or
`python -m kdp_scout <cmd>`).

If Amazon blocks kdp-scout's direct fetches (short HTML, "Dogs of Amazon" pages), read the Amazon
search and product pages another way: by hand in the browser, or with a scraper such as the Firecrawl
MCP (`firecrawl_scrape`, paid beyond its trial allowance). Product pages carry the real Best Sellers
Rank; search pages do not. Use markdown output, never LLM JSON extraction: it can invent review counts.
Say in niche-check.md which route the numbers came from.

If kdp-scout is not installed at all, the skill still works by hand: Amazon search autocomplete for
the phrases, product pages for BSR and reviews, and the same gates below.

## Stage 1: niche validation (run for EVERY book idea)

**Lanes.** Low-content books (plain colouring books, journals, planners) rarely earn much on their
own. Prefer: handwriting and skills workbooks for one audience, "101 Things" style nostalgia gift
books, puzzle and activity books for one named audience, and problem-solving NON-FICTION of
10-30k words that does "one specific thing for one specific person" (chair exercise for senior women,
calisthenics for men over 50, money skills for teens). Every one still has to pass everything below.

**Stage 0: topic funnel (before any scoring).** Browse Amazon bestseller categories (parenting, teens,
self-help, sports and outdoors, hobbies, personal finance, health and fitness, children's non-colouring)
and list 20-100 titles that are one thing for one person. If you cannot tell what a book is about from
its title, it is not a topic. Too broad ("diet book", "children's stories") is not a topic either.
Optionally put the same brief to two or three other AI assistants for more candidates; their ideas are
candidates only and go through the same scoring and gates.

**THE TWO-PART GATE (hard rule, on top of the score bands).** A niche is only a GO when BOTH hold:
1. **Several books are selling on the exact phrase**: at least 3 results on page 1 with a BSR that
   means real daily sales, not one lone winner.
2. **The sellers are beatable on reviews**: the books that are selling sit under ~150 reviews, and there
   are page-1 books with under 50. One winner with 1,000 reviews and nothing else selling = NO-GO,
   whatever the composite score says.

**REAL BSR REQUIRED.** kdp-scout's sales estimate is a guess from result position and review count,
not sales data. Before calling any phrase a GO, open the top 5 product pages for the exact phrase and
read the real Best Sellers Rank off each. The bar: at least 3 of the top 5 under BSR 100,000 in Books.
Record the gate result next to the score in niche-check.md.

**Two extra competition signals:**
3. **Graveyard check**: look at pages 2-4 of the exact-phrase search, not just page 1. A wall of dead
   books (no reviews, BSR in the millions, cheap covers) = saturated, even when page 1 looks beatable.
   Check before calling it: a pile of copycats is only a graveyard if they are NOT selling. Recent
   clones with dozens to hundreds of reviews each within a few months is a gold rush, not a graveyard.
4. **Search-result count**: read the "over N results" figure for the exact phrase. Under ~5,000 is
   comfortable; 30,000+ means the phrase is a broad category, so go one level more specific
   ("space facts for kids", not "STEM for kids").

```bash
kdp-scout niche-score "<niche phrase>" ["<variant 2>" ...] --department books
```
- Score is a 0-100 composite of top-result BSR, review counts and estimated revenue.
- Run 3-6 phrase variants, not just one.
- 70+ strong go; 50-69 viable if a differentiator exists (style, audience, format); under 50 = show the
  user the numbers and recommend against.
- The score is necessary, not sufficient: the two-part gate must also pass.
- Category beatability for the launch plan:
```bash
kdp-scout category-finder "<niche phrase>" --department books --target-sales 5
```
- **Category rule (same in every KDP skill):** category-finder only suggests shelves. Never write a
  category path from it or from memory. Read every path live: open 3+ competitor product pages, read the
  categories listed under Best Sellers Rank, and follow each to its full path from the top level
  (Books > ... > leaf). Do the same on the Kindle edition pages for the Kindle tree (it differs).
  Give 3 paperback + 3 Kindle (Kindle only if there will be a Kindle edition), each a full path with
  the ASIN it came from.
- Record the winning phrase and score in the book folder (niche-check.md).

## Stage 2: keyword mining and scoring (once per book)

```bash
kdp-scout mine "<winning niche phrase>" --department books
kdp-scout score
kdp-scout report keywords          # top keywords by composite score
kdp-scout explain "<keyword>"      # when a choice needs justifying
```
Optional and paid: DataForSEO search volumes via `kdp-scout config`. Confirm the cost with the user
first; autocomplete-position signals cost nothing.

## Stage 3: title, subtitle, 7 backend keywords

- Title and subtitle words: pick from the TOP of the scored report, phrased naturally.
- Backend slots come from the engine, not from feel:
```bash
kdp-scout export backend
```
  This packs the 7 slots from scored keywords; treat it as a first draft.
- **Keyword rule (same in every KDP skill):** each slot is 50 CHARACTERS or under. Put title,
  subtitle, description and the 7 slots in `listing.json` and run the kdp-cover-listing-check skill's
  `scripts/check.py --listing listing.json`; it must print PASS. It checks slot length, words already in
  the title or subtitle, repeats across slots, brand names, health claims and the word "free".
  Never trust `kdp-scout validate-keywords` on length: it allows 500 bytes and has passed slots of
  56-71 characters. Its other checks are fine.
- Hard rules: no keyword repeats words already in the title or subtitle; no emojis anywhere; never
  the word "free"; no brand names or other authors' titles; no health claims ("for teens with ADHD" is
  fine, "helps / treats / relieves" is not).

## Output contract (what callers get back)

A short block the book skills paste into their project notes:
```
NICHE: <phrase> - score NN/100 (variants: ...)
CATEGORIES: <3 paperback + 3 Kindle full live paths, each with its source ASIN>
TITLE/SUBTITLE basis: <top keywords used>
BACKEND SLOTS: <the 7 slots, each 50 characters or under, check.py PASS>
GATE: books-selling N / top-seller reviews N / sub-50-review page-1 books N / real BSR under 100k: N of top 5 -> PASS or FAIL
VERDICT: GO / GO-WITH-ANGLE / NO-GO (+ one-line why)
```
The user makes the final call on GO-WITH-ANGLE and NO-GO: present numbers, not vibes.

## Critic pass

Before any title, cover, listing or print package goes to the user, run the kdp-critic-pass skill:
fresh subagents attack it as a picky buyer and a picky KDP reviewer at the gates (title/author, cover,
listing, print files). Send only what survives, with one line on what was caught.
