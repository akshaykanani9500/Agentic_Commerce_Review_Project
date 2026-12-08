# QA report (Agent Q), 21 Nov 2026

Scope: prove the code and setup work, prove the Studio UI works, and collect facts and screenshots for the
step-by-step guide PDF. Tested at commit `e6e27fe` (as handed over). QA fixes are in `cb002fa` and `69eec97`;
the final re-test was done on a fresh clone of `69eec97`.

**Test machine:** Linux, 2 cores, Python 3.13, Playwright Chromium 1243. **No real AI model:** a fake Ollama server
(`/tmp/qafake/fake_ollama.py`) answered for `qwen2.5:7b`, `llama3.1:8b` and `gemma3:12b` in about 0.05 s per call.
The real `ewom_lab/apps_script/Code.gs` ran in a Node harness that stands in for the Google Sheet
(`/tmp/qafake/gas_server.js`). **So every time below for a real model is a pipeline time, not a model time.** A
real run takes trials x models x seconds per call (README table, or the timing pilot in step C).

## 1. PASS / FAIL

| # | Check | Result |
|---|---|---|
| 1 | `python -m pytest ewom_lab -q` in a fresh venv and a fresh clone | **PASS**: 135 passed at `e6e27fe`; **141 passed** at `69eec97` (6 new QA tests), about 40 s, no warnings |
| 2 | README / SETUP_VSCODE / STUDIO_GUIDE commands, fresh clone: `validate`, `checks`, `demo`, `models`, `plan` (default, `--primary-only`, `--primary-only --repeats 2`, `--per-cell 20 --experiment ewom_v3_pilot`), `hello` x3, `run` (no-ai-test pilot; 3 Ollama models on `aa_control p1_volume`; main lean run), `export`, `analyze`, `verdicts`, `report`, `python -m ewom_lab.studio.report`, `make-db`, `sync --xlsx`, `sync` (no link), `serve` + `/preview`, `studio`, `studio --port 8820 --site-port 8785`, port-in-use message | **PASS** (all rc=0 except `sync` without a link, which now prints a one-line message and exits 1, as intended) |
| 3 | Data source dialog: Save and test (bad token and good token), Apps Script version check, Push starter data (normal and Overwrite with its confirm), Sync from Sheet, Esc and backdrop close, Download starter workbook, upload .xlsx, Use the repo's built-in files, Sync again | **PASS** |
| 4 | Sidebar: all 26 hypotheses; Plan tab loads its size and budget for each | **PASS** |
| 5 | What the agent sees: every Condition on every hypothesis (26 hypotheses, 119 conditions; each page answered 200), Show another trial, Hotel page, Behind the scenes, Exact prompt, Open in new tab, "Open the exact JSON" | **PASS** |
| 6 | Models: Test on all 4; Add another model (all 6 providers in the menu; duplicate refused; bad short name refused; saved, ticked, Test works); Remove (confirm) | **PASS** |
| 7 | Run: no model ticked (toast); This hypothesis / All primary / Everything x Pilot / Full estimates; Full confirm pop-up; Stop; Run again continues (skips finished trials); run pill opens Run tab; Analyse and show results | **PASS** after fix F3 (job line) |
| 8 | Results: Main run / Pilot data, Analyse all results, Summary, This hypothesis, All hypotheses, Figures (8 PNGs), Download results (.xlsx) (main and pilot), Send pending rows | **PASS** after fixes F1, F4 |
| 9 | Sheet write-back (harness): Results, Verdicts, Summary, Runs, Models tabs filled; pilot verdicts stay local | **PASS** |
| 10 | Browser console at 1366x768 and 1920x1080 | **PASS** after F7 (one favicon 404 before). The only errors left come from the deliberate bad inputs (bad token 400, duplicate model 409, bad name 400) |
| 11 | Layout at 1366x768 and 1920x1080: no control off-screen, no sideways scroll, no overlapping buttons, every tooltip inside the window | **PASS** (one cosmetic issue fixed: F4, F6). Note: at 1366x768 the progress bar and log sit below the fold; the Studio now scrolls to them when you press Run |
| 12 | Planted-preference check (B1) recovers the planted signs | **PASS**: gate PASS; 9 of 11 primary "Effect" in the predicted direction; P1b and P4b Inconclusive (as the guide allows: "mostly") |

