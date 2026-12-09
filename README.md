# AI Injection KDP Studio

Claude Code skills for researching, building, checking and listing Amazon KDP books: niche check, colouring books, illustrated and picture books, text books, covers and listings, and a critic pass.

These skills turn Claude Code into a careful KDP production assistant. They validate a niche with real Amazon data before any work starts, build print-ready interiors and wrap covers with scripts, check every file against KDP's rules (margins, barcode zone, keyword length, plain-text descriptions, brand names, health claims), and put fresh reviewers on everything before it reaches you.

## Who it is for

- Self-publishers who want KDP books built to spec without hand-measuring margins and spines.
- People using Claude Code who want repeatable book pipelines instead of one-off prompts.
- Anyone who has had a KDP upload rejected and wants the checks done before upload, not after.

You still do the KDP upload and the final clicks yourself. The skills prepare a numbered upload folder.

## The skills

| Skill | What it does | Needs |
|---|---|---|
| `kdp-niche-check` | Validates a niche with Amazon data: niche score, a two-part gate (several books selling, sellers beatable on reviews), real Best Sellers Rank, graveyard check, keyword mining, 7 backend keyword slots, live category paths. Stage 1 for every book. | [kdp-scout](https://github.com/rxpelle/kdp-scout) (MIT, open source); optional DataForSEO (paid) or Firecrawl (paid) |
| `kdp-coloring-book` | End-to-end colouring book: line-art prompt recipe, interior PDF (300 DPI, blank backs, KDP margins), wrap cover with spine sized to page count, listing, optional fixed-layout Kindle EPUB. Also monochrome and colour-by-number mystery mosaic books. | Python 3 + Pillow, numpy, reportlab; Google Flow image models (no Flow credits) or Higgsfield (paid) |
| `kdp-illustrated-books` | Picture story books, anthologies and comics: character consistency, outlined story text, comic lettering, trim + bleed interiors, spread-art conversion, fixed-layout Kindle EPUB. | Python 3 + Pillow, PyMuPDF; an image model: Google Flow (no Flow credits) or Higgsfield (paid) |
| `kdp-text-book` | Non-fiction and fact/quiz books: niche to title to outline to grounded manuscript, HTML-to-PDF interior with warm design and workbook blocks, EPUB, wrap cover, mockup, listing, launch plan. Holds the margin preflight and barcode check every KDP book must pass. | Python 3 + PyMuPDF, pypdf, Pillow; Chrome or Chromium; Playwright (for the barcode check) |
| `kdp-cover-listing-check` | Fails cover text unreadable on the Amazon phone app, overlapping back-cover samples, title + subtitle over 150 characters or with repeated words, keyword slots over 50 characters or repeating title words, brand names, health claims, the word "free", and descriptions that do not sell before Read More. | Python 3 + Pillow |
| `kdp-critic-pass` | Spawns a panel of fresh subagents (KDP reviewer, buyer, cold scroller, skeptic) to attack titles, covers, listings and print files before they reach you. Gate 5 fact-checks every fact and re-solves every puzzle. | Claude Code subagents |

## Install

Copy the skill folders into your Claude Code skills directory, then restart Claude Code.

macOS / Linux:
```sh
git clone <this-repo-url> ai-injection-kdp-studio
mkdir -p ~/.claude/skills
cp -r ai-injection-kdp-studio/skills/* ~/.claude/skills/
```

Windows (PowerShell):
```powershell
git clone <this-repo-url> ai-injection-kdp-studio
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force ai-injection-kdp-studio\skills\* "$HOME\.claude\skills\"
```

Install all of them together: the book skills call `kdp-niche-check`, `kdp-cover-listing-check`, `kdp-critic-pass`, and the `kdp-text-book` preflight scripts.

## Requirements

**Tools**
- Python 3.10+ with: `pip install pillow pymupdf pypdf numpy reportlab playwright qrcode opencv-python` then `playwright install chromium`.
- Google Chrome or Chromium (the text-book engine prints HTML to PDF with headless Chrome).
- [kdp-scout](https://github.com/rxpelle/kdp-scout) for niche and keyword data (open source, MIT). Install it in its own folder:
  ```sh
  git clone https://github.com/rxpelle/kdp-scout.git
  cd kdp-scout && python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
  pip install -e . && kdp-scout config init
  ```
  Without it, the niche check can still be done by hand from Amazon autocomplete and product pages.

**Fonts (not bundled)**
KDP embeds your fonts, so use open-licence (SIL OFL) fonts only. Download from Google Fonts and keep them in a `fonts/` folder inside each book folder (the scripts look for `fonts/...` relative to where you run them):
- [Baloo 2](https://fonts.google.com/specimen/Baloo+2): save `Baloo2-VariableFont_wght.ttf` as `fonts/Baloo2.ttf` (colouring and illustrated scripts).
- [Bangers](https://fonts.google.com/specimen/Bangers): `fonts/Bangers-Regular.ttf` (comic SFX).
- [Open Sans](https://fonts.google.com/specimen/Open+Sans) and [Lora](https://fonts.google.com/specimen/Lora), static files: `OpenSans-Regular.ttf`, `OpenSans-Bold.ttf`, `Lora-Regular.ttf`, `Lora-Bold.ttf`, `Lora-Italic.ttf` (mosaic books).
- Text books: any OFL font, loaded through `extra_css` in `book.json`.

**Services**
- Google Flow image models (Nano Banana): currently cost no Flow credits; needs a Google account with Flow access.
- Higgsfield MCP (paid, credits per image): optional image generation for pages, covers and listing images.
- Firecrawl MCP (paid beyond its trial allowance): optional, for reading Amazon pages when direct fetches are blocked.
- DataForSEO (paid): optional search-volume data inside kdp-scout.

The skills ask you to confirm the prompt and cost before any paid generation.

## Credits

- Niche and keyword data come from [kdp-scout](https://github.com/rxpelle/kdp-scout) by rxpelle (MIT licence). It is a separate install and is not included here.

## Licence

MIT, see [LICENSE](LICENSE).

---

Built by AI Injection. For more Claude Code skills, walkthroughs and help building your own pipelines, join the AI Injection community on Skool: https://www.skool.com/ai-injection-4241
