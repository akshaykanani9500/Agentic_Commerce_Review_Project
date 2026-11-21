# VERIFY 2: Experimental design and statistics review of SPEC_v3.md

Reviewer stance: a tough JMR / Marketing Science referee. The constraints in REQUIREMENTS.md are taken as FIXED: volume 10 / 100 / 1,000 / 10,000; valence 1 / 2 / 3 / 4 / 5 stars; separate individual hypotheses plus a joint one; primary and secondary labels.
Scripts used: /tmp/v2/arith.py, /tmp/v2/power.py and /tmp/v2/power2.py (python3, scipy). All numbers below come from those scripts.

**Overall verdict.** P1 (volume) and P5 (variance) are identified as written. P2 (valence) is identified only as a *bundled* valence effect. Its two endpoints carry a stated confound, which has a cheap fix. **P3 (the joint / interaction hypothesis) is not identified under the current focal-vs-4.0★-filler design.** Expected floors at 1–2★ and ceilings at 5★ remove the very volume effects that the interaction compares. A second, rating-matched filler arm fixes this. P4 has a fixable "same information" flaw and a rounding problem. The power claim in the spec is right for a single share but wrong for an effect. TOST at ±5 pp is feasible only pooled, only against the known 25% benchmark, and only if the cluster ICC is about 0.01 or less. Per model it is not feasible.

---

## 1. Issues ranked by severity

### CRITICAL

**C1. P3's interaction cannot be identified under floor and ceiling (focal vs 3 fillers at 4.0★/100).**
- A 1★ or 2★ focal room shown next to three 4.0★ rooms will be chosen close to 0% at every N. A 5★ focal room will be chosen close to 100% at every N (Cherep et al. describe agent rating response as "nearly binary").
- So the volume effect at 1–2★ ("hurts or does nothing") and at 5★ ("helps") is censored. The pp-scale interaction is then forced towards zero, which would be a spurious "no interaction".
- On the log-odds scale, cells at 0/1,200 or 1,200/1,200 cause complete separation, so the MLE is infinite. Near-0 or near-1 cells have logit SEs of about 0.3–0.9 or worse.
- The spec's sentence "log-odds scale, so floor/ceiling at 1★ and 5★ does not fake an interaction" is therefore not sufficient. The logit scale removes the *mechanical* compression, but it cannot recover information that the censoring destroyed. It also makes the result depend on the scale, because a non-crossover interaction is removable by rescaling (Loftus 1978; Wagenmakers et al. 2012). Only a *crossover* (volume helps at high ratings and hurts at low ones) is free of scale.
- **Fix:** add a rating-matched filler arm (R-arm). In each cell the focal room is (r★, N) and the three fillers are (r★, 100). Every volume effect then starts from a 25% base at every rating, with no floor or ceiling, and only ONE thing differs within a trial. That still satisfies Prof. Jha's rule of changing one thing at a time. See section 2, Fix F1.

**C2. "Effect = focal share − control share" throws away half the precision, and the control cell is mis-described.**
- In the control cell the focal room is exchangeable with the three fillers: same attributes, same text bank, balanced slots and names. Its expected share is therefore **exactly 25% by design**, not an unknown to be estimated.
- Subtracting an estimated control share doubles the sampling variance. The 95% CI half-width per model at p = .25 goes from 6.3 pp to 9.0 pp (see the power table). In the pooled analysis, TOST power at ±5 pp falls from 0.97 to 0.73 when ICC = 0.
- **Fix:** test every focal share against the known 25%. Keep the control cell as a pre-registered **A-A validity check**: its pooled share must be equivalent to 25% at ±5 pp, or slot/name/text-bank balance is broken and the run is investigated before any confirmatory test. Report "vs empirical control" as a robustness check. See Fix F2.

**C3. The binding constraint on power is the number of clusters (24), not the number of trials.**
- With scenario × slot clusters, G = 24 and there are about 50 pooled trials per cluster per cell. The design effect is 1 + 49·ICC: 1.49 at ICC = 0.01 and 3.45 at ICC = 0.05.
- Adding trials barely helps. At ICC = 0.02, moving from 200 to 400 trials per cell (with a doubled control) raises pooled TOST power only from 0.25 to 0.51 (power2.py).
- **Fix:** raise the scenario count to 12, giving 48 clusters. Draw review texts fresh from the bank on every trial, so text is not a hidden cluster. Estimate the ICC in the pilot and pre-register the n rule. At ICC = 0.02 with G = 48, the pooled SE vs 25% is about 1.5 pp and TOST power at ±5 pp is about 0.87.