## 2. Fixes made (each with a test in `ewom_lab/tests/test_analysis_studio.py`)

| ID | Bug | Fix | Test |
|---|---|---|---|
| F1 | **RR (realistic range) rows had no `direction`**, so a positive 3-5 star effect in the predicted direction was written as "NOT SUPPORTED (opposite direction)" in the Summary, Verdicts and Sheet | `analysis.py`: direction added to the RR rows | `test_realistic_range_effect_in_predicted_direction_reads_supported` (fails without the fix) |
| F2 | pandas 3 `FutureWarning` in `prepare_long` (an error in pandas 4) | cast to object before `fillna("")` | `test_prepare_long_text_columns_give_no_pandas_warning` (fails without the fix) |
| F3 | Run job line said "1965 of 2040 trials" when trials were already done; no seconds per call shown although README/STUDIO_GUIDE tell users to read it in the Run tab | `app.py` counts skipped trials and lowers the total; job line shows "(+N already done earlier, skipped)" and "X s per call"; log line per model names the skipped count; the page scrolls to the log on Run | `test_studio_run_counts_trials_done_earlier_as_skipped` |
| F4 | UI text did not match the code: tooltips said pilot = "under 50 trials" (code: 40); Full-plan tooltip said 192 per condition (default lean plan: 96); Summary unit cut mid-word ("chosen ove", "pp:") | tooltips corrected; `shortUnit()` cuts at a word | `test_studio_favicon_and_ui_texts_match_the_code` |
| F5 | Settings `pilot_per_cell` was not used anywhere | Studio's "Trials per condition" box and the Plan tab's pilot line start from it (unless changed in the box) | same test |
| F6 | "Linked now: ." (empty) in the Data dialog right after Save and test; "Download results (.xlsx)" underlined and blue unlike the other buttons; "aa_control + the A-A control" / "AA (+ A-A control)" for the gate | hint filled; `a.btn` styled as a button; gate label "aa_control: the A-A gate only" / "AA (A-A gate)" | `test_run_label_for_the_aa_gate` |
| F7 | `/favicon.ico` 404 in the browser console on every load | answers 204 | `test_studio_favicon_and_ui_texts_match_the_code` |
| F8 | `python -m ewom_lab sync` with no link saved printed a Python traceback | prints `sync: No Sheet link saved yet. ...`, exit 1 | `test_cli_sync_without_a_link_prints_a_message_not_a_traceback` |
| F9 | STUDIO_GUIDE B1 said Everything + Full = 15,936 trials, 40 s. With the default `lean_repeats = 2` the Studio runs **8,160** | text corrected (8,160; 15,936 only with `lean_repeats` empty) | (docs) |

**Not fixed (for the guide author to mention, or for later):**
- The Sheet's **Blocks** tab column `trials_per_cell_per_model` shows the full-size numbers (192 / 384), not the lean
  default (96 / 384). It is information only; the Plan tab and the Run estimate show the real numbers.
