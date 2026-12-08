# Draft v3 — Hypotheses: eWOM metrics and AI shopping agents (hotel rooms)

## Core design (same for every hypothesis)
- 4 hotel-room cards per trial; positions shuffled (Latin square). Price, room type, amenities, photo identical; fictional hotel names rotate.
- Each card: summary line "Guest rating X.X/5 · N reviews" (+ star icons) and 8 short reviews (stars, date, text). P4 and P5 also show a star histogram on every card.
- **Focal-vs-baseline design:** in every cell ONE focal room is changed; the other 3 rooms are baseline fillers. Baseline = **4.0★ from 100 reviews, typical spread** (100 is close to the TripAdvisor average of ~120 reviews per hotel; 3.95 is the Expedia mean rating; Mayzlin et al. 2014).
- Primary outcome: focal room's choice share. If the focal room equals the baseline, share should be 25% (control / A-A check). Effect = focal share − control share, in percentage points (pp), per model and pooled; conditional logit with position and name fixed effects, clustered by scenario × focal slot.
- Baseline shown 8 reviews = [1★..5★ counts] [0,1,1,3,3] (mean 4.0, SD 1.0). Review texts are drawn from a bank written per star level on the same topics (cleanliness, staff, location, noise, breakfast) so star and text agree.
- Models: open-weight panel, 3 families × 2 sizes (≈7–9B and 30B+), temperature 1.0 (0.0 robustness), one main prompt + two neutral paraphrases. 200 trials per cell per model (≈ ±6–7 pp 95% CI at 25–50%).
- Inference: Benjamini–Hochberg across the primary family; for every primary contrast also an equivalence test (TOST, smallest effect of interest ±5 pp pooled across models) so a "no effect" result is a real finding.

## PRIMARY hypotheses (confirmatory family)

### P1 — Volume alone (number of reviews)
- Ha: holding rating at 4.0★, the focal room's share rises with its review count, with diminishing returns (concave in log N). H0: share does not change with N.
- Levels: N = 10 / 100 (control) / 1,000 / 10,000. Rating 4.0★ and the 8 shown reviews are IDENTICAL across levels: only the number changes.
- Contrasts: 10 vs 100; 1,000 vs 100; 10,000 vs 100; curvature (10→100 step vs 1,000→10,000 step).
- Human benchmark: volume is the most consistent eWOM signal (JMR r = .141; cumulative volume strongest across platforms & products; bandwagon effect). Volume elasticity .236 (You et al. 2015). Diminishing returns in hotels (Viglia et al. 2016). Agents: Baig 45→2,100 = +8.3 pp (45→420 = +2.3 pp) at 3 levels; ACES log-linear.
- New: first agent test of 10 and 10,000 (×1,000 range), with review text present, on 7B–30B+ open-weight models.
- If supported: agents are swayed by review counts → buying or inflating reviews pays off with agents. If not: agents ignore popularity, unlike humans (JMR: volume is the most consistent human signal).

### P2 — Valence alone (average rating)
- Ha: holding N at 100, the focal room's share rises with its rating 1→5, and agents do NOT show the human "too good to be true" dip at 5.0. H0: no change.
- Levels: 1.0 / 2.0 / 3.0 / 4.0 (control) / 5.0★, N = 100 for all. Shown 8 reviews consistent with the mean: 1★ [8,0,0,0,0]; 2★ [3,3,1,1,0]; 3★ [1,1,3,3,0]; 4★ [0,1,1,3,3]; 5★ [0,0,0,0,8]. SD = 1.0 at 2–4★; 1★ and 5★ must have SD 0 (all reviews identical) — noted as a design limit.
- Contrasts: each level vs 4.0; shape (linear vs step vs peak).
- Human benchmark: valence is weaker and less consistent than volume in sales data (JMR r = .049 average rating .075); but larger in elasticity meta-analyses (You et al. 2015: .417; Floyd et al. 2014: .69). Hotels: +10% rating → +4.4% online room sales (Ye et al. 2009). Purchase likelihood peaks at about 4.2–4.5★ and falls toward 5.0 (Maslowska et al. 2017). Agents: Baig 3.9→4.7 = +31.7 pp; Cherep et al.: rating response "nearly binary".
- New: full 1–5 range including the 5.0 ceiling and the 1–2★ floor; Baig only 3.9–4.7.
- If supported: perfect scores win → strong incentive for fake 5★ reviews aimed at agents. If agents dip at 5.0 like humans: they are sceptical of perfection.