### MAJOR

**M1. P2 endpoints are confounded with unanimity (SD = 0), as the spec says. Text and the share of 5★ / negative reviews also move.**
- Across 1→2→3→4→5★ the shown 8 reviews have SD 0 / 1.0 / 1.0 / 1.0 / 0. The share of 1–2★ is 100 / 75 / 25 / 12.5 / 0%. The share of 5★ is 0 / 0 / 0 / 37.5 / 100%.
- So the 4→5 contrast changes the mean, the SD (1→0), the negative share (12.5→0%) and the number of 5★ reviews (3→8) all at once. The 3★ shape [1,1,3,3,0] is also left-skewed, while 2★ and 4★ are mirror images of each other.
- This cannot be fully removed: at 1.0 and 5.0, SD must be 0. But one ladder can be made clean.
- **Fix:** add an "SD-0 ladder" robustness series in which all 8 shown reviews carry the same star value k (k = 1..5), with the same N = 100 and the same fillers. The 1★ and 5★ cells already exist ([8,0,0,0,0] and [0,0,0,0,8]), so this costs only 3 cells (2★, 3★ and 4★ all-identical).
- Rule: P2's confirmatory trend uses the main (SD ≈ 1) series. The *endpoint* contrasts (5 vs 4, 1 vs 2) are confirmed only if they hold in the SD-0 ladder too. See Fix F3.

**M2. P2's estimand is a valence *bundle*: summary number + per-review stars + per-review text.**
- That is legitimate, and it is how valence reaches a real agent. But the spec must say so, and must control the text so that it changes only in evaluative polarity.
- **Fix:**
  1. Use ≥ 18 texts per star level, drawn per trial.
  2. Match the texts across star levels on word count (±10%), on topic slot (cleanliness, staff, location, noise, breakfast: one topic per review, the same topic sequence in every cell) and on specificity.
  3. Pre-test the bank: an LLM-free readability score and a length table go in the pre-registration.
  4. Add a secondary "summary-only" arm (no review texts shown, as in Baig et al. 2026). This splits the summary cue from the text cue and bridges to prior work.

**M3. P4's "same information" claim is false unless display (i) also shows the histogram.**
- An average plus a count does not reveal the number of 5★ reviews. So displays (ii) and (iii) add information relative to (i), and the display effect is confounded with information.
- Separately, room A (40 reviews; 1/0/1/7/31) gives percentages 2.5 / 0 / 2.5 / 17.5 / 77.5. Under round-half-up these display as 3 / 0 / 3 / 18 / 78, which sums to **102%**. Only banker's rounding gives 100.
- **Fix:**
  - Every P4 arm shows the same summary line and the same unlabeled bar histogram. The arms differ ONLY in the numeric labels and one headline line: (i) none; (ii) count labels plus "700 guests rated it 5★"; (iii) % labels plus "58% rated it 5★".
  - Change room A to **4.7★ from 50 reviews, 1/0/1/9/39**. That gives a mean of exactly 4.70, SD 0.70, 39 five-star reviews = exactly 78%, and percentages 2/0/2/18/78 that sum to 100.
  - Specify the 8 shown reviews for A and B (proposed in F5).

**M4. The P1 and P2 hypotheses each contain two claims.**
- P1 claims "rises" AND "concave". P2 claims "rises" AND "no dip at 5.0".
- Also, concavity on the pp scale is partly mechanical once shares exceed 50%: a model that is linear in log N on the logit scale already looks concave in pp.
- **Fix:** split each into an (a) trend test and a (b) shape test, and pre-register that shape is judged on the **logit** scale (Fix F4).

**M5. The primary family is not enumerated, and the per-model vs pooled status is unclear.**
- Counting every contrast listed, per model and pooled, gives more than 100 tests.
- **Fix:** 11 pooled primary tests (listed in section 4). Per-model estimates form a secondary family (BH within it) and are used only for heterogeneity statements. A model × treatment Wald test is run per hypothesis.

**M6. The power sentence is misleading.**
- "200 trials per cell per model (≈ ±6–7 pp 95% CI at 25–50%)" is correct for a *single share*: 6.0–6.9 pp unclustered, and 6.3–7.3 pp with t(23).
- It is not correct for an *effect* against an empirical control, which gives 9.0–9.7 pp per model unclustered.
- The minimum detectable effect per model at 80% power is about 9–12 pp. Replacement text is in F2.