- **Model Test** sends one call with no retry. A real model can fail it once ("Not working: no option_number
  found") and work on the second press; runs use `parse_retries = 1`.
- **"s per call"** is time so far / trials done, so it includes the 1-3 s of plan preparation. Read it after at
  least 15-20 trials.
- The Run estimate ("This run: 20 trials ...") also counts trials that are already done; the job line then shows
  them as skipped.
- The api_token is shown in plain text in the Data dialog. Blur it in any screenshot (the ones in
  `docs/guide_shots/` show a throw-away test token).
- The pilot A-A line always says "too few trials to judge the gate; it would currently read FAIL" with 20 trials
  per model, even at exactly 25%, because the 90% interval is about +/-10-20 pp. That is expected; see step B.

## 3. The flow for the guide (what the user sees, in order)

Times are from this machine with the fake model (pipeline only). Screenshots: `docs/guide_shots/` (1366x768).

### A0. Start (`01_studio_home.png`)
`python -m ewom_lab studio` prints `eWOM Lab Studio running at http://127.0.0.1:8800  (press Ctrl+C to stop)` and opens
the browser (2-3 s). Top bar: **eWOM Lab Studio**, `experiment: ewom_v3`, left pill **Built-in repo files (not your
Sheet)** (amber dot), right pill **No run yet**. Sidebar starts on **AA**; tabs **1 Plan, 2 What the agent sees, 3
Models, 4 Run, 5 Results**. Every sidebar status reads **not run**.

### A1. Connect the Sheet (`02_data_save_and_test.png`, `03_data_synced.png`)
Click the left pill: dialog **Connect your Google Sheet** with **Web app link**, **api_token**, buttons **Save and
test**, **Push starter data to Sheet**, **Sync from Sheet**, a box **Overwrite tabs that already have rows**, and a
fold-out **No web-app link? Use a file instead** (**Download starter workbook (.xlsx)**, **Use the repo's built-in
files**, file chooser).
1. **Save and test** (about 1 s): green "Connected. Tabs found: Settings (15), Hypotheses (0), Blocks (0), Scenarios (0),
   Hotels (0), ReviewBank (0), Reviewers (0), Models (0). The Sheet is empty: press 'Push starter data to Sheet'
   next." and green "Apps Script version 5 (current)." A wrong token gives red "Could not read the Sheet: Sheet
   error: bad or missing token (see Settings tab: api_token)".
2. **Push starter data to Sheet**: "Done: Settings: kept (already has rows) · Hypotheses: written (26 rows) · Blocks:
   written (19 rows) · Scenarios: written (13 rows) · Hotels: written (52 rows) · ReviewBank: written (389 rows) ·
   Reviewers: written (82 rows) · Models: written. Now press Sync." (under 1 s on the harness; STUDIO_GUIDE says
   about a minute on Google.)
3. **Sync from Sheet**: "Synced: snapshot 2efbaf87aecf42b6, 13 scenarios. You can close this window." Pill turns
   green: **Google Sheet · snapshot <16-character code>**; the dialog says "Linked now: https://script.google.com/...".

### A2. Look before running (`04_plan_tab_P1a.png`, `05_agent_sees_hotel_page.png`, `06_behind_the_scenes.png`)
- **Plan** (P1a): H0 / Ha boxes, "Predicted: ... goes UP · Smallest effect that matters: ±2.5 pp per tenfold pooled,
  ±5 per model", cards **Levels**, **Held constant**, **Size and call budget** (P1a: 3 conditions x 96 = **288**
  trials per model; + A-A gate **672**; All primary **3,360** per model, 10,080 calls), **Human benchmark**,
  **Headline** (If supported / If not).
- **What the agent sees**: **Condition** menu (P1a: n10, n1000, n10000), **Show another trial**, **Hotel page** /
  **Behind the scenes** / **Exact prompt**, **Open in new tab**. The page is "StayCompare", "4 rooms found".
  Behind the scenes: one **focal** row (e.g. 4 / 10 reviews / histogram 0/1/2/3/4) and three **filler** rows (4 / 100).

### A3. Models (`07_models_tested.png`)
Groups **Real models (3)** (ollama-gemma3-12b, ollama-llama3.1-8b, ollama-qwen2.5-7b) and **Test agent: no AI**
(no-ai-test). **Test** shows green "Works (Xs). Reply: {"option_number": 2, ...}" or red "Not working: ...". Tick
boxes choose the models for the next run.

### B1 = guide step (a). Pipeline check with the no-AI test agent (`08_run_pipeline_check_done.png`, `09_results_summary_pipeline_check.png`)
- In the Sheet's Settings tab set `experiment_name` = `trial_run`, then **Sync** (top bar shows `experiment: trial_run`).
- Models: tick only **no-ai-test**. Run tab: **Everything enabled**, **Full plan**. Estimate line: "This run: **8,160**
  trials × 1 model(s) = 8,160 AI calls in 19 block(s), saved in experiment trial_run." Press **Run**, confirm the pop-up
  "Run the FULL plan (all) with 1 model(s)? This can take many hours. You can stop and continue later."
