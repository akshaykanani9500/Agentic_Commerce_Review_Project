# Review Lab Studio: step-by-step guide

The Studio is a local website that runs the whole study. The Google Sheet **"Hotel Review - Agentic
Commerce"** is its database: you edit scenarios, reviews, hypotheses and settings there, and the Studio writes
every result back to it.

**Main run guide: [docs/Review_Lab_Run_Guide.pdf](docs/Review_Lab_Run_Guide.pdf)** (6 pages: setting up a laptop from zero, the four rounds with the settings for every step, run times, where results are stored, what to do when a run stops, a second laptop, and later bigger models). Background and positioning: [docs/RESEARCH_POSITIONING.md](docs/RESEARCH_POSITIONING.md) and [docs/hypotheses_v3.pdf](docs/hypotheses_v3.pdf).

**Layout.** Hover over (or tab to) any **?** or button to see what it means.

- **Top bar:**
  - The left pill shows where the data comes from: your Google Sheet with its snapshot code, or the repo's
    built-in files. Click it to connect the Sheet.
  - The right pill shows the current run's progress. Click it to open the Run tab.
- **Sidebar:** every hypothesis, grouped as Gate (the A-A check), Primary (P1a–P5b), Secondary (S1–S9) and
  Robustness. Each shows its status: not run, N trials, Pilot, or its verdict.
- **Tabs, in the order you use them:**
  1. **Plan:** H0 and Ha side by side, the levels, what is held constant, the size and call budget, the human
     benchmark, and the headline for each outcome.
  2. **What the agent sees:** the hotel page exactly as the agent sees it. *Show another trial* gives a random
     scenario, focal slot and hotel names. *Behind the scenes* shows which room is focal and its signals
     (rating, review count, histogram, the stars of the 8 shown reviews). *Exact prompt* shows the text sent to the model.
  3. **Models:** the three real models (qwen2.5 3B, llama3.2 3B, gemma3 4B, free through Ollama) and the no-AI
     test agent. Click *Test*, then tick the ones you want.
  4. **Run:** choose what to run (this hypothesis, all primary blocks, or everything), Pilot or Full, then *Run*.
     Progress, the time left and the log appear here and in the top bar.
  5. **Results:** *Analyse all results* opens the **Summary** (one row per hypothesis, a conclusion each), and
     you can switch to the verdicts per model or the figures. The same Summary and Verdicts go to the Sheet.

---

## Part A. One-time setup (about 20 minutes)

### A1. Get the code
Follow [SETUP_VSCODE.md](SETUP_VSCODE.md) steps 1–6: clone, create `.venv`,
`pip install -r review_lab/requirements.txt`, pull the three models. If you already cloned it, run `git pull`
and the `pip install` line again.

