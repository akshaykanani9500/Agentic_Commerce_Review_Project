# Final verification 2 (independent), 21 Nov 2026

Tested at `580ec83` in a fresh clone (`/tmp/fv`) and a fresh venv (Python 3.13). The Studio was driven with
Playwright Chromium at 1366x768. The Sheet was the real `ewom_lab/apps_script/Code.gs` running in the Node harness,
and Ollama was a stand-in server (`/tmp/qafake/fake_ollama.py`, about 0.05 s per call, with 15% deliberately bad
replies) using the real model YAMLs. No real model was run, so every time below is a pipeline time, not a model time.

## Summary

| Part | Check | Result |
|---|---|---|
| A | Step 0a: clone, venv, `pip install`, `pytest` | **PASS**: 141 passed at `580ec83`. After this commit there are **142** (one new test); the guide now says 142 |
| A | Step 0a: `python -m ewom_lab demo` "about a minute" | **PASS** (12 s) |
| A | Step 0b: `setup` gives 13 tabs plus an api_token; Save and test shows "Apps Script version 5 (current)"; Push starter data, then Sync; pill reads "Google Sheet · snapshot …" (green) | **PASS**: wording matches exactly |
| A | Step 0c: Models, then Test: "Works" or "Not working" | **PASS**. With the stand-in's 15% bad replies, llama gave "Not working: no option_number found" once, which is the case the guide covers ("press Test again") |
| A | Step 1: trial_run, no-ai-test, Everything enabled, Full plan: 8,160 trials, about 25 s, confirm pop-up | **PASS**: 8,160 of 8,160, 24 s |
| A | Step 1 pass line | **PASS** after fix G1: the Studio shows "Overall: gate PASSED for 1 of 1 model(s); primary: 9 supported, 0 not supported, 2 inconclusive; …". AA = PASS; P1b and P4b are Inconclusive; P5a is negative |
| A | Step 2: AA, This hypothesis, Pilot, 20; job line "20 of 20 trials · N not usable"; "it would currently read FAIL" | **PASS**: "20 of 20 trials · 1 not usable … 0.1 s per call"; the pilot note matches word for word; scope label "aa_control: the A-A gate only" |
| A | Step 3: next model; earlier models skipped | **PASS**: "(+20 already done earlier, skipped)", then "(+40 …)" |
| A | Step 4: P1a, Pilot, 5; "s per call" in the job line; 3,360 × 12 s ÷ 3,600 ≈ 11 h | **PASS** |
| A | Step 5: All primary, Pilot, 20 = **680** per model; every verdict "Pilot (descriptive only)"; `runs/ewom_v3_pilot/analysis/1_failure_rates.csv`; Figures = 8 charts | **PASS**: 680 × 3 = 2,040; 8 PNGs. Most cells were over 5% here, but that comes from the stand-in's built-in 15% bad replies |
| A | Step 7: All primary, Full plan = **3,360** per model, 10,080 for 3 models | **PASS**: 10,080 of 10,080; gate PASS for all 3 models; Summary and Verdicts as described |
| A | Step 7: "≈44 h for 3 models" vs the Studio's own Rough time | **FAIL, then fixed (C1)**: the Studio said "Rough time: 13 h" while the guide and README say about 44 h |
| A | Step 7: running order qwen, then llama, then gemma | **FAIL, then fixed (G2)**: with all three ticked, the Studio runs gemma3 first (list order) |
| A | Step 8: +4,800 (Everything 8,160 − primary 3,360) and +576 (P4 + P5 = 6 cells × 96) | **PASS** (Studio estimate and `plan`) |
| A | Step 9: Download results (.xlsx) | **PASS** after fix G3: the file has sheets README, Summary, Verdicts, Results, Runs. Figures are in the Studio and as PNGs, not in the Excel file; the guide's table now says so |
| A | Consistency of 3,360 / 6,336 / 384 / 96 / 680 / 44 h / margins across README, STUDIO_GUIDE, HYPOTHESES.md, Settings defaults (`sesoi_pp 5/10`, `sesoi_P1a 2.5/5`, `sesoi_P1b 0.13/0.26`, `sesoi_P3a 0.06/0.12`) | **PASS** after D1 (STUDIO_GUIDE Part D lacked the per-test margins) |
| A | Guide cross-references | **FAIL, then fixed (G4)**: three references pointed to "page 6", but the Kaiser & Schulze and tuning page is page 7 |
| A | Browser console | **PASS**: no errors |
| B | 973 websites, $20B, 12 months (p. 699) | **PASS** |
| B | Under 0.2% of traffic; ChatGPT over 90% of LLM sessions (p. 701) | **PASS** |
| B | Conversion above paid social, below the other channels (p. 699, 704: paid social −53%, organic search +13%, affiliate +86%) | **PASS** |
| B | High-complexity sites have 4.6× the oLLM traffic share (p. 710) | **PASS** |
| B | "more granular, in-depth insights" (p. 713) | **PASS** (p. 713 confirmed by the running header) |
| B | Travel 0.10% (App. Table A.1, p. 37) | RESEARCH_POSITIONING **PASS**. Guide p. 7 **FAIL, then fixed (G5)**: it said "0.10% of their LLM sessions", but the figure is LLM traffic as a share of the travel sites' sessions |
| B | Travel's complexity rank: 14th of 24 (simple to complex); electronics and home rank above it (App. Table A.2, p. 38) | **PASS** |
| B | Appendix F (App. pp. 66-67), Table D.1 (App. p. 61) | **PASS** |
| B | IS 19000:2022 (BIS, launched 21 Nov 2022); CCPA Misleading Ads & Endorsements Guidelines (June 2022); EU Omnibus Directive 2019/2161; FTC final rule on fake reviews (14 Aug 2024) | **PASS** (checked on the web) |
| C | Full test suite | **PASS**: 142 passed |
| C | Studio and Sheet hypotheses vs `docs/hypotheses_v3.pdf` | **PASS**: the Sheet's Hypotheses tab equals `sheetdb.HYPOTHESES` (26 rows). P1-P5 levels, histograms, shown-review vectors, P4 A/B cards and labels, S1-S9 levels and predicted directions all match the PDF. The differences are the ones listed in HYPOTHESES.md (3 models, 192/384 instead of 200/400, paraphrases as robustness, CR2 plus Firth, P4 filler rule, narrower P1a/P1b/P3a margins, lean plan) |