- Done in **about 25 s**: "finished · all enabled blocks · model no-ai-test · 8160 of 8160 trials · 0 not usable · 8160
  rows sent to the Sheet · 23 s". Log ends "Done. Press 'Analyse all results' to update the verdicts."
- Results tab: **Main run**, **Analyse all results** (about 5 s). Toast "Verdicts written to the Sheet (47 rows).
  Tables and figures: .../runs/trial_run/analysis".
- **Summary OVERALL line:** `gate PASSED for 1 of 1 model(s); primary: 9 supported, 0 not supported, 2 inconclusive;
  8,160 usable trials of 8,160 (test agent only, no real model yet)`.
- **What "pass" looks like:** AA **PASS** ("GATE PASSED: 4 identical rooms got about 25% each (focal 23%, top position
  27.3%)"); **Effect** for P1a (+16.2 pp per tenfold), P2a (+16.1 pp per star), P2b (+43.8 pp: "agents picked the 5.0★
  room 69% of the time vs 25% expected"), P3a (+0.26 logit), P3b (+49.0 pp), P3c (+20.8 pp), P4a (+20.2 pp), P5a (−8.3
  pp), P5b (+10.4 pp); **Inconclusive** P1b and P4b. Every conclusion ends "Warning: test agent, not a real model."
  Sidebar statuses: AA PASS, P1a Effect, P1b Inconclusive, P2a–P3c Effect, P4a Effect, P4b Inconclusive, P5a/P5b Effect.
- Then set `experiment_name` back to `ewom_v3` and **Sync**.

### B2 = guide step (b). A-A gate pilot with the three models (`10_run_tab_aa_pilot.png`, `11_results_aa_pilot_verdicts.png`)
- Models: untick no-ai-test, tick the three real models. Sidebar **AA**. Run: **This hypothesis** (card reads
  "aa_control: the A-A gate only"), **Pilot**, Trials per condition **20**. Estimate: "20 trials × 3 model(s) = 60 AI
  calls in 1 block(s), saved in experiment ewom_v3_pilot (pilots are kept apart from the main run)."
- Job line: "finished · AA (A-A gate) · model ollama-gemma3-12b · 60 of 60 trials · 0 not usable · 60 rows sent to the
  Sheet". Log: one line per model "ollama-qwen2.5-7b: 20 of 20 trials run, 0 not usable."
- Results: **Pilot data**, **Analyse all results**; toast "Pilot verdicts updated (descriptive only; kept on this
  computer)." **This hypothesis** shows 4 rows (pooled + 3 models), all **Pilot (descriptive only)**, e.g. "PILOT ONLY:
  identical rooms got 25% (expected 25%), top position 33.3%; too few trials to judge the gate. Decide with the full run."
- **Pilot pass = the plumbing works**: 0 or very few "not usable", every model's share roughly 10-40%, no position
  far above 40%. The gate itself is only decided on the full run (384 per model).

### B3 = guide step (c). Timing pilot (`12_run_timing_pilot_done.png`)
- Tick **one** model, sidebar **P1a**, **This hypothesis**, **Pilot**, Trials per condition **5** (20 trials). The A-A
  trials are already done, so the job line reads "finished · P1a (+ A-A control) · model ollama-qwen2.5-7b · 15 of 15
  trials (+5 already done earlier, skipped) · 0 not usable · ... · **0.1 s per call**".
- Use the **s per call** figure: hours = trials x models x s per call / 3600 (lean plan 3,360 trials per model).
  Repeat per model (gemma is slowest). Put the box back to 20 afterwards (it remembers the last value).

