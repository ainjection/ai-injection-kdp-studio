---
name: kdp-critic-pass
description: Standing critic pass for every KDP job. Before any title, cover, listing, interior or upload package goes to the user, fresh subagents attack it as a picky buyer and a picky KDP reviewer, and only what survives is sent. Run it from kdp-niche-check, kdp-illustrated-books, kdp-coloring-book and kdp-text-book at the gates below.
---

# KDP critic pass

Why this exists: a single book can go through several cover rounds, a wrong trim size, an invented
category path and an author-name typo. Every one of those is visible to a second pair of eyes told to
find fault, and a fresh reviewer costs little.

## How to run it

**A panel, not one critic.** Spawn in ONE message, in parallel, fresh general-purpose subagents that
each get only the artefacts and their own brief, never your reasoning:
1. **KDP reviewer:** the brief below plus the gate checks.
2. **Buyer:** a gift-buyer or parent with 30 seconds on the Amazon page.
3. **Cold scroller:** sees only the thumbnail-sized cover and title for one second; says what the book
   is, who it is for, and whether they would click.
4. **Skeptic:** hunts claims the interior cannot back, filler, and anything that looks AI-made or cheap.

Reviewers 2 to 4 each score the artefact 1-10 and list their top 3 problems, quoting the text or naming
the spot. Gate 4 (print files) needs only reviewer 1. Anything 2 or more reviewers flag is real. Fix
what is real, ignore pure taste unless the user would care, then send the survivor plus one line saying
what the panel caught.

Brief skeleton for the KDP reviewer (adapt the gate section):

> You are two people: a picky parent buying on Amazon with 30 seconds, and a picky KDP content reviewer.
> Find every reason to reject this. Be specific, quote the offending text or describe the pixel location.
> Do not praise. Report: BLOCKERS (would fail KDP or embarrass us), FIXES (wrong but cheap), TASTE
> (optional). Verify claims yourself: open the files, measure, count characters, fetch the live Amazon page.

## The gates

Before gates 2 and 3, run the kdp-cover-listing-check skill (scripts/check.py). Its FAILs are fixed
first; the critic only sees what passes.

1. **Title, subtitle, series, author.** Trademark or exact-title clash on Amazon (search it); title and
   subtitle length (limits in kdp-cover-listing-check); the author name is the ONE house spelling, a
   person's name, whole name in the Last Name box only; series name matches the existing series page; no
   claim the interior cannot back (colour, page count, question count).
2. **Cover.** Open the PDF or PNG at full size. Wrap size equals KDP's number for the trim and page count
   to 0.001 in, and the trim matches the KDP dropdown text exactly; every glyph inside the safe zone; spell
   every word on the cover aloud (AI art invents misspellings); centred text, no barcode box drawn, no
   blurred or padded strips; back and front share a palette; phone-thumbnail readability.
   **Brand and health gate:** no brand name, character, show, sports league or product name, and no
   look-alike branded object in the art, anywhere on the front, back or the sample pages shown on the back
   (brand names inside the book are fine); no health claim: "for teens with ADHD" is fine, "helps / treats
   / relieves" a condition is a BLOCKER.
3. **Listing.** Keyword slots: check.py printed PASS (50 characters per slot, no title words, no "free");
   never trust `kdp-scout validate-keywords` on length. Categories: 3 paperback + 3 Kindle (Kindle only if
   there is a Kindle edition), each a full path from the top level, read live today from competitor
   product pages (Best Sellers Rank block), with the source ASIN noted; never from memory. Description is
   plain text only and states only what the interior does; the same brand and health gate as gate 2 on
   title, subtitle, description and all 7 keyword slots; price clears the Expanded Distribution minimum if
   ED is on; reading age set.
4. **Print files.**
   - `python ~/.claude/skills/kdp-text-book/scripts/preflight.py <interior.pdf>` exits 0 (margins, every
     page; full-bleed art pages fail it by design, so check the TEXT on those by eye).
   - The barcode box on the back is empty: for kdp-text-book HTML wraps, copy
     `~/.claude/skills/kdp-text-book/scripts/cover_check.py` into the book folder and run it (exit 0); for
     any other wrap, open it at full size and check the 2 x 1.2 in box, bottom-right of the back panel.
   - Every font embedded and open-licence:
     `python -c "import fitz,sys;print(sorted({f[3] for p in fitz.open(sys.argv[1]) for f in p.get_fonts()}))" <interior.pdf>`
   - Body text 16pt or more if the book is for over-50s or says large print.
   - Page count matches the cover's spine; interior page size equals trim (plus bleed if used).
   - No white frame around art; folio inside the safe zone.
   - A contact sheet of EVERY page viewed, not sampled; Kindle EPUB opens and its TOC lands on the right pages.

## Gate 5: facts and puzzles

Run on any book that prints facts, trivia, quiz answers or puzzles, before the interior proof goes to the
user. Writers miss wrong facts in their own content.

- **Facts.** A fresh agent that did not write the content checks EVERY fact, quiz answer and true/false
  item on the web and writes one line per item to `<book>/factcheck.log`: the item, the verdict, the
  source URL. "From my own knowledge" does not count as verified. Fix or cut anything wrong, dated or ambiguous.
- **Puzzles.** The generator proves one solution per puzzle; a second, independent checker re-solves
  every puzzle from the text of the final PDF; at least five are hand-solved from the printed page; each
  answer appears exactly once in its grid. Results go in `<book>/verify.log`.

## Output to the user

Never forward the critic's raw report. Send the fixed artefact and one sentence: "Critic pass caught X
and Y, both fixed." If the critic found nothing, say so in five words.
