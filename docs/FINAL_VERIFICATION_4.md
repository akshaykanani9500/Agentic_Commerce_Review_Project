# Final verification 4 (8 Dec 2026): small models, rename to Review Lab, new 6-page run guide

Independent check of HEAD `0fcb0ef` in a fresh clone (`/tmp/v4`) with a fresh venv (Python 3.13). The guide
(`docs/Review_Lab_Run_Guide.pdf`) was followed literally: A2 steps 3–5 and 7, A3 with the real `Code.gs` in the Node
Sheet harness, Rounds 0–3 and step 4.1, all through the Studio in Playwright Chromium at 1366×768. Ollama was a
stand-in server that answers only for `qwen2.5:3b`, `llama3.2:3b` and `gemma3:4b` (404 for any other name), so
these are pipeline checks, not real model speeds.

## Results

| # | Check | Result |
|---|---|---|
| 1a | No stale ewom / EWOM / eWOM_Lab names outside `docs/archive` and `legacy_reference` (code, YAML, Code.gs, Studio HTML, site templates, tests, docs); "eWOM" kept only for the research concept | PASS |
| 1b | No old study models (qwen2.5:7b, llama3.1:8b, gemma3:12b) or old times (12 s for Pro, 13.5, 20 s, 44 h) | PASS after fix 6 (LM Studio placeholder said `qwen2.5-7b-instruct`). `SECONDS_PER_CALL` keeps 7b/8b/12b entries on purpose for bigger models; "12 s" is the documented base-laptop figure |
| 1c | `python -m review_lab validate / models / studio`, imports, `pip install -r review_lab/requirements.txt`, test discovery from any folder (152, now 153 tests) | PASS |
| 1d | `.gitignore` ignores `.review_lab_local.json`, `.env`, `runs/*` (`git check-ignore`); clone stays clean after a full run | PASS |
| 1e | Code.gs `VERSION = 6` = `sheetdb.EXPECTED_SCRIPT_VERSION`; Settings default `experiment_name = study_v1` in Code.gs, sheetdb and experiment.yaml | PASS |
| 2a | A2: venv, install, `pytest` (41 s, "about 1 minute"), `python -m review_lab studio` → title "How AI Shopping Agents Read Product Reviews · Studio" | PASS |
| 2b | A3: setup() makes 13 tabs + api_token; Save and test → green "Apps Script version 6 (current)."; Push starter data; Sync → pill "Google Sheet · snapshot …" | PASS |
| 2c | Models tab: qwen2.5:3b "3B · about 5 s", llama3.2:3b "3B · about 5 s", gemma3:4b "4B · reads images · about 7 s"; Test → "Works" on all three | PASS |
| 2d | Round 0: header "experiment: trial_run"; "8,160 trials × 1 model(s)", finished in 23 s; "gate PASSED for 1 of 1 model(s); primary: 9 supported, 0 not supported, 2 inconclusive"; back to study_v1 | PASS |
| 2e | Round 1: "170 trials × 1 model(s) … study_v1_pilot", Rough time 15 min; 11 primary tests "Pilot (descriptive only)" | PASS |
| 2f | Round 2: qwen "15 of 15 (+5 …)", llama/gemma "20 of 20"; primary pilot 680 (58 / 58 / 82 min), qwen "495 of 495 (+185)", llama/gemma "660 of 660 (+20)"; 8 figures; `1_failure_rates.csv` exists | PASS |
| 2g | Round 3 (qwen): "384 trials" ≈33 min, AA PASS; 3.2 "384 of 3,360 trials already done", Rough time 4.8 h | PASS |
| 2h | Studio killed mid-3.2 (542 done), restarted, same options → "542 of 3,360 trials already done" → "2818 of 2818 (+542 …)"; raw 3,360 unique trials; Sheet Results 3,360 rows, 0 duplicates (all three experiments) | PASS |
| 2i | Model server killed mid-run → "Stopped after 5 failed calls in a row … Ollama stopped answering …"; restart, Test, Run → continued (183 of 183, +393) | PASS after fix 2 (guide quoted text that never appears) |
| 2j | "Settings changed" row: a global_seed edit → refusal; undo + Sync → original snapshot code back | PASS (guide quote corrected, fix 2) |
| 2k | 4.1: Everything enabled shows "3,360 of 8,160 trials already done" (Rough time 12 h); S1 This hypothesis Full plan: 384 new (+384 A-A skipped); primary numbers unchanged (re-analysis with and without S1 gives identical primary estimates, p and q) | PASS |
| 2l | Part C: `runs/study_v1/raw/<model>__text__low.jsonl`, `plan.jsonl`, `runs/_db/`, `export/` (trials, long, provenance), `analysis/` (00_summary, verdicts, figures), `results_workbook.xlsx` (README, Summary, Verdicts, Results, Runs) created; Download gives `study_v1_results.xlsx` | PASS |
| 2m | Rule 6 / "If something stops": which choices survive a Studio restart | FAIL → fixed (fix 1): the ticked model and sidebar item are kept (browser storage); What to run and How much reset |
| 3a | Page 4 time table = RUN_TIMES.md = trials × s × 1.03 with `SECONDS_PER_CALL` 5 / 5 / 7 s (every cell recomputed) | PASS |
| 3b | "Rough time is about 11% high" (PDF 3.2, RUN_TIMES §6) | FAIL → fixed (fix 3): 3,360 / 2,976 = 13% |
| 3c | FUTURE_BIGGER_MODELS.md vs models.py: providers `openai_compatible` / `anthropic`, YAML fields exist in `ModelConfig`, unknown fields refused, `api_key_env` read from env, `.env` loaded by CLI and Studio, fallbacks for max_tokens/temperature/seed/response_format, dropped list not logged, Anthropic ignores seed/json_mode/extra_body, OpenAI client retries 2×; cost figures (14.9 M / 36.1 M input) | PASS |
| 4 | README, STUDIO_GUIDE, SETUP_VSCODE, STEP_SETTINGS, SEQUENCE agree with the PDF (counts, times, version 6, names) | PASS after fix 5 (STUDIO_GUIDE said "all 12 tabs"; setup() makes 13) |
| 5a | PDF layout (pdftotext + pdftoppm, all 6 pages) | FAIL → fixed (fix 4): "Sideba r" header wrapped on pages 3–4; a path broke as "runs/stud y_v1_pilot…". Rebuilt: 6 pages, nothing cut off |
| 5b | `python -m pytest review_lab -q` | PASS: 153 passed (152 + 1 new) |