### A2. Open the database Sheet
The Sheet is **"Hotel Review - Agentic Commerce"**
(https://docs.google.com/spreadsheets/d/1Fkwgg0XCMWEyFA05XjI0dLxh_SQRov3DlxPLG0YZwj4), in the owner's Google
Drive. It starts **empty**. The owner does A3 once; a teammate follows **A3b** instead.

| Tab | What it holds | Who edits it |
|---|---|---|
| README | how the tabs work | – |
| Settings | experiment name, seed, prompts, interface, pilot size, `lean_repeats` (2 = the recommended lean plan), the equivalence margins (`sesoi_…`, to confirm with Prof. Jha), `api_token` | you |
| Hypotheses | AA, P1a–P5b, S1–S9, robustness: H0, Ha, levels, held constant, human benchmark, headlines. The Studio sidebar is built from it | you (text only) |
| Blocks | one row per experiment block; `enabled` TRUE/FALSE switches a block on or off | you |
| Scenarios | 12 hotel scenarios + 1 kettle (S8). The room template (price, amenities, policies) is identical for all 4 rooms | you |
| Hotels | 4 fictional hotel names per scenario; they rotate over the 4 slots | you |
| ReviewBank | the review texts, written per star level (1–5); `stars` must agree with the text | you |
| Reviewers | first name, home city, default trip type | you |
| Models | the models the Studio can use (never API keys) | Studio |
| **Summary** | **start here:** one row per hypothesis (pooled over the real models), one column per model, an OVERALL status line on top (gate, how many primary hypotheses are supported / not supported / inconclusive, trial counts); last column `conclusion` | Studio |
| Verdicts | one row per hypothesis × test × model, with estimate, CI, p, q and the verdict; last column `conclusion`, one direct sentence (e.g. "SUPPORTED: agents picked the 5.0★ room 69% of the time vs 25% expected (+44 pp, q<.001)") | Studio |
| Results | one row per trial: the condition in plain words (e.g. "Focal: 4.0★ from 10,000 reviews vs 3 baseline rooms (4.0★/100)"), the chosen hotel and its rating and review count, whether it was the focal room, the focal room's signal, and the model's one-line reason | Studio |
| Runs | one row per run | Studio |

### A3. Connect the Sheet to the Studio (Apps Script)
1. In the Sheet: **Extensions → Apps Script**.
2. Delete what is in `Code.gs`. Paste the whole file `review_lab/apps_script/Code.gs` from the repo. Click **Save** 💾.
3. **Run setup() once.** In the toolbar, pick **setup** in the function menu (next to "Debug") and click **Run**.
   Google asks for permission: choose your account → *Advanced* → *Go to … (unsafe)* → *Allow*. This screen
   appears because it is your own unpublished script.
   ✅ A message says "Review Lab setup done". The Sheet now has all 13 tabs (the table above), and **Settings** has a long
   `api_token`. (`setup()` never deletes anything; running it again is safe.)
4. Click **Deploy** (the blue button, top right) **→ New deployment**. Next to "Select type" click the gear icon
   **→ Web app**. (If you only see "Test deployments", you clicked the wrong item: choose **New deployment**.)
   - *Execute as:* **Me**
   - *Who has access:* **Anyone**
5. Click **Deploy** and copy the **Web app URL**. It ends in `/exec`.
6. Copy the `api_token` value from the Settings tab.

> **SPJIMR account note.** If the Sheet is in your SPJIMR Google Workspace, the college may not allow
> "Anyone" for web apps (only "Anyone within SPJIMR"), or may block unverified scripts ("Access blocked").
> A link containing `/a/macros/spjimr.org/` is the sign of this. Note that "Anyone" plus the token gives read
> access to the whole Sheet, so never post the link or the token in a group chat, an email to many people or on
GitHub. Share them only with your teammate, privately (A3b). If you can't pick **Anyone**:
> - **(a)** Make a copy of the Sheet in a personal Gmail account (File → Make a copy) and do A3 there, or
> - **(b)** use the offline route in A6.
>
> If the token ever leaks, run **newToken** in Apps Script (same menu as setup) and paste the new token into the Studio.

### A3b. If a teammate already set this up (for example Siddhant joining Akshay's Sheet)
1. The owner shares the Sheet with you as **Editor** (Share → your email → Editor).
2. The owner sends you the **Web app URL** and the **api_token** privately (a direct message, not a group chat).
3. **Do NOT run setup() and do NOT deploy again.** setup() would not delete anything, but a new deployment gives a
   second link, and newToken() would lock your teammate out.
4. Go to A4: paste the URL and token, **Save and test**, then **Sync from Sheet**. Skip "Push starter data" (the
   Sheet already has it).

### A4. Start the Studio, push the starter data, sync
```bash
python -m review_lab studio
```
Open **http://127.0.0.1:8800** and click the **Data** pill (top left).
1. Paste the URL and the token, then click **Save and test**. ✅ The tab names and row counts appear, with
   "The Sheet is empty: press 'Push starter data to Sheet' next".
2. Click **Push starter data to Sheet**. It fills Settings, Hypotheses, Blocks, Scenarios, Hotels, ReviewBank and
   Reviewers from the repo (about a minute). Tabs that already have rows are kept, unless you tick
   *Overwrite*. The `api_token` is never replaced.
3. Click **Sync from Sheet**. ✅ The top bar shows `Google Sheet · snapshot <code>`.

That code is a fingerprint of the exact data used. It is stored with every trial, so you can always tell which
version of the reviews produced a result. **Sync after every edit in the Sheet.** Runs always use the frozen
snapshot, so an edit never changes a run in progress.

### A5. If you pasted Code.gs before: paste the new one
**If you pasted Code.gs before, paste the new one and Deploy → Manage deployments → Edit → New version.** In detail:
Extensions → Apps Script → replace everything in `Code.gs` with the repo's `review_lab/apps_script/Code.gs` → Save →
**Deploy → Manage deployments → ✏️ (Edit) → Version: New version → Deploy**. The link and token stay the same; you do
not need to run setup() again (it is safe if you do: it only adds missing tabs, such as Summary).

The Studio checks this for you: **Data → Save and test** shows "Apps Script version 6 (current)" in green, or a red
message with the version your Sheet has and these steps. The current version is **6** (version 5 added the Summary tab, the plain-language Results columns and the
`conclusion` columns; version 6 is the rename to Review Lab). If your Sheet shows version 5, paste the new Code.gs as above.

### A6. Offline alternative (no Apps Script)
- To start a fresh Sheet without Apps Script: **Data → No web-app link? → Download starter workbook (.xlsx)**
  (its `api_token` is left blank on purpose: setup() in Apps Script creates one per Sheet, so no token is shared),
  upload it to Drive and open it with Google Sheets.
- To use your edited Sheet without the link: in Google Sheets **File → Download → Microsoft Excel (.xlsx)**, then
  in the Studio **Data → No web-app link? Use a file instead** and choose the file.

What you lose on this route: results are **not** written to the Sheet automatically (the Results, Verdicts and
Runs tabs stay empty) until a link is connected; everything else (preview, runs, analysis, verdicts in the Studio)
works the same. Send results later with **Send pending rows to the Sheet** (once a link is
connected), or import `runs/<experiment>/export/trials.csv` and `runs/<experiment>/analysis/verdicts.csv`
into the Sheet with **File → Import**.

**Tip when adding rows in the Sheet:** select the new rows and choose **Format → Number → Plain text** before you
type dates or ids. Dates are accepted as 2026-12-10 or 10/12/2026 (day first).

### A7. Your models

| In the Studio | What it is | Size | First time (in a terminal) |
|---|---|---|---|
| `ollama-qwen2.5-3b` | Alibaba's Qwen 2.5 | 3B, about 1.9 GB | `ollama pull qwen2.5:3b` |
| `ollama-llama3.2-3b` | Meta's Llama 3.2 | 3B, about 2.0 GB | `ollama pull llama3.2:3b` |
| `ollama-gemma3-4b` | Google's Gemma 3 (also reads images) | 4B, about 3.3 GB | `ollama pull gemma3:4b` |
| `no-ai-test` | Test agent, **no AI**, with planted preferences (see Part B) | – | nothing |

1. Keep the Ollama app open while you run.
2. In the **Models** tab click **Test** on each model. *Works* means it returned a valid answer. The first test
   loads the model into memory and can take up to a minute.
3. Tick the models you want to use in the next run.

All three together need about 7 GB of disk; 8 GB of RAM is enough, 16 GB is comfortable.

*Add another model* is optional (for example a bigger Ollama model later; for ChatGPT, Gemini or Claude see
[docs/FUTURE_BIGGER_MODELS.md](docs/FUTURE_BIGGER_MODELS.md)). A hosted model's API key is saved in
your local `.env`, never in the Sheet or on GitHub.

---

## Part B. Running the study (in this order)

### B1. Check the pipeline with the no-AI test agent (a few minutes)
In Settings, set `experiment_name` to `trial_run` (a throw-away name) and **Sync**. In the Run tab tick only `no-ai-test`, choose
**Everything enabled**, **Full plan**, and Run (confirm the pop-up). With the default `lean_repeats = 2` that is
8,160 trials (15,936 if `lean_repeats` is empty); the run took about 25 seconds and the analysis about 5 seconds on
our 2-core test machine; on a slow laptop allow a few minutes (the progress bar keeps moving). Then, on the Results
tab, choose **Main run** and press **Analyse all results**.

The test agent has planted preferences: it likes a higher rating, more reviews, more reviews at a higher rating,
dislikes spread when a histogram is shown, likes "700 guests rated it 5★" and dislikes "58% rated it 5★", and has a
small position-1 bias. So you should see **Effect** in the predicted direction for P1a, P2a, P2b, P3b, P3c, P5a,
P5b, mostly also P4a and P4b, and P3a as Effect or Real but negligible. Its A-A gate should PASS. That shows the
analysis finds real effects. Then set `experiment_name` back to the default **`study_v1`** (the same name the command line uses) and Sync. The test agent is never
pooled with real models, but a separate experiment keeps the tables clean.

### B2. Pilot (not used for confirmation)

| Step | Pick | Mode | Pass condition |
|---|---|---|---|
| 1 | **AA** (gate), real models | Pilot 20 per condition | no parse-failure warnings; the verdict says "Pilot" and the share is near 25% |
| 2 | **All primary blocks** | Pilot 20 per condition | parse failures under 5% in every cell (`1_failure_rates.csv`); time per call looks OK |
| 3 | Look at the shares | – | the cluster correlation: if effects vary a lot between scenarios, raise repeats (pre-registered rule: ICC > 0.02 → 300 trials per cell) |

**Pilots are kept apart from the main run.** A Studio pilot is saved in its own experiment folder,
`runs/<experiment_name>_pilot/` (e.g. `runs/study_v1_pilot/`), so pilot trials are never counted as done in the
main run and never enter the confirmatory results. On the Results tab, choose **Pilot data** to analyse them.
Every pilot verdict says **Pilot (descriptive only)** with no H0 decision; so does any result with fewer than 12
clusters or 40 trials in a condition. Pilot verdicts stay on your computer (the Sheet's Verdicts tab holds the
main run only); pilot trials do go to the Results tab, with the `_pilot` experiment name.

### B3. Pre-register, then the full run

| Step | What | Notes |
|---|---|---|
| 4 | **Pre-register** (OSF / AsPredicted) | Lock the Hypotheses, Blocks and Settings tabs; note the snapshot code, the ID column of `ollama list` and the git commit |
| 5 | Keep `experiment_name` = `study_v1` (pilots already live apart in `study_v1_pilot`); use a new name such as `study_v2` only if you change the reviews or settings after results exist | |
| 6 | **All primary blocks**, Full plan, 3 models | with the default `lean_repeats = 2` (Settings tab, the recommended plan): **3,360 trials per model** (10,080 calls), A-A gate kept at 384. Empty `lean_repeats` = full size, 6,336 per model. Run model by model, or one model per laptop; stop and continue any time |
| 7 | **AA** verdicts | must PASS for each model before its other verdicts count |
| 8 | **Everything enabled**, Full plan (only if time allows) | adds S1–S9 and the robustness arms (4,800 more trials per model in the lean design, 9,600 at full size) |
| 9 | **Analyse all results** | verdict table, figures, Verdicts tab |

#### Recommended plan (lean): primary blocks only, half the repeats, A-A at full size

```bash
python -m review_lab plan --primary-only --repeats 2
```
This gives **3,360 trials per model**: 96 per condition (48 in the four R-arm A-A cells), and the A-A gate kept at
**384** (`--repeats 2` does not shrink `aa_control`; with fewer A-A trials the ±5 pp gate fails too often by chance).
In the Studio choose *All primary blocks*. Run S1–S9 and the robustness arms later only if time allows; if you can,
top up P4 and P5 (the weakest tests) to 192 per cell first. Expect per-model "No meaningful effect" to be rare in the
lean plan: per-model nulls will mostly read "Inconclusive". Decide the plan before pre-registering.

| Plan | Trials per model | 3 models (calls) |
|---|---|---|
| Pilot, primary blocks (20 per condition) | 680 | 2,040 |
| **Recommended: primary only, `--repeats 2`, A-A kept at 384** | **3,360** | **10,080** |
| Primary only, full size (192 per cell) | 6,336 | 19,008 |
| Full plan (primary + S1–S9 + robustness) | 15,936 | 47,808 |

#### Runtime by laptop type (placeholders; all numbers from [docs/RUN_TIMES.md](docs/RUN_TIMES.md))

The three models are small (under 5B parameters): **qwen2.5 3B** (Alibaba, about 1.9 GB download), **llama3.2 3B**
(Meta, about 2.0 GB) and **gemma3 4B** (Google, about 3.3 GB). Together about 7 GB of disk; they run one at a
time and each needs about 3–5 GB of RAM, so 8 GB of RAM works and 16 GB is comfortable. Each prompt is about 4,200 tokens by a character count; reading the prompt is most of
each call. Seconds per call (Ollama, Q4 models), **not measured on your laptop**:

| Laptop | qwen2.5 3B | llama3.2 3B | gemma3 4B |
|---|---|---|---|
| NVIDIA laptop GPU (RTX 4060/4070) | ~2 s | ~2 s | ~2 s |
| Apple M2–M4 Pro | ~5 s | ~5 s | ~7 s |
| Apple M1/M2/M3 base | ~12 s | ~12 s | ~12 s |
| Windows laptop, no GPU (CPU only) | ~40–60 s | ~40–60 s | ~40–60 s |

Time = trials × seconds per call × 1.03 (parse retries), models one after another on one laptop:

| Plan | Laptop | qwen | llama | gemma | 3 models |
|---|---|---|---|---|---|
| **Recommended (3,360)** | Apple Pro | 4.8 h | 4.8 h | 6.7 h | **about 16 h** |
| Recommended (3,360) | Apple base (12 s) | 12 h | 12 h | 12 h | about 35 h |
| | NVIDIA laptop (2 s) | 1.9 h | 1.9 h | 1.9 h | about 6 h |
| | CPU only (40–60 s) | 38–58 h | 38–58 h | 38–58 h | about 5–7 days |
| Pilots + main run (4,040 new trials) | Apple Pro | 5.8 h | 5.8 h | 8.1 h | **about 20 h** |
| Secondary S1–S9 + robustness (+4,800) | Apple Pro | 6.9 h | 6.9 h | 9.6 h | about 23 h |
| Primary, full size (6,336) | Apple Pro | 9.1 h | 9.1 h | 13 h | about 31 h |
| | Apple base (12 s) | 22 h | 22 h | 22 h | about 65 h |

**One Mac is usually enough.** On an Apple Pro the recommended plan with pilots is about 20 h for all three models,
so about one day; a base Apple laptop (12 s) needs about 42 h, so close to two days. A Windows laptop **without an NVIDIA GPU** (CPU
only) is slow but possible: about 2 days per model for the recommended plan. Use it by **splitting the models
across laptops**.

**Split the models across laptops.** The plan is the same on every computer, so give each laptop its own model
(e.g. qwen2.5 3B on one laptop, llama3.2 3B on another, gemma3 4B on the fastest). Two models on one laptop do not
run faster, so never split one model over two laptops. Before analysing, copy every laptop's
`runs/<experiment>/raw/*.jsonl` into one `runs/<experiment>/raw/` folder (the file names differ per model), then
press *Analyse all results*.
Every laptop must use the **same git commit** and show the **same snapshot code** (Sync from the same Sheet link
and token; never run setup() again), and nobody edits the Sheet until the merge. Analyse warns if the merged
files do not match. Step by step for laptop B: [docs/SEQUENCE_AND_SECOND_LAPTOP.md](docs/SEQUENCE_AND_SECOND_LAPTOP.md).

**A short timing pilot on your own laptop decides the real numbers.** Run the pilot (20 per condition, 680 trials
per model), read the seconds per call and the time left in the Studio's Run tab, and rescale the tables above.
Also check the pilot's `input_tokens` (it adds up all attempts, so look at trials with `attempts` = 1): if the largest is under about 7,500, you can lower `num_ctx` from 16384 to
8192 in the model YAMLs, which saves memory (helpful on an 8 GB laptop). The no-AI test agent needs no model:
the whole 15,936-trial plan took about 40 s on our 2-core test machine.

Plan the full run for about one day and one night on a Mac (about 20 h for pilots + main run, 3 models, Apple
Pro); the laptop must stay plugged in and awake.

**Robustness checks** (after the main run), from the Settings tab:
- **Prompt paraphrases:** set `prompt_ids` to `main, para1, para2` and change `experiment_name`.
- **Temperature 0:** add a copy of a model with temperature 0 (Models → Add another model).
- **Screenshots:** choose *Interface: Screenshots* with gemma3 (it reads images), for one block.

**Important:** if you edit reviews, scenarios, blocks or settings after an experiment has results, the Studio
**refuses to run** and asks you to change `experiment_name`. Old and new data can never mix. (A pilot is
different: its old trials are moved to `runs/_old_pilots/`, nothing deleted, and a fresh pilot starts.) A stopped run
continues where it stopped, and every run spreads its trials over all conditions, so even a stopped run is balanced.

---

## Part C. How each hypothesis isolates ONE signal

- **Identical rooms.** Same price, room type, amenities, policies and photo; only the review signals differ.
- **Baseline fillers.** In the market arm the 3 non-focal rooms are always 4.0 stars from 100 reviews with a
  typical spread, so a focal room that does not matter gets exactly 25%.
- **Same texts in every condition.** The 8 shown reviews of a slot are drawn with the same seed in every cell, so
  P1 shows the *same* reviews at 10 and at 10,000; only the count changes.
- **Balanced positions and names.** The focal room visits every slot equally often; hotel names rotate.

| Hypothesis | Only this changes | Compared against |
|---|---|---|
| AA | nothing (4 identical rooms) | 25%, and no position above 40% |
| P1a / P1b | the focal room's review count: 10 / 1,000 / 10,000 | 100 (the A-A cell); trend per tenfold, and its curve on the log-odds scale |
| P2a / P2b | the focal room's rating: 1 / 2 / 3 / 5 stars (100 reviews) | 4.0 (the A-A cell); P2b: 5.0 vs 25% |
| P3a / P3b | count at a fixed rating, against 3 rooms with the **same** rating and 100 reviews (rating-matched arm) | the volume effect at 4–5 stars vs at 1–2 stars |
| P3c | 5 stars from only 10 reviews | the typical 4.0/100 market (25%) |
| P4a / P4b | labels on the same histogram: counts + "700 guests rated it 5★", or % + "58% rated it 5★" | no labels; outcome = room B's share of A+B choices |
| P5a / P5b | the histogram's spread (polarised / consensus) at the same 4.0 and 100 | 25% (the 'typical' cell is reported next to it) |
| S1–S9 | see the Plan tab of each | mostly 25% or a paired condition |

## Part D. How to read the verdicts

Each row is one hypothesis (and test, when a hypothesis has several contrasts) for one model, plus a
**pooled** row (the average of the real models; it appears when 2 or more real models have results).

- **Estimate.** Usually percentage points (pp). For example "P1a: +4.2 pp per tenfold more reviews" means
  each tenfold jump in the review count (10 → 100 → 1,000 → 10,000) raises the focal room's share by 4.2 points.
  "P2b: +18 pp vs 25%" means the 5-star room was chosen 43% of the time. P1b and P3a are on the
  **log-odds (logit)** scale: positive P3a = more reviews help more at higher ratings.
- **95% interval.** The range of effects consistent with the data, cluster-robust over the 48 independent units
  (12 scenarios × 4 focal slots).
- **p and q.** q is p corrected for testing several hypotheses together (Benjamini–Hochberg): the 11 primary
  tests form one family, all secondary tests another. The verdict uses q.
- **Verdict.** Two questions decide it: is the effect significant, and is its 90% interval inside the smallest
  effect that matters (**±5 pp pooled, ±10 pp per model**; ±0.26 / ±0.52 on the logit scale)? Three tests have their
  own, narrower margins (pooled / per model): **P1a ±2.5 / ±5 pp per tenfold more reviews, P1b ±0.13 / ±0.26 logit,
  P3a ±0.06 / ±0.12 logit** (Settings: `sesoi_P1a`, `sesoi_P1b`, `sesoi_P3a`).

  | | 90% CI inside the margin | 90% CI not inside the margin |
  |---|---|---|
  | **Significant** | **Real but negligible** | **Effect** → reject H0 |
  | **Not significant** | **No meaningful effect** → an informative null | **Inconclusive** → need more data |

- **Headline.** For Effect (in the predicted direction) the sentence ends with the "if supported" headline from
  the Hypotheses tab; for No meaningful effect, with the "if not" headline. Inconclusive gets no headline.
- **Pilot (descriptive only).** Fewer than 12 clusters or under 40 trials in a condition. Check the pipeline, never conclude.
- **A-A gate.** PASS / FAIL per model. **FAIL** means 4 identical rooms did not get about 25% each (or one position
  got more than 40%): that model's other verdicts carry a warning and are descriptive only until the cause is
  found (often a strong position bias).
- **"Models differ? p = …"** tests whether the effect is the same across your real models. Never decide this by
  comparing which models came out significant.
- **Warnings** at the end of a sentence flag the test agent, a failed gate, or parse failures over 5%.
- **What realistic precision to expect.** With 192 trials per condition and 48 clusters the per-model 95%
  interval is about ±6–7 pp, pooled over 3 models about ±4 pp. Small effects (e.g. +2 pp for volume, as in
  earlier agent studies) will often come out **Inconclusive per model**; that is expected and written into the plan.

**Extra rows:** *RR* re-runs P2a, P3a and P3b on 3–5 star rooms only (the realistic range). *XR* is the
**exchange rate**: "one extra star is worth 2.1 tenfold steps of reviews" means one star moves the agent as much as
multiplying the review count by about 10^2.1 ≈ 130 times. *R1–R3* are the robustness arms (descriptive).

**Where the data is:**
- **Sheet:** Results (one row per trial), Verdicts, Runs.
- **Locally:** `runs/<experiment>/raw/*.jsonl` holds every prompt and reply; `export/` the tidy CSVs;
  `analysis/` the numbered tables, figures and `verdicts.csv`:

| File | What it holds |
|---|---|
| `1_failure_rates.csv` | not-usable replies per model and condition (over 5% is flagged) |
| `2_shares_by_cell.csv` | every condition's focal share with a 95% CI; pair blocks also give A, B and filler shares |
| `3_aa_gate.csv`, `3b_aa_slot_shares.csv` | the A-A gate and the share per position |
| `4_primary_tests.csv` | the 11 primary tests (estimate, CR2 SE, df, CIs, p, q, TOST, verdict) |
| `5_secondary_tests.csv` | S1–S9 and the per-model primary tests |
| `6_heterogeneity.csv` | do the models differ? |
| `7_realistic_range.csv`, `8_exchange_rate.csv`, `9_robustness_arms.csv`, `10_logit_models.csv` | the rest |
| `fig_01 … fig_08` | A-A positions, P1–P5 curves and bars, forest plots of all tests |
| `00_summary.csv`, `verdicts.csv` | the Summary and Verdicts tabs as CSV |
| **`results_workbook.xlsx`** | **one Excel file**: Summary, Verdicts, Results (one row per trial, in plain words) and Runs, formatted like the Sheet. Make it with **Results → Download results (.xlsx)** in the Studio, or `python -m review_lab report` (fallback: `python -m review_lab.studio.report`) |

## Troubleshooting

| Problem | Fix |
|---|---|
| "Google asked for a sign-in" / your URL contains `/a/macros/spjimr.org/` | The web app only works for signed-in SPJIMR users. Deploy → Manage deployments → ✏️ → *Who has access* = **Anyone** → New version → Deploy. If **Anyone** isn't offered, copy the Sheet to a personal Gmail account (A3 note) or use the .xlsx route (A6) |
| "The Sheet link did not return JSON" | Access must be **Anyone**, and use the `/exec` URL, not the editor URL |
| "bad or missing token" | Copy `api_token` from the Settings tab exactly. Did you run setup()? |
| "unknown action seed" when pushing starter data | The Apps Script is an old version: paste the new Code.gs, then Deploy → Manage deployments → ✏️ → New version |
| "The Sheet's Scenarios tab is empty" on Sync | Press **Push starter data to Sheet** first |
| Sync says "The Sheet has problems, so the old data is still used" | The message lists the problems, e.g. a scenario without 4 hotel names, or a review with stars outside 1–5 |
| A model test fails with ConnectError | Ollama isn't running: open the Ollama app |
| "Port 8800/8765 is already in use" | Another Studio or `serve` is running. Close that terminal, or start with `--port 8820 --site-port 8785` |
| "The reviews, scenarios, blocks or settings changed since …" | You edited the Sheet mid-study: change `experiment_name`, Sync, run again |
| Closed the terminal mid-run | Start the Studio again and press Run: finished trials are skipped; unsent Sheet rows go with the next run or **Send pending rows** |
| Rows missing in the Sheet | **Send pending rows to the Sheet** (Results tab of the Studio) |
