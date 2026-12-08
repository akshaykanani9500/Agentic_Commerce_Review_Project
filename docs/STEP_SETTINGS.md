# Exact Studio settings for every step of the run

Checked on 5 Dec 2026 (times and versions updated on 8 Dec 2026 for the small models and Code.gs version 6) against the Studio code at `e72b0bc` (plus the sweep fixes) and in a fresh clone with
Playwright at 1366×768. The trial counts come from the real planner (see docs/RUN_TIMES.md for times). The sequence
follows docs/SEQUENCE_AND_SECOND_LAPTOP.md: smoke test as one *All primary blocks + Pilot 5* run, and in the main run
the A-A gate (384) first, then *All primary blocks*.

## Rules that hold for every step

- **Interface** and **Reasoning** (Run tab) always keep their defaults: **Text / JSON (main)** and **Low: answer
  directly (main)**. The Studio resets them to these at every page load; never change them for the study runs.
- **Pilot size** is typed in the Run tab box **Trials per condition** (next to *Pilot*), never in the Settings tab.
  The box remembers the last value, so after the smoke test (5) type **20** again.
- **Settings tab (Google Sheet):** the only value you ever change is `experiment_name`, and only in step 0
  (`trial_run`, then back to `study_v1`). After each change press **Sync from Sheet** in the Studio (Data pill).
  **Never touch** `global_seed` (20261121), `prompt_ids` (`main`), `interface` (`text`), `reasoning_depth` (`low`),
  `parse_retries` (1), `lean_repeats` (2), `pilot_per_cell` (20), `push_results` (TRUE), `sesoi_pp`, `sesoi_logit`,
  `sesoi_P1a`, `sesoi_P1b`, `sesoi_P3a`, `api_token`. Any Settings, Blocks, Scenarios, Hotels, ReviewBank or Reviewers edit
  after `study_v1` has results makes the Studio refuse the main run, and after a pilot it moves the pilot to
  `runs/_old_pilots/` and starts the pilot again. The `sesoi_*` margins only affect the analysis, but the guard still
  counts them, so settle them with Prof. Jha **before step 1**.
- **Blocks tab:** leave every block `enabled = TRUE`; choose the scope in the Run tab instead.
- **Models:** tick only the model(s) named in the step on the Models tab, and **untick** all others, including
  `no-ai-test`. The Run tab shows the ticked models as chips under "Models in this run"; check them before Run.
  When several are ticked they run one after another in list order (gemma3 first), and the job line's s per call
  mixes them, so tick **one model per run** unless a step says otherwise.
- **Full plan** asks for confirmation ("Run the FULL plan (…) with N model(s)? …"): press OK.
- Before pressing Run, the line under the choices shows "This run: N trials × M model(s) = … AI calls … Rough time: …".
  If part of the selection was already run, it also says "X of Y trials already done: press Run to continue where it
  stopped" (or "All Y trials of this selection are done"). N below is the number to expect there.
- Job line format (Run tab, under the progress bar), when a run ends:
  `finished · <label> · model <name> · <done> of <total> trials (+<k> already done earlier, skipped) · <f> not usable · <r> rows sent to the Sheet · <time> · <s> s per call`.
  Labels: `AA (A-A gate)`, `P1a (+ A-A control)`, `all primary blocks`, `all enabled blocks`.
- After every step: Results tab → choose **Pilot data** (pilot steps) or **Main run** → **Analyse all results**.

Model names: `ollama-qwen2.5-3b`, `ollama-llama3.2-3b`, `ollama-gemma3-4b`, `no-ai-test`.

## Step 0a. Setup (once per laptop)

| Setting | Value |
|---|---|
| Code | `git rev-parse --short HEAD` the same on every laptop; `python -m pytest review_lab` all pass |
| Data pill | Web app link + `api_token` → **Save and test** → green "Apps Script version 6 (current)" → owner only: **Push starter data to Sheet** → **Sync from Sheet** |
| Top bar | `Google Sheet · snapshot <code>` (green); the same code on every laptop |
| Models tab | press **Test** on each model this laptop will run → "Works (…s)". With the real model, a "Not working: no option_number found" now and then: press Test again |

## Step 0b. Pipeline check with the no-AI agent

| Setting | Value |
|---|---|
| Settings tab | `experiment_name` = `trial_run` → Studio: **Sync from Sheet** (top bar shows the new snapshot, header "experiment: trial_run") |
| Models | tick **`no-ai-test` only**; untick qwen, llama, gemma |
| Sidebar | any item (the scope below ignores it), e.g. AA |
| What to run | **Everything enabled** |
| How much | **Full plan** (confirm the pop-up) |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 8,160 trials × 1 model(s) = 8,160 AI calls in 19 block(s), saved in experiment trial_run" |
| Expected job line | `finished · all enabled blocks · model no-ai-test · 8160 of 8160 trials · <f> not usable · 8160 rows sent to the Sheet · about 25 s` (a slow laptop: a few minutes) |
| Then | Results → **Main run** → **Analyse all results** |
| Pass | Summary's top line "Overall: gate PASSED for 1 of 1 model(s); primary: 9 supported, …" (P1b and P4b may read Inconclusive); AA = PASS; Effect in the planted direction for P1a, P2a, P2b, P3b, P3c, P5a, P5b |
| Afterwards | Settings tab: `experiment_name` = **`study_v1`** → **Sync from Sheet** → header "experiment: study_v1" and the new snapshot code in the top bar. Do not skip this, or pilots go to `trial_run_pilot` |

