# VERIFY A: statistics, maths, design logic and analysis

Reviewer: Verifier A (a JMR-style referee and a software tester). Date: 21 Nov 2026.
Inputs read: BUILD_CONTRACT.md, hypotheses_v3.pdf, SPEC_v3.md, VERIFY2_methods.md, docs/handoff/*.
Code audited: profiles.py, design.py, conditions.py, models.py (planted agent), export.py, analysis.py, verdicts.py.
Scratch scripts (not in the repo): `/tmp/va/scripts/{design_check,reimpl,sim,summ,tokens}.py`.

**Bottom line.**
- The design matches contract §3 and the PDF levels in every block and cell. I recomputed every mean, SD, % and largest-remainder figure and none of them is wrong.
- The 11 primary tests are implemented correctly. An independent statsmodels/numpy re-implementation matches them to 3–4 decimals.
- Under the null, the error rates are right: each test sits at about 5%, and BH holds the familywise error at 5%.
- Planted effects are recovered without bias.
- I found and fixed 2 bugs, both in the pilot rule. Under the lean plan they would have made P3a and P4 always read "Pilot".
- I added one missing pre-registered companion test (P3b_low).
- Two things need a team decision before pre-registration:
  1. the SESOIs for P1b, P3a and P1a;
  2. the A-A cell size in the lean plan.

---

## 1. Issues by severity

### MAJOR

**M1. The SESOIs for the logit-scale shape and interaction tests (P1b, P3a) are much too wide, so real effects read "Real but negligible".**
- The ±0.26 margin is the logit change that equals 5 pp at p = .25. That is a sensible margin for a *main-effect contrast*.
- It was applied unchanged to a *per-unit coefficient of a second-order term*.
- **P3a.** β is the logit per star × decade. Over the design's own contrast (the 10 → 10,000 volume effect at 4.5★ vs at 1.5★), β = 0.26 means that the volume effect differs by 9β = 2.3 logit. That is roughly the difference between "+0 pp" and "+45 pp".
  - In simulation, the "small" agent has β = 0.08. Its 10 → 10,000 volume effect is about +19 pp at 5★ and about 0 at 1★, a large substantive interaction.
  - That agent reads **"Real but negligible" in 120/120 runs**.
  - The planted agent (β = 0.25) also reads "Real but negligible", as Builder 3 flagged.
- **P1b.** c multiplies (log10 N − 2.5)². The curvature contrast (step 1,000 → 10,000 minus step 10 → 100) is 4c. So ±0.26 lets the two steps differ by ±1.04 logit (about ±20 pp) and still be called "no meaningful curvature".
- The recommended values are in section 5.

**M2. Lean plan: the A-A gate has only ~71% power to PASS when nothing is wrong.**
- With `--repeats 2`, the A-A cell falls from 384 to 192 trials per model.
- In 200 null simulations (3 models, position bias 0.3), the gate passed in **71%** of runs under the lean plan, against **96.5%** under the full plan.
- The cause is TOST power: the pooled SE rises from 1.3 to 1.8 pp against a ±5 pp margin.
- **Fix (recommendation):** keep `aa_control` at repeats 8 (384) in the lean plan. This adds 192 trials per model. See section 6.

**M3 (fixed). Under the lean plan, P3a always read "Pilot (descriptive only)".**
- `MIN_PER_CELL = 50`, but `--repeats 2` gives 48 trials in each R-arm A-A cell, and those cells enter the P3a logit.
- In 200 of 200 lean null simulations, P3a was labelled Pilot.
- Fixed by setting `MIN_PER_CELL = 40`. Pilots (`--per-cell 20`, the 24-trial demo) are still flagged.

**M4 (fixed). The pilot rule for P4, S4 and S7 counted the A+B-conditioned subset, not the design cell.**
- `min_cell_n` was computed after `subset=among_ab`. Its size depends on the outcome: with a random agent only about half the trials choose A or B.
- So under the lean plan P4a and P4b read "Pilot" in 199 of 200 null runs. A real model that often picks fillers would also be silenced.
- Fixed: `min_cell_n` now counts the usable trials of the design cell before the subset. `n_trials` still reports the subset size.

**M5 (added). P3b, as coded, does not test the PDF's crossover claim on its own.**
- The PDF P3b says: "at 1–2★, more reviews do nothing or even hurt". The code, following contract §4, tests (slope at 4–5★) − (slope at 1–2★) > 0.
- That contrast is positive whenever volume helps good rooms more, even if volume still *helps* 1–2★ rooms. The planted agent shows this: P3b = +45 pp "Effect", while the volume effect at 1–2★ is +7.4 pp.
- VERIFY2 F1(b) pre-registered a companion test of the low-rating slope itself (tested for ≤ 0, plus TOST). It was missing.
- Added `P3b_low` (secondary family, predicted "−") and listed it under P3b in the Hypotheses rows.
- Interpretation rule for the write-up: claim a *crossover* only if P3b > 0 **and** P3b_low ≤ 0, or P3b_low is equivalent to 0.

**M6. S8 (goods) has only 4 clusters, so it can never get a verdict.**
- There is 1 goods scenario × 4 slots, giving G = 4.
- That is below `MIN_CLUSTERS = 12`, so every S8 row is "Pilot (descriptive only)" even at 192 trials per cell. With 4 clusters the CR2 df ≤ 3, so any test would be nearly powerless anyway.
- **Fix (recommendation, Builder 2/1):** use ≥ 3 goods scenarios (12 clusters), or declare S8 descriptive in the pre-registration.

### MINOR

**m1. The P1a SESOI (±5 pp per decade) equals the prior benchmark effect.**
- Baig's +8.3 pp over 45 → 2,100 is about 5 pp per decade. With a margin of 5 pp per decade, a Baig-sized volume effect would be called "negligible".
- The "small" simulated agent (4.5 pp/decade) read "Real but negligible" in 16 of 120 full-plan runs.
- Recommended margin: ±2.5 pp per decade (section 5).

**m2. Per-model rows in `4_primary_tests.csv` carry unadjusted Lakens labels.**
- In `4_primary_tests.csv`, the per-model rows are labelled using raw p, because their BH family is the secondary family.
- `verdicts.csv` correctly uses their secondary-family copy with q values.
- The two files can therefore disagree for a per-model row. Read per-model results from `5_secondary_tests.csv` or `verdicts.csv`.

**m3. The exchange-rate CI is a symmetric delta-method interval around a skewed ratio.**
- The analysis gives 2.313, SE 0.256, which my independent calculation reproduces.
- A parametric simulation of β_star/β_decade gives 2.5–97.5% = 1.88–2.91, against the delta-method interval of 1.81–2.83.
- This is acceptable as a secondary statistic. Fieller or a log-ratio CI would be better.
- The ratio also assumes a logit that is linear in rating over 1–5★. With step-like agents (r1 = 0/192) it depends on that assumption, so report a 3–5★ version next to it.

**m4. P4 filler share.**
- VERIFY2 m4 said to use B-among-(A+B) only if fillers get < 5%.
- `2_shares_by_cell.csv` computes `fillers_over_5pct`, but the verdict text does not warn about it.
- The planted agent gives fillers about 20%.

**m5. P4 Latin square.** A and B always sit 2 slots apart (pairs {1,3} and {2,4}), so A is never next to B. Each room visits every slot equally often, so the shares are balanced, but A–B adjacency is never varied. State this.

**m6. S1 shown-8 means are 3.625, not 3.6.** Eight reviews cannot average 3.6. This is unavoidable; note it.

**m7. Some Builder 3 hand-off figures are single draws, not planted truths.**
- The hand-off's "P4a +18.5, P4b −6.4" come from one seed. The analytic planted values are **P4a +7.5 and P4b −7.4 pp**.
- The simulated means are +8.2 and −7.1 (60 runs).
- The P4 per-model 95% CI is about ±15 pp, so single-run values swing widely.

---

## 2. Fixes made (every change)

| File | Change |
|---|---|
| `ewom_lab/analysis.py` | `MIN_PER_CELL` 50 → 40 (comment explains the lean-plan reason); docstring "50 trials" → "40 trials" |
| `ewom_lab/analysis.py` `pp_test` | `cell_n` = usable trials per (agent, block, cell) counted **before** the outcome subset; `min_cell_n` uses it |
| `ewom_lab/analysis.py` `secondary_tests` | new `P3b_low` row: the volume effect (10 → 10,000) at 1–2★, predicted "−", secondary family |
| `ewom_lab/sheetdb.py` | P3b `tests="P3b, P3b_low"` |
| `docs/HYPOTHESES.md` | P3b tests line updated to match |
| `ewom_lab/verdicts.py` | docstrings only: "50 trials" → "40 trials" |
| `STUDIO_GUIDE.md` | two lines: "50 trials" → "40 trials" |
| `ewom_lab/tests/test_analysis_studio.py` | `test_pilot_verdicts_are_labelled…` now thins its export to 24 trials per cell (it relied on 48 < 50) |
| `ewom_lab/tests/test_verify_a.py` (new) | regression tests listed below |

The new regression tests are:
- `test_lean_plan_is_not_pilot`: P3a, P4a and P4b at 48 trials per cell are not Pilot, and `min_cell_n` is 48, the design cell size.
- `test_p3b_low_companion`: P3b_low exists and recovers the planted sign.
- `test_cr2_closed_form_matches_explicit`: the closed-form CR2 SE and Satterthwaite df equal an explicit-matrix CR2.

Results: `python -m pytest ewom_lab -q` gives **116 passed**. `python -m ewom_lab demo` runs end to end, and the P3b_low verdict appears.
Other agents were editing analysis.py, verdicts.py and sheetdb.py at the same time. I re-read each region before editing, and every edit is a small exact-string replacement.

---

## 3. Design check (contract §3 and the PDF): recomputed

All numbers come from `design.build_plan` on the real stimuli, checked with `profiles.*` and independent arithmetic. There were 0 profile-check errors and 0 text-pairing mismatches (P1 n10 vs n10000, same scenario/item/repeat, all 4 rooms).

| Cell | Histogram (1★..5★) | n | Mean | SD | % neg / % 5★ | Displayed % (largest remainder) | Shown 8 | Shown mean / SD |
|---|---|---|---|---|---|---|---|---|
| Baseline / aa / filler | 4/5/21/27/43 | 100 | 4.000 | 1.095 | 9 / 43 | 4/5/21/27/43 | [0,1,1,3,3] | 4.00 / 1.00 |
| P1 n10 (hist not shown) | 0/1/2/3/4 | 10 | 4.000 | 1.000 | | | baseline | same texts |
| P1 n1000 / n10000 | baseline ×10 / ×100 | | 4.000 | 1.095 | | | baseline | same texts |
| P2 r1 / r5 | 100/0/0/0/0 ; 0/0/0/0/100 | 100 | 1 / 5 | 0 | | | [8,0,0,0,0] / [0,0,0,0,8] | SD 0 |
| P2 r2 | 45/30/10/10/5 | 100 | 2.000 | 1.183 | | (not shown) | [3,3,1,1,0] | 2.00 / 1.00 |
| P2 r3 | 20/15/25/25/15 | 100 | 3.000 | 1.342 | | (not shown) | [1,1,3,3,0] | 3.00 / 1.00 |
| P3 R-arm | focal (r, N), fillers (r, 100); the shown vector of r on all 4 rooms | | exact | | | | | only n and the hidden histogram differ |
| P4 A | 1/0/1/9/39 | 50 | 4.700 | 0.700 | 2 / 78 | 2/0/2/18/78 (= 100) | [0,0,0,2,6] | 4.75 / 0.43 |
| P4 B | 70/70/110/250/700 | 1200 | 4.200 | 1.180 | 11.7 / 58.3 | **6/6/9/21/58** (= 100) | [0,1,1,2,4] | 4.125 / 1.27 |
| P5 consensus | 0/0/12/76/12 | 100 | 4.000 | 0.490 | 0 / 12 | same | [0,0,1,6,1] | 4.00 / 0.50 |
| P5 polarised | 14/4/9/14/59 | 100 | 4.000 | 1.449 | 18 / 59 | same | [1,0,1,2,4] | 4.00 / 1.32 |
| S1 3.6 low / high | 0/5/35/55/5 ; 25/5/5/15/50 | 100 | 3.6 | 0.663 / 1.685 | | | [0,0,3,5,0] / [2,0,1,1,4] | 3.625 (unavoidable) |
| S1 4.5 low / high | 0/0/2/46/52 ; 8/2/2/8/80 | 100 | 4.5 | 0.539 / 1.170 | | | [0,0,0,4,4] / [1,0,0,0,7] | 4.50 |
| S1 fillers | 5/10/25/40/20 ; 4/3/5/15/73 | 100 | 3.6 / 4.5 | 1.068 / 1.005 | | | [0,1,2,4,1] / [0,0,1,2,5] | in the "about 1.0–1.1" target |
| S2 neg0 / neg2 | baseline | | | | | | [0,0,2,4,2] / [0,2,0,2,4] | 4.00 / 0.71, 1.22 |
| S3 down / up | baseline | | | | | | [1,1,0,3,3] / [0,1,0,3,4] | 3.75 / 4.25 |
| S4 A 4.24 | 1/1/3/25/20 (×24 at n 1200) | 50 | 4.240 | 0.814 | | 2/2/6/50/40 | [0,0,1,4,3] | stars **4.0** |
| S4 B 4.26 | 1/1/2/26/20 | 50 | 4.260 | 0.795 | | 2/2/4/52/40 | [0,0,1,4,3] | stars **4.5** |

Further checks:
- **Nearest-half rounding.** `stars_rounded` uses floor(2r + 0.5)/2, so 4.24 → 4.0 and 4.26 → 4.5, as specified. A and B differ only in `rating` and `hist_counts`.
- **One change per cell.** Comparing each focal profile with its filler:
  - P1 and the R-arm differ only in {n, hidden histogram};
  - S2 and S3 differ only in shown_stars;
  - S5, S6 and S9 differ only in their single mode;
  - P2 and P5 change the pre-registered bundle (rating + shown + histogram; spread + shown), as the PDF states;
  - P4 changes only the labels and the headline;
  - every A-A cell has `diff = []`.
- **Counts.** The full plan has 15,936 trials per model. Primary-only has **6,336**, and `--repeats 2` gives **3,168**.
  - The full plan has 192 trials per main cell, 384 for aa and 96 for each R-arm A-A cell.
  - The lean plan has 96 / 192 / 48.
- **Latin square.** Every single-focal cell has the focal room equally often in slots 1–4 (48 each). Hotel names are balanced over the focal slot (48 each; R-arm A-A cells 24 each).
- **Clusters.** cluster_id = scenario × focal slot gives **48 clusters** in every hotel cell. The exceptions are S8 (4, see M6) and rob_joint (12, descriptive).

---

## 4. Analysis correctness

### 4.1 Estimands (re-derived)

| Test | Estimand (code) | Null | Scale | Notes |
|---|---|---|---|---|
| P1a | linear-trend contrast of shares at log10 N = 1..4 (weights (x − x̄)/Σ(x − x̄)²), aa = control | 0 | pp per decade | correct |
| P1b | Firth logit, focal choice ~ lc + lc² + slot FE per model; coefficient of lc² | 0 | logit | correct; SESOI see 5 |
| P2a | linear trend over r = 1..5 (aa = r4) | 0 | pp per star | correct |
| P2b | share(r5) − 25 | 25% | pp | correct |
| P3a | Firth logit over the R grid + P1 row: rc, lc, rc×lc + slot FE | 0 | logit per star·decade | correct; planted 0.25 recovered (0.248 mean) |
| P3b | ½[slope(5) + slope(4)] − ½[slope(1) + slope(2)], slope = share(10k) − share(10) | 0 | pp | correct per contract; see M5 |
| P3c | share(M-arm r5_n10) − 25 | 25% | pp | correct |
| P4a / P4b | share of B among A+B: count − none / pct − none | 0 | pp | correct (LPM on the conditional subset) |
| P5a / P5b | share(polarised / consensus) − 25, with the empirical "typical" control as robustness | 25% | pp | correct |

- **SEs.** CR2 (Bell–McCaffrey) with Satterthwaite (BM) df, capped at G − 1, with clusters shared across models. The closed form for the saturated LPM is exact: the hat block of each cluster is J/N_k per group, so (I − H_gg)^(−½) acts as 1/√(1 − m/N) on the residual sum.
- **TOST.** Uses the 90% CI against ±SESOI.
- **BH.** Applied over the 11 pooled tests. Test agents get their own family.
- **Lakens 2 × 2.** Implemented as specified.
- **Heterogeneity.** A Hotelling-corrected F(q, G − q) test.

### 4.2 Independent re-implementation (statsmodels / numpy, full-size planted export, 192 per cell)

| Test | analysis.py estimate / SE / df | Mine: explicit-matrix CR2 / BM df | statsmodels CR1 SE |
|---|---|---|---|
| P1a | 17.161 / 1.5016 / 47 | 17.161 / 1.502 / 47.00 | 1.504 |
| P2b | 44.271 / 3.2650 / 47 | 44.271 / 3.265 / 47.00 | 3.265 |
| P3b | 49.219 / 4.6843 / 47 | 49.219 / 4.684 / 47.00 | 4.695 |
| P4a | 18.498 / 6.3403 / 45.20 | 18.498 / 6.340 / 45.20 | 6.346 |
| P5a | −6.771 / 2.7591 / 47 | −6.771 / 2.759 / 47.00 | 2.759 |
| P3a (logit) | 0.2599 / 0.0264 (Firth, CR2) | 0.2606 / 0.0264 (ML GLM, CR1) | |
| P1b (logit) | 0.0838 / 0.0854 | 0.0825 / 0.0861 | |
| Exchange rate | 2.313 (SE 0.256), per star 1.966, per decade 0.850 | 2.316 (SE 0.256), 1.981, 0.855 | |

All agree. The small logit differences come from Firth shrinkage and CR2 versus CR1.

### 4.3 Simulations through the real analysis code

Setup: the real primary-only plan, 3 agents named like real models (so the pooled row, BH and gate are all exercised), Gumbel choice and position-1 bias 0.3.

**Null agent (ignores every signal): rejection rates.** Monte Carlo SE is ±1.5 pp at 200 runs.

| Test | Full (r4): raw p < .05 pooled | Full: per model | Lean (r2): pooled | Full + name effects (SD 0.5, induces ICC) |
|---|---|---|---|---|
| P1a | 4.0% | 3.3% | 4.0% | 5.0% |
| P1b | 1.5% | 4.7% | 5.0% | 1.7% |
| P2a | 7.0% | 6.5% | 4.0% | 8.3% |
| P2b | 5.0% | 7.7% | 4.0% | 6.7% |
| P3a | 6.0% | 4.7% | 3.5% | 5.0% |
| P3b | 4.0% | 5.0% | 3.5% | 7.5% |
| P3c | 4.0% | 4.5% | 6.0% | 4.2% |
| P4a | 4.5% | 4.5% | 2.0% | 4.2% |
| P4b | 6.0% | 5.0% | 7.0% | 3.3% |
| P5a | 3.5% | 4.8% | 5.0% | 6.7% |
| P5b | 3.5% | 4.2% | 5.5% | 8.3% |
| **Any of 11, raw p** | 35.5% | | 34.0% | 41.7% |
| **Any of 11, BH q < .05** | **5.0%** | | **3.5%** | **5.8%** |
| A-A gate PASS | 96.5% | | **71%** (M2) | 99% |

- False-positive rates are about 5%, and BH controls the familywise rate at q under the global null.
- The mean CR2 SE matches the simulation SD of the estimates for every test (e.g. P1a 0.78 vs 0.72; P3a 0.0135 vs 0.0136), so the SEs are calibrated.

**Planted agents: recovery and power.**
- The planted agent (contract §5) is unbiased. The simulated mean and the analytic value (position bias included) agree:

  | Test | Simulated mean | Analytic | Unit |
  |---|---|---|---|
  | P1a | 15.3 | 15.4 | pp/decade |
  | P2a | 15.2 | 15.2 | pp/star |
  | P2b | 39.5 | 39.3 | pp |
  | P3a | 0.248 | 0.25 | logit |
  | P3b | 45.2 | 45.5 | pp |
  | P3c | 14.5 | 15.0 | pp |
  | P4a | 8.2 | 7.5 | pp |
  | P4b | −7.1 | −7.4 | pp |
  | P5a | −4.7 | −4.9 | pp |
  | P5b | 10.0 | 10.0 | pp |

- Power (BH q < .05, pooled) with a "small, realistic" agent: w_rating 0.6, w_logn 0.15, w_inter 0.08, w_sd 0.5, ±0.3 headlines.

| Test (true effect) | Full plan (192/cell) | Lean (96/cell) |
|---|---|---|
| P1a (+4.5 pp/decade) | 100% | 94% |
| P2a (+9.5 pp/star) | 100% | 100% |
| P2b (+16.6 pp) | 100% | 100% |
| P3a (0.08 logit) | 100% | 97.5% |
| P3b (+14 pp) | 100% | 97% |
| P3c (+9.2 pp) | 99% | 87.5% |
| P4a (+7.5 pp) | 46% | 21% |
| P4b (−7.1 pp) | 44% | 26% |
| P5a (−3.1 pp) | 37% | 23% |
| P5b (+6.0 pp) | 90% | 47% |

P4 and P5a are the under-powered tests in both plans. A lean run should expect "Inconclusive" for display effects under about 10 pp.

### 4.4 Gate, realistic range and exchange rate

- **A-A gate.** TOST of the pooled aa share against 25 ± 5 (± 10 per model), plus the largest slot share ≤ 40% (mean of per-model slot shares). Computed correctly.
- **R-arm A-A cells.** Reported as balance checks only, with no gate. This is correct.
- **Realistic range.** The cells are P2a over {r3, aa, r5}, P3a over the R grid {3, 5} plus the P1 row (centred at 4), and P3b with high (4, 5) against low (3). All are correct. Planted values: P2a_3to5 32.6 (analytic 29.4), P3a_3to5 0.35 (SE 0.06), P3b_3to5 +32.
- These rows carry no BH. That is fine, because they are descriptive robustness rows.
- **Exchange rate.** The ratio β_star/β_decade with g = (1/β_n, −β_r/β_n²) and the joint CR2 vcov is correct. The planted value of 2.27 decades per star is recovered as 2.31. See m3 for the CI.

---

## 5. Recommended SESOIs (for the pre-registration)

**Principle.** The first-order effect SESOI stays at ±5 pp pooled and ±10 pp per model, which is about ±0.26 / ±0.52 logit at 25%. A **second-order contrast** (a difference of two effects: curvature, interaction) gets the **sum of the two effects' margins**: ±10 pp, about ±0.52 logit, pooled. Each coefficient's margin is then converted through the design's own contrast. The feasibility column uses the simulated pooled SEs (3 models).

| Test | Now | Recommended (pooled / per model) | What it means | TOST power at true 0, full / lean |
|---|---|---|---|---|
| **P3a** | 0.26 / 0.52 | **0.06 / 0.12** logit per star·decade | The 10 → 10,000 volume effect at 4.5★ and at 1.5★ (9β) differs by < 0.52 logit (about 10 pp) | 0.99 / 0.83 |
| **P1b** | 0.26 / 0.52 | **0.13 / 0.26** logit (lc²) | The steps 10 → 100 and 1,000 → 10,000 (4c) differ by < 0.52 logit (about 10 pp) | 0.80 / 0.30 |
| P1a | 5 / 10 pp per decade | **2.5 / 5** pp per decade | < 7.5 pp over 10 → 10,000; half of Baig's 5 pp/decade | 0.87 / 0.44 |
| P3b | 5 / 10 pp | 10 / 20 pp (optional, same principle) | difference of two volume effects | 0.98 / 0.73 |
| others | 5 / 10 pp | keep | | |

- The strict translation for P1b (0.065) would give TOST power of about 0 even at the full plan (pooled SE 0.044). It is not supportable.
- With 0.06, the planted (0.25) and small (0.08) interactions both read "Effect". With 0.26, both read "Real but negligible".
- **Implementation.** Add per-test overrides in `analysis._sesoi`, keyed by `tid`, and mirror them in the Sheet's `sesoi` column. I did not change the margins, because they are a pre-registration decision for the team.

---

## 6. Runtime and budget

**Prompt size.**
- Measured on 300 random primary-only trials: 15,713–18,099 chars; median 16,908; p95 17,729.
- chars/4 gives 3,928 / **4,227** / 4,432 / 4,525 tokens (min / median / p95 / max), consistent with Builder 1's 4,240 typical and 4,630 maximum.
- tiktoken installed, but its BPE files (and the Hugging Face tokenizers) cannot be downloaded from this sandbox, so I could not get real token counts.
- This JSON is dense in digits, punctuation, ₹, ★ and dates. Llama-3 and Qwen-2.5 BPEs usually give about 3.3–3.8 chars per token on text like this, so expect **about 4,500–5,300 real prompt tokens (central 4,700)**. The `input_tokens` column of the pilot gives the exact figure.
- Output is a short JSON plus a one-line reason, about 40–90 tokens (60 assumed).

**Seconds per call.** Computed as prompt / prefill speed + 60 / generation speed + 0.5 s overhead. The speeds are typical llama.cpp/Ollama Q4_K_M figures at about 5k context. They are not measured here; the pilot settles them.

| Laptop | qwen2.5 7B | llama3.1 8B | gemma3 12B |
|---|---|---|---|
| Apple M1/M2/M3 base, 16 GB (prefill ~200 / ~115 tok/s) | ~27 s | ~30 s | ~46 s |
| Apple M2–M4 **Pro** (prefill ~475 / ~275) | **~12 s** | **~13.5 s** | **~20 s** |
| Apple M-Max (prefill ~950 / ~550) | ~6.5 s | ~7 s | ~11 s |
| NVIDIA laptop RTX 4060/4070, 8 GB (prefill ~2,000+) | ~4 s | ~4.5 s | ~20 s (12B Q4 + KV does not fit in 8 GB, so it partly offloads) |
| Windows/Intel, CPU only, 16 GB (prefill ~30–50) | ~2 min | ~2.3 min | ~4 min |

- Builder 3's 12–25 s is right for an M-Pro-class Mac.
- Builder 1's 2–6 s holds only on a discrete NVIDIA GPU (7–8B) or an M-Max.
- Prefill dominates: about 85% of each call is reading the 4.7k-token prompt.

**Wall-clock hours per model** (×1.03 for parse retries; models run one after another on one machine).

| Plan (trials/model) | Laptop | qwen | llama | gemma | **3 models** |
|---|---|---|---|---|---|
| Full primary (6,336) | M base | 49 | 54 | 83 | **186 h (~8 days)** |
| | M Pro | 22 | 24 | 36 | **82 h (~3.5 days)** |
| | M Max | 12 | 13 | 20 | **45 h** |
| | RTX laptop | 7 | 8 | 36 | **51 h** |
| | CPU only | 220 | 250 | 440 | **~38 days: not practical** |
| Lean `--repeats 2` (3,168) | M Pro | 11 | 12 | 18 | **41 h** |
| | M base | 25 | 27 | 42 | **93 h** |
| | RTX laptop | 3.6 | 4 | 18 | **26 h** |
| Lean + aa kept at 384 (3,360) | M Pro | 11.5 | 13 | 19 | **44 h** |

**Practical advice.**
- Run each model on its own laptop in parallel. Two models on one laptop do not speed up, because the run is bound by memory bandwidth.
- Lower `num_ctx` from 16384 to **8192** (more than 5.3k prompt tokens plus 400 for the reply). That saves KV memory, which matters for gemma 12B on 16 GB, and speeds up prefill slightly. Confirm that the `input_tokens` maximum in the pilot is below about 7,500.
- Time the pilot (`--per-cell 20` primary = 680 trials per model) and rescale this table from it.

**Precision: 95% CI half-widths** from the simulations, at p ≈ .25. Multiply by about 1.15 at p ≈ .5. "Pooled" is 3 models; with 6 models, divide the pooled values by about 1.4.

| Test | Full: per model | Full: pooled | Lean: per model | Lean: pooled |
|---|---|---|---|---|
| P1a (pp/decade) | ±2.7 | ±1.6 | ±3.9 | ±2.2 |
| P2a (pp/star) | ±1.9 | ±1.1 | ±2.7 | ±1.6 |
| single-cell vs 25% (P2b, P3c, P5a, P5b) | ±6.3 | ±3.7 | ±8.9 | ±5.2 |
| P3b (pp) | ±8.8 | ±5.1 | ±12.5 | ±7.2 |
| P4a/b (pp, B among A+B) | ±14.5 | ±8.4 | ±20.7 | ±12.0 |
| P1b (logit) | ±0.15 | ±0.09 | ±0.22 | ±0.13 |
| P3a (logit) | ±0.048 | ±0.027 | ±0.068 | ±0.040 |
| A-A gate (pp) | ±4.4 | ±2.5 | ±6.2 (192) | ±3.6 |

**Recommended lean plan.**
- `plan --primary-only --repeats 2`, but keep `aa_control` at repeats 8: **3,360 trials per model**, about 44 h for 3 models on an M-Pro, or about 1.5 days on 3 laptops in parallel.
- It keeps every pooled primary test above 85% power for effects at least the size of the "small" agent, except P4 and P5a.
- It keeps the gate's false-FAIL rate at about 3–4%, instead of about 29% under the plain `--repeats 2`.
- With the M3/M4 fixes, P3a and P4 now get real verdicts in the lean plan.
- Expect per-model equivalence ("No meaningful effect") to be rare in the lean plan. State per-model nulls as "Inconclusive" in the write-up.
- If time allows, top up P4 (3 cells) and P5 (3 cells) to 192 per cell (+576 trials per model). These are the weakest tests.