## Fixes (minimal)

1. Guide rule 6: "What to run and How much go back to This hypothesis and Pilot when the Studio restarts; the ticked
   model and the sidebar item are kept, so check them" (it said the model resets).
2. Guide "If something stops" table: quotes now match the screen ("Stopped after 5 failed calls in a row … Ollama
   stopped answering"; "Apps Script version …, but this repo expects version 6"; "The reviews, scenarios, blocks or
   settings changed since …" refusal).
3. Guide 3.2 and RUN_TIMES.md / gen_runtimes.py: the Rough time (4.8 h) is about 13% above the real 4.3 h, not 11%.
4. Guide layout: Sidebar column 14 → 17 mm (pages 3–4); the failure-rates path no longer breaks mid-word.
5. STUDIO_GUIDE A3: "all 13 tabs".
6. Code: the refusal message suggested `main_v2` (now `study_v2`); the LM Studio preset example said
   `qwen2.5-7b-instruct` (now `qwen2.5-3b-instruct`). Test: `test_user_facing_examples_use_the_study_names`.
7. Test hygiene: `test_studio_run_counts_trials_done_earlier_as_skipped` wrote `runs/x_pilot/` into the user's real
   runs folder during A2 step 5; it now writes to tmp_path (asserted in the test).
8. `requirements.txt` header comment: "Review Lab dependencies".

## Notes (not blockers)

- With **one** real model the Summary shows the per-model q value from the secondary BH family (e.g. P1a q=.018,
  then .022 after S1 was added), while `4_primary_tests.csv` has the primary-family q (.020). With 3 models (the final
  reading) the pooled primary row is used, so the final verdicts are not affected.
- `docs/guide_src/gen_runtimes.py` reads the active Sheet snapshot; in a copy connected to a Sheet it prints the
  lean size in the Full-size column. Regenerate RUN_TIMES.md only in a fresh clone with no Sheet linked.
- After a crash and resume the job line can say "rows sent" a little above "trials" (2826 for 2818): pending rows
  from before the crash are sent too. The Sheet still had exactly 3,360 rows, no duplicates.
- Browser storage keys still use the old internal prefix `ew_` (never shown to the user).

## Decision

**GO.** Every number, message and Rough time in the guide matched the Studio after the fixes above; resume, the
model-stop message, the settings guard and the Sheet route behaved as described; 153 tests pass.
