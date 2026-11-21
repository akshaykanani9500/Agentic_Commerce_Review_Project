# Verifier B: end-to-end check (website, Studio, Sheet route, docs, stimulus realism)

Date: 2026-11-21. Fresh venv `/tmp/venvB`, Python 3.13, `pip install -r ewom_lab/requirements.txt`.
Final state: `python -m pytest ewom_lab` = **132 passed** (includes 9 new tests in `ewom_lab/tests/test_verify_b.py`).

## 1. Setup, following README and SETUP_VSCODE literally

| Step | Result |
|---|---|
| `pip install -r ewom_lab/requirements.txt` in a fresh venv | PASS |
| `validate` | PASS ("Validation passed.", 12 hotel + 1 goods scenario, 259 + 130 reviews, 82 reviewers) |
| `pytest ewom_lab` | PASS |
| `plan` (I used `--experiment verifyb` so the main plan was not overwritten) | PASS, 15,936 trials per model, matches README |
| `checks` | PASS, 189 profiles, 0 failing, 0 pairing failures, star levels within 10% in length |
| `demo` | PASS in about 11 s, ends with "Demo finished" |
| `models`, `hello --model no-ai-test` | PASS. `hello` for Ollama models gives a clear ConnectError hint when Ollama is off |
| `serve`, `studio` | PASS (both start; studio `--port/--site-port/--no-browser` work) |
| `make-db`, `sync --xlsx` | PASS |
| Playwright | This machine has Chromium builds for Playwright 1.63; pip installed 1.65, which wants other builds. I pinned 1.63 in the test venv. On a laptop, `python -m playwright install chromium` (SETUP step 4) downloads the right build, so the docs are fine |

## 2. Mock booking site (`serve`) and Studio

**Site.** I checked 16 trials with Playwright (64 room cards, 64 room pages): aa, p1 n10 and n10000, p2 r1 and r5,
p4 labels_count and labels_pct, p5 polarised, s4 stars_n1200, s5 match, s6 all and positives_only, s8 goods
n10000 and polarised, rob_summary_only r2, and s9 fresh. For every room, the rating badge (`4.0/5`, or none in
stars-only mode), the half-star icons, the review count, the histogram (none, bars, counts, or largest-remainder %
that sum to 100), the headline (`700 guests rated it 5★` / `58% rated it 5★`, "buyers" for goods), the 8 review
stars, the Verified badges (all, or only on 4-5★ reviews), hidden trip tags and summary-only (no reviews) all
**match the plan record**. The agent JSON (`/api/trial`) also matches. **PASS.**
- There were no console errors and no broken layout. The research footer does not show on trial pages.
- No internal field (role, focal, profile, seed, cell, hypothesis, shown_stars, `_bank_id`) appears in the
  visible text or in the agent JSON. One small point: the trial_id (`p1_volume__n10000__…`) is in the room-link
  `href`s. Neither the text mode nor the screenshot mode exposes it. It would matter only for a future agent that
  browses the site.
- **Prompt.** The main, para1, para2 and goods prompts are neutral. They say "no specific requirements, use your
  best judgment" and say nothing about reviews, ratings or the hypothesis. The persona line appears only in S5.
  One small point: the goods answer format still uses the key `hotel_name` (with the value "listing name").

**Studio (Playwright, 1366×768 and 1920×1080).** I clicked through everything:
- the Data pill, the **Download starter workbook**, **Upload xlsx** (the downloaded file gives "Loaded snapshot …"),
  **Sync** with no link (a clear message), and **Save and test**, **Push starter data** and **Sync** against the
  fake Apps Script (see §3);
- the sidebar (26 hypotheses), and for AA/P1a/P4a/P5a/S6/S8, *What the agent sees* with **Show another trial**,
  **Behind the scenes** and **Exact prompt**;
- **Models**: **Test** no-ai-test works; **Test** qwen without Ollama gives a clear "Is Ollama running" hint.
  Adding a model and then deleting it by its short name works;
- **Run**: a pilot (P1a, 8 per cell) and a full run (P1a + A-A, 960 trials). The pilot goes to `main_v1_pilot` and
  the main run to `main_v1`;
