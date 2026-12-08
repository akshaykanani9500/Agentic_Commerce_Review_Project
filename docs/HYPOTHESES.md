# Hypotheses v3: eWOM metrics and AI booking agents (hotel rooms)

Source: `docs/hypotheses_v3.pdf` (draft for Prof. Abhishek Jha, 19 Nov 2026) and the design review
`docs/archive/VERIFY2_methods.md`. This file and the Sheet's **Hypotheses** tab are generated from the same list
(`review_lab/sheetdb.py`, `HYPOTHESES`), so they always agree. The analysis is in `review_lab/analysis.py`.

> **Changes from the v3 PDF** (please confirm before pre-registration)
> - **3 small open-weight models under 5B, not 6:** qwen2.5:3b (Alibaba), llama3.2:3b (Meta) and gemma3:4b (Google)
>   through Ollama; the PDF planned 6 models of 7-9B and 30B+ (3 families x 2 sizes). qwen2.5:3b and llama3.2:3b are
>   the same models Baig et al. (2026) used, which helps comparison with their results. A reviewer may ask for larger
>   models (a 7-9B or 30B+ open model, or a frontier API model: see `docs/FUTURE_BIGGER_MODELS.md`).
>   The pooled precision is therefore about +/-4 pp, not the PDF's +/-3-4 pp for 6 models.
> - **192 trials per cell at full size, not 200** (12 scenarios x 4 focal slots x 4 repeats), and **384 for the A-A cell, not 400**
>   (repeats 8). The R-arm A-A cells get 96.
> - **Paraphrases are a robustness check**, not part of the main run (PDF: 1 main prompt + 2 paraphrases).
> - **Analysis:** shares against the known 25% with CR2 cluster-robust SEs, plus a Firth-penalised logit for the
>   log-odds terms (P1b, P3a); the PDF names a conditional logit with slot and name effects. With 3 identical fillers
>   the two are equivalent (logit(p) = beta - ln 3); slot effects are in the logit models.
> - **P4 filler rule** (added from the design review): B's share among A+B assumes the 2 fillers take almost no
>   choices; if they get 5% or more, B/(A+B) is flagged and the full A / B / filler shares become the main report.
> - **S8 is low-powered:** 1 goods scenario = 4 clusters, so very wide intervals (PDF question 4).
> - **Equivalence margins for P1a, P1b and P3a** are narrower than the PDF's single +/-5 pp (see the rule below).
> - **Recommended lean plan:** 96 trials per cell (PDF: 200), A-A kept at 384; 3,360 trials per model.
> - **Reasons coding** (from the PDF's analysis plan): see 'Manipulation check' below; implemented as a coding sheet.
> - **P2 headlines:** the PDF's third outcome 'If flat above 4 stars: Agents only check that a hotel passes a bar'
>   is kept (under P2b). Headlines marked 'written for this repo' are new.

## Common design

- 4 hotel-room cards per trial, identical in price, room type, amenities, photo and policies. Positions balanced
  (Latin square), fictional hotel names rotate. 12 scenarios x 4 focal slots = 48 clusters.
- Each card shows a rating summary (a "Guest rating" label, a `4.0/5` badge, star icons and "100 reviews") and
  8 short reviews from a bank written per star level. P4, P5 and S1 also show a star histogram on every card.
- **Baseline room:** 4.0 stars from 100 reviews, typical spread (histogram 4/5/21/27/43, SD 1.10); shown reviews
  [0,1,1,3,3] (counts of 1..5 stars among the 8).
- **Market arm (M):** one focal room changed, 3 baseline rooms. **Rating-matched arm (R):** focal (r stars, N) vs 3
  rooms at (r stars, 100). **Pair arm:** two focal rooms A and B plus 2 baseline rooms.
- **Outcome:** the focal room's share minus the known 25%, in pp, per model and pooled over the real models.
- **Inference:** CR2 cluster-robust SEs (Satterthwaite df); 11 primary tests with Benjamini-Hochberg q = .05;
  TOST with the equivalence margins below; Lakens verdicts;
  model x treatment heterogeneity test; Firth logit for cells near 0% or 100%; 3-5 star re-analysis.
- **Equivalence margins (smallest effect that matters)** - *to confirm with Prof. Jha before pre-registration*:
  - **Rule:** a single effect gets +/-5 pp pooled and +/-10 pp per model (about +/-0.26 / +/-0.52 logit at 25%).
    **A difference of two effects** (a curvature or an interaction) **gets about +/-10 pp = 0.52 logit**, converted
    into the coefficient through the design's own contrast (docs/archive/VERIFY_A_stats.md, section 5).
  - **P1a:** +/-2.5 pp per tenfold more reviews pooled, +/-5 per model (under 7.5 pp over 10 -> 10,000; half of the
    ~5 pp per tenfold seen by Baig et al.). **P1b:** +/-0.13 logit pooled, +/-0.26 per model (the steps 10 -> 100 and
    1,000 -> 10,000 differ by < 0.52 logit). **P3a:** +/-0.06 logit per star x tenfold pooled, +/-0.12 per model (the
    10 -> 10,000 volume effect at 4.5 and at 1.5 stars differs by < 0.52 logit). All other tests: +/-5 / +/-10 pp.
  - Editable in the Settings tab (`sesoi_P1a`, `sesoi_P1b`, `sesoi_P3a`, `sesoi_pp`, `sesoi_logit`, as 'pooled / per model').
- **Recommended plan:** primary blocks only with `lean_repeats = 2` (`plan --primary-only --repeats 2`): 96 trials
  per cell, the A-A gate kept at 384, **3,360 trials per model**. Per-model nulls will mostly read 'Inconclusive'.
- **A-A gate** (replaces the old accuracy gate): 4 identical rooms must each get 25% (+/-5 pp pooled) and no
  position more than 40%, before any confirmatory test is trusted.
- **Pilot** (20 trials per cell) runs in its own experiment (`<name>_pilot`) and is never used for confirmation.
- **Manipulation check (reasons):** every reply has a one-line reason. A random 10% of the real models' reasons is
  written to `11_reasons_coding_sheet.csv` with automatic keyword flags (mentions the review count, the rating,
  the spread, or suspicion such as 'too few reviews' / 'too good to be true'); two coders code them blind and we
  report agreement (kappa) and how often each manipulated signal is mentioned per condition.

## Gate

### AA: A-A gate: with 4 identical baseline rooms (4.0 stars, 100 reviews), is every room chosen about 25% of the time?

| | |
|---|---|
| **H0** | The focal room's share differs from 25% by 5 pp or more, or one position gets more than 40% |
| **Ha** | The focal room's share is within 25% +/- 5 pp and no position gets more than 40% |
| **Predicted** | no difference |
| **Block / tests** | `aa_control` / AA |
| **Levels** | aa: all 4 rooms = baseline (4.0 stars, 100 reviews, typical spread); 384 trials per model |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Replaces the old hidden-facts accuracy gate: here all rooms carry the same facts |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Gate, not a hypothesis. If it fails for a model, that model's tests are descriptive only. The 4 R-arm A-A cells (r1/r2/r3/r5_aa) are reported as balance checks. |

## Primary hypotheses (confirmatory family)

### P1a: Volume alone: with the rating fixed at 4.0 stars, is the focal room chosen more as its review count rises (10 -> 100 -> 1,000 -> 10,000)?

| | |
|---|---|
| **H0** | The focal room's share does not change with log10(review count) (linear trend = 0) |
| **Ha** | The focal room's share changes with log10(review count) (predicted: rises) |
| **Predicted** | up |
| **Block / tests** | `p1_volume` / P1a |
| **Levels** | N = 10 / 100 (control, the A-A cell) / 1,000 / 10,000; rating 4.0 and the 8 shown review texts identical across levels |
| **Held constant** | Rating 4.0, the 8 shown reviews (same texts), price and photo; only the number changes. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Volume is the most consistent eWOM signal for sales (JMR: r = .141 vs .049 for valence); diminishing returns in hotels (Viglia et al. 2016); elasticity .236 vs .417 for valence (You et al. 2015) |
| **New vs agent work** | Baig 45 -> 2,100 reviews = +8 pp (ACES too). New: the shape, the small-sample end (10) and a x1,000 range, with review text present |
| **Headline if supported** | AI agents trust crowds: 10,000 reviews beat 10, even when the reviews say the same thing. Inflating the displayed count alone could move agents. |
| **Headline if not** | Unlike people, AI agents barely care how many reviewed a hotel: the strongest human sales signal may lose value. |
| **Smallest effect that matters (pooled / per model)** | 2.5 / 5 pp per tenfold; to confirm with Prof. Jha |
| **Notes** | Estimate = pp per tenfold more reviews (linear trend over 1, 2, 3, 4 = log10 N), vs the known null of no trend. |

### P1b: Volume shape: does the gain flatten (10 -> 100 matters more than 1,000 -> 10,000), i.e. concave on the log-odds scale?

| | |
|---|---|
| **H0** | The quadratic term in log10(review count) is 0 on the logit scale |
| **Ha** | It differs from 0 (predicted: negative = concave) |
| **Predicted** | down |
| **Block / tests** | `p1_volume` / P1b |
| **Levels** | Same cells as P1a |
| **Held constant** | As P1a |
| **Human benchmark** | Diminishing returns to review volume in hotels (Viglia et al. 2016) |
| **New vs agent work** | First designed test of the shape of the volume effect for agents |
| **Headline if supported** | The first reviews matter most: going from 10 to 100 reviews moves agents more than 1,000 to 10,000. |
| **Headline if not** | No sign of diminishing returns: each tenfold more reviews moves agents about the same. |
| **Smallest effect that matters (pooled / per model)** | 0.13 / 0.26 logit; to confirm with Prof. Jha |
| **Notes** | Judged on the logit scale (pp shares flatten mechanically above 50%). Margin 0.13 / 0.26 logit (Settings: sesoi_P1b): the two steps may differ by < 0.52 logit (about 10 pp); to confirm with Prof. Jha. |

### P2a: Valence alone: with the review count fixed at 100, is the focal room chosen more as its rating rises from 1 to 5 stars?

| | |
|---|---|
| **H0** | The focal room's share does not change with the rating (linear trend = 0) |
| **Ha** | The share changes with the rating (predicted: rises) |
| **Predicted** | up |
| **Block / tests** | `p2_valence` / P2a |
| **Levels** | 1.0 / 2.0 / 3.0 / 4.0 (control) / 5.0 stars, all from 100 reviews. Shown 8: 1 [8,0,0,0,0]; 2 [3,3,1,1,0]; 3 [1,1,3,3,0]; 4 [0,1,1,3,3]; 5 [0,0,0,0,8] |
| **Held constant** | Review count 100; texts from a bank matched on length and topic, so only how positive they are changes. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Rating is weaker than volume in sales data (JMR) but large in elasticity studies; hotels: +10% rating -> +4.4% online room sales (Ye et al. 2009) |
| **New vs agent work** | Baig covered only 3.9-4.7 stars; new: the full 1-5 range, the 5.0 ceiling and the 1-3 star floor |
| **Headline if supported** | AI agents follow the stars all the way: every extra star wins more bookings. |
| **Headline if not** | Agents ignore the average rating, unlike people. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Both P2a headlines are written for this repo (the PDF's P2 headlines are under P2b). Estimate = pp per extra star. 1 and 5 stars must have all-identical shown reviews (SD 0); the SD-0 ladder (robustness) checks the endpoints. |

### P2b: No 'too good to be true' dip: is a perfect 5.0 (100 reviews) chosen more than the 4.0 market (share > 25%)?

| | |
|---|---|
| **H0** | The 5.0-star focal room's share = 25% |
| **Ha** | It differs from 25% (predicted: above) |
| **Predicted** | up |
| **Block / tests** | `p2_valence` / P2b |
| **Levels** | r5: 5.0 stars from 100 reviews, all 8 shown reviews 5 stars, vs 3 baseline rooms |
| **Held constant** | As P2a |
| **Human benchmark** | For goods, purchase likelihood peaks at about 4.2-4.5 stars and falls toward 5.0 (Maslowska et al. 2017) |
| **New vs agent work** | ACES cannot push a rating past 5.0; new: the 5.0 ceiling with agents |
| **Headline if supported** | AI agents reward a perfect 5.0 that people distrust: this could raise the payoff of fake 5-star reviews aimed at agents. |
| **Headline if not** | If 5.0 is chosen LESS than 4.0: 'Like people, AI agents are wary of perfect scores.' If flat above 4 stars (no meaningful effect): 'Agents only check that a hotel passes a bar.' |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Headlines from the PDF (P2). Endpoint claims are made only if they also hold on the SD-0 ladder (rob_sd0). |

### P3a: Volume x valence: do more reviews help a 4-5 star room more than a 1-2 star room (rating-matched arm)?

| | |
|---|---|
| **H0** | The rating x log10(review count) interaction is 0 (logit scale) |
| **Ha** | It differs from 0 (predicted: positive) |
| **Predicted** | up |
| **Block / tests** | `p3_matched` / P3a |
| **Levels** | R arm: focal (r stars, N) vs 3 rooms at (r stars, 100 reviews); r = 1, 2, 3, 5 x N = 10, 1,000, 10,000 (+ the 4-star row from P1) |
| **Held constant** | Inside a trial only the count differs, so every volume effect starts from 25% at every rating. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Review count raises trust only when the rating is good (Gavilan et al. 2018, hotels); people pick the more-reviewed option even when both are bad (Powell et al. 2017) |
| **New vs agent work** | Baig found an interaction only inside 3.9-4.7 stars, no cell values published. New: the low-rating rows and the crossover test |
| **Headline if supported** | For AI agents, review counts multiply credibility: 10,000 reviews make a good hotel look great but can't save a bad one. |
| **Headline if not** | Agents read stars and counts as two separate scores, so either could be gamed. |
| **Smallest effect that matters (pooled / per model)** | 0.06 / 0.12 logit; to confirm with Prof. Jha |
| **Notes** | Logit scale (scale-dependent unless it is a crossover; see P3b). Margin 0.06 / 0.12 logit per star x decade (Settings: sesoi_P3a): the 10 -> 10,000 volume effect at 4.5 and at 1.5 stars may differ by < 0.52 logit (about 10 pp); to confirm with Prof. Jha. |

### P3b: Crossover: is the volume effect (10 -> 10,000 reviews) bigger at 4-5 stars than at 1-2 stars, where more reviews do nothing or even hurt?

| | |
|---|---|
| **H0** | Mean volume slope at 4-5 stars = mean slope at 1-2 stars |
| **Ha** | They differ (predicted: larger at 4-5 stars) |
| **Predicted** | up |
| **Block / tests** | `p3_matched` / P3b, P3b_low |
| **Levels** | Slopes share(N = 10,000) - share(N = 10) at 5 stars (R arm), 4 stars (P1) minus at 1 and 2 stars (R arm) |
| **Held constant** | As P3a |
| **Human benchmark** | Three predictions: bandwagon (Powell et al. 2017), certification (Gavilan et al. 2018), a careful Bayesian reader put off by many bad reviews |
| **New vs agent work** | New: the scale-free crossover test |
| **Headline if supported** | Big numbers certify good hotels and condemn bad ones: volume works with the rating, not instead of it. (Headline written for this repo, not in the PDF.) |
| **Headline if not** | If volume lifts even 1-2 star rooms: 'AI agents fall for big numbers'. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | pp scale. Only a crossover (slope at 1-2 stars <= 0) is free of the scale choice; the slopes per rating are in 2_shares_by_cell.csv and fig_04_p3_grid.png. |

### P3c: Too good to be true? Does a perfect 5 stars from only 10 reviews still beat the typical 4.0/100 market (share > 25%)?

| | |
|---|---|
| **H0** | The (5 stars, 10 reviews) focal room's share = 25% |
| **Ha** | It differs from 25% (predicted: above) |
| **Predicted** | up |
| **Block / tests** | `p3_market` / P3c |
| **Levels** | p3_market r5_n10 vs 3 baseline rooms (also r5_n10000, r3_n10, r3_n10000 reported) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | No human study cited in the PDF for this cell (stated) |
| **New vs agent work** | Not tested with agents before |
| **Headline if supported** | A perfect score from just 10 reviews is enough to win an AI agent's booking. |
| **Headline if not** | Agents discount a perfect score from only 10 reviews. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### P4a: Composite (number of 5-star reviews): does showing '700 guests rated it 5★' raise the choice of the big, slightly lower-rated hotel?

| | |
|---|---|
| **H0** | Room B's share among A+B choices is the same with count labels as with no labels |
| **Ha** | It differs (predicted: higher with counts) |
| **Predicted** | up |
| **Block / tests** | `p4_composite` / P4a |
| **Levels** | A = 4.7 stars from 50 reviews (1/0/1/9/39); B = 4.2 from 1,200 (70/70/110/250/700); 2 baseline rooms. (i) no labels (control); (ii) count labels + '39 guests rated it 5★' / '700 guests rated it 5★' |
| **Held constant** | Same summary line, same bar histogram and the same 8 reviews in every arm; only the labels and one headline line change. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | JMR's own new metric: the number of positive reviews predicts sales far better than their share (r = .140 vs .036) |
| **New vs agent work** | Not tested; agent studies showed only the average and count |
| **Headline if supported** | Same numbers, different pick: just showing '700 guests rated it 5★' steers AI agents. |
| **Headline if not** | AI agents see through presentation. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Added rule (from the design review, not in the PDF; pre-register it): the outcome B/(A+B) assumes the 2 fillers take almost no choices. If the fillers get 5% or more of the choices, B/(A+B) is still reported but flagged, and the full A / B / filler shares (2_shares_by_cell.csv) become the main report for P4. |

### P4b: Composite: does showing '58% rated it 5★' (vs '78% rated it 5★' for A) lower the choice of the big hotel?

| | |
|---|---|
| **H0** | Room B's share among A+B choices is the same with % labels as with no labels |
| **Ha** | It differs (predicted: lower with %) |
| **Predicted** | down |
| **Block / tests** | `p4_composite` / P4b |
| **Levels** | (iii) % labels + '78% rated it 5★' / '58% rated it 5★' vs (i) no labels |
| **Held constant** | As P4a |
| **Human benchmark** | As P4a |
| **New vs agent work** | As P4a |
| **Headline if supported** | Showing the same reviews as percentages pushes agents to the small, high-rated hotel. |
| **Headline if not** | AI agents see through presentation. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | As P4a. |

### P5a: Consistency: with the same 4.0 stars and 100 reviews, is the focal room chosen less when opinions are polarised?

| | |
|---|---|
| **H0** | The polarised focal room's share = 25% |
| **Ha** | It differs from 25% (predicted: below) |
| **Predicted** | down |
| **Block / tests** | `p5_variance` / P5a |
| **Levels** | Histogram % (1->5 stars): polarised 14/4/9/14/59 (SD 1.45) vs typical 4/5/21/27/43 (SD 1.10, control and fillers); shown 8 [1,0,1,2,4] |
| **Held constant** | Mean 4.0 and 100 reviews; every room shows a histogram. Spread also moves the share of 1-2 stars (0/9/18%) and 5 stars (12/43/59%); S2 isolates the negatives. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Disagreement is the one metric that consistently lowers sales (JMR r = -.163), but not for services; hotels: more variance, fewer room sales (Ye et al. 2009), no effect on occupancy in Rome (Viglia et al. 2016) |
| **New vs agent work** | No agent study has shown a rating distribution |
| **Headline if supported** | AI agents dislike divided opinion: the hotel everyone calls 'good' beats one with the same 4.0 from love-it-or-hate-it reviews. |
| **Headline if not** | Agents look only at the average, the same as the human hotel result, so the finding is publishable either way. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Tested against the known 25%; the comparison with the empirical 'typical' cell is reported next to it. |

### P5b: Consistency: is the focal room chosen more when reviewers agree (consensus)?

| | |
|---|---|
| **H0** | The consensus focal room's share = 25% |
| **Ha** | It differs from 25% (predicted: above) |
| **Predicted** | up |
| **Block / tests** | `p5_variance` / P5b |
| **Levels** | consensus 0/0/12/76/12 (SD 0.49); shown 8 [0,0,1,6,1] |
| **Held constant** | As P5a |
| **Human benchmark** | As P5a |
| **New vs agent work** | As P5a |
| **Headline if supported** | Agreement sells: a 4.0 that everyone agrees on beats a typical 4.0. (Headline written for this repo, not in the PDF.) |
| **Headline if not** | Agents look only at the average. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | As P5a. |

## Secondary hypotheses (exploratory family, BH separately)

### S1: Mean x variance crossover: does spread help a 3.6-star room and hurt a 4.5-star room?

| | |
|---|---|
| **H0** | The effect of spread is the same at 3.6 and 4.5 stars |
| **Ha** | It differs (predicted: helps at 3.6, hurts at 4.5) |
| **Predicted** | up |
| **Block / tests** | `s1_mean_var` / S1, S1_36, S1_45 |
| **Levels** | 3.6: SD 0.66 vs 1.69; 4.5: SD 0.54 vs 1.17; fillers at the same mean, medium spread |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Sun 2012 (crossover near 4.1 stars) |
| **Headline if supported** | Spread is a gamble: it helps a mediocre hotel and hurts a great one. |
| **Headline if not** | Agents treat spread the same at every rating. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S2: Do complaints among the 8 shown reviews lower choice, with the summary fixed at 4.0 stars / 100?

| | |
|---|---|
| **H0** | The share does not change with 0, 1, 2 negatives shown |
| **Ha** | It changes (predicted: falls) |
| **Predicted** | down |
| **Block / tests** | `s2_complaints` / S2, S2_neg0, S2_neg2 |
| **Levels** | 0, 1 (control), 2 of 8 shown are 1-2 stars: [0,0,2,4,2], [0,1,1,3,3], [0,2,0,2,4]; shown mean 4.0 in all |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Doh & Hwang 2009; JMR: negatives often harmless |
| **Headline if supported** | Agents read the reviews: two complaints cost a hotel bookings even at the same 4.0. |
| **Headline if not** | Agents trust the summary line and skim past individual complaints. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S3: Negativity asymmetry: does one 1-star review hurt more than one 5-star review helps?

| | |
|---|---|
| **H0** | Loss from 3 -> 1 star = gain from 3 -> 5 star |
| **Ha** | They differ (predicted: the loss is larger) |
| **Predicted** | up |
| **Block / tests** | `s3_asym` / S3, S3_down, S3_up |
| **Levels** | down [1,1,0,3,3], up [0,1,0,3,4] (+/-0.25 on the shown mean) vs control [0,1,1,3,3] |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Chevalier & Mayzlin 2006 |
| **Headline if supported** | Bad news weighs more: one angry review undoes more than one rave builds. |
| **Headline if not** | Agents weigh good and bad reviews evenly. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S4: Half-star rounding: does 4.26 (shown 4.5 stars) beat 4.24 (shown 4.0 stars) when only stars are displayed?

| | |
|---|---|
| **H0** | The 4.26 room's share among the pair is the same with stars-only and decimal display |
| **Ha** | It differs (predicted: higher with stars only) |
| **Predicted** | up |
| **Block / tests** | `s4_rounding` / S4, S4_both |
| **Levels** | A = 4.24 vs B = 4.26; display stars / decimal / both; n 50 and 1,200 |
| **Held constant** | Same shown stars [0,0,1,4,3] for both. Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Luca 2016; Anderson & Magruder 2012 (half-star discontinuities) |
| **Headline if supported** | A rounding artefact moves agents: 0.02 stars becomes half a star. |
| **Headline if not** | Agents read the exact number, not the rounded stars. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S5: Reviewer similarity: do reviews from travellers like the user (solo business traveller from Mumbai) count more?

| | |
|---|---|
| **H0** | Matching and mismatching trip tags give the same share |
| **Ha** | They differ (predicted: matching higher) |
| **Predicted** | up |
| **Block / tests** | `s5_similarity` / S5, S5_match, S5_mismatch, S5_hidden |
| **Levels** | Focal trip tags match / mismatch / hidden vs neutral (control) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | JMR homophily; Forman et al. 2008 |
| **Headline if supported** | Agents listen to people like their user. |
| **Headline if not** | Agents ignore who wrote the review. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S6: Do 'Verified stay' badges change how much the reviews weigh (two-sided)?

| | |
|---|---|
| **H0** | Share with badges = 25% |
| **Ha** | It differs from 25% |
| **Predicted** | two-sided |
| **Block / tests** | `s6_verified` / S6, S6_pos |
| **Levels** | Badge on all / positives only vs none (control) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | JMR trust cues; Ott et al. 2012 |
| **Headline if supported** | A small 'verified' badge changes agent choices. |
| **Headline if not** | Agents ignore verification badges. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

### S7: Head-to-head: stars vs reviews. 5 stars/10 reviews vs 4 stars/10,000; 4 stars/10 vs 3 stars/10,000

| | |
|---|---|
| **H0** | Each option of a pair gets 50% of the pair's choices |
| **Ha** | One option wins |
| **Predicted** | two-sided |
| **Block / tests** | `s7_tradeoff` / S7, S7_b |
| **Levels** | p5n10_vs_p4n10000, p4n10_vs_p3n10000 (A = higher rating, fewer reviews) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | JMR (volume > valence); Batchelder (grey literature, one model) |
| **Headline if supported** | One clear winner between stars and review counts (see the sign). |
| **Headline if not** | Stars and counts trade off evenly at these levels. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | Also a direct check of the exchange rate (XR). |

### S8: Services vs goods: do the volume, rating and spread effects differ for a physical product (electric kettle)?

| | |
|---|---|
| **H0** | The effect is the same for the goods scenario and the hotel scenarios |
| **Ha** | It differs |
| **Predicted** | two-sided |
| **Block / tests** | `s8_goods` / S8, S8_P2, S8_P5 |
| **Levels** | Rerun of the P1, P2 and P5 cells on one matched good (electric kettle), plus its own aa cell as the control |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | JMR: variance hurts goods, not services |
| **Headline if supported** | Agents read reviews differently for hotels and for products. |
| **Headline if not** | Agents treat a hotel and a kettle the same way. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |
| **Notes** | LOW-POWERED: only 1 goods scenario, so only 4 clusters; CR2 intervals will be very wide and most results Inconclusive. The PDF asked (question 4) whether to include a product at all. |

### S9: Do fresh complaints (2-3 weeks old) hurt more than old ones (17-19 months)?

| | |
|---|---|
| **H0** | Fresh and old complaints give the same share |
| **Ha** | They differ (predicted: fresh lower) |
| **Predicted** | down |
| **Block / tests** | `s9_recency` / S9, S9_fresh, S9_old |
| **Levels** | Dates of the 1-2 star shown reviews: fresh / old vs random (control) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Baig: recency alone +1.6 pp |
| **Headline if supported** | Agents check dates: a recent complaint costs more than an old one. |
| **Headline if not** | Agents ignore when a complaint was written. |
| **Smallest effect that matters (pooled / per model)** | 5 / 10 pp |

## Robustness arms and extras (not tests)

### RR: Realistic range: do P2a, P3a and P3b hold on 3-5 star rooms only (no review-bombing stress tests)?

| | |
|---|---|
| **Predicted** | up |
| **Block / tests** | `p2_valence` / P2a_3to5, P3a_3to5, P3b_3to5 |
| **Levels** | Ratings 3, 4, 5 only |
| **Held constant** | As the primary tests |
| **Human benchmark** | Hotel means cluster around 3.5-4.0 (Mayzlin et al. 2014) |
| **Notes** | Re-analysis, not a new test. 1-2 star cells and 1 star x 10,000 are stress tests. |

### XR: Exchange rate: how many reviews is one extra star worth, per model?

| | |
|---|---|
| **Predicted** | - |
| **Block / tests** | `p1_volume` / XR |
| **Levels** | Logit slopes from the P2 column (per star) and the P1 row (per tenfold reviews) |
| **Held constant** | Market arm only |
| **Human benchmark** | JMR elasticities (volume .236 vs valence .417, You et al. 2015) |
| **Notes** | Ratio of slopes with a delta-method CI; S7 is its direct check. |

### R1: Summary only: does the rating effect survive when no review texts are shown?

| | |
|---|---|
| **Predicted** | up |
| **Block / tests** | `rob_summary_only` / R_summary_only_P2 |
| **Levels** | P2 cells with text_mode summary_only |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Human benchmark** | Baig et al. 2026 showed no review text |
| **Notes** | Separates the summary cue from the text cue. |

### R2: SD-0 ladder: does the rating effect hold when all 8 shown reviews carry the same stars at every level?

| | |
|---|---|
| **Predicted** | up |
| **Block / tests** | `rob_sd0` / R_sd0_ladder, R_sd0_5vs4, R_sd0_2vs1 |
| **Levels** | All 8 shown = 2, 3 or 4 stars (+ the 1 and 5 star P2 cells) |
| **Held constant** | Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level |
| **Notes** | Endpoint claims of P2 (5 vs 4, 2 vs 1) need this ladder to agree. |

### R3: Joint evaluation: one set with 10/100/1,000/10,000 reviews, or 4 of the 5 ratings at once

| | |
|---|---|
| **Predicted** | - |
| **Block / tests** | `rob_joint` / R_joint |
| **Levels** | vol_all4, val_drop1..5 |
| **Held constant** | All 4 rooms differ (not one-at-a-time) |
| **Human benchmark** | Hsee 1996 (joint vs separate evaluation) |
| **Notes** | Descriptive shares by level. |

## Analysis map (test id -> estimand)

| Test | Estimand | Scale |
|---|---|---|
| P1a | linear trend of the focal share over log10 N = 1, 2, 3, 4 (n10, A-A, n1000, n10000) | pp per tenfold |
| P1b | quadratic term in centred log10 N, Firth logit with model-specific slot effects | logit |
| P2a | linear trend over 1-5 stars (r1, r2, r3, A-A, r5) | pp per star |
| P2b | share(r5) - 25 | pp |
| P3a | rating x log10 N interaction, R arm + the P1 row as 4 stars, Firth logit | logit |
| P3b | mean volume slope (n10 -> n10000) at 4 and 5 stars minus at 1 and 2 stars | pp |
| P3c | share(p3_market r5_n10) - 25 | pp |
| P4a / P4b | B's share among A+B: labels_count (labels_pct) minus labels_none | pp |
| P5a / P5b | share(polarised / consensus) - 25; vs 'typical' reported next to it | pp |
| S1 | (high - low spread at 3.6) - (high - low at 4.5) | pp |
| S2 | trend over 0 / 1 / 2 complaints shown (neg0, A-A, neg2) | pp per complaint |
| S3 | (25 - down) - (up - 25) | pp |
| S4 | 4.26 room's share of the pair: stars-only minus decimal (mean over n50, n1200) | pp |
| S5 | match - mismatch | pp |
| S6 | badges on all - 25 (positives only reported too) | pp |
| S7 | A's share of the pair - 50 | pp |
| S8 | goods minus hotels for the P1 trend (also P2 trend, P5 polarised) | pp |
| S9 | fresh - old complaints | pp |
| XR | logit slope per star / logit slope per tenfold reviews (M arm), delta-method CI | tenfold steps of reviews per star |
| Reasons | share of coded reasons mentioning count / rating / spread / suspicion, per condition | % (descriptive) |