### P3 — Volume and valence together (interaction)
- Ha: the volume effect depends on the rating: more reviews help a well-rated room (4–5★) and hurt or do nothing for a poorly rated room (1–2★) — volume "certifies" the rating. H0: effects add (no interaction).
- Levels: full 4 × 5 grid (N 10/100/1,000/10,000 × rating 1–5) = 20 focal cells vs baseline fillers. The P1 row (rating 4.0) and P2 column (N 100) are part of this grid, so P1 and P2 are estimated from their own cells and P3 from the whole grid.
- Test: N × rating interaction in the conditional logit (log-odds scale, so floor/ceiling at 1★ and 5★ does not fake an interaction); planned contrasts: volume effect (10 vs 10,000) at 5★, 4★, 3★, 2★.
- Planned single contrast "too good to be true": 5.0★ from 10 reviews vs 4.0★ from 100 (control).
- Human benchmark: Gavilán et al. 2018 (hotels: review count raises trust only when rating is high); Chen et al. 2011; Baig: rating effect grows with volume (Wald 178.3) but no cell values published.
- Exchange rate: from the grid we compute how many reviews one extra star is worth for each model.
- If supported: agents use reviews like a careful human (count = confidence). If not: they treat the two cues separately and can be gamed on either.

### P4 — Composite valence–volume (count of 5★ reviews)
- Ha: showing the absolute number of 5★ reviews raises the choice of a high-volume, lower-rated room, compared with showing the average; showing the 5★ percentage lowers it. H0: display does not matter.
- Two focal rooms (same 2 fillers at baseline): A = 4.7★ from 40 reviews (histogram 1/0/1/7/31), B = 4.2★ from 1,200 (70/70/110/250/700). Same information, 3 displays: (i) average + count (control); (ii) "31 vs 700 guests rated 5★" + histogram in counts; (iii) "78% vs 58% rated 5★" + histogram in %.
- Outcome: share of B among A+B choices, display (ii) vs (i), (iii) vs (i).
- Human benchmark: JMR's new metric: positive volume (number of positive reviews) r = .140 vs positive valence (share) r = .036; mixing them reversed earlier conclusions.
- New: not tested with agents (they only saw average + count).
- If supported: platforms can steer agents just by how they display the same numbers.

### P5 — Consistency (variance) alone
- Ha: with the same 4.0★ average and 100 reviews, the focal room is chosen more when reviewers agree and less when opinions are polarised. H0: spread does not matter.
- Levels (histogram %, 1★..5★; all mean 4.0): consensus 0/0/12/76/12 (SD 0.49); typical 4/5/21/27/43 (SD 1.10, control, also on fillers); polarised 14/4/9/14/59 (SD 1.45). Shown 8 reviews follow the shape: [0,0,1,6,1] (SD 0.5); [0,1,1,3,3] (SD 1.0); [1,0,1,2,4] (SD 1.32), all mean 4.0. Real hotel within-property SD ≈ 1.0–1.2 (Viglia et al. 2016).
- Human benchmark: variability is the one metric that consistently lowers sales (JMR r = −.163), but not significant for services — open question for hotels; Ye et al. 2009: +10% variance → −2.8% sales; Sun 2012.
- New: no agent study has shown a rating distribution.
- Note: % of 1–2★ and 5★ move with SD; reported. Extends the dropped "few strong complaints vs mixed" idea from texts to the platform's histogram.

## SECONDARY hypotheses (exploratory family, BH separately)
- S1 Mean × variance crossover (Sun 2012): spread helps at 3.0★ and hurts at 5.0? — use 3.6★ vs 4.5★ (low SD 0/5/35/55/5 vs high 25/5/5/15/50; 4.5: 0/0/2/46/52 vs 8/2/2/8/80).
- S2 Negative reviews in the shown 8: summary fixed at 4.0★/100; 0/1/2/3 of 8 shown are 1–2★.
- S3 Negativity asymmetry: one 3★ → 1★ vs 3★ → 5★ (±0.25 on the 8-review mean).
- S4 Half-star rounding: 4.24 (shown 4.0★) vs 4.26 (shown 4.5★); display stars / exact / both.
- S5 Reviewer similarity: traveller-type tags match / mismatch / hidden vs the user's trip.
- S6 "Verified stay" badge on reviews: all / none / positives only.
- S7 Head-to-head trade-off pairs using the P1/P2 levels: 5★/10 vs 4★/10,000; 4★/10 vs 3★/10,000.
- S8 Services vs goods: rerun P1, P2 on one matched good (JMR: variance and volume behave differently for services).
- S9 Fresh vs old complaints (recency × valence).

## Size
Primary: P1–P3 grid 20 cells + P4 3 + P5 3 = 26 cells (P1 and P2 cells are inside the grid) × 200 trials × 6 models ≈ 31,000 calls. Secondary ≈ 20 more cells.