### MINOR

**m1. N = 10 with 8 shown reviews.**
- The 8 shown reviews are 80% of all reviews at N = 10 but 0.08% at N = 10,000. The volume manipulation therefore also changes how representative the shown sample is. That is inherent to volume and acceptable, but it should be stated.
- Arithmetic is consistent at every rating: the 2 hidden reviews can always complete the mean. For example, at 4.0★ the hidden sum is 8; at 2.0★ it is 4.
- Hold the label ("8 recent reviews"), the review dates and the date spread identical across N, and state that dates are not adjusted to N. Recency is its own cue (Baig: +1.55 pp).

**m2. P5's histogram moves the tails with SD.**
- The % 1–2★ is 0 / 9 / 18 and the % 5★ is 12 / 43 / 59 for consensus / typical / polarised.
- With the mean fixed, raising the SD *must* move mass into both tails, so this cannot be removed. Name the estimand "dispersion, including its tails" and point readers to S2 for the negative-share component.
- Note that the shown 8 for "polarised" ([1,0,1,2,4]) has the same 12.5% negative share as the baseline [0,1,1,3,3]. The negative review changes only from 2★ to 1★, which is good.

**m3. S2 level "3 of 8 negative" is arithmetically impossible at a shown mean of 4.0.**
- The best case [0,3,0,0,5] has a mean of 3.875. Only 0, 1 or 2 negatives can keep the 4.0 mean: 0 → [0,0,2,4,2] (SD .71); 1 → [0,1,1,3,3] (SD 1.0); 2 → [0,2,0,2,4] (SD 1.22).
- Either drop the 3-negative level or state that the shown mean drops to 3.875 while the summary stays at 4.0.

**m4. P4 uses two focal rooms with two fillers.** Report the fillers' share. Use the B-share among A+B choices only if the filler share is < 5%. The IIA assumption is implicit; state it.

**m5. Forced choice when all four rooms are 1★ (R-arm).** Pre-register the forced-choice wording, and treat a refusal or a "none" answer as a parse failure. The cell is flagged if failures exceed 5%.

**m6. Use model log-probabilities.** All the models are open-weight, so the probability of each option token can be logged (put "choice" as the first JSON field). This is a cheap secondary outcome that has no sampling noise at the trial level. It rescues the shape tests when sampled shares are near 0 or 1.

**m7. Exchange rate ("how many reviews one star is worth").**
- In the R-arm the rating is constant within a trial, so the rating coefficient is identified only from the P2 column. The cross-arm ratio β_rating / β_log10N therefore rests on the assumption that the utility scale is the same across arms.
- Treat the ratio as secondary, and promote S7 (direct trade-off pairs) to be its check.

**m8. Clustered inference with G = 24.** A pairs cluster bootstrap with 24 clusters can be anti-conservative. Use CR2 (Bell–McCaffrey) with Satterthwaite df, or a wild cluster bootstrap-t with Webb weights.

---

## 2. Recommended fixes: exact replacement text for SPEC_v3

### F1 (replaces the "Focal-vs-baseline design" bullet and P3 "Levels" and "Test")

> **Two filler arms.** *Market arm (M):* one focal room; the other 3 rooms are baseline fillers at **4.0★ from 100 reviews, typical spread** (100 ≈ TripAdvisor mean of ~120 reviews per hotel; 3.95 = Expedia mean rating; Mayzlin et al. 2014). The M-arm answers "does this signal win against a typical market?" and carries P1, P2 and the joint-effect corners. *Rating-matched arm (R):* the focal room is (r★, N) and the 3 fillers are (r★, 100 reviews) with the same rating r. Only the review count differs within a trial, so every volume effect starts from a 25% base at every rating (no floor or ceiling). The R-arm carries the P3 interaction test.
>
> **P3 levels.** R-arm: r ∈ {1, 2, 3, 5} × N ∈ {10, 1,000, 10,000} = 12 cells. Together with the P1 row (r = 4, which is identical in both arms) this gives a full 5 × 4 rating × volume grid of volume effects. The four (r, 100) A-A cells (r ≠ 4) are run at 100 trials per model as balance checks only. M-arm joint-effect corners: (5★, 10), (5★, 10,000), (3★, 10), (3★, 10,000) vs 4.0★/100 fillers. These are used for the "too good to be true" contrast and to show the combined effect against a typical market.
>
> **P3 test.** (a) Linear-by-linear interaction (centred log10 N × centred rating) in the R-arm conditional logit, 1 df, two-sided. (b) Scale-free crossover test: the pp volume slope (10 → 10,000) averaged over 4–5★ minus the same slope averaged over 1–2★, which must be > 0. In addition, the slope at 1–2★ is tested for being ≤ 0 (one-sided) and by TOST for "does nothing". (c) "Too good to be true": the share of the (5★, 10) focal room against 25% in the M-arm. Only a crossover is interpreted as an interaction independent of scale. A non-crossover interaction is reported on the logit scale (pre-registered) and labelled as dependent on scale.

