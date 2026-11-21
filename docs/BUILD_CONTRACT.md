# BUILD CONTRACT: eWOM Lab (Agentic Commerce Review Project)

This file is the single source of truth for the builder agents. If something is unclear, follow this
file; if this file is silent, follow the old engine in `legacy_reference/hotel_lab` (the previous,
working project, *How AI agents read hotel reviews*). `ewom_lab/` currently holds a renamed copy of
that old engine. Builders **rewrite it in place** for the new study. Keep the same feel, commands,
Studio, Sheet-as-database and test discipline as the old project.

## 0. The study in one paragraph
Open-weight AI agents choose one of 4 hotel rooms that are identical (price, room type, amenities,
photo, policies) except for **review signals**. We manipulate the eWOM metrics from Babić Rosario et
al. (2016, JMR) one at a time:
- **volume** = review count,
- **valence** = average rating,
- **composite** = number of 5★ reviews,
- **consistency** = rating spread.

We also manipulate volume × valence jointly. The hypotheses are in
`docs/hypotheses_v3.pdf` (copy from the project) and in §3 below. There are **no hidden facts and
no "best room"** in this study: all review texts come from one bank written per star level, so the
star level, not hidden facts, carries the quality signal. The old accuracy gate is replaced by an
**A-A gate**: 4 identical baseline rooms must each get 25%.

## 1. Repo layout and ownership

| Path | Owner |
|---|---|
| `ewom_lab/__init__.py, __main__.py, cli.py` | Builder 1 (engine) |
| `ewom_lab/design.py` (planner), `ewom_lab/conditions.py` (profile → PageModel), `ewom_lab/profiles.py` (NEW: baseline/level profiles, histogram maths, largest-remainder %) | Builder 1 |
| `ewom_lab/stimuli.py` (loads scenarios + review bank + reviewer pool; `validate`) | Builder 1 (format) + Builder 2 (content) |
| `ewom_lab/prompts.py, models.py, parse.py, runner.py, export.py, screenshots.py, checks.py` | Builder 1 |
| `ewom_lab/config/experiment.yaml, config/models/*.yaml, config/prompts/*.txt` | Builder 1 |
| `ewom_lab/site/app.py` (routes) | Builder 1 |
| `ewom_lab/site/templates/*, site/static/*` (look and feel of the mock booking site) | Builder 2 |
| `ewom_lab/stimuli/scenarios/*.yaml` (12 hotel scenarios + 1 goods scenario for S8) | Builder 2 |
| `ewom_lab/stimuli/review_bank.yaml` (human-like reviews per star level), `stimuli/reviewers.yaml`, `stimuli/SCHEMA.md`, `docs/REVIEW_STYLE_RESEARCH.md` | Builder 2 |
| `ewom_lab/analysis.py, verdicts.py` | Builder 3 |
| `ewom_lab/sheetdb.py, apps_script/Code.gs, studio/*` (Studio website) | Builder 3 |
| `README.md, STUDIO_GUIDE.md, SETUP_VSCODE.md, docs/HYPOTHESES.md` | Builder 3 |
| `ewom_lab/tests/*` | each builder adds tests for its own modules (one file each: `test_engine.py`, `test_stimuli.py`, `test_analysis_studio.py`) |

Do not edit files owned by another builder. If you need a change there, write it to
`docs/handoff/<you>_to_<them>.md` and keep going with a stub or adapter on your side.
Python ≥3.10, same requirements as the old `requirements.txt`. **No new heavy dependencies** without
noting them in `docs/handoff`.

## 2. Core data model (all builders depend on this; do not change names)

### 2.1 Signal profile (one per room per trial)
```python
Profile = {
  "role": "focal" | "focal_A" | "focal_B" | "filler",
  "rating": 4.0,                 # true mean shown (float, 1 decimal normally; 2 decimals for S4)
  "n_reviews": 100,              # review count shown
  "hist_counts": [4,5,21,27,43], # counts 1★..5★ consistent with rating and n (sum == n), or None if not defined
  "hist_mode": "none" | "bars" | "bars_counts" | "bars_percent",
  "rating_display": "both" | "decimal" | "stars",   # both = "4.0/5" + star icons (default)
  "headline": None | "count5" | "pct5",             # P4: "39 guests rated it 5★" / "78% rated it 5★"
  "shown_stars": [2,3,4,4,4,5,5,5],                 # the 8 shown reviews' stars (display order is shuffled by seed)
  "text_mode": "full" | "summary_only",             # summary_only = no review texts (robustness)
  "verified_mode": "none" | "all" | "positives_only",   # S6 ("Verified stay" badge)
  "trip_tag_mode": "neutral" | "match" | "mismatch" | "hidden",  # S5
  "complaint_age": "random" | "fresh" | "old",       # S9: dates of 1–2★ shown reviews
}
```
Baseline profile (`BASELINE`): rating 4.0, n 100, hist_counts [4,5,21,27,43] (SD 1.10), hist_mode
"none", rating_display "both", headline None, shown_stars from [0,1,1,3,3] → `[2,3,4,4,4,5,5,5]`,
text_mode "full", verified_mode "none", trip_tag_mode "neutral", complaint_age "random".

