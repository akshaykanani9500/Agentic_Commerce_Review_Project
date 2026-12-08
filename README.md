# How AI Shopping Agents Read Product Reviews

*Review Lab: how AI booking agents read review volume, rating and consistency.*

This repo is a research test bench. It checks whether an AI booking agent picks a hotel room because of
**how many reviews** it has (volume), **how good the rating is** (valence), **how many 5-star reviews** it
shows (the composite metric) and **whether reviewers agree** (consistency). These are the eWOM metrics from
Babić Rosario, Sotgiu, De Valck & Bijmolt (2016, *JMR*), tested one at a time and then volume × rating together.

> Project: SPJIMR live project with Prof. Abhishek Jha, "How AI shopping agents read product reviews"
> (service version: hotel rooms). The hypotheses are in [docs/HYPOTHESES.md](docs/HYPOTHESES.md) and
> `docs/hypotheses_v3.pdf`.

**Main run guide: [docs/Review_Lab_Run_Guide.pdf](docs/Review_Lab_Run_Guide.pdf)** (6 pages: setting up a laptop from zero, the four rounds with the settings for every step, run times, where results are stored, what to do when a run stops, a second laptop, and later bigger models). Background and positioning: [docs/RESEARCH_POSITIONING.md](docs/RESEARCH_POSITIONING.md) and [docs/hypotheses_v3.pdf](docs/hypotheses_v3.pdf).

The earlier version of this project (order, style, summaries, hidden facts) is kept read-only in
`legacy_reference/`. This study has **no hidden facts and no "best room"**: the 4 rooms are identical except
for their review signals, and all review texts come from one bank written per star level.

---

## Start here: Review Lab Studio (website + Google Sheet database)

```bash
python -m review_lab studio          # then open http://127.0.0.1:8800
```
A local control panel for the whole study:
- **Database:** the Google Sheet **"Hotel Review - Agentic Commerce"** holds the scenarios, hotel names, review
  bank, reviewers, hypotheses, blocks and settings, and receives every result. Runs always use a frozen
  snapshot of it. An offline `.xlsx` route works too.
- **Hypothesis sidebar:** the A-A gate, P1a–P5b (primary), S1–S9 (secondary) and the robustness arms.
- **What the agent sees:** the hotel page exactly as the agent sees it, what is hidden behind it, and the exact prompt.
- **Models:** qwen2.5 3B, llama3.2 3B and gemma3 4B through Ollama (free, on your laptop) plus a no-AI test
  agent with planted preferences. Each has a **Test** button.