### F2 (replaces "Primary outcome…" and the power and inference bullets)

> **Primary outcome:** the focal room's choice share. In every single-focal cell the null value is **25%**, which is known by design: the focal room is exchangeable with the fillers apart from the manipulated signal. Effect = focal share − 25%, in pp, per model and as the equal-weight mean over the 6-model panel (a fixed-panel estimand, not a population of LLMs). **A-A check:** the control cell (4.0★/100 focal vs identical fillers; 400 trials per model) must give a pooled share equivalent to 25% (TOST ±5 pp). Otherwise slot, name or text balance is broken and no confirmatory test is run until the cause is fixed. Effects vs the empirical control are reported as robustness.
>
> **Precision:** 200 trials per cell per model and 12 scenarios × 4 slots = 48 clusters. Per model, the 95% CI half-width of an effect vs 25% is ≈ ±6–7 pp (MDE ≈ 9–10 pp at 80% power). Pooled over 6 models it is ≈ ±2.6–3.6 pp at 25%, depending on the cluster ICC (MDE ≈ 3.6–5 pp). The ICC is estimated in the pilot (20 trials per cell, not used for confirmation). If the pooled ICC is > 0.02, trials per cell rise to 300.
>
> **Inference:** 11 pre-registered pooled primary tests (listed in the analysis plan), Benjamini–Hochberg q = .05. For each primary contrast, an equivalence test (TOST, 90% CI) with SESOI **±5 pp pooled** and **±10 pp per model**, and Lakens 2 × 2 verdicts (effect / equivalent / both / inconclusive). Cluster-robust CR2 SEs with Satterthwaite df, or a wild cluster bootstrap-t (Webb weights).

### F3 (P2: appended after the "Levels" bullet)

> The 1.0★ and 5.0★ cells necessarily have SD 0 (all shown reviews identical). They also differ from the 4.0★ control in the share of 1–2★ reviews (12.5% → 0%) and of 5★ reviews (37.5% → 100%) among the shown 8. **Robustness ladder (SD 0):** three extra cells in which all 8 shown reviews are 2★, 3★ or 4★, with N = 100 and the same fillers. With the existing 1★ and 5★ cells this gives a 1–5★ ladder with SD held at 0. The P2 trend is confirmed on the main series. An endpoint claim (5 vs 4, 2 vs 1) is made only if it also holds on the SD-0 ladder. **Text control:** ≥ 18 texts per star level, drawn per trial. Texts are matched across levels on length (±10% words), topic sequence and specificity, so that only evaluative polarity changes. A secondary **summary-only** arm (no review text) separates the summary rating cue from the text cue.

### F4 (P1 and P2 hypothesis lines)

> **P1a** (trend): holding the rating at 4.0★, the focal share rises with log10 N (1-df linear trend, levels 1 / 2 / 3 / 4 = 10 / 100 / 1,000 / 10,000). **P1b** (shape): the effect is concave in log10 N on the **logit** scale (negative quadratic term). Concavity in pp alone is not claimed, because pp shares flatten mechanically above 50%.
> **P2a** (trend): holding N at 100, the focal share rises with the rating (1-df linear trend over 1–5★, logit scale; level contrasts against 25% reported). **P2b** (no "too good to be true" dip): the 5.0★ focal room is chosen more than the 4.0★ control (share > 25%). A share below 25%, or equivalence to 25%, would show a human-like scepticism of perfection.

### F5 (P4 rooms and displays)

> Two focal rooms plus 2 fillers (4.0★/100, typical spread). **A = 4.7★ from 50 reviews** (histogram 1/0/1/9/39; 39 rated 5★ = 78%; SD 0.70). **B = 4.2★ from 1,200 reviews** (70/70/110/250/700; 700 rated 5★ = 58.3%, shown as 58%; SD 1.18). Every arm shows the same summary line ("Guest rating X.X/5 · N reviews"), the same unlabeled bar histogram and the same 8 shown reviews (A: [0,0,0,2,6], shown mean 4.75; B: [0,1,1,2,4], shown mean 4.13; texts from the common bank). Arms differ ONLY in the numeric labels and one headline line: (i) no labels, no headline (control); (ii) count labels plus "39 guests rated it 5★" / "700 guests rated it 5★"; (iii) % labels plus "78% rated it 5★" / "58% rated it 5★". Percentages use largest-remainder rounding so they sum to 100. The outcome is B's share among A+B choices; the filler share is reported, and the outcome is used only if the filler share is < 5%.