## Step 1. Smoke test (qwen2.5 3B, all primary hypotheses in one run)

| Setting | Value |
|---|---|
| Settings tab | nothing to change (`experiment_name` = `study_v1`) |
| Models | tick **`ollama-qwen2.5-3b` only**; untick llama, gemma, `no-ai-test` |
| Sidebar | any item, e.g. P1a |
| What to run | **All primary blocks** |
| How much | **Pilot**, Trials per condition = **5** |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 170 trials × 1 model(s) = 170 AI calls in 7 block(s), saved in experiment study_v1_pilot (pilots are kept apart from the main run). Rough time: 15 min" (qwen at 5 s) |
| Expected job line | `finished · all primary blocks · model ollama-qwen2.5-3b · 170 of 170 trials · <f> not usable · 170 rows sent to the Sheet · … · <s> s per call` |
| Then | Results → **Pilot data** → **Analyse all results** |
| Pass | `<f>` close to 0; the Pilot Summary has a "Pilot (descriptive only)" row for AA and all 11 primary tests (none "Not run yet"); `runs/study_v1/` does not exist yet; note the s per call |

Same result, six clicks (if you prefer to look at one hypothesis at a time): **This hypothesis + Pilot 5** for
P1a, P2a, P3c, P3a, P4a, P5a in this order. Each covers its partner (P1b, P2b, P3b, P4b, P5b).

| Sidebar | Before Run | Job line ends with |
|---|---|---|
| P1a | 20 trials (5 A-A + 15) | `20 of 20 trials` |
| P2a | 25 | `20 of 20 trials (+5 already done earlier, skipped)` |
| P3c | 25 | `20 of 20 trials (+5 already done earlier, skipped)` |
| P3a | 100 (A-A + `p3_matched` + `p1_volume`) | `80 of 80 trials (+20 already done earlier, skipped)` |
| P4a | 20 | `15 of 15 trials (+5 already done earlier, skipped)` |
| P5a | 20 | `15 of 15 trials (+5 already done earlier, skipped)` |
| total | | 170 new trials, the same 170 as the one-click run |

## Step 2. A-A pilot (all 3 models; one model per run, on the laptop that will run it)

| Setting | Value |
|---|---|
| Settings tab | nothing to change |
| Models | run 1: tick **qwen only**; run 2: **llama only**; run 3: **gemma only** (untick the others and `no-ai-test`) |
| Sidebar | **AA** |
| What to run | **This hypothesis** (its label reads "aa_control: the A-A gate only") |
| How much | **Pilot**, Trials per condition = **20** (type it again after the smoke test) |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 20 trials × 1 model(s)"; for qwen also "5 of 20 trials already done: press Run to continue where it stopped" |
| Expected job line | qwen: `finished · AA (A-A gate) · model ollama-qwen2.5-3b · 15 of 15 trials (+5 already done earlier, skipped) · …`; llama and gemma: `20 of 20 trials` |
| Then | Results → **Pilot data** → **Analyse all results** |
| Pass | no parse-failure warning; AA verdict "Pilot (descriptive only)", with a note that it would currently read PASS or FAIL; no position above 60%; the model does not always pick the same option |

## Step 3. Timing pilot

The A-A pilot of step 2 is the timing pilot: read **s per call** at the end of each model's job line (one model per
run, so it is that model's figure). It includes the model's loading time, so press **Test** first (step 0a). For the
exact figure, use the median `latency_s` per model in `runs/study_v1_pilot/export/trials.csv` after step 4.
Hours per model for the main run ≈ 3,360 × 1.03 × s ÷ 3,600 ≈ **0.96 × s per call** (docs/RUN_TIMES.md, section 4):
about 4.8 h at 5 s, 6.7 h at 7 s, 12 h at 12 s, and 38–58 h at 40–60 s.
The Studio's *Rough time* uses placeholders (`SECONDS_PER_CALL` in `review_lab/studio/engine.py`): 5 s for the two
3B models and 7 s for gemma3 4B, so on a slower laptop the real time is longer.
No settings change.

## Step 4. Primary pilot (all 3 models, one per run)