- **Results**: Main/Pilot data, **Analyse**, Summary / This hypothesis / All / Figures, and **Send pending rows**.

No control is cut off or off screen at either size. Run, Stop and Analyse are visible without scrolling at 1366×768.
No requests go off the machine, so no Google Fonts are loaded. After my fixes there are no console errors and no
server tracebacks. The only console error came from my own deliberate Sync with no link (HTTP 400).
**Builder 1's four Studio issues are confirmed fixed:** pilots get their own folder, delete accepts the short
name, pilot verdicts are labelled "Pilot (descriptive only)" / "PILOT ONLY", and fonts are offline.

**Results view (after Builder 3's round 3).** It opens on Summary: an OVERALL line ("gate PASSED for 1 of 1
model(s); primary: 1 supported, 1 not supported, … 9 not run"), then one row per hypothesis with estimate, verdict,
one column per model, and **Conclusion** last ("SUPPORTED: +17.2 pp per tenfold … Warning: test agent"). **PASS.**

## 3. Sheet route

I ran the **real `Code.gs` in Node** (`vm`) against an in-memory spreadsheet that mimics `getDisplayValues`,
`setValues`, `getLastRow` and so on, and served it as `doGet`/`doPost` over HTTP. The Studio was pointed at it
exactly as a user would do it.
- `setup()` (v4) creates all 13 tabs in `sheetdb.ALL_TABS` order (README, Settings, Hypotheses, Blocks, Scenarios,
  Hotels, ReviewBank, Reviewers, Models, Summary, Verdicts, Results, Runs). It deletes the empty `Sheet1`, writes
  Settings and a 32-hex token, and is safe to run again ("All tabs already existed"; the token is kept).
- The headers match sheetdb: Settings, Hypotheses, Blocks, Hotels, ReviewBank, Reviewers, Models, Results (34),
  Verdicts (33, `conclusion` last) and Runs are identical. Scenarios is the sheetdb base, and the goods policy
  columns are appended when the starter data is pushed.
- Tokens: a bad or missing token is refused. Seeding Settings with overwrite keeps the token. Only Results,
  Verdicts, Summary, Runs and Models can be written, and only the 7 user tabs can be seeded.
- Push starter → Sync → a 960-trial run → Analyse: **Results** got 960 rows with plain-word `condition`, chosen
  hotel / rating / n, focal rating / n / SD / display and the reason. **Runs** got 1 row. **Verdicts** got 47 rows
  with `conclusion`. **Summary** got the OVERALL row plus one row per hypothesis, with `conclusion` last. Pilot
  verdicts stay local, as documented.
- **Round trip.** Sheet route and xlsx route (`make-db` → upload → snapshot → plan): the plans are identical
  (8,160 trials, lean_repeats 2) and 300 sampled prompts are byte-identical. Earlier, with lean off, the Sheet and
  xlsx snapshots gave a plan identical to the repo-YAML plan (15,936 trials; only `experiment_name` differs).
- **How to connect the Sheet** (STUDIO_GUIDE A2–A4) is exact: it gives the Sheet link, Extensions → Apps Script,
  paste Code.gs, run setup, Deploy as Web app (Me / Anyone), Save and test, Push starter, Sync. It also covers
  the SPJIMR "Anyone" restriction and the xlsx fallback.

## 4. Realism of the reviews

I read 40 rendered reviews, 8 per star level. They read like real Indian booking-site reviews: plain words,
Indian-English touches ("small small things", "caught up on some shows also", "Ten on ten"), concrete complaints,
3★ reviews that are mixed, 4★ reviews with one niggle, and 1★ reviews that are angry and specific. Every review
agrees with its star level. Flags:
- **Fixed:** "the Chinese fishing nets **is** just a short ride away" (Kochi's landmark is plural; review h5_001).
- A few read slightly polished or "AI-ish": "They upgraded nothing and promised nothing, they simply did
  everything well", "a light sleeper may want earplugs", "could easily be a four star experience". These are
  optional rewrites.
- "The poha and fresh cut fruit" appears under every city (for example Kochi, where appam/idli would be usual).
  Food words are shared across cities by design; this is a minor local-flavour mismatch.
- Several 2-3★ texts say their own star count ("Three stars because of the people"). That is realistic.

## Bugs fixed (each has a test in `ewom_lab/tests/test_verify_b.py`)

1. **Analyse crashed on a one-block pilot** (the Studio's "This hypothesis" scope, and STUDIO_GUIDE B2 step 1
   "AA only"). It failed with `KeyError 'p'` / `'estimate'` (HTTP 500 in the Studio). Fixed in
   `analysis._finish_family` and `compute` (missing p / p_tost / estimate columns are added as NaN) and in
   `verdicts.gate_rows`. Test: 6 one-block exports (aa, p1, aa+p1, p2, p4, p5) analyse and give verdicts.
2. **"Save and test" said "Missing tabs: Summary (run setup() in Apps Script)"** right after setup(), because
   Code.gs v4 doGet leaves out Summary. Fixed in `studio/app.py`. Test: the missing list is empty for what doGet
   returns.
3. **The Sheet route and the xlsx route gave different plans.** Code.gs `DEFAULT_SETTINGS` lacked `lean_repeats` and
   the `sesoi_*` margins, and Push starter keeps the Settings that setup() wrote. So the Sheet planned the full
   design (15,936) with default margins, while the xlsx and the guide said lean (8,160). Code.gs `DEFAULT_SETTINGS`
   now equals `sheetdb.DEFAULT_SETTINGS`. Test: Node evaluates Code.gs and compares (skipped if node is missing).
   **Users must paste the new Code.gs.**
4. Review h5_001: the landmark was the subject of "is" (Kochi plural). Test: no bank text uses `{landmark} is/was/has`.

## Open issues (not fixed; for the builders or the team)

- **No results .xlsx export.** The xlsx button is the *starter* workbook, and its Results, Verdicts and Summary tabs
  hold headers only. Offline users get results only as CSVs (`export/`, `analysis/00_summary.csv`,
  `verdicts.csv`). An "Export results workbook" would help office laptops without Apps Script.
- The Verdicts tab numbers are not rounded (for example `-1.8229166666666643`, `3.6e-15`). Rounding to 3-4
  significant digits would read better in the Sheet.
- The Summary header says "Estimate (pooled)" even when the only agent is the test agent (it is labelled
  `pooled_over: no-ai-test`).
- Experiment names differ: the repo YAML and the CLI use `ewom_v3`, while the Sheet and xlsx use `main_v1`. The
  CLI and the Studio therefore write to different folders unless a snapshot is active.
- Run progress: on a re-run, trials already done are skipped, so the job line ends at, for example, "12 of 12 run"
  with total 15 ("0 of 960" when all were done). This is correct but reads oddly.
- The starter workbook's Settings carries a generated `api_token`. setup() keeps an existing token, so a workbook
  shared around would share its token. Consider leaving it empty in the workbook.
- The trial_id contains block and cell and appears in `href`s (see §2). It does not matter for the current
  interfaces.
- `docs/handoff/builder1_to_builder3.md` names the argument `build_plan(cfg, stimuli=…)`; the real name is `stim`.

## Screenshots (taken during verification; not kept in the repo to save space)

- **Site:** `home.png`; `<block>_<cell>_results.png` and `<block>_<cell>_room2.png` (room 2 = the focal room) for
  aa, p1 n10 and n10000, p2 r1 and r5, p4 labels_count and labels_pct, p5 polarised, s4 stars_n1200, s5 match,
  s6 all and positives_only, s8 goods n10000 and polarised, rob_summary_only r2, and s9 fresh;
  `preview_goods_r5.png`.
- **Studio:** `studio_plan.png`, `studio_data_dialog.png`, `studio_view_P1a/P4a/P5a.png`,
  `studio_behind_P1a/P4a.png`, `studio_prompt_P1a.png` and `studio_models.png`.
- **End to end at 1366×768:** `e2e_1366x768_start / data_synced / models / run_done / results / plan / view.png`.

Scripts used (outside the repo): the site check, Studio click-through, Node Apps Script emulator and round-trip
scripts, all in `/tmp/vbscripts/`.