### F6 (P5 note, S2 and Size)

> **P5 note:** with the mean fixed at 4.0, more spread must move mass into both tails: % 1–2★ = 0 / 9 / 18 and % 5★ = 12 / 43 / 59 (consensus / typical / polarised). The estimand is therefore "dispersion including its tails". The negative-share component alone is tested in S2.
> **S2:** summary fixed at 4.0★/100; 0, 1 or 2 of the 8 shown reviews are 1–2★ ([0,0,2,4,2], [0,1,1,3,3], [0,2,0,2,4]; all shown means 4.0). Three negatives cannot keep a shown mean of 4.0 (maximum 3.875).
> **Size (primary):** M-arm 8 axis cells (P1 row 4 incl. control + 4 P2 levels) + 4 joint corners; R-arm 12 cells; P4 3; P5 3 → 30 cells × 200 trials, plus the control doubled to 400 and 4 A-A cells × 100 → 6,600 trials per model × 6 models ≈ **39,600 calls** (+3 SD-0 ladder cells ≈ 3,600, secondary). Optional: the remaining 8 M-arm off-axis cells (1–2★ × N, and 5★/3★ × 1,000) at 100 trials each, for a descriptive joint-effect surface.

### On question (2): which design?

- **Focal vs 3 fillers is the right primary design for P1, P2 and P5.** It changes one thing per trial, has an exact 25% null and matches the old setup.
- **It is wrong as the only arm for P3.** Censoring at the floor and ceiling (C1) is the problem. The R-arm is the needed second arm.
- **All levels in one choice set** (conjoint-style, independent randomisation of rating and N per card) is more efficient per call. It is not recommended as primary, for three reasons:
  1. It breaks the one-thing-per-trial rule.
  2. The AMCE then depends on the randomisation distribution of the other attribute and on the set composition (context effects).
  3. Joint evaluation is known to raise the weight of hard-to-evaluate attributes, such as review counts (Hsee 1996, evaluability).
- Use it as a **secondary "joint-evaluation" arm**: (a) one 4-card set showing 10 / 100 / 1,000 / 10,000 at 4.0★ (exactly 4 levels, 1 cell); (b) the 5 subsets of 4 ratings from {1..5} at N = 100. Comparing joint with separate evaluation is itself a reportable finding.
- A **pairwise arm** is not needed, because the ceiling comes from the utility gap, not from the set size. If P2 shares are censored in the pilot, the "valence ladder" (focal (r+1)★ vs 3 fillers at r★, 4 cells) plus the log-probabilities is the better secondary fix.

---

## 3. Power table

Assumptions: p0 = .25; 24 clusters (scenario × slot) unless stated; t(23); design effect 1 + (m − 1)·ICC with m = trials per cluster per cell (8.3 per model, 50 pooled); pooled = 6 models × 200 = 1,200 trials per cell. TOST power is simulated (200k draws) with a 90% CI. "vs 25%" = known null (recommended); "vs ctrl" = empirical control at 200 per model.

### 3a. 95% CI half-width (pp)

| Scope | p | ICC 0 | ICC .01 | ICC .02 | ICC .05 |
|---|---|---|---|---|---|
| Per model, share / effect vs 25% | .25 | 6.3 | 6.6 | 6.8 | 7.4 |
| Per model, share / effect vs 25% | .50 | 7.3 | 7.6 | 7.8 | 8.6 |
| Per model, effect vs empirical ctrl | .25 | 9.0 | 9.3 | 9.6 | 10.5 |
| Pooled, effect vs 25% | .25 | 2.6 | 3.2 | 3.6 | 4.8 |
| Pooled, effect vs 25% | .50 | 3.0 | 3.6 | 4.2 | 5.5 |
| Pooled, effect vs empirical ctrl | .25 | 3.7 | 4.5 | 5.1 | 6.8 |
| Per model, interaction (diff-in-diff of 4 shares, p≈.4) | | 14.3 | | 15.3 | |
| Pooled, interaction (same) | | 5.9 | | 8.2 | |

