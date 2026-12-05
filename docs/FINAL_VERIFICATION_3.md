# Final verification 3 (independent), 5 Dec 2026

The guide under test was `docs/eWOM_Lab_Run_Guide.pdf` at `9490e5e`. I followed it word for word as a first-time user,
on a fresh clone (`/tmp/a3`, laptop A) and a second fresh clone (`/tmp/a3b`, laptop B, `git checkout 9490e5e`). Each
clone had its own venv (Python 3.13). The Studio was started with `python -m ewom_lab studio` and driven with
Playwright Chromium at 1366×768, using a persistent browser profile per laptop. The Sheet was the real
`ewom_lab/apps_script/Code.gs` in the Node harness. Ollama was a stand-in on port 11434 (0.02 s per call, 3% bad
replies). All times below are pipeline times, not model times.

## Results per round and step

| Round · step | What was checked | Result |
|---|---|---|
| 0.1 | Clone, venv, `pip install`, `pytest`: **150 passed** | **PASS** (152 after the two new tests below; the guide now says 152) |
| 0.2 | `setup` gives 13 tabs and an api_token. Save and test shows "Apps Script version 5 (current)". Push starter data, then Sync: the pill reads "Google Sheet · snapshot da10694e401db3fd" (green). Test on all 4 models gives "Works" | **PASS** |
| 0.3 | `trial_run` → Sync → "experiment: trial_run". no-ai-test only, Everything enabled, Full plan, OK pop-up. "This run: 8,160 trials × 1 model(s)". Job line "finished · all enabled blocks · model no-ai-test · 8160 of 8160 trials" (22 s) | **PASS** |
| 0.3 pass line | "Overall: gate PASSED for 1 of 1 model(s); primary: 9 supported, 0 not supported, 2 inconclusive …". P1b and P4b are Inconclusive. Back to `ewom_v3`, then Sync: "experiment: ewom_v3" | **PASS**. The guide said "Each line ends Warning…", but the AA line has no warning. Fixed (G3) |
| 1.1 | qwen only, All primary, Pilot 5: "170 trials × 1 model(s) … ewom_v3_pilot", Rough time 35 min. Pilot Summary shows AA and all 11 primary tests as Pilot; "Not run yet" appears only for S/R rows | **PASS** |
| 2.1 × 3 | AA, Pilot 20. qwen: "15 of 15 trials (+5 already done earlier, skipped)". llama and gemma: "20 of 20 trials". Every job line ends with "s per call". The scope reads "aa_control: the A-A gate only" | **PASS** |
| 2.2 × 3 | qwen: "495 of 495 trials (+185 already done earlier, skipped)". llama and gemma: "660 of 660 trials (+20 …)". `runs/ewom_v3_pilot/analysis/1_failure_rates.csv` exists. Figures show 8 charts | **PASS** (the guide's wording now matches the job line exactly) |
| 3.1 (qwen) | AA, Full plan: "384 trials … ewom_v3", job line "384 of 384". Main-run Summary: AA PASS | **PASS**, but the resume line wrongly said "All 20 trials of this selection are done." Code bug fixed (C2) |
| 3.2 (qwen) | "384 of 3,360 trials already done: press Run to continue where it stopped". Job line "2976 of 2976 trials (+384 already done earlier, skipped)". Rough time 12 h | **PASS**. The note "Rough time about 11% too high" was unclear; it now says that the 12 h also counts the 384 done (G5) |
| Secondary (S1) | This hypothesis, Full plan: "384 of 768 already done", "384 of 384 trials (+384 …)". S1 gets a verdict. Everything enabled then shows "3,744 of 8,160 trials already done" (3,360 + S1's 384) | **PASS** |
| Excel | Download results (.xlsx) has the tabs README, Summary, Verdicts, Results, Runs | **PASS** |
| Page 5, laptop B | Same commit, Save and test (version 5), Sync: **same snapshot da10694e401db3fd**. Test gemma, then 2.1 "20 of 20", 2.2 "660 of 660 (+20)", 3.1 "384 of 384" with AA PASS | **PASS** |
| Resume (Studio killed) | On B during 3.2, `kill -9` the Studio at 946 trials, then restart it. The Run tab reopens on Pilot + This hypothesis (it showed "All 20 trials … done"). After choosing All primary + Full plan: "1,338 of 3,360 trials already done: press Run to continue where it stopped". Job line "2022 of 2022 trials (+1338 already done earlier, skipped)". Raw file 3,360 unique; Sheet 3,360 gemma rows, 0 missing, 0 duplicates | **PASS**. The guide said "keep the same settings", but What to run and How much reset when the Studio reopens. Rule 6 and troubleshooting fixed (G2) |
| Resume (model crashed) | Ollama killed during llama 3.1. Message: "Stopped after 5 failed calls in a row … Ollama stopped answering …". After restarting Ollama: "374 of 374 (+10 …)", Sheet llama = 384, exactly once | **PASS**. The guide quoted a message that does not exist; fixed (G7) |
| Merge | Zip of B's raw file is 4.9 MB ("about 5 MB"). Unzipped into A's raw folder → Analyse: "gate PASSED for 2 of 2 model(s)", no red warning | **PASS** |
| Merge → Sheet exactly once | The next run on A (and *Send pending rows*) re-sent all **3,360 gemma rows** that B had already sent, so the Results tab held them twice | **FAIL, then fixed (C1)**. Re-tested live: no re-send ("Nothing waiting to be sent"); gemma count unchanged |
| Sheet rows exactly once (overall) | Raw records vs Results tab per experiment and model: trial_run 8,160, pilots 680 per model, main qwen 3,744, llama 384, gemma 3,360. No gaps. The only duplicates came from the C1 bug, plus gemma's pilot run on both A and B (now ruled out in the guide, G9) | **PASS** after fixes |

## Page 1 rules, Lock table, time table, troubleshooting

| Check | Result |
|---|---|
| Rule 1: chips under "Models in this run" | **PASS** |
| Rule 2: Interface and Reasoning reset to *Text / JSON (main)* and *Low: answer directly (main)* when the page reloads; they are not stored | **PASS** |
| Rule 3: "Trials per condition" is remembered (localStorage) | **PASS** |
| Rule 4: editing `pilot_per_cell`, `sesoi_P1a` or `push_results` changes the snapshot and the main run is refused: "The reviews, scenarios, blocks or settings changed since 'ewom_v3' started …". Undoing the edit and syncing restores snapshot da10694e and runs work again. Every Settings key except `api_token` is part of the config hash. Pilots are not refused: the old pilot is moved to `runs/_old_pilots/` | **PASS** |
| Rule 6: resume line text | **PASS** (see G2 for "same settings") |
| Lock: margins (5/10, P1a 2.5, P1b 0.13, P3a 0.06) equal the Settings defaults; full size 6,336; num_ctx 16384 in the raw records; a sesoi change blocks the main run | **PASS** |
| Time table (p. 4) vs `docs/RUN_TIMES.md` and the Run tab's Rough time (trials × s × 1.03): every cell recomputed. Studio: 170 → 35 min, 680 → 2.3 / 2.6 / 3.9 h, 3,360 → 12 / 19 h | **PASS**. Round 2 "20 + 680" is really 20 + 660 = 680 (G1). The S1–S9 row now shows S8's larger counts (G6) |
| Troubleshooting strings vs UI | "Send pending rows to the Sheet", "Not working" and "Check before trusting these results" match. Three rows did not match the real messages; fixed (G7) |
| Layout: 5 pages, nothing cut off | **PASS** after G4: the failure-rates path wrapped mid-word ("analys is"), and the time-table headers left "s" alone on a line |
| README / STUDIO_GUIDE pointer | Neither linked the guide. **Added** a one-line pointer to `docs/eWOM_Lab_Run_Guide.pdf` (main run guide), with `docs/eWOM_Lab_Where_To_Start.pdf` kept as the background and positioning guide |
| Browser console | No errors on any page |

## Fixes made

| ID | Where | Fix |
|---|---|---|
| C1 | `ewom_lab/sheetdb.py`, `ewom_lab/studio/app.py` | **Duplicate Sheet rows after the second-laptop merge.** `queue_missing` re-queued every raw record not in this laptop's sent-ledger, including laptop B's copied file. Fix: the Studio records each model it runs in `runs/<exp>/sheet_local_models.txt`, and only those models are recovered. New test `test_raw_file_merged_from_laptop_b_is_not_sent_to_the_sheet_again` (fails without the fix). The existing crash test now marks its model |
| C2 | `ewom_lab/studio/static/index.html` | **Stale resume line.** A slower, older `/api/progress` answer (from the Pilot selection) overwrote the line under a Full plan: "All 20 trials of this selection are done." under a 384-trial run. Fix: only the newest request may write the line (`RESUMEQ`). New test `test_resume_line_ignores_a_stale_progress_answer`. Re-tested in the browser |
| G1 | Guide p. 1 | Round 2: "20 + 660 = 680", "≈2.3–4 h per model" |
| G2 | Guide p. 1 rule 6, p. 5 troubleshooting | Choose the same model, *What to run* and *How much* again (they reset when the Studio reopens) |
| G3 | Guide p. 2 | "Every hypothesis line after AA ends 'Warning: test agent …'"; 152 tests |
| G4 | Guide p. 3, p. 4 | The 2.2 path is split so it no longer breaks mid-word. Exact job-line wording for 2.2. Two-line headers in the time table |
| G5 | Guide p. 4 | 3.2: "the Rough time, 12 h, also counts the 384 done". 4.1: "3,360 of 8,160 trials already done" |
| G6 | Guide p. 4 | S1–S9 row shows S8: 110 / 440 / 2,496 / 1,152 |
| G7 | Guide p. 5 | Real messages: "Stopped after 5 failed calls in a row … Ollama stopped answering", "Apps Script version 4, but this repo expects version 5", "Run refused: '… settings changed since 'ewom_v3' started …'" (undo the edit and Sync) |
| G8 | Guide p. 5 footer | 152 tests; merge tested with B's rows reaching the Sheet once |
| G9 | Guide p. 5 step 7 | "laptop A skips gemma in Round 2" (otherwise gemma's pilot rows reach the Sheet twice) |
| D1 | README.md, STUDIO_GUIDE.md | One-line pointer to the run guide and the background guide |

The guide was rebuilt with `python3 /home/claude/research/build_run_guide.py`, and the script was copied to
`docs/guide_src/build_run_guide.py`.

**Not fixed (minor):** while a run is going, the job line counts already-done trials in the total ("946 of 3360").
At the end it shows "2976 of 2976 (+384 …)". Real model speed and real parse rates can only be measured on the user's laptop (Round 2).

## GO / NO-GO

**GO** with the fixes in this commit. Before them, the second-laptop procedure on page 5 put every one of laptop B's
trials into the Sheet twice as soon as laptop A ran again, so the result would have been NO-GO. With C1, every step
of the guide works as written on fresh clones, and the numbers, buttons and messages match the Studio.
