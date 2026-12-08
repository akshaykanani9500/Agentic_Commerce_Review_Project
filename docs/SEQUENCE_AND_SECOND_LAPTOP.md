# Run sequence, rounds and a second laptop (checked 5 Dec 2026; times updated 8 Dec 2026 for the small models)

Checked by running the real code: three fresh clones with their own venvs (`/tmp/lapA`, `/tmp/lapB`,
`/tmp/lapRef`), one Sheet (the real `Code.gs` run in a stand-in Apps Script server) and a stand-in Ollama
server whose answer depends only on (model, seed, prompt), so a trial gives the same answer on any laptop.
Laptop A ran the whole pilot sequence and then qwen2.5 3B, laptop B ran llama3.2 3B, and laptop "Ref" ran both
models alone (with a stop and restart in the middle). These are pipeline checks, not real model timings.

## 1. Verdict on the sequence

**The order is right and safe:** no-AI pipeline check → smoke test on qwen2.5 3B → A-A pilot (3 models) → timing
→ primary pilot → lock the plan → main run model by model → secondary. Five changes:

1. **Press Test on each model first** (Models tab). It takes seconds and loads the model, so the first timed
   run does not include the model's loading time.
2. **The smoke test can be one click.** Running *This hypothesis + Pilot 5* for P1a, P2a, P3a, P3c, P4a and P5a
   runs the same 170 trials (34 primary cells × 5) as one *All primary blocks + Pilot 5* run. Those six cover all
   11 primary tests (P1b, P2b, P3b, P4b and P5b share their blocks). Either way is fine.
3. **Timing belongs to the laptop that will run the model.** Seconds per call depend on the laptop, so do the
   A-A pilot and timing for each model on the laptop that will run it in the main run. The A-A pilot already
   gives the timing: tick **one model per run**, because the job line's "s per call" is the job time ÷ trials,
   so it mixes models when several are ticked. For the exact figure, take the median `latency_s` per model
   in `runs/study_v1_pilot/export/trials.csv` after the primary pilot (680 calls).
4. **Main run: the A-A gate first, per model.** Run *AA → This hypothesis → Full plan* (384 trials), then
   Analyse. If it reads PASS, run *All primary blocks → Full plan*. Its 384 A-A trials are skipped because they
   are already done, and the design stays the same, because they are the same trials from the same plan. A
   model that fails the gate is caught after about 1/9 of its time.
5. **Missing step: write down the frozen settings before the main run** (section 4), including the `ollama
   list` ID of each model *on the laptop that runs it*.

## 2. Answers to the specific questions (all checked in code and in the simulation)

| Question | Answer |
|---|---|
| Do smoke tests and pilots stay out of the main experiment? | **Yes.** Any run in **Pilot** mode goes to `runs/<experiment_name>_pilot/` (`engine.prepare(..., pilot=True)`), with its own plan and manifest. After the whole smoke test and pilot sequence on laptop A, `runs/study_v1/` did not exist. Pilot verdicts always read "Pilot (descriptive only)" and are never pushed to the Verdicts tab. The command line needs `--experiment study_v1_pilot` for the same separation. |
| Smoke test (Pilot 5), then Pilot 20? | **Trials are reused, not run twice.** Pilot N takes the first N trials of each cell in a fixed order, so the 5 smoke trials are the first 5 of the 20. The job line says "+5 already done earlier, skipped". After the full pilot, every one of the 102 (model × cell) groups had exactly 20 trials, so **the pilot reading is balanced and not affected**. The only cases to avoid are a changed model YAML (json_mode, num_ctx, max_tokens) or a different Ollama model between the smoke test and the pilot. Then clear the pilot folder (next row). |
| Clear `runs/study_v1_pilot` before the real pilot? | **Not needed.** It is safe to clear: close the Studio, rename the folder or move it into `runs/_old_pilots/`, and start again. The next pilot makes a fresh plan. Pilot data is never used for confirmation. **Fixed:** before this check, changing any Settings value after a pilot made the Studio refuse the next pilot and say "change experiment_name". That would also have moved the main run. Now the old pilot folder is moved to `runs/_old_pilots/` (nothing is deleted) and a fresh pilot starts. The main run is still refused when settings change. |
| Does running models one at a time keep the design balanced? | **Yes.** Every model runs the same plan (same trial ids, seeds, positions, names and review texts), with the 48 clusters shared. Each model is analysed on its own, and the pooled estimate is the equal-weight mean of the models, so the order of the models does not matter. Two laptops (qwen on A, llama on B), with the raw files merged, gave **byte-identical** analysis tables and figures to one laptop running both models (only the timestamp column in `verdicts.csv` differed). Rule: every model must finish its 3,360 trials before the final reading. |
| What if they stop mid-run? | **Nothing is lost, and the cells stay balanced.** Stop takes effect after the current trial. Each trial is written to disk at once, and a half-written last line is skipped. In the test, a stop after 443 trials left 13–14 trials in each of the 34 cells. Press Run again and finished trials are skipped. Trials that hit a connection error are run again. Parse failures are kept as "not usable" (as pre-registered) and are not retried. Sheet rows that were not sent wait in the outbox. The stopped-and-resumed laptop gave results identical to an uninterrupted run. |
| Two laptops on the same Sheet: same snapshot? | **Yes, when both Sync from the same Sheet link and nobody edits the Sheet in between.** Both laptops got snapshot `f7011d68f1fced38`, and identical stimuli, plan and manifest. Re-syncing after results were written still gave the same code, because the Results, Verdicts, Summary, Runs and Models tabs are not part of it. **Do not mix routes:** an `.xlsx` download of the same Sheet gives a **different** code (7a2cc85d… vs f7011d68…), because numbers come back typed instead of as text. Use the link on every laptop, or the same .xlsx file on every laptop. |
| Copying the snapshot folder instead of syncing? | **Works now (fixed).** `runs/_db/current.json` stores absolute paths, so a copied `runs/_db/` folder used to be ignored on the other laptop. The Studio then quietly fell back to the repo's built-in YAML, with a different (empty) snapshot code. It now finds the copied `snapshot_<code>` folder, even with a Windows path from a Mac. Test: the plan and manifest were identical to laptop A's. |