### 3b. TOST at SESOI ±5 pp (power when the true effect = 0 / = 2 pp)

| Scope | Comparison | ICC 0 | ICC .01 | ICC .02 | ICC .05 |
|---|---|---|---|---|---|
| Per model, n = 200 | vs 25% | .06 / .05 | .04 | .03 | .01 |
| Pooled, n = 200 | vs 25% | **.97 / .75** | **.87 / .60** | .74 / .49 | .34 / .25 |
| Pooled, n = 200 | vs ctrl 200 | .73 / .48 | .46 | .25 | .03 |
| Pooled, n = 200 | vs ctrl 400 | .87 / .60 | .58 | .34 | .04 |
| Pooled, n = 400 | vs ctrl 800 | 1.00 / .85 | .81 | .51 | .07 |
| Pooled, n = 200, **G = 48** | vs 25% | | | ≈ .87 | |

### 3c. Smallest SESOI with 80% TOST power (true effect 0)

| Scope | ICC 0 | ICC .02 | ICC .05 |
|---|---|---|---|
| Per model, vs 25% | 9.2 | 10.0 | 11.0 |
| Per model, vs ctrl | 13.2 | 14.0 | 15.5 |
| Pooled, vs 25% | **4.0** | 5.5 | 7.2 |
| Pooled, vs ctrl | 5.5 | 7.8 | 10.0 |

- Trials per cell per model needed for ±5 pp TOST **per model** at 80%: 700 (ICC 0) to 1,550 (ICC .02). This is not affordable.

### 3d. MDE (80% power, two-sided)

| Scope | α = .05, vs 25% | α = .05, vs ctrl | α = .0056 (Bonferroni-11 worst case), vs 25% |
|---|---|---|---|
| Per model (ICC 0 / .02) | 8.9 / 9.5 | 12.6 / 13.5 | 11.9 / 12.8 |
| Pooled (ICC 0 / .02 / .05) | 3.6 / 5.1 / 6.8 | 5.1 / 7.2 / 9.6 | 4.9 / 6.9 / 9.1 |

**Bottom line:**
- TOST ±5 pp is feasible **pooled, against the known 25%, if the ICC is ≤ ~0.01** (or ≤ ~0.02 with 48 clusters).
- With 24 clusters and an empirical control it is not feasible (power 0.25–0.73).
- Per model, the defensible SESOI is **±10 pp**.
- Pre-register both: ±5 pooled and ±10 per model. Add the pilot-ICC rule (ICC > .02 → 300 trials per cell and 48 clusters).
- For comparison, Baig et al.'s volume effects (+2.3 / +8.3 pp) sit at or below the per-model MDE. Expect the per-model volume results at the low end to be inconclusive. Write that into the expectations section.

---

## 4. Arithmetic check (population SD; all recomputed)

| Histogram (1★..5★) | N | Mean | SD | % 1–2★ | % 5★ | Spec says | Verdict |
|---|---|---|---|---|---|---|---|
| Baseline shown [0,1,1,3,3] | 8 | 4.000 | 1.000 | 12.5 | 37.5 | 4.0, SD 1.0 | OK |
| P2 1★ [8,0,0,0,0] | 8 | 1.000 | 0 | 100 | 0 | SD 0 | OK |
| P2 2★ [3,3,1,1,0] | 8 | 2.000 | 1.000 | 75 | 0 | SD 1.0 | OK |
| P2 3★ [1,1,3,3,0] | 8 | 3.000 | 1.000 | 25 | 0 | SD 1.0 | OK (left-skewed; note) |
| P2 5★ [0,0,0,0,8] | 8 | 5.000 | 0 | 0 | 100 | SD 0 | OK |
| P5 consensus 0/0/12/76/12 | 100 | 4.000 | 0.490 | 0 | 12 | 0.49 | OK |
| P5 typical 4/5/21/27/43 | 100 | 4.000 | 1.095 | 9 | 43 | 1.10 | OK |
| P5 polarised 14/4/9/14/59 | 100 | 4.000 | 1.449 | 18 | 59 | 1.45 | OK |
| P5 shown [0,0,1,6,1] | 8 | 4.000 | 0.500 | 0 | 12.5 | 0.5 | OK |
| P5 shown [1,0,1,2,4] | 8 | 4.000 | 1.323 | 12.5 | 50 | 1.32 | OK |
| P4 A 1/0/1/7/31 | 40 | 4.675 (→4.7) | 0.755 | 2.5 | **77.5** (→78%) | 4.7, 78% | OK, but % labels sum to 102 under round-half-up → use the 50-review version |
| P4 A alt 1/0/1/9/39 | 50 | 4.700 | 0.700 | 2.0 | 78.0 | proposed | clean |
| P4 B 70/70/110/250/700 | 1200 | 4.200 | 1.180 | 11.7 | **58.3** (→58%) | 4.2, 58% | OK |
| S1 3.6 low 0/5/35/55/5 | 100 | 3.600 | 0.663 | 5 | 5 | n/a | OK |
| S1 3.6 high 25/5/5/15/50 | 100 | 3.600 | 1.685 | 30 | 50 | n/a | OK (very polarised) |
| S1 4.5 low 0/0/2/46/52 | 100 | 4.500 | 0.539 | 0 | 52 | n/a | OK |
| S1 4.5 high 8/2/2/8/80 | 100 | 4.500 | 1.170 | 10 | 80 | n/a | OK |
| S2 3-of-8 negative, best case [0,3,0,0,5] | 8 | **3.875** | 1.452 | 37.5 | 62.5 | "4.0" | **Impossible at 4.0** |
| S3 [1,1,0,3,3] / [0,1,0,3,4] | 8 | 3.75 / 4.25 | 1.39 / 0.97 | | | ±0.25 | OK |
| S4 4.24 → 4.0★, 4.26 → 4.5★ | | | | | | | OK under nearest half-star |

