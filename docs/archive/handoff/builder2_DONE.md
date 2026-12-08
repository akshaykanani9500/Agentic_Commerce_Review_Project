# Builder 2 DONE (content and look)

## Built
- `ewom_lab/stimuli/SCHEMA.md` v3 (scenario, review bank, reviewer pool formats).
- `review_bank.yaml`: 259 hotel reviews (51–52 per star). Mean words per star 40.0–43.7 (±5% of grand),
  SD 12–15.6, range 25–88. 3★ mixed; trip-type neutral; generic complaints; placeholders {city} {landmark} {area}.
- `review_bank_goods.yaml`: 130 electric-kettle reviews (25–27 per star), mean 29.5–32.1 words.
- `reviewers.yaml`: 82 reviewers (55 India, 27 international), 5 trip types balanced.
- `scenarios/*.yaml`: 12 hotel scenarios (6 legacy adapted + Hyderabad, Chennai, Kochi, Udaipur, Rishikesh,
  Kolkata; purposes Business 3, Solo 3, Couple 2, Family 2, Friends 2) + `goods_electric_kettle`.
  Old-format files removed from `ewom_lab/stimuli/` root (originals remain in legacy_reference).
- Site: `site/templates/{base,macros,home,results,room}.html`, `static/style.css`, `static/kettle-placeholder.svg`.
  Modern booking look, offline (no CDN/fonts), SVG half stars, histogram bars (none/counts/percent),
  headline line, Verified stay/purchase badge, trip tag, goods variant, accessible (landmarks, aria labels,
  skip link, focus outlines).
- `docs/REVIEW_STYLE_RESEARCH.md`; `ewom_lab/tests/test_stimuli.py` (27 tests).

## Test
`python -m pytest ewom_lab/tests/test_stimuli.py -q`; `python -m ewom_lab validate`; `python -m ewom_lab serve`
then `/preview?scenario=mumbai_bkc_business&block=p4_composite&cell=labels_count`.

## Known gaps
- Some wifi complaints mention "work" ("could not work"), a mild Business cue; balanced across cells since
  texts are drawn independently of cell.
- Star–text agreement is checked lexically only; a human read of the bank is still advised.
- Full suite: 1 failure in test_analysis_studio.py::test_studio_starts (Builder 3, create_studio(start_site=)), not mine.

## Round 2 (human-style read of both banks)
- Read all 259 hotel and 130 kettle reviews one by one. Fixes:
  - Work/business hints removed from wifi and other reviews (e.g. "could not work", "work desk", "GST invoice",
    "upload big files", "got my work done", "work stays").
  - Facts that could make one room objectively different, or that clash with some templates, removed:
    "hotel right on a busy junction", "hotel bar", "breakfast charged extra", "view was just other buildings",
    "safe not working", "pillow menu", kettle "matte finish" / "blue light".
  - Polished wording toned down ("immaculate", "tastefully done", "temperamental", "truly memorable", repeated
    "genuinely", "Individually these are small things..."); a few Indian-English touches added ("small small
    things", "ok only", "bit dated").
  - Plain titles added: "Good stay", "Nice stay", "Decent stay", "Okay stay", "Average", "Very nice stay",
    "Not worth the price". Star/text agreement re-checked (2 vs 3, 4 vs 5); one 2-star kettle title fixed.
  - 5-star texts trimmed so per-star length also matches in characters: hotel words 39.9-41.2 per level,
    chars 216-231. The 5-star reviews still score a little lower on Flesch reading ease (73 vs 79-83).
- `docs/coder_sheet_star_agreement.csv`: 75 reviews (20%, stratified by star and bank, shuffled, placeholders
  resolved to Mumbai values), star hidden, columns for two blind coders plus mixed/unnatural flags.
  The answer key is `docs/coder_sheet_star_agreement_KEY.csv`; do not give it to coders.
- Results: test_stimuli 27 passed, full suite 97 passed; `python -m ewom_lab checks` shows 0 failing profiles,
  0 pairing failures, and all star levels within 10% of the grand mean length.
- builder3_DONE.md had not appeared yet, so README/STUDIO_GUIDE were not reviewed.

## Round 3
- The research footer now shows only on `/` and `/preview*`. Trial pages (`/trial/...`, `/e/.../trial/...`) never
  show it. Tests for this are in test_stimuli.py (footer per path, home/preview via the app, and no internal
  fields on trial pages).
- A small "Guest rating" (goods: "Customer rating") label now sits above the badge, matching the PDF's
  summary line.
- `docs/handoff/builder2_to_builder3.md`: first-time-user review of the README, SETUP_VSCODE and
  STUDIO_GUIDE, plus a HYPOTHESES.md vs PDF check.