The star-vector notation `[a,b,c,d,e]` means counts of 1★..5★ among the 8 shown reviews.

### 2.2 Plan record (one JSON line per trial in `runs/<exp>/plan.jsonl`)
```
trial_id, experiment, block, cell, arm ("M"|"R"|"pair"|"joint"), hypothesis_ids [list],
scenario_id, item (focal slot rotation index), repeat, seed, prompt_id, persona_id (or null),
interface, cluster_id ("<scenario_id>__s<slot>"), focal_slots [list of 1..4],
profiles [4 Profiles in slot order 1..4], is_control (bool), is_aa (bool)
```
The cluster is **scenario × focal slot** (12 scenarios × 4 slots = 48 clusters). Each (scenario, item,
repeat) must draw the **same review texts per slot across cells**, so that cells are paired and only the
manipulated signal changes. Draw review texts with a seed derived from (scenario, item, repeat, slot,
star) and **not** from the cell.

### 2.3 PageModel (what the site renders and what the agent receives in text mode)
```
{ trial_id, scenario: {scenario_id, kind:"hotel"|"product", city, query, check_in, nights, currency, persona_text},
  rooms: [ { slot, option_number, hotel_name, location, room_name, size_sqm, bed, max_guests, view,
             price_per_night, taxes_and_fees, amenities[], policies{},
             rating_value, rating_text ("4.0/5" etc. per rating_display), stars_rounded (nearest 0.5),
             review_count, histogram: null | {mode, counts[5], percents[5]},   # percents via largest remainder, sum 100
             headline_text: null|str,
             reviews: [ {review_id, author, home, trip_type|null, stayed, posted_date, stars, title, text,
                         verified: bool, helpful_votes} ×8 ] } ×4 ] }
```
Text mode sends a cleaned JSON of this (no internal keys such as `role`, `profile` or `seed`).

### 2.4 Log record (runner, append-only JSONL, same fields as old runner) plus
`block, cell, arm, hypothesis_ids, cluster_id, focal_slots, chosen_slot, chosen_role`, and a
`rooms` summary list with per-slot `{slot, role, rating, n_reviews, log10n, sd, pct_neg (1–2★ share of
hist or of shown), pct5, hist_mode, headline, rating_display, shown_mean, shown_sd}`.

### 2.5 Export (`export` → `trials.csv`, `long.csv`)
`long.csv` has one row per room per trial, with these columns: `trial_id, model, arm_name, block, cell,
arm, scenario_id, cluster_id, slot, role, chosen (0/1), rating, n_reviews, log10n, sd, pct_neg, pct5,
hist_mode, headline, rating_display, shown_mean, shown_sd, is_control, is_aa, parse_ok`.
`trials.csv` has one row per trial. Builder 3's analysis reads **only** these two CSVs.

## 3. Blocks and cells (planner must produce exactly these; names are used by analysis)
Fillers are always BASELINE unless stated. "focal" = 1 room; its slot rotates across items (Latin square).
Trials per cell per model: `scenarios(12) × items(4) × repeats(4) = 192` (main). The A-A control
cell uses repeats 8 = 384. R-arm A-A cells use repeats 2 = 96. Pilot = `--per-cell 20`.