## 3. Rounds (like V1 / V2 / V3 last time) with exit criteria

| Round | What | Trials per model | Exit criterion (all must be true to move on) |
|---|---|---|---|
| **0. Set up + pipeline check** | Install; Sheet connected; `experiment_name = trial_run`, Sync; `no-ai-test`, *Everything enabled*, *Full plan*; Analyse (Main run) | 8,160 (no AI, about 1 min) | `python -m pytest review_lab` all pass; Summary top line "gate PASSED for 1 of 1"; the planted effects read Effect; **then `experiment_name` is back to `study_v1`, Synced, and the top bar shows the new snapshot code** (otherwise pilots go to `trial_run_pilot` and the main run mixes with the test agent) |
| **1. Smoke test** | qwen2.5 3B: Test, then each primary hypothesis (P1a, P2a, P3a, P3c, P4a, P5a) with *This hypothesis + Pilot 5*, or once with *All primary blocks + Pilot 5*. Results → **Pilot data** → Analyse | 170 (about 15 min at 5 s per call) | Every run "finished" with almost 0 not usable; the Pilot Summary has a "Pilot (descriptive only)" row for AA and **all 11 primary tests** (none says "Not run yet"); `runs/study_v1/` still does not exist; s per call noted |
| **2. Pilot** | On the laptop that will run each model: (a) A-A pilot, *AA + Pilot 20*, one model per run (this is also the timing pilot); (b) *All primary blocks + Pilot 20* | 20, then 680 | Not usable under 5% in every cell (`runs/study_v1_pilot/analysis/1_failure_rates.csv`); no A-A position above 60% and no model stuck on one option; largest first-attempt `input_tokens` well under `num_ctx`; **hours per model known** (rule below) and laptops assigned; the open points in section 4 decided |
| **Lock** | Pre-registration with Prof. Jha | – | Everything in section 4 written down and filed; no Sheet edits after this |
| **3. Main run** | Per model, on its laptop: *AA + This hypothesis + Full plan* → Analyse (Main run) → PASS → *All primary blocks + Full plan*. When all models are done, merge the raw files on the main laptop and Analyse | 384, then 2,976 more (3,360 in all) | Every model has 3,360 trials; AA PASS per model; not usable under 5%; **no "Check before trusting these results" warning after Analyse** (new provenance check, see `export/provenance.csv`) |
| **3b. Secondary** (only if time allows) | *Everything enabled + Full plan*, same experiment, same laptops per model | +4,800 | Same as round 3; primary trials are skipped, not rerun |

