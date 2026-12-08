# Builder 3 (analysis + Studio + Sheet + docs): done

## What I built
- `ewom_lab/analysis.py`: reads only `runs/<exp>/export/{trials,long}.csv`. Shares with 95% CIs (Wilson /
  Clopper-Pearson; pooled rows cluster-robust), A-A gate (TOST vs 25% at ±5 pp pooled / ±10 per model + max slot
  share ≤ 40%; R-arm A-A cells as balance checks), the 11 primary tests vs the known 25% null, S1–S9 contrasts,
  per-model primary tests, two BH families (primary pooled; secondary incl. per-model), TOST + Lakens 2×2,
  model × treatment Wald heterogeneity, 3–5★ re-analysis, exchange rate with delta-method CI, robustness arms,
  numbered CSVs 1–10 + 8 PNG figures + README.txt in `runs/<exp>/analysis/`.
  Stats: closed-form CR2 (Bell–McCaffrey) + Satterthwaite df for the saturated LPM (pp contrasts); Firth logit with
  model-specific coefficients and slot effects + CR2 via the working-weights linearisation (P1b, P3a, exchange
  rate). Pooled = equal-weight mean of REAL models, only when ≥ 2 real models; test agents never pooled.
- `ewom_lab/verdicts.py`: `evaluate`, `build_rows`, `write_verdicts` → plain-English verdict per hypothesis ×
  test × model (+ pooled), with the Sheet's headlines, gate warnings, pilot labels; `VERDICT_COLUMNS`.
- `ewom_lab/sheetdb.py`: Hypotheses (AA, P1a–P5b, S1–S9, RR, XR, R1–R3 with H0/Ha/levels/held constant/benchmark/
  headlines from the PDF), Blocks, Settings; SCHEMA.md ⇄ tabs (Scenarios, Hotels, ReviewBank, Reviewers; exact
  round trip on the real stimuli); starter workbook; `push_starter` (seed action, never replaces api_token);
  Sync → `runs/_db/snapshot_<sha>/{stimuli/, experiment.yaml, tabs.json}` + `current.json`, validated by the
  engine's validator; `active_stimuli_dir()` / `active_experiment_yaml()` (Builder 1's loader uses them);
  Results outbox + SheetPusher.
- `ewom_lab/apps_script/Code.gs`: one-click `setup()` (all 12 tabs, headers, README, Settings + generated
  api_token, safe to re-run), `newToken()`, token-protected `doGet`/`doPost` (append/replace for
  Results/Verdicts/Runs/Models, `seed` for user tabs, refuses non-empty tabs unless overwrite).
- `ewom_lab/studio/` (`app.py`, `engine.py` adapter, `static/index.html`): same UX as before at :8800 — data pill
  (Save and test, Push starter data, Sync, xlsx download/upload, repo YAML), hypothesis sidebar, Plan (H0/Ha,
  levels, held constant, benchmark, headlines, call budget + runtime), What the agent sees (page / behind the
  scenes / exact prompt via `/preview`), Models with Test, Run (this hypothesis / all primary / everything;
  pilot or full; time left), Results (verdicts + figures; pushed to the Verdicts tab), Runs tab rows.
- Docs: `README.md`, `STUDIO_GUIDE.md`, `SETUP_VSCODE.md` (repo root), `docs/HYPOTHESES.md` (generated from
  `sheetdb.HYPOTHESES`, so it matches the Sheet).
- Tests: `ewom_lab/tests/test_analysis_studio.py` (25): synthetic contract-schema export from the planted agent;
  recovers P1a+, P2a+, P3a+, P5a−, P4a+, P4b− (+P2b, P3b, P5b); random agents give nulls and pass the gate; CR2,
  Firth, TOST, BH, exchange rate, verdict text, Code.gs, hypotheses rows, tab⇄YAML round trip, workbook,
  push_starter, Studio endpoints.

## How to test
    python -m pytest ewom_lab -q                      # 99 passed (all builders)
    python -m ewom_lab demo                           # analyze + verdicts at the end
    python -m ewom_lab demo --per-cell 192 --models no-ai-test   # full-size planted check (~30 s)
    python -m ewom_lab studio                         # http://127.0.0.1:8800
On the real engine output (192/cell) the planted agent gives P1a +17 pp/decade, P2a +16 pp/star, P3a +0.26 logit,
P3b +49 pp, P4a +18.5, P4b −6.4 (inconclusive), P5a −6.8, P5b +10.4; gate PASS; exchange rate 2.31 decades/star
(planted 2.27).

## Known gaps / notes
- I could not run Apps Script against the real Sheet from here; `setup()`/`seed` are tested only by reading the
  code and with a fake DB. First real use: follow STUDIO_GUIDE A3–A4.
- With SESOI 0.26 logit, P3a for the planted agent (0.25) reads "Real but negligible": that margin is the one in
  VERIFY2 §5; revisit before pre-registration if it seems too wide for an interaction.