| block | arm | cells (cell id → focal profile change) | hypotheses |
|---|---|---|---|
| `aa_control` | M | `aa` (all 4 baseline) | gate, control for P1, P2, S2, S3 |
| `p1_volume` | M | `n10`, `n1000`, `n10000` (rating 4.0, shown_stars = baseline, same texts) | P1a, P1b |
| `p2_valence` | M | `r1`, `r2`, `r3`, `r5` (n 100; shown 1★ [8,0,0,0,0], 2★ [3,3,1,1,0], 3★ [1,1,3,3,0], 5★ [0,0,0,0,8]) | P2a, P2b |
| `p3_matched` | R | `r{1,2,3,5}_n{10,1000,10000}` (12 cells) + `r{1,2,3,5}_aa` (4 A-A cells); fillers = (same rating r, n 100, shown vector of r) | P3a, P3b |
| `p3_market` | M | `r5_n10`, `r5_n10000`, `r3_n10`, `r3_n10000` vs baseline fillers | P3c (r5_n10) |
| `p4_composite` | pair | `labels_none`, `labels_count`, `labels_pct`. Two focal rooms: A = 4.7/50 hist [1,0,1,9,39] shown [0,0,0,2,6]; B = 4.2/1,200 hist [70,70,110,250,700] shown [0,1,1,2,4]; 2 baseline fillers. Every room shows a histogram (`bars` / `bars_counts`+headline count5 / `bars_percent`+headline pct5); fillers get the same display mode | P4a, P4b |
| `p5_variance` | M | `typical` (control: focal = baseline but hist_mode bars_percent), `consensus` hist [0,0,12,76,12] shown [0,0,1,6,1], `polarised` hist [14,4,9,14,59] shown [1,0,1,2,4]. All rooms: hist_mode `bars_percent`; n 100, rating 4.0 | P5a, P5b |
| `s1_mean_var` | R-like | focal at 3.6 low [0,5,35,55,5] / high [25,5,5,15,50]; at 4.5 low [0,0,2,46,52] / high [8,2,2,8,80] (hist ×1 = %, n 100); fillers at the same mean with a medium-SD histogram (Builder 1 computes, SD about 1.0–1.1); hist bars_percent | S1 |
| `s2_complaints` | M | `neg0` shown [0,0,2,4,2], `neg2` shown [0,2,0,2,4] (control = aa, shown [0,1,1,3,3]); summary stays 4.0/100 | S2 |
| `s3_asym` | M | `down` shown [1,1,0,3,3], `up` shown [0,1,0,3,4] (control aa) | S3 |
| `s4_rounding` | pair | A = 4.24 hist [1,1,3,25,20] (n 50), B = 4.26 hist [1,1,2,26,20]; same shown stars [0,0,1,4,3] for both; cells `stars_n50`, `decimal_n50`, `both_n50`, `stars_n1200`, `decimal_n1200`, `both_n1200` (n 1200 = hist ×24) | S4 |
| `s5_similarity` | M | persona "solo business traveller from Mumbai" in all cells; focal trip tags `match` / `mismatch` / `hidden`; control `neutral` | S5 |
| `s6_verified` | M | focal verified `all` / `positives_only`; control `none` | S6 |
| `s7_tradeoff` | pair | `p5n10_vs_p4n10000`, `p4n10_vs_p3n10000` (A = higher rating / fewer reviews) | S7 |
| `s8_goods` | M | goods scenario(s) only: repeat of `aa`, `p1_volume` cells, `p2_valence` cells and `p5_variance` cells | S8 |
| `s9_recency` | M | focal complaint_age `fresh` (2–3 weeks before check-in) / `old` (17–19 months); control `random` | S9 |
| `rob_joint` | joint | `vol_all4` (one room each at 10/100/1,000/10,000, 4.0★), `val_drop{1..5}` (4 of the 5 ratings, n 100) | robustness |
| `rob_summary_only` | M | P2 cells with text_mode `summary_only` | robustness |
| `rob_sd0` | M | focal all 8 shown = 2★, 3★ or 4★ (rating = that value, n 100) | robustness (P2 check) |

All blocks have `enabled: true|false` in `experiment.yaml`. Default enabled: aa, P1–P5, all S, robustness.
`plan --primary-only` restricts the plan to aa + P1–P5.

## 4. Primary statistical family (Builder 3 implements; Builder 1 must supply the data)
These are 11 pooled tests with Benjamini–Hochberg q = .05. Null = 25% (known by design). Effects are in pp,
with a cluster-robust SE (clusters = cluster_id). TOST margins are ±5 pp pooled and ±10 pp per model. Each
test gets a Lakens verdict.
- P1a: linear trend in log10 n (M arm; levels 1,2,3,4).
- P1b: quadratic in log10 n (logit scale).
- P2a: linear trend in rating 1–5.
- P2b: r5 share vs 25%.
- P3a: linear × linear interaction in the R arm.
- P3b: crossover = mean volume slope (n10→n10000) at r5 (plus r4 from P1) minus the mean at r1, r2; must be > 0.
- P3c: r5_n10 (M) vs 25%.
- P4a / P4b: B's share among A+B choices, count vs none and pct vs none.
- P5a: polarised vs typical.
- P5b: consensus vs typical.

Gate: the A-A pooled share is equivalent to 25% (±5 pp), and no slot gets > 40%. Firth or penalised logit
is used for cells near 0 or 100%. A realistic-range re-analysis (ratings 3–5 only) is reported.

## 5. Models
There are three real open-weight models through Ollama (same as last time): `ollama-qwen2.5-7b`,
`ollama-llama3.1-8b`, `ollama-gemma3-12b`. There is also one **no-AI test agent** (`no-ai-test`, provider
mock, strategy simulated) with **known planted preferences** for this study, so the analysis can be
validated:
- utility = 1.2·(rating−4) + 0.5·log10(n) + interaction 0.25·(rating−3)·log10(n) − 0.8·(sd−1.1) [when a histogram is shown]
- +0.3 for B when headline=count5
- −0.3 for B when headline=pct5
- position-1 bias 0.3
- Gumbel noise

Builder 3's tests must show the analysis recovers the planted signs. OpenRouter, Groq and the other
providers stay optional, as before.

## 6. Done criteria for each builder
- `python -m pytest ewom_lab -q` passes, including your new tests.
- `python -m ewom_lab validate`, `plan`, `demo` (mock end-to-end: plan → run mock → export → analyze →
  verdicts) and `serve` work.
- Write a short `docs/handoff/<builder>_DONE.md`: what you built, how to test it, known gaps.