**When is a second laptop needed?** In the lean plan (3,360 trials per model, +3% retries),
**hours per model ≈ 0.96 × seconds per call** from the pilot (3,360 × 1.03 ÷ 3,600 = 0.96). Add the three numbers
together. If the total is more than the hours the laptop can run before the deadline (on a college schedule,
about 2 nights and a day ≈ 40–48 h), add a laptop and give each laptop its own model.

- **On a Mac one laptop is usually enough.** Apple M2–M4 Pro placeholders 5 / 5 / 7 s give 4.8 + 4.8 + 6.7 ≈ 16 h for
  the main run, or about 20 h with the pilots: about one day. A base Apple laptop at 12 s gives about 35 h (about
  42 h with the pilots), still inside the window. An NVIDIA laptop GPU (about 2 s) needs about 6 h.
- **A Windows laptop with no GPU** (CPU only, about 40–60 s per call) is slow but possible: about 38–58 h, so about
  2 days, **per model**. Use it by splitting the models: for example qwen2.5 3B on the Windows laptop and llama3.2 3B +
  gemma3 4B (about 11.5 h at 5 / 7 s) on a Mac. Never run all three models on a CPU-only laptop.
- Full size (6,336 per model): hours ≈ 1.8 × s per call. Secondary (+4,800 per model) adds ≈ 1.4 × s per call.

All numbers come from [RUN_TIMES.md](RUN_TIMES.md); your own A-A pilot gives the real seconds per call.

## 4. Decide before the main run, never change afterwards

Fixed by the guard (if any of these change after `study_v1` has results, the Studio refuses to run and asks for a new
`experiment_name`): **everything in the Sheet's Settings, Blocks, Scenarios, Hotels, ReviewBank and Reviewers
tabs.** That includes `experiment_name` (`study_v1`), `global_seed` (20261121), `lean_repeats` (2),
`prompt_ids` (`main`), `parse_retries`, the `sesoi_*` margins and even `push_results`. **Leave all blocks enabled**
and choose the scope in the Run tab. Switching S-blocks off for the main run and on later changes the plan and
forces a new experiment_name.

Not checked by the guard, so they are written down and never touched:
- **The snapshot code** (top bar). Every laptop must show the same code.
- **The git commit** (`git rev-parse --short HEAD`, also in the Runs tab). Same on every laptop; no `git pull` during the main run.
- **Model YAMLs** (`review_lab/config/models/*.yaml`): temperature 1.0, `num_ctx`, `max_tokens`, `json_mode`. Decide the `num_ctx` change (16384 → 8192) and `json_mode` from the pilot, before round 3.
- **Ollama model IDs** (`ollama list`, ID column) on the laptop that runs each model. Never `ollama pull` again mid-run, because that can update the model. The new provenance check warns if one model's trials used two digests.
- **Interface = Text, Reasoning = Low** in the Run tab. A different choice goes to a separate file (arm), so nothing mixes, but it is not the main run.
- **Code.gs version 6** (Data → Save and test is green). It only affects writing to the Sheet, not results.
- **Open point to decide with Prof. Jha:** STUDIO_GUIDE B2 and the README mention a pre-registered rule
  "ICC > 0.02 → 300 trials per cell", but the analysis does not compute an ICC and no setting gives 300 per cell.
  Either drop the rule from the plan or say how it is measured, before filing.

## 5. Second laptop (laptop B): step by step

Laptop B runs **one model** (e.g. qwen2.5 3B on a slower Windows laptop) in the **same** experiment. Laptop A (the main laptop) keeps the
Sheet, does the merge and the final analysis.

1. **Install** (once): Python 3.13 (Windows: tick "Add python.exe to PATH"), Git, VS Code, Ollama
   (ollama.com/download). SETUP_VSCODE.md step 1 has the links and checks.
2. **Clone** into a folder outside OneDrive/iCloud (Windows `C:\code`, Mac `~/code`):
   `git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git`, then `cd` into it.
3. **Same code as laptop A:** on A run `git rev-parse --short HEAD`; on B run
   `git checkout <that code>`. Both show the same value from `git rev-parse --short HEAD`.
4. **venv:** Windows `python -m venv .venv` then `.venv\Scripts\Activate.ps1`; Mac `python3 -m venv .venv`
   then `source .venv/bin/activate`. The prompt shows `(.venv)`.