| Setting | Value |
|---|---|
| Settings tab | nothing to change |
| Models | one at a time: **qwen only**, then **llama only**, then **gemma only** |
| Sidebar | any item |
| What to run | **All primary blocks** |
| How much | **Pilot**, Trials per condition = **20** |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 680 trials × 1 model(s) … Rough time: 58 min" (qwen at 5 s); qwen: "185 of 680 trials already done"; llama/gemma: "20 of 680" |
| Expected job line | qwen: `495 of 495 trials (+185 already done earlier, skipped)`; llama and gemma: `660 of 660 trials (+20 already done earlier, skipped)` |
| Then | Results → **Pilot data** → **Analyse all results** |
| Pass | not usable under 5% in every cell (`runs/study_v1_pilot/analysis/1_failure_rates.csv`); every verdict "Pilot (descriptive only)"; Figures shows 8 charts; largest first-attempt `input_tokens` well under `num_ctx` |
| Decide now (before the lock) | `num_ctx` (16384 → 8192 only if the largest first-attempt `input_tokens` is under about 7,500) and `json_mode` in the model YAMLs; which laptop runs which model |

## Step 5. Main run (per model; tick one model only)

**5a. A-A gate at full size**

| Setting | Value |
|---|---|
| Settings tab | nothing to change; the snapshot code and git commit are the ones written in the pre-registration |
| Models | **one model only** (e.g. qwen), the others and `no-ai-test` unticked |
| Sidebar | **AA** |
| What to run | **This hypothesis** |
| How much | **Full plan** (confirm the pop-up) |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 384 trials × 1 model(s) … saved in experiment study_v1. Rough time: 33 min" (qwen at 5 s) |
| Expected job line | `finished · AA (A-A gate) · model ollama-qwen2.5-3b · 384 of 384 trials · <f> not usable · 384 rows sent to the Sheet · …` |
| Then | Results → **Main run** → **Analyse all results** |
| Pass | AA row reads **PASS** for this model (not "Pilot"). FAIL: stop and look at the position shares before spending the other 2,976 trials |

**5b. All primary blocks**

| Setting | Value |
|---|---|
| Models | the same single model |
| Sidebar | any item |
| What to run | **All primary blocks** |
| How much | **Full plan** (confirm) |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 3,360 trials × 1 model(s) … Rough time: 4.8 h" (qwen at 5 s) and "384 of 3,360 trials already done: press Run to continue where it stopped". The real time is for 2,976 trials (about 4.3 h at 5 s) |
| Expected job line | `finished · all primary blocks · model <name> · 2976 of 2976 trials (+384 already done earlier, skipped) · <f> not usable · 2976 rows sent to the Sheet · …` |
| Stopped or crashed | open the Studio, same settings, press **Run** again: finished trials are skipped |
| Then | when every model has 3,360 trials (raw files merged on the main laptop): Results → **Main run** → **Analyse all results** |
| Pass | the Summary's top line counts 3 models; AA PASS for each model; not usable under 5%; no red "Check before trusting these results" message |

Repeat 5a and 5b for llama, then gemma (or on their own laptops).

## Step 6. Secondary (only if time allows)

| Setting | Value |
|---|---|
| Models | one model at a time, the same laptop per model as in step 5 |
| Sidebar | any item |
| What to run | **Everything enabled** |
| How much | **Full plan** (confirm) |
| Interface / Reasoning | Text / JSON (main), Low (defaults, unchanged) |
| Expected before Run | "This run: 8,160 trials × 1 model(s)" and "3,360 of 8,160 trials already done" |
| Expected job line | `finished · all enabled blocks · model <name> · 4800 of 4800 trials (+3360 already done earlier, skipped) · …` |
| Then / Pass | Results → **Main run** → **Analyse all results**; the primary verdicts do not change (same trials); S1–S9 and R1–R3 get verdicts |

If only part of the secondary set fits, use *This hypothesis + Full plan* per S item instead: each adds its own
block only (S2, S3, S6, S7, S9: 192 new trials; S1, S5: 384; S4: 576; S8: 1,152; R1: 480; R2: 288; R3: 576; RR and XR: 0).

## Sheet recording and resume

Agent 2 took over these checks and fixed them in `e72b0bc` (sent-ledger so each trial reaches the Results tab once,
re-queue after a crash, stop after 5 failed model calls in a row, and the "X of Y trials already done: press Run to
continue" line); their full results are in docs/SEQUENCE_AND_SECOND_LAPTOP.md, section 7. What this sweep found before that commit, on the real `Code.gs` in the Node harness with the
stand-in Ollama server:

| Check | Result |
|---|---|
| A-A pilot (20), then P1a pilot (60 new, 20 skipped) | raw 80 = Results tab 80, no duplicates, none missing, outbox empty |
| P1a Full plan for qwen (672), then qwen + llama (672 new, 672 skipped) | raw 1,344 = Results tab 1,344, no duplicates; Runs tab 4 rows; Analyse wrote 129 Verdicts rows and 27 Summary rows (OVERALL first) |
| Model server killed mid-run (before `e72b0bc`) | **Bug:** the run did not stop; every later trial was logged as a connection error and sent to the Results tab (115 error rows). After restarting the server and pressing Run, the 115 trials were run again and sent again: 115 duplicate trial ids in the Sheet. The local export and the analysis were right (they keep the good record). Fixed in `e72b0bc` (stop after 5 failed calls in a row; error rows are not sent) |