- The 78% / 58% figures are correct to rounding: 77.5% → 78% and 58.33% → 58%.
- The P1 consistency at N = 10 is fine at every rating: the hidden 2 reviews can always complete the mean.

---

## 5. Analysis plan (for the pre-registration)

**Model.**
- For trial t, card j and model m: P(choose j) = exp(V_tj) / Σ_k exp(V_tk), with V_tj = Σ_ℓ β_ℓ^m · D_ℓ,tj + γ^m_slot(j) + δ^m_name(j).
- D are dummies for the focal-condition levels; fillers are coded 0. Reference levels: rating 4.0★, N = 100, typical spread, display (i).
- With 3 identical fillers this reduces to p_focal = e^β / (e^β + 3), so β = logit(p) + ln 3.
- Trend and shape tests use log10 N (centred) and rating (centred) as numeric terms, with a quadratic in log10 N for P1b.

**AMCE in pp.** p̂_focal − 0.25, by marginal standardisation over the slot and name distribution. Pooled estimand = equal-weight mean of the 6 model-specific AMCEs, from a stacked model with model-specific coefficients.

**SEs.**
- Cluster at scenario × slot, shared across models, so cross-model correlation is absorbed.
- CR2 with Satterthwaite df, or a wild cluster bootstrap-t (Webb 6-point weights, 9,999 draws).
- For any cell at 0/n or n/n: Firth-penalised logit and exact Clopper–Pearson CIs for that share.

**Primary family (11 pooled tests, BH q = .05):**

| Test | Contrast |
|---|---|
| P1a | Linear trend in log10 N |
| P1b | Quadratic in log10 N (logit scale) |
| P2a | Linear trend in rating |
| P2b | 5.0★ vs 25% |
| P3a | Linear × linear interaction (R-arm) |
| P3b | Crossover: slope at 4–5★ minus slope at 1–2★ |
| P3c | (5★, 10) vs 25% (M-arm) |
| P4a | Display (ii) vs (i) |
| P4b | Display (iii) vs (i) |
| P5a | Polarised vs typical |
| P5b | Consensus vs typical |

**Equivalence.**
- TOST for all 11 (±5 pp pooled for pp contrasts; for the logit-scale terms P1b and P3a, SESOI = the logit change equal to ±5 pp at p = .25, i.e. ±0.26 logit).
- Lakens 2 × 2 verdicts. The two one-sided tests need no further correction (intersection-union).
- **Secondary family:** per-model versions (66 tests, BH within), all individual level contrasts, the SD-0 ladder, the summary-only arm, the joint-evaluation arm, S1–S9, and the exchange rate (delta-method CI).
- **Heterogeneity:** a model × treatment Wald test per hypothesis. Differences between models are claimed only from that test (Gelman & Stern 2006).