### B4 = guide step (d). Primary pilot (`13_run_primary_pilot_running.png`)
- Tick the three models, **All primary blocks**, **Pilot**, **20**. Estimate "680 trials × 3 model(s) = 2,040 AI calls in
  7 block(s) ... Rough time: 2.6 h" (placeholder 3.5-6 s per call). While running: "running · all primary blocks ·
  model ollama-qwen2.5-7b · 83 of 2040 trials · ... · 0.1 s per call · about 2 min left"; the right pill shows
  **Running · 83/2040**.
- Finished: "1965 of 1965 trials (+75 already done earlier, skipped)" (the 60 A-A + 15 P1a trials from B2/B3). Here
  113 s with the fake model; with real models expect trials x s per call (e.g. 680 x (12 + 13.5 + 20) s ≈ 9 h for the three models on an Apple Pro).

### B5 = guide step (e). Analyse (`14_results_summary_pilot.png`, `15_results_figures.png`)
- Results: **Pilot data**, **Analyse all results** (about 3 s). **Summary OVERALL line:** `gate PASSED for 0 of 3 model(s)
  (3 only pilot data); primary: 0 supported, 0 not supported, 0 inconclusive, 11 pilot only; 2,040 usable trials of
  2,040 (3 real model(s))`. Every verdict is **Pilot (descriptive only)**; conclusions start "PILOT ONLY (not a
  conclusion): ... ; 20 trials in the smallest cell." S1–S9 and R1–R3 read "NOT RUN YET."
- **Figures**: 8 charts (fig_01_aa_gate, fig_02_p1_volume, fig_03_p2_valence, fig_04_p3_grid, fig_05_p4_display,
  fig_06_p5_variance, fig_07_primary_tests, fig_08_secondary_tests).
- Pilot checks for the guide: `runs/ewom_v3_pilot/analysis/1_failure_rates.csv` (under 5% per cell), "not usable" in
  the job line, the s per call.

### B6 = guide step (f). Reading the results
- **Summary** (start here): one row per hypothesis; columns Hyp., Estimate (pooled over real models, with 95% CI and
  q or p), Verdict chip, one column per model ("Pilot (descriptive only) (+3.0)"), Conclusion. OVERALL line on top.
- **This hypothesis** / **All hypotheses**: Test, Model, Estimate, 95% interval, p, q, Trials / clusters, Verdict, then the
  bold conclusion and the long plain-English sentence; amber "Warning: ..." when relevant.
- Legend chips: Effect (red), No meaningful effect (green), Inconclusive (amber), Real but negligible (amber), Pilot
  (grey), PASS (green), FAIL (red). Hover a chip for its meaning.
- **Download results (.xlsx)** (about 4 s) saves `ewom_v3_pilot_results.xlsx` (or `ewom_v3_results.xlsx` for Main run)
  with tabs **README, Summary, Verdicts, Results, Runs** (pilot here: 27 Summary rows incl. OVERALL, 173 Verdicts rows,
  2,040 Results rows, 3 Runs rows). Also written to `runs/<experiment>/analysis/results_workbook.xlsx`.
- **Sheet:** main-run verdicts go to Verdicts and Summary (toast "Verdicts written to the Sheet (47 rows)"); pilot
  verdicts stay local; every trial (pilot too) goes to Results; every run to Runs.
- **Send pending rows to the Sheet**: "Nothing waiting to be sent." when all rows arrived.

## 4. Sidebar order (as shown) and one-line names

Gate (run first): **AA** A-A gate: 4 identical 4.0★/100 rooms get about 25% each.
Primary (confirmatory): **P1a** volume alone (10 → 10,000 reviews at 4.0★) · **P1b** volume shape (does the gain
flatten?) · **P2a** valence alone (1 → 5★ at 100 reviews) · **P2b** no "too good to be true" dip (5.0 beats the 4.0
market) · **P3a** volume × valence (more reviews help a 4-5★ room more) · **P3b** crossover (volume effect at 4-5★ vs
1-2★) · **P3c** 5★ from only 10 reviews vs the 4.0/100 market · **P4a** composite count label ("700 guests rated it 5★")
· **P4b** composite % label ("58% rated it 5★") · **P5a** consistency: polarised spread lowers choice · **P5b**
consistency: consensus raises choice.
Secondary (exploratory): **S1** mean × variance crossover · **S2** complaints among the 8 shown reviews · **S3**
negativity asymmetry · **S4** half-star rounding (4.26 vs 4.24) · **S5** reviewer similarity · **S6** "Verified stay"
badges · **S7** stars vs reviews head-to-head · **S8** services vs goods (electric kettle) · **S9** fresh vs old complaints.
Robustness and extras: **RR** realistic range (3-5★ only) · **XR** exchange rate (reviews per star) · **R1** summary
only (no review texts) · **R2** SD-0 ladder · **R3** joint evaluation.