- Runtime estimates in the docs/Studio assume ~12/14/25 s per call (qwen 7B / llama 8B / gemma 12B) on an
  M-series Pro laptop; Builder 1 used 2–6 s. Both are guesses; the pilot gives the real figure.
- `ewom_lab/study.py` (legacy glue) is no longer imported by anything; deleting it was blocked by permissions,
  so it is still there (see builder3_to_builder1.md).
- My Studio test run left nothing in `runs/` except `demo_mock` (demo output).

## Round 2 (Builder 1's end-to-end review + Builder 2's docs review)
- Pilots now run in their own experiment `runs/<name>_pilot/` (engine.prepare(pilot=True)); Results tab has
  Main run / Pilot data; pilot verdicts stay local. Delete model accepts `foo` and `local-foo`.
- Pilot labelling: any pilot experiment, or < 12 clusters / < 50 trials (NaN counts as too few) -> "Pilot
  (descriptive only)", no H0 decision, no significant/equivalent, gate not PASS/FAIL; `pilot` column in the CSVs.
- Studio uses system fonts only (no internet). Placeholder 2-6 s/call estimates; docs carry Builder 1's measured
  prompt size (~4.2k tokens), the 2/4/6 s budget table, a Windows-no-GPU table and the lean plan.
- All 23 items of builder2_to_builder3.md handled (teammate path A3b, Windows pitfalls, "Changes from the v3 PDF"
  box, P2 "flat above 4★" headline, P4 filler rule, S8 low-powered, wording "700 guests rated it 5★", measured demo
  times: demo 20 s and the full test-agent plan 40 s on our 2-core machine).
- New: `11_reasons_coding_sheet.csv` (PDF's reasons manipulation check). Tests: 113 passed.

## Round 3 (user: Sheet output useful on its own; UI pass)
- Results tab rows: `condition` in plain words (sheetdb.describe_condition), chosen hotel / rating / n / was-focal,
  focal rating / n / SD / display, reason first; RESULT_COLUMNS reordered (Code.gs headers match).
- Verdicts: `conclusion` is the LAST column (SUPPORTED / NOT SUPPORTED (equivalent|negligible|opposite) /
  INCONCLUSIVE / PILOT ONLY / GATE PASSED|FAILED, with warnings).
- New Summary tab + runs/<exp>/analysis/00_summary.csv: OVERALL status row, one row per hypothesis, one column per
  model, `conclusion` last. Code.gs v4 setup() creates it; Studio Results opens on Summary.
- UI pass: Playwright screenshots of every tab at 1366x768 and 1920x1080 in docs/samples/studio/; automated
  checks for cut-off, overflowing and overlapping controls found nothing. Run/Stop/Analyse moved up so they are
  visible at 1366x768 without scrolling. NOTE: Apps Script users must paste the new Code.gs (v4) and deploy a new
  version for the Summary tab. 126 tests pass.

## Round 4 (Verifier A)
- Equivalence margins: P1a 2.5 / 5 pp per tenfold, P1b 0.13 / 0.26 logit, P3a 0.06 / 0.12 logit (analysis.SESOI_OVERRIDES),
  editable in the Settings tab (`sesoi_P1a`, `sesoi_P1b`, `sesoi_P3a`, `sesoi_pp`, `sesoi_logit`; "pooled / per model",
  one number = per model doubled). The rule and "to confirm with Prof. Jha" are in HYPOTHESES.md, README, Settings.
- Recommended plan: Settings `lean_repeats = 2` (default) -> design.scale_repeats, A-A kept at 384 -> 3,360 trials per
  model for the primary blocks (checked against `plan --primary-only --repeats 2`). README + STUDIO_GUIDE carry
  Verifier A's runtime tables by laptop type, "CPU only is not practical", and how to split models across laptops.
- Note: an experiment that already has results under the full design will now refuse to run in the Studio (config
  changed); set `lean_repeats` empty to continue it, or use a new experiment_name. 131 tests pass.

## Round 5 (Verifier B open issues)
- Results workbook: sheetdb.write_results_workbook -> runs/<exp>/analysis/results_workbook.xlsx (README, Summary,
  Verdicts, Results, Runs; frozen header, filters, widths, wrap, conclusion last, numbers as numbers). Studio button
  "Download results (.xlsx)" (/api/results_workbook?data=main|pilot); CLI fallback `python -m ewom_lab.studio.report`;
  `python -m ewom_lab report` requested from Builder 1 (builder3_to_builder1.md, snippet included). Runs are also
  logged locally to runs/<exp>/runs.jsonl.
- Rounding (verdicts.round_rows): pp 1 decimal, logit 2, p/q/p_tost/heterogeneity 3 or "<0.001"; Verdicts tab + CSV.
- One default experiment name `ewom_v3` (Settings, Code.gs, docs). Starter workbook ships no api_token.
- Code.gs VERSION 5 = sheetdb.EXPECTED_SCRIPT_VERSION (tested); Save and test / Sync show the Sheet's script version
  and how to update; STUDIO_GUIDE A5 says "paste the new one and Deploy -> Manage deployments -> Edit -> New version".
- 135 tests pass.