5. **Packages:** `pip install -r review_lab/requirements.txt`, then `python -m pytest review_lab` (all pass).
6. **Pull only B's model:** e.g. `ollama pull qwen2.5:3b`. Run `ollama list` and copy the ID for the pre-registration.
7. **Studio:** `python -m review_lab studio` → http://127.0.0.1:8800 → click the Data pill → paste **the same
   Web app link and api_token** that laptop A uses (sent privately) → **Save and test** (green "Apps Script version 6
   (current)"). **Never run setup(), never deploy again, never run newToken(), never press Push starter data.**
8. **Sync from Sheet** and **compare the snapshot code** in the top bar with laptop A's. If it differs, someone edited
   the Sheet: stop and sort it out before running. (No link possible? Copy laptop A's whole `runs/_db/` folder to B's
   `runs/` folder and restart the Studio; the top bar must show the same code.)
9. **Sleep off:** see the gotchas below. Plug in the charger.
10. **Models tab:** press **Test** on B's model only and tick **only that model**.
11. **Pilot on B** (round 2 for this model): *AA + Pilot 20*, then *All primary blocks + Pilot 20*; note the s per call.
12. **Main run on B:** *AA + This hypothesis + Full plan* → Results → Main run → Analyse → AA PASS → *All primary
    blocks + Full plan*. Stop and continue any time. (Analysing on B is fine for checking, but it writes B's
    one-model Verdicts/Summary to the Sheet. The final analysis on A overwrites them.)
13. **Copy back when B has finished:** the file `runs/study_v1/raw/ollama-qwen2.5-3b__text__low.jsonl` (about 70 MB,
    about 5 MB zipped; Windows: right-click → Send to → Compressed (zipped) folder; Mac: right-click → Compress)
    via USB or Google Drive.
14. **On laptop A:** unzip it into A's `runs/study_v1/raw/` (next to A's own files) → Studio → Results → Main run →
    **Analyse all results**. No red "Check before trusting these results" message should appear, and
    `runs/study_v1/export/provenance.csv` shows one snapshot code for all models.

**Gotchas**
- Same git commit and same snapshot code on every laptop; nobody edits the Sheet from the lock until the merge.
- One Code.gs in the Sheet serves both laptops; a laptop on a newer commit would show a red version message.
- Raw file names are `<model>__text__low.jsonl`, so different models never overwrite each other. **Never run the same
  model on two laptops**: same file name, duplicate trials, and outputs can differ slightly on different hardware.
  Only if it cannot be avoided: copy the half-done file to the other laptop and continue there (finished trials are
  skipped), with the same `ollama list` ID.
- Copy a raw file only when that laptop has stopped or finished. If it continues later, copy the file again (the
  newer file has all lines).
- Pilots stay on each laptop (`runs/study_v1_pilot/`); only `runs/study_v1/raw/` goes back to A.
- Do not use `python -m review_lab plan` on a laptop that uses the Studio. The Studio plans all enabled blocks with
  `lean_repeats`; `plan` now refuses to overwrite a plan that already has results.
- **Sleep:** Windows: Settings → System → Power & battery → Screen and sleep → "When plugged in … sleep: Never";
  Control Panel → Power Options → "Choose what closing the lid does" → Do nothing (plugged in); Settings → Windows
  Update → **Pause updates** for a week (an update restart kills the run). Mac: keep the lid open; System Settings →
  Battery → Options → "Prevent automatic sleeping on power adapter when the display is off", or run `caffeinate -dims`
  in a second Terminal window during the run.

## 6. Fixes made (commit "Multi-laptop and pilot safety…")

| # | Problem | Fix |
|---|---|---|
| 1 | Changing any Settings value after a pilot made the next pilot fail with "change experiment_name", which would also move the main run | `engine.prepare`: a changed pilot is moved to `runs/_old_pilots/<name>_<time>` (nothing deleted) and a fresh pilot starts; the Run log says so. Main run still refused |
| 2 | A copied `runs/_db/` snapshot was ignored on another laptop (absolute paths), which quietly fell back to repo YAML with a different snapshot | `sheetdb.current_snapshot` finds the same `snapshot_<code>` folder locally (also Windows paths); `stimuli.snapshot_sha` uses it |
| 3 | Merged raw files were never checked for coming from the same snapshot, code and model version | `export` writes `export/provenance.csv` + warnings; the Studio shows a red "Check before trusting these results" message after Analyse |
| 4 | `python -m review_lab plan` could overwrite the plan of an experiment that already has results (e.g. CLI after Studio) | refuses when the trial list differs |
| 5 | Tests | `review_lab/tests/test_multi_laptop.py` (4 tests; whole suite passes) |