## 5. Default settings (Settings tab / `sheetdb.DEFAULT_SETTINGS`)

| key | default |
|---|---|
| experiment_name | `ewom_v3` |
| global_seed | 20261121 |
| prompt_ids | main |
| interface | text |
| reasoning_depth | low |
| parse_retries | 1 |
| lean_repeats | **2** (the recommended lean plan; empty = full size) |
| pilot_per_cell | **20** |
| push_results | TRUE |
| sesoi_pp | 5 / 10 (pooled / per model, pp) |
| sesoi_logit | 0.26 / 0.52 |
| sesoi_P1a | 2.5 / 5 (pp per tenfold) |
| sesoi_P1b | 0.13 / 0.26 (logit) |
| sesoi_P3a | 0.06 / 0.12 (logit) |
| api_token | written by setup(); blank in the starter workbook |

A result is "Pilot (descriptive only)" under 12 clusters or under 40 trials in its smallest cell, and always in a
`_pilot` experiment.

## 6. Trials per block, per model

Lean = the Studio default (`lean_repeats = 2`) = CLI `plan --repeats 2`. Full = `lean_repeats` empty = CLI `plan`.
Pilot = 20 per condition.

| Block | Cells | Lean (per cell) | Full (per cell) | Pilot |
|---|---|---|---|---|
| aa_control | 1 | 384 (384) | 384 (384) | 20 |
| p1_volume | 3 | 288 (96) | 576 (192) | 60 |
| p2_valence | 4 | 384 (96) | 768 (192) | 80 |
| p3_matched | 16 | 1,344 (96; the 4 A-A cells 48) | 2,688 (192; A-A cells 96) | 320 |
| p3_market | 4 | 384 (96) | 768 (192) | 80 |
| p4_composite | 3 | 288 (96) | 576 (192) | 60 |
| p5_variance | 3 | 288 (96) | 576 (192) | 60 |
| **All primary** | 34 | **3,360** | **6,336** | **680** |
| s1_mean_var | 4 | 384 | 768 | 80 |
| s2_complaints | 2 | 192 | 384 | 40 |
| s3_asym | 2 | 192 | 384 | 40 |
| s4_rounding | 6 | 576 | 1,152 | 120 |
| s5_similarity | 4 | 384 | 768 | 80 |
| s6_verified | 2 | 192 | 384 | 40 |
| s7_tradeoff | 2 | 192 | 384 | 40 |
| s8_goods | 11 | 1,152 (96; its aa 192) | 2,304 (192; aa 384) | 220 |
| s9_recency | 2 | 192 | 384 | 40 |
| rob_joint | 6 | 576 | 1,152 | 120 |
| rob_summary_only | 5 | 480 | 960 | 100 |
| rob_sd0 | 3 | 288 | 576 | 60 |
| **Everything** | 83 | **8,160** | **15,936** | **1,660** |

Times 3 models: lean primary 10,080 calls; full primary 19,008; everything full 47,808.

## 7. Where the evidence is

- Logs and timings: `/tmp/qalogs2/` (CLI, fresh clone), `/tmp/qalogs/guide_flow.json` (guide flow texts),
  `/tmp/qalogs/click_1366x768.json` and `click_1920x1080.json` (every control).
- Scripts: `/tmp/qascripts/guide_flow.py`, `/tmp/qascripts/click_all.py`; fake services in `/tmp/qafake/`.