- **Run:** a pilot (20 trials per condition) or the full plan, for one hypothesis, all primary blocks or everything.
- **Results:** a Summary (one row per hypothesis, an overall status line, a plain conclusion each), the verdict
  per model, and the figures. The Sheet gets the same **Summary** and **Verdicts** tabs (last column
  `conclusion`), and a **Results** tab whose rows explain themselves (condition in plain words, chosen hotel,
  its rating and review count, the model's reason). Locally: `runs/<exp>/analysis/00_summary.csv`, and *Download results (.xlsx)* gives all four
  tabs in one Excel file (useful on office laptops without Apps Script).

**Step-by-step guide: [STUDIO_GUIDE.md](STUDIO_GUIDE.md).** First-time setup on Windows or Mac:
**[SETUP_VSCODE.md](SETUP_VSCODE.md).**

## The design in one paragraph

Each trial shows 4 hotel-room cards that are identical in price, room type, amenities, photo and policies.
Every card has a rating summary (a "Guest rating" label, a `4.0/5` badge, star icons and "100 reviews") and 8 short reviews; some
blocks also show a star histogram. In most conditions **one focal room** gets the change and the other 3
stay at the baseline: **4.0 stars from 100 reviews, typical spread**. If the signal does not matter, the focal
room is chosen 25% of the time, so every test has a **known null of 25%**. Positions are balanced (Latin
square), hotel names rotate, and the same review texts are shown per slot in every condition, so only the
manipulated number changes. 12 hotel scenarios × 4 focal slots = **48 clusters** for the standard errors.

| Hypothesis | What changes (focal room) |
|---|---|
| **A-A gate** | nothing: 4 identical rooms must get 25% each, and no position more than 40% |
| **P1a / P1b** volume | 10 / 100 / 1,000 / 10,000 reviews at 4.0 stars (trend; shape on the log-odds scale) |
| **P2a / P2b** valence | 1 / 2 / 3 / 4 / 5 stars at 100 reviews (trend; is 5.0 chosen more than 4.0?) |
| **P3a / P3b / P3c** together | rating × volume grid in a rating-matched arm (interaction; crossover; 5 stars from 10 reviews) |
| **P4a / P4b** composite | same two rooms, shown with count labels ("700 guests rated it 5★") or % labels ("58% rated it 5★") |
| **P5a / P5b** consistency | polarised or consensus histogram at the same 4.0 / 100 |
| **S1–S9** (secondary) | mean × spread, complaints shown, negativity asymmetry, half-star rounding, reviewer similarity, "Verified stay" badges, stars-vs-reviews trade-offs, a physical product (kettle), complaint recency |
| robustness | summary only (no texts), all-identical-stars ladder, joint evaluation, the 3–5 star range, the exchange rate |

## Quick start (about 10 minutes, no AI model needed)

```bash
git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git
cd Agentic_Commerce_Review_Project
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1     Mac/Linux:  source .venv/bin/activate
# (Windows: if scripts are disabled, run once:  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)
pip install -r review_lab/requirements.txt

python -m review_lab validate      # check the scenarios, review bank and reviewers
python -m pytest review_lab        # all tests (engine, stimuli, analysis + Studio)
python -m review_lab demo          # whole pipeline with two no-AI agents (about 20 s on our test machine)
python -m review_lab studio        # the control panel at http://127.0.0.1:8800
```

## Commands

| Command | What it does |
|---|---|
| `validate` | Checks the stimulus files (scenarios, review bank per star level, reviewers) |
| `checks` | Manipulation checks: histogram sums, means, SDs, shown means, text lengths, pairing |
| `plan [--primary-only] [--per-cell N]` | Builds `runs/<experiment>/plan.jsonl` from `review_lab/config/experiment.yaml` (or the synced Sheet) and prints the call budget |
| `serve` | Only the agent-facing booking site at http://127.0.0.1:8765 (use `studio` for everything else), including `/preview?scenario=…&block=…&cell=…` |
| `models`, `hello --model X` | List the model configs; check that a model returns valid JSON |
| `run --models A B [--per-cell 20] [--blocks p1_volume …]` | Runs trials. Safe to stop and restart: finished trials are skipped |
| `export` | Raw logs → `runs/<exp>/export/trials.csv` and `long.csv` |
| `analyze` | All tests, tables and figures → `runs/<exp>/analysis/` |
| `verdicts` | Plain-English verdicts → `runs/<exp>/analysis/verdicts.csv` |
| `report` | One Excel file with Summary, Verdicts, Results and Runs → `runs/<exp>/analysis/results_workbook.xlsx` (same as the Studio's *Download results (.xlsx)*; fallback: `python -m review_lab.studio.report`) |
| `studio` | The control panel (Sheet, preview, models, run, results) |
| `make-db` | The starter workbook (.xlsx) with every Sheet tab filled from the repo |
| `sync [--xlsx file]` | Pull the Sheet (or an .xlsx copy) into a local snapshot |
| `demo` | plan → run → export → analyze → verdicts in one go, with `no-ai-test` (planted preferences) and `mock` (a random chooser used only by `demo` and the tests; it is not listed by `models`) |

## How the analysis works (pre-registered)

- **Outcome:** the focal room's choice share; **effect = share − 25%** in percentage points (pp), per model and
  pooled (the equal-weight mean of the real models; the test agent is never pooled).
- **Standard errors:** cluster-robust **CR2** with Satterthwaite degrees of freedom, clusters = scenario × focal
  slot (48), shared across models.
- **11 primary tests** (P1a, P1b, P2a, P2b, P3a, P3b, P3c, P4a, P4b, P5a, P5b), Benjamini–Hochberg at q = .05.
  P1b and P3a are on the log-odds scale (Firth-penalised logit, so 0% and 100% cells do not break it).
- **Secondary family:** S1–S9 contrasts and the per-model versions of the primary tests, with their own BH.
- **Equivalence:** TOST with the smallest effect that matters set to **±5 pp pooled and ±10 pp per model** for a
  single effect; a difference of two effects (a curvature or an interaction) gets about ±10 pp ≈ 0.52 logit. So
  **P1a ±2.5 pp per tenfold (±5 per model), P1b ±0.13 logit (±0.26), P3a ±0.06 logit (±0.12)**, editable in the
  Settings tab and **to confirm with Prof. Jha before pre-registration** (docs/archive/VERIFY_A_stats.md, section 5).
  Every test ends as **Effect / No meaningful effect / Real but negligible / Inconclusive** (Lakens' 2 × 2).
- **Also:** do the models differ (model × treatment Wald test), the 3–5 star "realistic range" re-analysis, and
  the **exchange rate** (how many reviews one extra star is worth, with a delta-method CI).
- The analysis code is tested on simulated data from the no-AI agent's planted preferences: it recovers
  every planted sign (`review_lab/tests/test_analysis_studio.py`).

## Call budget and runtime (read this before the main run)

### Recommended plan (lean): primary blocks only, half the repeats, A-A at full size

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

### Runtime by laptop type (placeholders; all numbers from [docs/RUN_TIMES.md](docs/RUN_TIMES.md))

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

## Folder layout

```
review_lab/
  stimuli/          scenarios/*.yaml (12 hotels + 1 kettle), review_bank*.yaml, reviewers.yaml, SCHEMA.md
  config/           experiment.yaml (blocks and cells), models/*.yaml, prompts/*.txt
  site/             the mock booking website the agents see
  design.py, profiles.py, conditions.py, prompts.py, runner.py, export.py   the engine
  analysis.py       shares, A-A gate, CR2 tests, Firth logit, BH, TOST, heterogeneity, exchange rate, figures
  verdicts.py       one plain-English verdict per hypothesis, test and model
  sheetdb.py        Google Sheet <-> repo YAML, snapshots, Results/Verdicts/Runs rows
  apps_script/Code.gs   paste into the Sheet (Extensions -> Apps Script); run setup() once
  studio/           the Studio website
  tests/            python -m pytest review_lab
docs/               hypotheses, build contract, design review
legacy_reference/   the previous study (read-only)
runs/               all outputs (git-ignored; back them up to Drive yourself)
```

## Things to decide as a team (before pre-registration)

- **Who owns the Sheet and the Apps Script deployment.** One person runs `setup()` and deploys; teammates get
  Editor access and the link + token from that person (STUDIO_GUIDE.md, A3b).
- **Lock the model list in week 1** (copy the ID column of `ollama list`) and do not change it mid-study.
- **Bigger models later (ChatGPT, Gemini, Claude):** not set up now. If the results are good, see
  [docs/FUTURE_BIGGER_MODELS.md](docs/FUTURE_BIGGER_MODELS.md) for the settings, costs and design choices.
- **Pilot first:** if the pilot's cluster correlation is high, the plan says to raise trials to 300 per cell.
- **1-2 star rooms and 10,000 reviews** are stress tests; the 3–5 star re-analysis is the realistic check.
- **The review bank is the stimulus.** Edit it in the Sheet's ReviewBank tab, keep the star level and the text
  in agreement, and Sync. Changing it after results exist needs a new `experiment_name`.

## Credit

Built on the earlier Hotel Lab bench, which was built on ACES (Allouah et al., 2025, arXiv:2508.02630).
Metric definitions from Babić Rosario et al. (2016), *The effect of electronic word of mouth on sales: a
meta-analytic review of platform, product, and metric factors*, JMR 53(3).