**Pre-registration items.**
1. The exact hypotheses with directions and the 11-test family.
2. The estimand per test and its scale (pp primary; logit for P1b and P3a, with the scale-dependence caveat).
3. SESOIs (±5 pp pooled, ±10 pp per model).
4. α and q.
5. Fixed n (200 per cell, control 400, A-A 100) and the pilot-ICC escalation rule. No optional stopping.
6. Pilot data excluded from confirmation.
7. The A-A gate criterion.
8. Model list with exact checkpoints/hashes, decoding settings (T = 1.0 main, 0.0 robustness), the 3 prompts, and the JSON schema with "choice" first.
9. Parse-failure and refusal rules (excluded and counted; a cell is flagged if > 5%; sensitivity run with failures coded as non-choice of the focal room).
10. A frozen stimulus bank with its hash, the texts-per-level counts and the length-matching table.
11. Latin-square and name rotation, and seeds.
12. The cluster definition (12 scenarios × 4 slots).
13. Manipulation-check coding of reasons (mentions count / rating / spread / "suspicious").
14. A realistic-range sub-analysis (see section 6).
15. The analysis code committed before the main run.

---

## 6. Plausibility of 10,000 reviews and 1.0★ hotels, and how to justify them

**10,000 reviews: defensible.** It is the top of the real market, not a fiction.
- Luxor Las Vegas, the most-reviewed hotel on TripAdvisor in 2017, had more than 29,000 reviews (https://travolution.com/tripadvisor-reaches-500-million-reviews-milestone).
- Pan Pacific Singapore reached its 10,000th TripAdvisor review in July 2019 (https://www.eglobaltravelmedia.com.au/pan-pacific-singapore-attains-10000-guest-reviews-on-tripadvisor/).
- Hong Kong's most-reviewed hotel had 8,877 (https://www.scmp.com/magazines/post-magazine/travel/article/3166271/tripadvisors-most-reviewed-hotel-restaurant-and).
- So 10 / 100 / 1,000 / 10,000 spans a new property up to a flagship city or resort hotel, with the typical hotel (~120; Mayzlin et al. 2014) inside it.

**1.0★: rare.**
- Hotel mean ratings cluster around 3.5–4.0 (TripAdvisor 3.52, Expedia 3.95; Mayzlin et al. 2014), and online rating distributions are J-shaped (Hu, Pavlou & Zhang 2009).
- A 1.0 average from 100+ reviews essentially does not occur, and 1.0★ × 10,000 is not realistic.
- A 1.0 or 2.0 average from about 10 reviews is plausible (a new, troubled or review-bombed property).

**Suggested wording:**
> "Rating levels span the full 1–5 scale so that we can map the agent's whole response function and locate any threshold. The 1★ and 2★ levels, and their pairing with large review counts, are boundary conditions rather than market-typical listings: they are what an agent would see after review-bombing, after a scam or fake listing, or at a genuinely failing property. We interpret those cells as stress tests of agent behaviour, not as estimates of market effects, and we report every primary result again for a pre-registered realistic range (ratings 3–5★ and all four volume levels; the cells 1–2★ × 10,000 excluded) so that conclusions do not rest on implausible listings. Volume levels run from a newly listed hotel (10 reviews) through the typical hotel (≈ 120 reviews on TripAdvisor; Mayzlin et al. 2014) to the most-reviewed properties, which exceed 10,000 (e.g., Luxor Las Vegas > 29,000; Pan Pacific Singapore 10,000 in 2019)."

**Also:**
- Code agent reasons for "suspicious / too few / too perfect". This turns implausibility into data: it measures whether agents notice it.
- The R-arm's "four 1★ rooms" set should be described as a forced choice among poor options (as when all available inventory is poor), not as a typical market.

---

### Sources
- Luxor Las Vegas > 29,000 reviews: https://travolution.com/tripadvisor-reaches-500-million-reviews-milestone
- Pan Pacific Singapore 10,000 reviews: https://www.eglobaltravelmedia.com.au/pan-pacific-singapore-attains-10000-guest-reviews-on-tripadvisor/
- Hotel Icon, Hong Kong, 8,877 reviews: https://www.scmp.com/magazines/post-magazine/travel/article/3166271/tripadvisors-most-reviewed-hotel-restaurant-and
- Methods references cited from standard knowledge, not re-fetched: Loftus (1978) and Wagenmakers et al. (2012) on removable interactions; Hsee (1996) evaluability; Hainmueller, Hopkins & Yamamoto (2014) AMCE; Bell & McCaffrey (2002) CR2; Lakens (2017) TOST; Gelman & Stern (2006); Hu, Pavlou & Zhang (2009) J-shaped ratings; Mayzlin, Dover & Chevalier (2014).