Not changed, but flagged: the ICC → 300 trials rule has no implementation (section 4). The Studio's "s per call"
is job time ÷ trials, so it includes model loading and mixes models when several are ticked.

## 7. Sheet recording and resume (checked 5 Dec 2026)

Set-up: a fresh clone, the real `Code.gs` in the stand-in Apps Script harness (it can be switched offline, answering
HTTP 503), and a stand-in Ollama. `check.py` compared the Sheet's Results tab with the raw logs after each step,
key = experiment × model × trial.

| Test | Before the fixes | After the fixes |
|---|---|---|
| Pilot (P2a, 2 models, 200 trials) + Full P2a (768) + Analyse | Results 200 + 768, once each; Runs 1 row per run; Verdicts 47, Summary 27 rows | same |
| Sheet offline mid-run, back before the run ends | caught up in the same run, once each | same; the old error message is cleared once the Sheet is back |
| Sheet offline until after the run ends | 668 rows waited in `runs/<exp>/sheet_outbox.jsonl`; *Send pending rows* sent them once; **the Runs row was lost** | rows wait and go with *Send pending rows* **or automatically at the start of the next run** (568 rows, once each); **the Runs row waits too** (`sheet_outbox_runs.jsonl`) |
| (a) Stop at 300, Run again | continued; 0 duplicates | same; Run tab shows "1,084 of 3,360 trials already done: press Run to continue where it stopped" |
| (b) Studio killed (`kill -9`) at about 413 | raw log fine; 15–17 queued rows sent on the next run; 0 duplicates; Run tab empty after restart | same; after restart the Run tab shows "1,185 of 3,360 already done: press Run to continue". If the kill falls between writing a trial and queueing its Sheet row, the row is now **re-queued from the raw log** at the next run (tested: 3 removed rows came back, "3 finished trial(s) had not reached the Sheet… queued again") |
| (c) Ollama killed at about 300 | **the run kept going**, logging each remaining trial as a connection error at about 2 per second (thousands of "not usable" if nobody notices); the error rows went to the Sheet and, after the re-run, **31 trials appeared twice** in Results; job said "finished" | **stops after 5 failed calls in a row**: status *stopped*, log "Ollama stopped answering… press Run again: finished trials are skipped and these 5 are run again. Nothing is lost." Connection-error trials are not sent to the Sheet. After restarting Ollama and Run: 3,360 per model, 0 duplicates in the raw-log export and in the Sheet, 0 API errors left |

Final state after all tests: 3 models × 3,360 = 10,080 main trials; Sheet Results 10,080 unique rows, 0 duplicates,
0 missing; `export/trials.csv` 3,360 per model, 0 duplicates, 0 API errors; the pilot had 780 trials, all in the
Sheet once.

**How exactly-once works now** (`sheetdb.py`):
- Every finished trial is written to the raw log first, then to the outbox.
- The outbox is sent in batches. The keys of the rows sent go into `runs/<exp>/sheet_sent.txt`, and a row whose
  key is already there is never sent again.
- At the start of every run, and on *Send pending rows*, raw-log trials newer than that ledger that never reached
  the outbox are queued again.
- One lock stops the run and the *Send pending rows* button from sending the same outbox twice.
- One case remains: if the Sheet saves a batch but its answer never arrives (a time-out after the write), that batch
  can appear twice. The analysis is not affected, because it reads the raw logs, not the Sheet.

**For the user:**
- To resume after a Stop, a crash, a sleep or Ollama stopping: start the Studio (and Ollama), pick the same
  selection (scope, Pilot or Full, model, Text/Low), and look for the line "X of Y trials already done: press Run to
  continue". Then press Run.
- The A-A gate and all counts come from the raw logs, so the Sheet can lag behind without changing any result.

**Code changes:**
- `runner.py`: `STOP_AFTER_API_ERRORS = 5`.
- `sheetdb.py`: the ledger, `queue_missing`, `outbox_add`, `outbox_runs_add`, the lock, and no Sheet rows for
  API-error trials.
- `studio/app.py`: re-queue and flush at the start of a run; a model that stops answering makes the run *stopped*;
  the Runs row is queued when the Sheet is offline; `POST /api/progress`.
- `studio/engine.py`: `progress()`.
- `index.html`: the resume line (line 614 changed, lines 615–616 added).
- Tests in `review_lab/tests/test_multi_laptop.py`.