## Fixes made

| ID | Where | Fix |
|---|---|---|
| C1 | `ewom_lab/studio/engine.py` | Placeholder seconds per call changed from 3.5 / 4 / 6 s to README's Apple-Pro figures (12 / 13.5 / 20 s), so the Run tab's "Rough time" for the lean plan × 3 models is about 44 h (it was 13 h). New test `test_studio_rough_time_matches_readme_for_the_lean_plan` fails without the fix |
| D1 | `STUDIO_GUIDE.md` Part D | Added the per-test margins: P1a ±2.5/±5 pp, P1b ±0.13/±0.26, P3a ±0.06/±0.12 logit |
| G1 | Guide, Step 1 | Pass line quoted as "Overall: gate PASSED …". "Every line ends Warning…" changed to "every hypothesis line after AA" (the AA line has no warning). "OVERALL line" changed to "Overall line" (OVERALL is the row id in the Sheet and Excel) |
| G2 | Guide, Step 7 | Tick ONE model at a time; if several are ticked, the Studio runs them in list order (gemma3 first) |
| G3 | Guide, Phase E | Figures are in the Studio and in `runs/ewom_v3/analysis`; the Excel file holds README, Summary, Verdicts, Results, Runs |
| G4 | Guide | "page 6" changed to "page 7" (3 places) |
| G5 | Guide p. 7 | "On travel sites only 0.10% of sessions came from LLMs (App. Table A.1)" |
| G6 | Guide | Test count 141 changed to 142 (two places); rebuilt; build script copied to `docs/guide_src/build_guide.py` (paths relative to the repo, with `02_blur.png`), so `python3 docs/guide_src/build_guide.py` rebuilds it |

**Not fixed (minor):**
- The Step 2 screenshot (`docs/guide_shots/10_run_tab_aa_pilot.png`) still shows the old, lower rough time.
- The stand-in model cannot test real-model speed or real parse rates. Step 4 on the user's laptop is still needed.

## GO / NO-GO

**GO.** With the fixes above, every step of the guide works as written on a fresh clone. The numbers and messages
match what the Studio shows, and the research claims match the paper and its supplement.
