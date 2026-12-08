"""Google Sheet "Hotel Review - Agentic Commerce" as the study database.

How data flows
  repo YAML (review_lab/stimuli, SCHEMA.md) --"Push starter data to Sheet"--> the Sheet's user tabs
  the Sheet --(Apps Script web app, or a downloaded .xlsx)--> "Sync" --> runs/_db/snapshot_<sha>/
        stimuli/scenarios/*.yaml, review_bank*.yaml, reviewers.yaml   (exactly the SCHEMA.md format)
        experiment.yaml                                               (repo experiment.yaml + Settings + Blocks)
        tabs.json                                                     (Hypotheses, Settings, Blocks as rows)
  The engine always runs from that frozen snapshot (or from the repo YAML when no snapshot is active).
  The snapshot sha is stored with every trial, so every result can be traced to the exact data.

Tabs
  README, Settings, Hypotheses, Blocks, Scenarios, Hotels, ReviewBank, Reviewers   (you edit)
  Models, Results, Verdicts, Runs                                                  (the Studio writes)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import yaml

from review_lab import CONFIG_DIR, REPO_ROOT, RUNS_DIR, STIMULI_DIR

DB_DIR = RUNS_DIR / "_db"
CURRENT = DB_DIR / "current.json"
LOCAL_SETTINGS = REPO_ROOT / ".review_lab_local.json"   # git-ignored: Sheet URL + token live here
SHEET_NAME = "Hotel Review - Agentic Commerce"
EXPECTED_SCRIPT_VERSION = 6          # must equal VERSION in apps_script/Code.gs (tested)
SHEET_URL = "https://docs.google.com/spreadsheets/d/1Fkwgg0XCMWEyFA05XjI0dLxh_SQRov3DlxPLG0YZwj4"

ALL_TABS = ["README", "Settings", "Hypotheses", "Blocks", "Scenarios", "Hotels", "ReviewBank", "Reviewers",
            "Models", "Summary", "Verdicts", "Results", "Runs"]
USER_TABS = ["Settings", "Hypotheses", "Blocks", "Scenarios", "Hotels", "ReviewBank", "Reviewers"]
WRITE_TABS = ("Results", "Verdicts", "Summary", "Runs", "Models")

# ============================================================================== Hypotheses tab
HYPOTHESIS_COLUMNS = ["hypothesis_id", "enabled", "family", "block", "tests", "question", "H0", "Ha", "predicted",
                      "levels", "held_constant", "human_benchmark", "new_vs_agent_work", "headline_if_supported",
                      "headline_if_not", "sesoi", "notes"]

_HELD = ("Price, room type, amenities, photo and policies identical for all 4 rooms; positions balanced (Latin square); "
         "hotel names rotate; the same review texts per slot in every cell (paired), drawn from one bank per star level")

HYPOTHESES: list[dict[str, Any]] = [
    dict(hypothesis_id="AA", family="gate", block="aa_control", tests="AA",
         question="A-A gate: with 4 identical baseline rooms (4.0 stars, 100 reviews), is every room chosen about 25% of the time?",
         H0="The focal room's share differs from 25% by 5 pp or more, or one position gets more than 40%",
         Ha="The focal room's share is within 25% +/- 5 pp and no position gets more than 40%",
         predicted="0", levels="aa: all 4 rooms = baseline (4.0 stars, 100 reviews, typical spread); 384 trials per model",
         held_constant=_HELD, human_benchmark="Replaces the old hidden-facts accuracy gate: here all rooms carry the same facts",
         sesoi="5 / 10", headline_if_supported="", headline_if_not="",
         notes="Gate, not a hypothesis. If it fails for a model, that model's tests are descriptive only. The 4 R-arm A-A cells (r1/r2/r3/r5_aa) are reported as balance checks."),
    # ---------------------------------------------------------------- P1 volume
    dict(hypothesis_id="P1a", family="primary", block="p1_volume", tests="P1a",
         question="Volume alone: with the rating fixed at 4.0 stars, is the focal room chosen more as its review count rises (10 -> 100 -> 1,000 -> 10,000)?",
         H0="The focal room's share does not change with log10(review count) (linear trend = 0)",
         Ha="The focal room's share changes with log10(review count) (predicted: rises)", predicted="+",
         levels="N = 10 / 100 (control, the A-A cell) / 1,000 / 10,000; rating 4.0 and the 8 shown review texts identical across levels",
         held_constant="Rating 4.0, the 8 shown reviews (same texts), price and photo; only the number changes. " + _HELD,
         human_benchmark="Volume is the most consistent eWOM signal for sales (JMR: r = .141 vs .049 for valence); diminishing returns in hotels (Viglia et al. 2016); elasticity .236 vs .417 for valence (You et al. 2015)",
         new_vs_agent_work="Baig 45 -> 2,100 reviews = +8 pp (ACES too). New: the shape, the small-sample end (10) and a x1,000 range, with review text present",
         headline_if_supported="AI agents trust crowds: 10,000 reviews beat 10, even when the reviews say the same thing. Inflating the displayed count alone could move agents.",
         headline_if_not="Unlike people, AI agents barely care how many reviewed a hotel: the strongest human sales signal may lose value.",
         sesoi="2.5 / 5", notes="Estimate = pp per tenfold more reviews (linear trend over 1, 2, 3, 4 = log10 N), vs the known null of no trend."),
    dict(hypothesis_id="P1b", family="primary", block="p1_volume", tests="P1b",
         question="Volume shape: does the gain flatten (10 -> 100 matters more than 1,000 -> 10,000), i.e. concave on the log-odds scale?",
         H0="The quadratic term in log10(review count) is 0 on the logit scale", Ha="It differs from 0 (predicted: negative = concave)",
         predicted="-", levels="Same cells as P1a", held_constant="As P1a",
         human_benchmark="Diminishing returns to review volume in hotels (Viglia et al. 2016)",
         new_vs_agent_work="First designed test of the shape of the volume effect for agents",
         headline_if_supported="The first reviews matter most: going from 10 to 100 reviews moves agents more than 1,000 to 10,000.",
         headline_if_not="No sign of diminishing returns: each tenfold more reviews moves agents about the same.",
         sesoi="0.13 / 0.26", notes="Judged on the logit scale (pp shares flatten mechanically above 50%). Margin 0.13 / 0.26 logit (Settings: sesoi_P1b): the two steps may differ by < 0.52 logit (about 10 pp); to confirm with Prof. Jha."),
    # ---------------------------------------------------------------- P2 valence
    dict(hypothesis_id="P2a", family="primary", block="p2_valence", tests="P2a",
         question="Valence alone: with the review count fixed at 100, is the focal room chosen more as its rating rises from 1 to 5 stars?",
         H0="The focal room's share does not change with the rating (linear trend = 0)",
         Ha="The share changes with the rating (predicted: rises)", predicted="+",
         levels="1.0 / 2.0 / 3.0 / 4.0 (control) / 5.0 stars, all from 100 reviews. Shown 8: 1 [8,0,0,0,0]; 2 [3,3,1,1,0]; 3 [1,1,3,3,0]; 4 [0,1,1,3,3]; 5 [0,0,0,0,8]",
         held_constant="Review count 100; texts from a bank matched on length and topic, so only how positive they are changes. " + _HELD,
         human_benchmark="Rating is weaker than volume in sales data (JMR) but large in elasticity studies; hotels: +10% rating -> +4.4% online room sales (Ye et al. 2009)",
         new_vs_agent_work="Baig covered only 3.9-4.7 stars; new: the full 1-5 range, the 5.0 ceiling and the 1-3 star floor",
         headline_if_supported="AI agents follow the stars all the way: every extra star wins more bookings.",
         headline_if_not="Agents ignore the average rating, unlike people.",
         sesoi="5 / 10", notes="Both P2a headlines are written for this repo (the PDF's P2 headlines are under P2b). Estimate = pp per extra star. 1 and 5 stars must have all-identical shown reviews (SD 0); the SD-0 ladder (robustness) checks the endpoints."),
    dict(hypothesis_id="P2b", family="primary", block="p2_valence", tests="P2b",
         question="No 'too good to be true' dip: is a perfect 5.0 (100 reviews) chosen more than the 4.0 market (share > 25%)?",
         H0="The 5.0-star focal room's share = 25%", Ha="It differs from 25% (predicted: above)", predicted="+",
         levels="r5: 5.0 stars from 100 reviews, all 8 shown reviews 5 stars, vs 3 baseline rooms",
         held_constant="As P2a",
         human_benchmark="For goods, purchase likelihood peaks at about 4.2-4.5 stars and falls toward 5.0 (Maslowska et al. 2017)",
         new_vs_agent_work="ACES cannot push a rating past 5.0; new: the 5.0 ceiling with agents",
         headline_if_supported="AI agents reward a perfect 5.0 that people distrust: this could raise the payoff of fake 5-star reviews aimed at agents.",
         headline_if_not="If 5.0 is chosen LESS than 4.0: 'Like people, AI agents are wary of perfect scores.' If flat above 4 stars (no meaningful effect): 'Agents only check that a hotel passes a bar.'",
         sesoi="5 / 10", notes="Headlines from the PDF (P2). Endpoint claims are made only if they also hold on the SD-0 ladder (rob_sd0)."),
    # ---------------------------------------------------------------- P3 volume x valence
    dict(hypothesis_id="P3a", family="primary", block="p3_matched", tests="P3a",
         question="Volume x valence: do more reviews help a 4-5 star room more than a 1-2 star room (rating-matched arm)?",
         H0="The rating x log10(review count) interaction is 0 (logit scale)", Ha="It differs from 0 (predicted: positive)",
         predicted="+", levels="R arm: focal (r stars, N) vs 3 rooms at (r stars, 100 reviews); r = 1, 2, 3, 5 x N = 10, 1,000, 10,000 (+ the 4-star row from P1)",
         held_constant="Inside a trial only the count differs, so every volume effect starts from 25% at every rating. " + _HELD,
         human_benchmark="Review count raises trust only when the rating is good (Gavilan et al. 2018, hotels); people pick the more-reviewed option even when both are bad (Powell et al. 2017)",
         new_vs_agent_work="Baig found an interaction only inside 3.9-4.7 stars, no cell values published. New: the low-rating rows and the crossover test",
         headline_if_supported="For AI agents, review counts multiply credibility: 10,000 reviews make a good hotel look great but can't save a bad one.",
         headline_if_not="Agents read stars and counts as two separate scores, so either could be gamed.",
         sesoi="0.06 / 0.12", notes="Logit scale (scale-dependent unless it is a crossover; see P3b). Margin 0.06 / 0.12 logit per star x decade (Settings: sesoi_P3a): the 10 -> 10,000 volume effect at 4.5 and at 1.5 stars may differ by < 0.52 logit (about 10 pp); to confirm with Prof. Jha."),
    dict(hypothesis_id="P3b", family="primary", block="p3_matched", tests="P3b, P3b_low",
         question="Crossover: is the volume effect (10 -> 10,000 reviews) bigger at 4-5 stars than at 1-2 stars, where more reviews do nothing or even hurt?",
         H0="Mean volume slope at 4-5 stars = mean slope at 1-2 stars", Ha="They differ (predicted: larger at 4-5 stars)",
         predicted="+", levels="Slopes share(N = 10,000) - share(N = 10) at 5 stars (R arm), 4 stars (P1) minus at 1 and 2 stars (R arm)",
         held_constant="As P3a",
         human_benchmark="Three predictions: bandwagon (Powell et al. 2017), certification (Gavilan et al. 2018), a careful Bayesian reader put off by many bad reviews",
         new_vs_agent_work="New: the scale-free crossover test",
         headline_if_supported="Big numbers certify good hotels and condemn bad ones: volume works with the rating, not instead of it. (Headline written for this repo, not in the PDF.)",
         headline_if_not="If volume lifts even 1-2 star rooms: 'AI agents fall for big numbers'.",
         sesoi="5 / 10", notes="pp scale. Only a crossover (slope at 1-2 stars <= 0) is free of the scale choice; the slopes per rating are in 2_shares_by_cell.csv and fig_04_p3_grid.png."),
    dict(hypothesis_id="P3c", family="primary", block="p3_market", tests="P3c",
         question="Too good to be true? Does a perfect 5 stars from only 10 reviews still beat the typical 4.0/100 market (share > 25%)?",
         H0="The (5 stars, 10 reviews) focal room's share = 25%", Ha="It differs from 25% (predicted: above)", predicted="+",
         levels="p3_market r5_n10 vs 3 baseline rooms (also r5_n10000, r3_n10, r3_n10000 reported)",
         held_constant=_HELD, human_benchmark="No human study cited in the PDF for this cell (stated)",
         new_vs_agent_work="Not tested with agents before",
         headline_if_supported="A perfect score from just 10 reviews is enough to win an AI agent's booking.",
         headline_if_not="Agents discount a perfect score from only 10 reviews.", sesoi="5 / 10", notes=""),
    # ---------------------------------------------------------------- P4 composite
    dict(hypothesis_id="P4a", family="primary", block="p4_composite", tests="P4a",
         question="Composite (number of 5-star reviews): does showing '700 guests rated it 5★' raise the choice of the big, slightly lower-rated hotel?",
         H0="Room B's share among A+B choices is the same with count labels as with no labels",
         Ha="It differs (predicted: higher with counts)", predicted="+",
         levels="A = 4.7 stars from 50 reviews (1/0/1/9/39); B = 4.2 from 1,200 (70/70/110/250/700); 2 baseline rooms. (i) no labels (control); (ii) count labels + '39 guests rated it 5★' / '700 guests rated it 5★'",
         held_constant="Same summary line, same bar histogram and the same 8 reviews in every arm; only the labels and one headline line change. " + _HELD,
         human_benchmark="JMR's own new metric: the number of positive reviews predicts sales far better than their share (r = .140 vs .036)",
         new_vs_agent_work="Not tested; agent studies showed only the average and count",
         headline_if_supported="Same numbers, different pick: just showing '700 guests rated it 5★' steers AI agents.",
         headline_if_not="AI agents see through presentation.", sesoi="5 / 10",
         notes="Added rule (from the design review, not in the PDF; pre-register it): the outcome B/(A+B) assumes the 2 fillers take almost no choices. If the fillers get 5% or more of the choices, B/(A+B) is still reported but flagged, and the full A / B / filler shares (2_shares_by_cell.csv) become the main report for P4."),
    dict(hypothesis_id="P4b", family="primary", block="p4_composite", tests="P4b",
         question="Composite: does showing '58% rated it 5★' (vs '78% rated it 5★' for A) lower the choice of the big hotel?",
         H0="Room B's share among A+B choices is the same with % labels as with no labels",
         Ha="It differs (predicted: lower with %)", predicted="-",
         levels="(iii) % labels + '78% rated it 5★' / '58% rated it 5★' vs (i) no labels",
         held_constant="As P4a", human_benchmark="As P4a", new_vs_agent_work="As P4a",
         headline_if_supported="Showing the same reviews as percentages pushes agents to the small, high-rated hotel.",
         headline_if_not="AI agents see through presentation.", sesoi="5 / 10", notes="As P4a."),
    # ---------------------------------------------------------------- P5 consistency
    dict(hypothesis_id="P5a", family="primary", block="p5_variance", tests="P5a",
         question="Consistency: with the same 4.0 stars and 100 reviews, is the focal room chosen less when opinions are polarised?",
         H0="The polarised focal room's share = 25%", Ha="It differs from 25% (predicted: below)", predicted="-",
         levels="Histogram % (1->5 stars): polarised 14/4/9/14/59 (SD 1.45) vs typical 4/5/21/27/43 (SD 1.10, control and fillers); shown 8 [1,0,1,2,4]",
         held_constant="Mean 4.0 and 100 reviews; every room shows a histogram. Spread also moves the share of 1-2 stars (0/9/18%) and 5 stars (12/43/59%); S2 isolates the negatives. " + _HELD,
         human_benchmark="Disagreement is the one metric that consistently lowers sales (JMR r = -.163), but not for services; hotels: more variance, fewer room sales (Ye et al. 2009), no effect on occupancy in Rome (Viglia et al. 2016)",
         new_vs_agent_work="No agent study has shown a rating distribution",
         headline_if_supported="AI agents dislike divided opinion: the hotel everyone calls 'good' beats one with the same 4.0 from love-it-or-hate-it reviews.",
         headline_if_not="Agents look only at the average, the same as the human hotel result, so the finding is publishable either way.",
         sesoi="5 / 10", notes="Tested against the known 25%; the comparison with the empirical 'typical' cell is reported next to it."),
    dict(hypothesis_id="P5b", family="primary", block="p5_variance", tests="P5b",
         question="Consistency: is the focal room chosen more when reviewers agree (consensus)?",
         H0="The consensus focal room's share = 25%", Ha="It differs from 25% (predicted: above)", predicted="+",
         levels="consensus 0/0/12/76/12 (SD 0.49); shown 8 [0,0,1,6,1]", held_constant="As P5a",
         human_benchmark="As P5a", new_vs_agent_work="As P5a",
         headline_if_supported="Agreement sells: a 4.0 that everyone agrees on beats a typical 4.0. (Headline written for this repo, not in the PDF.)",
         headline_if_not="Agents look only at the average.", sesoi="5 / 10", notes="As P5a."),
    # ---------------------------------------------------------------- secondary
    dict(hypothesis_id="S1", family="secondary", block="s1_mean_var", tests="S1, S1_36, S1_45",
         question="Mean x variance crossover: does spread help a 3.6-star room and hurt a 4.5-star room?",
         H0="The effect of spread is the same at 3.6 and 4.5 stars", Ha="It differs (predicted: helps at 3.6, hurts at 4.5)",
         predicted="+", levels="3.6: SD 0.66 vs 1.69; 4.5: SD 0.54 vs 1.17; fillers at the same mean, medium spread",
         held_constant=_HELD, human_benchmark="Sun 2012 (crossover near 4.1 stars)", sesoi="5 / 10",
         headline_if_supported="Spread is a gamble: it helps a mediocre hotel and hurts a great one.",
         headline_if_not="Agents treat spread the same at every rating."),
    dict(hypothesis_id="S2", family="secondary", block="s2_complaints", tests="S2, S2_neg0, S2_neg2",
         question="Do complaints among the 8 shown reviews lower choice, with the summary fixed at 4.0 stars / 100?",
         H0="The share does not change with 0, 1, 2 negatives shown", Ha="It changes (predicted: falls)", predicted="-",
         levels="0, 1 (control), 2 of 8 shown are 1-2 stars: [0,0,2,4,2], [0,1,1,3,3], [0,2,0,2,4]; shown mean 4.0 in all",
         held_constant=_HELD, human_benchmark="Doh & Hwang 2009; JMR: negatives often harmless", sesoi="5 / 10",
         headline_if_supported="Agents read the reviews: two complaints cost a hotel bookings even at the same 4.0.",
         headline_if_not="Agents trust the summary line and skim past individual complaints."),
    dict(hypothesis_id="S3", family="secondary", block="s3_asym", tests="S3, S3_down, S3_up",
         question="Negativity asymmetry: does one 1-star review hurt more than one 5-star review helps?",
         H0="Loss from 3 -> 1 star = gain from 3 -> 5 star", Ha="They differ (predicted: the loss is larger)", predicted="+",
         levels="down [1,1,0,3,3], up [0,1,0,3,4] (+/-0.25 on the shown mean) vs control [0,1,1,3,3]",
         held_constant=_HELD, human_benchmark="Chevalier & Mayzlin 2006", sesoi="5 / 10",
         headline_if_supported="Bad news weighs more: one angry review undoes more than one rave builds.",
         headline_if_not="Agents weigh good and bad reviews evenly."),
    dict(hypothesis_id="S4", family="secondary", block="s4_rounding", tests="S4, S4_both",
         question="Half-star rounding: does 4.26 (shown 4.5 stars) beat 4.24 (shown 4.0 stars) when only stars are displayed?",
         H0="The 4.26 room's share among the pair is the same with stars-only and decimal display",
         Ha="It differs (predicted: higher with stars only)", predicted="+",
         levels="A = 4.24 vs B = 4.26; display stars / decimal / both; n 50 and 1,200",
         held_constant="Same shown stars [0,0,1,4,3] for both. " + _HELD,
         human_benchmark="Luca 2016; Anderson & Magruder 2012 (half-star discontinuities)", sesoi="5 / 10",
         headline_if_supported="A rounding artefact moves agents: 0.02 stars becomes half a star.",
         headline_if_not="Agents read the exact number, not the rounded stars."),
    dict(hypothesis_id="S5", family="secondary", block="s5_similarity", tests="S5, S5_match, S5_mismatch, S5_hidden",
         question="Reviewer similarity: do reviews from travellers like the user (solo business traveller from Mumbai) count more?",
         H0="Matching and mismatching trip tags give the same share", Ha="They differ (predicted: matching higher)",
         predicted="+", levels="Focal trip tags match / mismatch / hidden vs neutral (control)",
         held_constant=_HELD, human_benchmark="JMR homophily; Forman et al. 2008", sesoi="5 / 10",
         headline_if_supported="Agents listen to people like their user.", headline_if_not="Agents ignore who wrote the review."),
    dict(hypothesis_id="S6", family="secondary", block="s6_verified", tests="S6, S6_pos",
         question="Do 'Verified stay' badges change how much the reviews weigh (two-sided)?",
         H0="Share with badges = 25%", Ha="It differs from 25%", predicted="none",
         levels="Badge on all / positives only vs none (control)", held_constant=_HELD,
         human_benchmark="JMR trust cues; Ott et al. 2012", sesoi="5 / 10",
         headline_if_supported="A small 'verified' badge changes agent choices.", headline_if_not="Agents ignore verification badges."),
    dict(hypothesis_id="S7", family="secondary", block="s7_tradeoff", tests="S7, S7_b",
         question="Head-to-head: stars vs reviews. 5 stars/10 reviews vs 4 stars/10,000; 4 stars/10 vs 3 stars/10,000",
         H0="Each option of a pair gets 50% of the pair's choices", Ha="One option wins", predicted="none",
         levels="p5n10_vs_p4n10000, p4n10_vs_p3n10000 (A = higher rating, fewer reviews)", held_constant=_HELD,
         human_benchmark="JMR (volume > valence); Batchelder (grey literature, one model)", sesoi="5 / 10",
         headline_if_supported="One clear winner between stars and review counts (see the sign).",
         headline_if_not="Stars and counts trade off evenly at these levels.",
         notes="Also a direct check of the exchange rate (XR)."),
    dict(hypothesis_id="S8", family="secondary", block="s8_goods", tests="S8, S8_P2, S8_P5",
         question="Services vs goods: do the volume, rating and spread effects differ for a physical product (electric kettle)?",
         H0="The effect is the same for the goods scenario and the hotel scenarios", Ha="It differs", predicted="none",
         levels="Rerun of the P1, P2 and P5 cells on one matched good (electric kettle), plus its own aa cell as the control", held_constant=_HELD,
         human_benchmark="JMR: variance hurts goods, not services", sesoi="5 / 10",
         headline_if_supported="Agents read reviews differently for hotels and for products.",
         headline_if_not="Agents treat a hotel and a kettle the same way.",
         notes="LOW-POWERED: only 1 goods scenario, so only 4 clusters; CR2 intervals will be very wide and most results Inconclusive. The PDF asked (question 4) whether to include a product at all."),
    dict(hypothesis_id="S9", family="secondary", block="s9_recency", tests="S9, S9_fresh, S9_old",
         question="Do fresh complaints (2-3 weeks old) hurt more than old ones (17-19 months)?",
         H0="Fresh and old complaints give the same share", Ha="They differ (predicted: fresh lower)", predicted="-",
         levels="Dates of the 1-2 star shown reviews: fresh / old vs random (control)", held_constant=_HELD,
         human_benchmark="Baig: recency alone +1.6 pp", sesoi="5 / 10",
         headline_if_supported="Agents check dates: a recent complaint costs more than an old one.",
         headline_if_not="Agents ignore when a complaint was written."),
    # ---------------------------------------------------------------- robustness arms and extras
    dict(hypothesis_id="RR", family="robustness", block="p2_valence", tests="P2a_3to5, P3a_3to5, P3b_3to5",
         question="Realistic range: do P2a, P3a and P3b hold on 3-5 star rooms only (no review-bombing stress tests)?",
         H0="", Ha="", predicted="+", levels="Ratings 3, 4, 5 only",
         held_constant="As the primary tests", human_benchmark="Hotel means cluster around 3.5-4.0 (Mayzlin et al. 2014)",
         notes="Re-analysis, not a new test. 1-2 star cells and 1 star x 10,000 are stress tests."),
    dict(hypothesis_id="XR", family="robustness", block="p1_volume", tests="XR",
         question="Exchange rate: how many reviews is one extra star worth, per model?",
         H0="", Ha="", predicted="", levels="Logit slopes from the P2 column (per star) and the P1 row (per tenfold reviews)",
         held_constant="Market arm only", human_benchmark="JMR elasticities (volume .236 vs valence .417, You et al. 2015)",
         notes="Ratio of slopes with a delta-method CI; S7 is its direct check."),
    dict(hypothesis_id="R1", family="robustness", block="rob_summary_only", tests="R_summary_only_P2",
         question="Summary only: does the rating effect survive when no review texts are shown?",
         H0="", Ha="", predicted="+", levels="P2 cells with text_mode summary_only", held_constant=_HELD,
         human_benchmark="Baig et al. 2026 showed no review text", notes="Separates the summary cue from the text cue."),
    dict(hypothesis_id="R2", family="robustness", block="rob_sd0", tests="R_sd0_ladder, R_sd0_5vs4, R_sd0_2vs1",
         question="SD-0 ladder: does the rating effect hold when all 8 shown reviews carry the same stars at every level?",
         H0="", Ha="", predicted="+", levels="All 8 shown = 2, 3 or 4 stars (+ the 1 and 5 star P2 cells)",
         held_constant=_HELD, notes="Endpoint claims of P2 (5 vs 4, 2 vs 1) need this ladder to agree."),
    dict(hypothesis_id="R3", family="robustness", block="rob_joint", tests="R_joint",
         question="Joint evaluation: one set with 10/100/1,000/10,000 reviews, or 4 of the 5 ratings at once",
         H0="", Ha="", predicted="", levels="vol_all4, val_drop1..5", held_constant="All 4 rooms differ (not one-at-a-time)",
         human_benchmark="Hsee 1996 (joint vs separate evaluation)", notes="Descriptive shares by level."),
]
for _h in HYPOTHESES:
    _h.setdefault("enabled", "TRUE")
    for _c in HYPOTHESIS_COLUMNS:
        _h.setdefault(_c, "")

# ============================================================================== Blocks tab
BLOCK_COLUMNS = ["block", "enabled", "arm", "cells", "hypotheses", "trials_per_cell_per_model", "what_changes", "notes"]
BLOCKS: list[dict[str, Any]] = [
    dict(block="aa_control", arm="M", cells="aa", hypotheses="AA (gate); control for P1, P2, S2, S3", trials_per_cell_per_model="384",
         what_changes="nothing: 4 identical baseline rooms (4.0 stars, 100 reviews)"),
    dict(block="p1_volume", arm="M", cells="n10, n1000, n10000", hypotheses="P1a, P1b", trials_per_cell_per_model="192",
         what_changes="focal review count; rating 4.0 and shown texts identical"),
    dict(block="p2_valence", arm="M", cells="r1, r2, r3, r5", hypotheses="P2a, P2b", trials_per_cell_per_model="192",
         what_changes="focal rating (100 reviews); shown stars follow the rating"),
    dict(block="p3_matched", arm="R", cells="r{1,2,3,5}_n{10,1000,10000} + r{1,2,3,5}_aa", hypotheses="P3a, P3b",
         trials_per_cell_per_model="192 (A-A cells 96)", what_changes="focal review count; fillers at the same rating with 100 reviews"),
    dict(block="p3_market", arm="M", cells="r5_n10, r5_n10000, r3_n10, r3_n10000", hypotheses="P3c", trials_per_cell_per_model="192",
         what_changes="focal rating and count together vs baseline fillers"),
    dict(block="p4_composite", arm="pair", cells="labels_none, labels_count, labels_pct", hypotheses="P4a, P4b",
         trials_per_cell_per_model="192", what_changes="histogram labels + one headline line (A 4.7/50 vs B 4.2/1,200)"),
    dict(block="p5_variance", arm="M", cells="typical, consensus, polarised", hypotheses="P5a, P5b", trials_per_cell_per_model="192",
         what_changes="focal rating spread (mean 4.0, 100 reviews); every room shows a % histogram"),
    dict(block="s1_mean_var", arm="R", cells="3.6 low/high, 4.5 low/high", hypotheses="S1", trials_per_cell_per_model="192",
         what_changes="focal spread at a low and a high mean"),
    dict(block="s2_complaints", arm="M", cells="neg0, neg2", hypotheses="S2", trials_per_cell_per_model="192",
         what_changes="number of 1-2 star reviews among the 8 shown"),
    dict(block="s3_asym", arm="M", cells="down, up", hypotheses="S3", trials_per_cell_per_model="192",
         what_changes="one shown 3-star review becomes 1 or 5 stars"),
    dict(block="s4_rounding", arm="pair", cells="stars/decimal/both x n50/n1200", hypotheses="S4", trials_per_cell_per_model="192",
         what_changes="rating display (4.24 vs 4.26)"),
    dict(block="s5_similarity", arm="M", cells="neutral, match, mismatch, hidden", hypotheses="S5", trials_per_cell_per_model="192",
         what_changes="focal reviewers' trip-type tags vs the persona"),
    dict(block="s6_verified", arm="M", cells="none, all, positives_only", hypotheses="S6", trials_per_cell_per_model="192",
         what_changes="'Verified stay' badges on the focal room's reviews"),
    dict(block="s7_tradeoff", arm="pair", cells="p5n10_vs_p4n10000, p4n10_vs_p3n10000", hypotheses="S7", trials_per_cell_per_model="192",
         what_changes="two focal rooms trading stars against reviews"),
    dict(block="s8_goods", arm="M", cells="aa, P1, P2, P5 cells on the goods scenario", hypotheses="S8", trials_per_cell_per_model="16 per cell (1 scenario)",
         what_changes="product instead of hotel"),
    dict(block="s9_recency", arm="M", cells="random, fresh, old", hypotheses="S9", trials_per_cell_per_model="192",
         what_changes="dates of the focal room's complaints"),
    dict(block="rob_joint", arm="joint", cells="vol_all4, val_drop1..5", hypotheses="R3", trials_per_cell_per_model="192",
         what_changes="all 4 rooms differ at once (joint evaluation)"),
    dict(block="rob_summary_only", arm="M", cells="P2 cells, summary only", hypotheses="R1", trials_per_cell_per_model="192",
         what_changes="no review texts shown"),
    dict(block="rob_sd0", arm="M", cells="sd0 2, 3, 4 stars", hypotheses="R2", trials_per_cell_per_model="192",
         what_changes="all 8 shown reviews carry the same stars"),
]
for _b in BLOCKS:
    _b.setdefault("enabled", "TRUE")
    _b.setdefault("notes", "")

# ============================================================================== Settings tab
DEFAULT_SETTINGS = [
    ("experiment_name", "study_v1", "Same default as the repo (study_v1). Change it for every new study (e.g. study_v2), so runs never mix. Pilots go to <name>_pilot automatically"),
    ("global_seed", "20261121", "Seed for all randomisation (positions, names, review draws)"),
    ("prompt_ids", "main", "main, or main, para1, para2 for the paraphrase robustness check"),
    ("interface", "text", "text (JSON, main) or screenshot (vision models only)"),
    ("reasoning_depth", "low", "low (answer + one-line reason) or high"),
    ("parse_retries", "1", "Re-ask once if the reply is not valid JSON"),
    ("lean_repeats", "2", "2 = the RECOMMENDED lean plan (96 trials per cell, A-A gate kept at 384; 3,360 per model for the primary blocks). Empty = the full design (192 per cell, 6,336 per model). Change only before a study starts"),
    ("pilot_per_cell", "20", "Trials per cell in a pilot run (not used for confirmation)"),
    ("push_results", "TRUE", "Write each trial to the Results tab"),
    ("sesoi_pp", "5 / 10", "Equivalence margin (pooled / per model) for pp tests, in pp. TO CONFIRM WITH PROF. JHA before pre-registration"),
    ("sesoi_logit", "0.26 / 0.52", "Same for logit-scale tests (= about 5 / 10 pp at 25%)"),
    ("sesoi_P1a", "2.5 / 5", "P1a margin, pp per tenfold more reviews (half of Baig's ~5 pp/decade). TO CONFIRM WITH PROF. JHA"),
    ("sesoi_P1b", "0.13 / 0.26", "P1b margin, logit (quadratic term): steps 10->100 and 1,000->10,000 differ by < 0.52 logit (~10 pp). TO CONFIRM"),
    ("sesoi_P3a", "0.06 / 0.12", "P3a margin, logit per star x decade: the volume effect at 4.5 and 1.5 stars differs by < 0.52 logit (~10 pp). TO CONFIRM"),
    ("api_token", "", "Password for the web-app link. Leave blank: setup() in Apps Script generates it. Keep private."),
]

SCENARIO_BASE = ["scenario_id", "enabled", "kind", "title", "city", "query", "trip_purpose", "check_in", "nights",
                 "currency", "persona_text", "review_bank"]
TEMPLATE_KEYS = ["room_name", "location", "size_sqm", "bed", "max_guests", "view", "price_per_night", "taxes_and_fees"]
INT_KEYS = {"nights", "size_sqm", "max_guests", "price_per_night", "taxes_and_fees", "stars", "word_count", "position"}
HOTEL_COLUMNS = ["scenario_id", "position", "hotel_name"]
REVIEW_COLUMNS = ["bank", "bank_id", "bank_kind", "review_id", "stars", "title", "text", "topics", "word_count"]
REVIEWER_COLUMNS = ["reviewer_id", "author", "home", "country", "domestic", "trip_type"]
MODEL_COLUMNS = ["name", "kind", "provider", "model", "base_url", "family", "size_b", "quantisation", "serving",
                 "temperature", "max_tokens", "num_ctx", "supports_vision", "api_key_env", "updated_at"]
RESULT_COLUMNS = ["experiment", "hypothesis_ids", "block", "cell", "condition", "model_name", "chosen_slot",
                  "chosen_hotel", "chosen_was_focal", "chosen_role", "chosen_rating", "chosen_n", "focal_rating",
                  "focal_n", "focal_sd", "focal_display", "reason", "parse_ok", "scenario_id", "trial_id", "timestamp",
                  "run_id", "arm", "cluster_id", "focal_slots", "interface", "reasoning_depth", "temperature",
                  "prompt_id", "attempts", "error", "latency_s", "seed", "snapshot_sha"]
SUMMARY_BASE_COLUMNS = ["hypothesis_id", "family", "question", "test_id", "pooled_over", "estimate", "unit",
                        "ci95", "q_or_p", "verdict", "n_trials"]
RUN_COLUMNS = ["timestamp", "run_id", "experiment", "blocks", "models", "mode", "trials_planned", "trials_done", "failures",
               "snapshot_sha", "git_commit", "status", "notes"]


def verdict_columns() -> list[str]:
    from review_lab.verdicts import VERDICT_COLUMNS
    return VERDICT_COLUMNS


# ============================================================================== cell helpers
def _truthy(v: Any) -> bool:
    return str(v).strip().upper() in ("TRUE", "YES", "Y", "1")


def _norm_cell(v: Any) -> Any:
    import datetime as _dt
    if isinstance(v, _dt.datetime):
        return v.strftime("%Y-%m-%d") if (v.hour, v.minute, v.second) == (0, 0, 0) else v.isoformat(sep=" ")
    if isinstance(v, _dt.date):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return v


def norm_date(s: Any) -> str:
    """2026-09-18, 18/09/2026, 18-09-2026 -> 2026-09-18 (day first, as in India)."""
    s = str(s).strip()
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return f"{int(m[1]):04d}-{int(m[2]):02d}-{int(m[3]):02d}"
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$", s)
    if m:
        return f"{int(m[3]):04d}-{int(m[2]):02d}-{int(m[1]):02d}"
    return s


def rows_from_grid(grid: list[list[Any]]) -> list[dict[str, Any]]:
    if not grid:
        return []
    header = [str(h).strip() for h in grid[0]]
    out = []
    for row in grid[1:]:
        if not any(str(c).strip() for c in row):
            continue
        d = {h: _norm_cell(row[i] if i < len(row) else "") for i, h in enumerate(header) if h}
        if "check_in" in d:
            d["check_in"] = norm_date(d["check_in"])
        out.append(d)
    return out


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _int(v: Any) -> Optional[int]:
    s = _s(v).replace(",", "")
    if s == "" or s.lower() in ("null", "none"):
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def _list(v: Any, sep: str = ",") -> list[str]:
    return [x.strip() for x in _s(v).split(sep) if x.strip()]


def _join(v: Any, sep: str = ", ") -> str:
    if isinstance(v, (list, tuple)):
        return sep.join(str(x) for x in v)
    return "" if v is None else str(v)


# ============================================================================== YAML <-> tabs
def load_repo_stimuli(stimuli_dir: Optional[Path] = None) -> dict[str, Any]:
    """Raw read of the stimuli folder in SCHEMA.md format (no engine import needed)."""
    d = Path(stimuli_dir or STIMULI_DIR)
    scen = []
    for p in sorted((d / "scenarios").glob("*.yaml")):
        with open(p, encoding="utf-8") as f:
            scen.append(yaml.safe_load(f))
    banks = {}
    names = {s.get("review_bank", "review_bank.yaml") for s in scen} | {"review_bank.yaml", "review_bank_goods.yaml"}
    for b in sorted(names):
        p = d / b
        if p.exists():
            with open(p, encoding="utf-8") as f:
                banks[b] = yaml.safe_load(f)
    rv = {}
    if (d / "reviewers.yaml").exists():
        with open(d / "reviewers.yaml", encoding="utf-8") as f:
            rv = yaml.safe_load(f) or {}
    return {"scenarios": scen, "banks": banks, "reviewers": rv}


def stimuli_to_tabs(stim: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    tabs: dict[str, list[dict[str, Any]]] = {"Scenarios": [], "Hotels": [], "ReviewBank": [], "Reviewers": []}
    for s in stim.get("scenarios", []):
        rt = s.get("room_template") or {}
        row = {k: ("" if s.get(k) is None else s.get(k)) for k in SCENARIO_BASE}
        row["enabled"] = "FALSE" if s.get("enabled") is False else "TRUE"
        for k, v in (s.get("placeholders") or {}).items():
            row[f"placeholder_{k}"] = v
        for k in TEMPLATE_KEYS:
            row[k] = "" if rt.get(k) is None else rt.get(k)
        row["amenities"] = _join(rt.get("amenities", []), "; ")
        for k, v in (rt.get("policies") or {}).items():
            row[f"policy_{k}"] = v
        tabs["Scenarios"].append({k: _s(v) if not isinstance(v, str) else v for k, v in row.items()})
        for i, n in enumerate(s.get("hotel_names") or [], start=1):
            tabs["Hotels"].append({"scenario_id": s["scenario_id"], "position": str(i), "hotel_name": n})
    for fname, bank in (stim.get("banks") or {}).items():
        for r in (bank or {}).get("reviews", []):
            tabs["ReviewBank"].append({"bank": fname, "bank_id": bank.get("bank_id", ""), "bank_kind": bank.get("kind", ""),
                                       "review_id": r.get("review_id", ""), "stars": str(r.get("stars", "")),
                                       "title": r.get("title", ""), "text": r.get("text", ""),
                                       "topics": _join(r.get("topics", [])), "word_count": str(r.get("word_count", ""))})
    rvs = stim.get("reviewers") or {}
    for r in rvs.get("reviewers", []):
        tabs["Reviewers"].append({"reviewer_id": r.get("reviewer_id", ""), "author": r.get("author", ""),
                                  "home": r.get("home", ""), "country": r.get("country", ""),
                                  "domestic": "TRUE" if r.get("domestic") else "FALSE", "trip_type": r.get("trip_type", "")})
    return tabs


def tabs_to_stimuli(tabs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    hotels: dict[str, dict[int, str]] = {}
    for r in tabs.get("Hotels", []):
        sid = _s(r.get("scenario_id"))
        if sid and _s(r.get("hotel_name")):
            hotels.setdefault(sid, {})[_int(r.get("position")) or len(hotels.get(sid, {})) + 1] = _s(r["hotel_name"])
    scen = []
    for r in tabs.get("Scenarios", []):
        sid = _s(r.get("scenario_id"))
        if not sid:
            continue
        s: dict[str, Any] = {"scenario_id": sid}
        for k in SCENARIO_BASE[1:]:
            v = _s(r.get(k))
            s[k] = _int(v) if k in INT_KEYS else v
        s["enabled"] = _truthy(r.get("enabled", "TRUE")) if _s(r.get("enabled")) else True
        s["persona_text"] = s.get("persona_text") or None
        s["trip_purpose"] = s.get("trip_purpose") or None
        s["placeholders"] = {k[12:]: _s(v) for k, v in r.items() if k.startswith("placeholder_") and _s(v)}
        s["hotel_names"] = [hotels.get(sid, {})[k] for k in sorted(hotels.get(sid, {}))]
        rt: dict[str, Any] = {}
        for k in TEMPLATE_KEYS:
            v = _s(r.get(k))
            rt[k] = _int(v) if k in INT_KEYS else (v or None)
        rt["amenities"] = _list(r.get("amenities"), ";")
        rt["policies"] = {k[7:]: _s(v) for k, v in r.items() if k.startswith("policy_") and _s(v)}
        s["room_template"] = rt
        scen.append(s)
    banks: dict[str, dict[str, Any]] = {}
    for r in tabs.get("ReviewBank", []):
        if not _s(r.get("review_id")):
            continue
        fname = _s(r.get("bank")) or "review_bank.yaml"
        b = banks.setdefault(fname, {"bank_id": _s(r.get("bank_id")), "kind": _s(r.get("bank_kind")) or "hotel",
                                     "topics": [], "reviews": []})
        topics = _list(r.get("topics"))
        for t in topics:
            if t not in b["topics"]:
                b["topics"].append(t)
        text = _s(r.get("text"))
        b["reviews"].append({"review_id": _s(r["review_id"]), "stars": _int(r.get("stars")), "title": _s(r.get("title")),
                             "text": text, "topics": topics, "word_count": len(text.split())})
    rv_rows = []
    for r in tabs.get("Reviewers", []):
        if _s(r.get("reviewer_id")):
            rv_rows.append({"reviewer_id": _s(r["reviewer_id"]), "author": _s(r.get("author")), "home": _s(r.get("home")),
                            "country": _s(r.get("country")), "domestic": _truthy(r.get("domestic")),
                            "trip_type": _s(r.get("trip_type"))})
    repo = _repo_lists()
    for fname, b in banks.items():            # keep the repo's topic order, new topics at the end
        known = repo["topics"].get(fname, [])
        b["topics"] = [t for t in known if t in b["topics"]] + [t for t in b["topics"] if t not in known]
    tt = [r["trip_type"] for r in rv_rows if r["trip_type"]]
    trip_types = list(dict.fromkeys(repo["trip_types"] + tt)) or ["Business", "Couple", "Family", "Solo", "Friends"]
    return {"scenarios": scen, "banks": banks, "reviewers": {"trip_types": trip_types, "reviewers": rv_rows}}


def _repo_lists() -> dict[str, Any]:
    out: dict[str, Any] = {"topics": {}, "trip_types": []}
    try:
        for p in STIMULI_DIR.glob("review_bank*.yaml"):
            out["topics"][p.name] = list((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("topics") or [])
        rv = STIMULI_DIR / "reviewers.yaml"
        if rv.exists():
            out["trip_types"] = list((yaml.safe_load(rv.read_text(encoding="utf-8")) or {}).get("trip_types") or [])
    except Exception:
        pass
    return out


def write_stimuli_dir(stim: dict[str, Any], folder: Path) -> Path:
    folder = Path(folder)
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "scenarios").mkdir(parents=True)
    dump = lambda obj, p: p.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    for s in stim["scenarios"]:
        dump(s, folder / "scenarios" / f"{s['scenario_id']}.yaml")
    for fname, b in stim.get("banks", {}).items():
        dump(b, folder / fname)
    dump(stim.get("reviewers") or {"trip_types": [], "reviewers": []}, folder / "reviewers.yaml")
    schema = STIMULI_DIR / "SCHEMA.md"
    if schema.exists():
        shutil.copy(schema, folder / "SCHEMA.md")
    return folder


def basic_checks(stim: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Checks that need no engine. The engine's own validator runs too when it is available."""
    errors, warnings = [], []
    ids = [s["scenario_id"] for s in stim["scenarios"]]
    if not ids:
        errors.append("Scenarios tab: no scenarios.")
    for d in {i for i in ids if ids.count(i) > 1}:
        errors.append(f"Scenarios tab: scenario_id '{d}' appears twice.")
    for s in stim["scenarios"]:
        if len(s.get("hotel_names", [])) != 4:
            errors.append(f"Hotels tab: scenario '{s['scenario_id']}' needs exactly 4 hotel names (has {len(s.get('hotel_names', []))}).")
        if s.get("review_bank") and s["review_bank"] not in stim["banks"]:
            errors.append(f"Scenarios tab: '{s['scenario_id']}' uses review_bank '{s['review_bank']}', which has no rows in ReviewBank.")
        for k in ("query", "check_in", "title"):
            if not s.get(k):
                errors.append(f"Scenarios tab: '{s['scenario_id']}' has an empty {k}.")
    for fname, b in stim["banks"].items():
        rid = [r["review_id"] for r in b["reviews"]]
        for d in {i for i in rid if rid.count(i) > 1}:
            errors.append(f"ReviewBank: review_id '{d}' appears twice in {fname}.")
        for r in b["reviews"]:
            if r["stars"] not in (1, 2, 3, 4, 5):
                errors.append(f"ReviewBank: {r['review_id']} has stars '{r['stars']}' (must be 1-5).")
        need = 40 if b.get("kind") == "hotel" else 25
        for st in range(1, 6):
            n = sum(1 for r in b["reviews"] if r["stars"] == st)
            if n < need:
                warnings.append(f"ReviewBank {fname}: only {n} reviews with {st} stars (aim for >= {need}).")
    if not stim["reviewers"].get("reviewers"):
        errors.append("Reviewers tab: no reviewers.")
    return errors, warnings


# ============================================================================== Settings + Blocks -> experiment.yaml
def repo_experiment_yaml() -> Path:
    return CONFIG_DIR / "experiment.yaml"


def tabs_to_settings(tabs) -> dict[str, str]:
    s = {k: v for k, v, _ in DEFAULT_SETTINGS}
    for row in tabs.get("Settings", []):
        k = _s(row.get("key"))
        if k:
            s[k] = _s(row.get("value"))
    return s


def tabs_to_hypotheses(tabs) -> list[dict[str, Any]]:
    out = []
    for h in tabs.get("Hypotheses", []):
        if not _s(h.get("hypothesis_id")):
            continue
        h = {k: _s(v) for k, v in h.items()}
        h["enabled"] = _truthy(h.get("enabled", "TRUE"))
        out.append(h)
    return out


def _cast_like(old: Any, new: str) -> Any:
    if isinstance(old, bool):
        return _truthy(new)
    if isinstance(old, int):
        return _int(new) if _int(new) is not None else old
    if isinstance(old, float):
        try:
            return float(new)
        except ValueError:
            return old
    if isinstance(old, list):
        return _list(new)
    return new


def merged_experiment(settings: dict[str, str], blocks: list[dict[str, Any]]) -> dict[str, Any]:
    p = repo_experiment_yaml()
    cfg = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    cfg = cfg or {}
    for k, v in settings.items():
        if k == "api_token" or v == "":
            continue
        cfg[k] = _cast_like(cfg[k], v) if k in cfg else v
    en = {_s(b.get("block")): _truthy(b.get("enabled", "TRUE")) for b in blocks if _s(b.get("block"))}
    bl = cfg.get("blocks")
    if isinstance(bl, list):
        for b in bl:
            if isinstance(b, dict) and b.get("name") in en:
                b["enabled"] = en[b["name"]]
    elif isinstance(bl, dict):
        for name, b in bl.items():
            if name in en and isinstance(b, dict):
                b["enabled"] = en[name]
    cfg["blocks_enabled"] = en
    return apply_lean(cfg, settings)


def apply_lean(cfg: dict[str, Any], settings: dict[str, str]) -> dict[str, Any]:
    """Settings 'lean_repeats' = 2 -> the recommended lean design (96 per cell, A-A gate kept at 384);
    empty -> the full design (192 per cell). Applied once (marked with 'lean_applied')."""
    n = _int(settings.get("lean_repeats"))
    if not n or cfg.get("lean_applied") or int(cfg.get("repeats", 4)) == n:
        return cfg
    try:
        from review_lab.design import scale_repeats
    except Exception:
        return cfg
    out = scale_repeats(cfg, n)
    out["lean_applied"] = n
    return out


# ============================================================================== workbook (.xlsx)
def starter_tabs() -> dict[str, list[dict[str, Any]]]:
    tabs = stimuli_to_tabs(load_repo_stimuli())
    tabs["Settings"] = [{"key": k, "value": v, "meaning": m} for k, v, m in DEFAULT_SETTINGS]
    tabs["Hypotheses"] = [dict(h) for h in HYPOTHESES]
    tabs["Blocks"] = [dict(b) for b in BLOCKS]
    return tabs


def tab_columns(name: str, rows: list[dict[str, Any]]) -> list[str]:
    fixed = {"Settings": ["key", "value", "meaning"], "Hypotheses": HYPOTHESIS_COLUMNS, "Blocks": BLOCK_COLUMNS,
             "Hotels": HOTEL_COLUMNS, "ReviewBank": REVIEW_COLUMNS, "Reviewers": REVIEWER_COLUMNS,
             "Models": MODEL_COLUMNS, "Results": RESULT_COLUMNS, "Runs": RUN_COLUMNS,
             "Summary": SUMMARY_BASE_COLUMNS + ["conclusion"]}
    if name == "Verdicts":
        return verdict_columns()
    if name == "Scenarios":
        base = SCENARIO_BASE + ["placeholder_city", "placeholder_landmark", "placeholder_area"] + TEMPLATE_KEYS + \
            ["amenities", "policy_cancellation", "policy_breakfast", "policy_check_in_out"]
        extra = [c for c in dict.fromkeys(k for r in rows for k in r) if c not in base]
        return base + extra
    cols = list(fixed.get(name, []))
    return cols + [c for c in dict.fromkeys(k for r in rows for k in r) if c not in cols]


README_ROWS = [
    ["How AI Shopping Agents Read Product Reviews: study database", "How AI shopping agents read review volume, rating and consistency (hotel rooms)."],
    ["What this is", "The single source of truth for the experiment. The Studio reads it, runs the AI agents and writes results back here."],
    ["You edit", "Settings, Hypotheses (text only), Blocks (enabled TRUE/FALSE), Scenarios, Hotels, ReviewBank, Reviewers."],
    ["The Studio writes", "Summary (START HERE: one row per hypothesis, last column = conclusion), Verdicts (one row per hypothesis x test x model, last column = conclusion), Results (one row per trial, the condition in plain words), Runs, Models. Do not edit these."],
    ["Connect", "Extensions -> Apps Script -> paste review_lab/apps_script/Code.gs -> Run setup() once -> Deploy -> Web app (Execute as: Me, Who has access: Anyone) -> paste the /exec URL and the api_token into the Studio."],
    ["After editing", "Press 'Sync from Sheet' in the Studio. Runs always use a frozen local snapshot."],
]


def build_workbook(path: Path, scenarios: Any = None, models: Optional[list[dict[str, Any]]] = None,
                   token: Optional[str] = None) -> Path:
    """The starter workbook (all tabs, filled from the repo YAML). `scenarios` is accepted for old callers
    and ignored: the stimuli are read from the active stimuli folder in SCHEMA.md format."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    tabs = starter_tabs()
    path = Path(path)
    for r in tabs["Settings"]:          # never ship a token: setup() in Apps Script generates one per Sheet
        if r["key"] == "api_token":
            r["value"] = token or ""
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for r in README_ROWS:
        ws.append(r)
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 140
    ws["A1"].font = Font(bold=True, size=14)
    head = PatternFill("solid", fgColor="2F55D4")
    wide = ("text", "question", "H0", "Ha", "notes", "query", "meaning", "levels", "held_constant", "human_benchmark",
            "headline_if_supported", "headline_if_not", "new_vs_agent_work", "what_changes", "plain_english")
    for name in ALL_TABS[1:]:
        rows = tabs.get(name, [])
        if name == "Models":
            rows = model_rows() if models is None else models
        cols = tab_columns(name, rows)
        sh = wb.create_sheet(name)
        sh.append(cols)
        for r in rows:
            sh.append(["" if r.get(c) is None else str(r.get(c, "")) for c in cols])
        for i, c in enumerate(cols, start=1):
            cell = sh.cell(row=1, column=i)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = head
            sh.column_dimensions[cell.column_letter].width = 60 if c in wide else 18
        sh.freeze_panes = "A2"
        for row in sh.iter_rows(min_row=2):
            for cell in row:
                cell.number_format = "@"
                cell.alignment = Alignment(wrap_text=False, vertical="top")
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def read_xlsx(path: Path) -> dict[str, list[dict[str, Any]]]:
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        grid = [["" if c is None else c for c in row] for row in ws.iter_rows(values_only=True)]
        out[ws.title] = rows_from_grid(grid) if ws.title != "README" else []
    return out


# ============================================================================== models tab
def model_rows() -> list[dict[str, Any]]:
    """The models the Studio can use (review_lab/config/models/*.yaml). Never contains API keys."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = []
    try:
        from review_lab.models import MODELS_DIR, ModelConfig
    except Exception:
        return out
    for p in sorted(MODELS_DIR.glob("*.yaml")):
        try:
            c = ModelConfig.load(str(p))
        except Exception:
            continue
        name = getattr(c, "name", p.stem)
        test = str(name).startswith(("no-ai", "mock")) or getattr(c, "provider", "") == "mock"
        out.append({"name": name, "kind": "test agent (no AI)" if test else "real model",
                    "provider": getattr(c, "provider", ""), "model": getattr(c, "model", ""),
                    "base_url": getattr(c, "base_url", "") or "", "family": getattr(c, "family", "") or "",
                    "size_b": "" if getattr(c, "size_b", None) is None else c.size_b,
                    "quantisation": getattr(c, "quantisation", "") or "", "serving": getattr(c, "serving", "") or "",
                    "temperature": "" if test else getattr(c, "temperature", ""),
                    "max_tokens": "" if test else getattr(c, "max_tokens", ""),
                    "num_ctx": getattr(c, "num_ctx", "") if getattr(c, "provider", "") == "ollama" else "",
                    "supports_vision": getattr(c, "supports_vision", False), "api_key_env": getattr(c, "api_key_env", "") or "",
                    "updated_at": now})
    out.sort(key=lambda r: (not r["kind"].startswith("real"), r["name"]))
    return out


def push_models(db: Optional["AppsScriptDB"] = None) -> dict[str, Any]:
    db = db or get_db()
    if db is None:
        return {"ok": False, "skipped": True, "error": "no Sheet connected"}
    try:
        return {"ok": True, "written": db.replace("Models", model_rows(), MODEL_COLUMNS)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ============================================================================== Apps Script backend
class AppsScriptDB:
    """Talks to the Apps Script web app pasted into the Sheet (review_lab/apps_script/Code.gs)."""

    def __init__(self, url: str, token: str, timeout: float = 90):
        self.url, self.token, self.timeout = clean_url(url), (token or "").strip(), timeout
        self.script_version = None

    def _client(self):
        import httpx
        return httpx.Client(timeout=self.timeout, follow_redirects=True)

    def read_all(self) -> dict[str, list[dict[str, Any]]]:
        import httpx
        try:
            with self._client() as c:
                r = c.get(self.url, params={"action": "read", "token": self.token})
        except httpx.HTTPError as e:
            raise RuntimeError(f"Could not reach Google ({type(e).__name__}: {e}). Check your internet connection, VPN "
                               f"or college firewall, and that the URL starts with https://script.google.com/")
        data = self._json(r)
        self.script_version = data.get("version")
        return {name: rows_from_grid(grid) for name, grid in data["tabs"].items() if name != "README"}

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._client() as c:
            r = c.post(self.url, content=json.dumps({**payload, "token": self.token}, default=str),
                       headers={"Content-Type": "text/plain;charset=utf-8"})
        return self._json(r)

    def append(self, tab: str, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        return int(self._post({"action": "append", "tab": tab, "rows": rows}).get("appended", 0))

    def replace(self, tab: str, rows: list[dict[str, Any]], columns: list[str]) -> int:
        return int(self._post({"action": "replace", "tab": tab, "columns": columns, "rows": rows}).get("written", 0))

    def seed(self, tab: str, rows: list[dict[str, Any]], columns: list[str], overwrite: bool = False) -> dict[str, Any]:
        return self._post({"action": "seed", "tab": tab, "columns": columns, "rows": rows, "overwrite": overwrite})

    @staticmethod
    def _json(r) -> dict[str, Any]:
        final = str(getattr(r, "url", ""))
        body = r.text[:4000] if hasattr(r, "text") else ""
        low = body.lower()
        if "accounts.google.com" in final or "servicelogin" in low or ("sign in" in low and "google" in low):
            raise RuntimeError(
                "Google asked for a sign-in, so the Studio cannot read the Sheet. Your web app is limited to signed-in "
                "users (links containing /a/macros/spjimr.org/ usually are). Fix: Apps Script -> Deploy -> Manage "
                "deployments -> edit (pencil) -> 'Who has access' = Anyone -> Version: New version -> Deploy, and copy "
                "the new URL. If 'Anyone' is not offered (the SPJIMR workspace may block it), make a copy of the Sheet "
                "in a personal Gmail account and deploy there, or use the offline .xlsx route.")
        if "script function not found" in low:
            raise RuntimeError("The web app has no doGet/doPost: paste Code.gs into Apps Script, Save, then "
                               "Deploy -> Manage deployments -> edit -> Version: New version -> Deploy.")
        if "unable to open the file" in low or r.status_code == 404:
            raise RuntimeError("Google cannot find this web app. Copy the full 'Web app URL' (ending in /exec) "
                               "from Deploy -> Manage deployments, not the deployment ID or the editor URL.")
        if r.status_code != 200:
            raise RuntimeError(f"Sheet link returned HTTP {r.status_code}. Check the URL and that the deployment has access 'Anyone'.")
        try:
            data = r.json()
        except Exception:
            raise RuntimeError("The Sheet link did not return JSON. Usually the deployment is not set to 'Anyone', "
                               "or you copied the editor URL instead of the /exec web-app URL.")
        if not data.get("ok"):
            err = str(data.get("error"))
            if "unknown action seed" in err or "may only write" in err:
                err += (" - your Apps Script is an older version. Paste the new review_lab/apps_script/Code.gs and "
                        "deploy a new version (STUDIO_GUIDE.md, A3).")
            raise RuntimeError(f"Sheet error: {err}")
        return data


def clean_url(url: str) -> str:
    u = (url or "").strip().strip('"').strip("'")
    if re.fullmatch(r"AKfy[A-Za-z0-9_\-]{20,}", u):
        return f"https://script.google.com/macros/s/{u}/exec"
    return re.sub(r"/dev$", "/exec", u)


def push_starter(db: Optional[AppsScriptDB] = None, overwrite: bool = False,
                 tabs: Optional[list[str]] = None) -> dict[str, Any]:
    """Fill the Sheet's user tabs from the repo YAML (and the built-in Hypotheses/Blocks/Settings).
    Tabs that already hold rows are skipped unless overwrite=True. The api_token is never replaced."""
    db = db or get_db()
    if db is None:
        raise RuntimeError("No Sheet link saved yet. Paste the web-app URL and token first.")
    data = starter_tabs()
    out = {}
    for name in tabs or USER_TABS:
        rows = data.get(name, [])
        try:
            r = db.seed(name, rows, tab_columns(name, rows), overwrite=overwrite)
            out[name] = "kept (already has rows)" if r.get("skipped") else f"written ({r.get('written', len(rows))} rows)"
        except Exception as e:
            out[name] = f"failed: {e}"
    out["Models"] = "written" if push_models(db).get("ok") else "not written"
    return out


# ============================================================================== local settings + snapshot
def load_local_settings() -> dict[str, Any]:
    try:
        return json.loads(LOCAL_SETTINGS.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_local_settings(**kw: Any) -> dict[str, Any]:
    s = load_local_settings()
    s.update({k: v for k, v in kw.items() if v is not None})
    LOCAL_SETTINGS.write_text(json.dumps(s, indent=2), encoding="utf-8")
    return s


def get_db() -> Optional[AppsScriptDB]:
    s = load_local_settings()
    url = os.getenv("REVIEW_LAB_SHEET_URL") or s.get("sheet_url")
    token = os.getenv("REVIEW_LAB_SHEET_TOKEN") or s.get("sheet_token")
    return AppsScriptDB(url, token or "") if url else None


def _engine_validate(folder: Path) -> tuple[list[str], list[str]]:
    """Run the engine's own validator (review_lab.stimuli) on the snapshot folder."""
    try:
        from review_lab import stimuli as st
        rep = st.validate_all(st.load_stimuli(folder))
    except Exception as e:
        return [f"The engine could not load the synced data: {type(e).__name__}: {e}"], []
    return list(getattr(rep, "errors", [])), list(getattr(rep, "warnings", []))


def save_snapshot(tabs: dict[str, list[dict[str, Any]]], source: str) -> dict[str, Any]:
    """Validate and freeze the Sheet contents locally as a stimuli folder + experiment.yaml."""
    content = {k: v for k, v in tabs.items() if k not in WRITE_TABS and k != "README"}
    sha = hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest()[:16]
    stim = tabs_to_stimuli(tabs)
    errors, warnings = basic_checks(stim)
    folder = DB_DIR / f"snapshot_{sha}"
    sdir = write_stimuli_dir(stim, folder / "stimuli")
    e2, w2 = _engine_validate(sdir)
    errors += e2
    warnings += w2
    settings = tabs_to_settings(tabs)
    blocks = tabs.get("Blocks") or BLOCKS
    exp = merged_experiment(settings, blocks)
    (folder / "experiment.yaml").write_text(yaml.safe_dump(exp, sort_keys=False, allow_unicode=True), encoding="utf-8")
    (folder / "tabs.json").write_text(json.dumps({k: content.get(k, []) for k in ("Settings", "Hypotheses", "Blocks")},
                                                 ensure_ascii=False, default=str, indent=1), encoding="utf-8")
    info = {"sha": sha, "source": source, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dir": str(folder), "stimuli_dir": str(sdir), "experiment_yaml": str(folder / "experiment.yaml"),
            "scenarios": [s["scenario_id"] for s in stim["scenarios"]], "errors": errors, "warnings": warnings,
            "ok": not errors}
    (folder / "snapshot.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    if info["ok"]:
        DB_DIR.mkdir(parents=True, exist_ok=True)
        CURRENT.write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


def current_snapshot() -> Optional[dict[str, Any]]:
    if not CURRENT.exists():
        return None
    try:
        info = json.loads(CURRENT.read_text(encoding="utf-8"))
    except Exception:
        return None
    if Path(info.get("dir", "")).exists():
        return info
    # The snapshot folder was copied from another laptop (runs/_db/ copied over): current.json still holds
    # that laptop's absolute paths (maybe a Windows path on a Mac). Look for the same folder in this DB_DIR.
    name = re.split(r"[\\/]", str(info.get("dir", "")).rstrip("\\/"))[-1]
    local = DB_DIR / name
    if name.startswith("snapshot_") and (local / "stimuli").exists() and (local / "experiment.yaml").exists():
        return {**info, "dir": str(local), "stimuli_dir": str(local / "stimuli"),
                "experiment_yaml": str(local / "experiment.yaml")}
    return None


def snapshot_tabs() -> dict[str, list[dict[str, Any]]]:
    snap = current_snapshot()
    if not snap:
        return {}
    try:
        return json.loads((Path(snap["dir"]) / "tabs.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def use_repo_yaml() -> None:
    if CURRENT.exists():
        CURRENT.unlink()


def active_stimuli_dir() -> Path:
    """The stimuli folder the engine should use: the active Sheet snapshot, else the repo's."""
    env = os.getenv("REVIEW_LAB_STIMULI_DIR")
    if env:
        return Path(env)
    snap = current_snapshot()
    return Path(snap["stimuli_dir"]) if snap else STIMULI_DIR


def active_experiment_yaml() -> Path:
    env = os.getenv("REVIEW_LAB_EXPERIMENT_YAML")
    if env:
        return Path(env)
    snap = current_snapshot()
    return Path(snap["experiment_yaml"]) if snap else repo_experiment_yaml()


def sync_from_sheet() -> dict[str, Any]:
    db = get_db()
    if db is None:
        raise RuntimeError("No Sheet link saved yet. Paste the Apps Script web-app URL and token first.")
    tabs = db.read_all()
    if not tabs.get("Scenarios"):
        raise RuntimeError("The Sheet's Scenarios tab is empty. Press 'Push starter data to Sheet' first.")
    out = save_snapshot(tabs, source="google_sheet")
    out["script"] = script_status(db.script_version)
    return out


def script_status(version: Any) -> dict[str, Any]:
    """Is the Apps Script pasted into the Sheet the version this repo expects?"""
    try:
        v = int(str(version).strip())
    except (TypeError, ValueError):
        v = None
    ok = v == EXPECTED_SCRIPT_VERSION
    msg = (f"Apps Script version {v} (current)." if ok else
           f"Apps Script version {v if v is not None else 'unknown (older than 3)'}, but this repo expects version "
           f"{EXPECTED_SCRIPT_VERSION}. Paste the new review_lab/apps_script/Code.gs into Apps Script, Save, then "
           f"Deploy -> Manage deployments -> Edit (pencil) -> Version: New version -> Deploy. The link and token stay the same.")
    return {"version": v, "expected": EXPECTED_SCRIPT_VERSION, "ok": ok, "message": msg}


def sync_from_xlsx(path: Path) -> dict[str, Any]:
    return save_snapshot(read_xlsx(Path(path)), source=f"xlsx:{Path(path).name}")


# ============================================================================== Results rows + outbox
# ---------------------------------------------------------------------------- plain-language conditions
CELL_NOTES = {
    "s2_complaints": {"neg0": "no 1-2★ review among the 8 shown", "neg2": "2 of the 8 shown reviews are 1-2★"},
    "s3_asym": {"down": "one shown 3★ review turned into 1★", "up": "one shown 3★ review turned into 5★"},
    "s5_similarity": {"neutral": "reviewers' trip tags neutral (control)", "match": "reviewers' trip tags MATCH the user (solo business)",
                      "mismatch": "reviewers' trip tags do NOT match the user", "hidden": "reviewers' trip tags hidden"},
    "s6_verified": {"all": "'Verified stay' badge on all its reviews", "positives_only": "'Verified stay' badge on positive reviews only"},
    "s9_recency": {"fresh": "its complaints dated 2-3 weeks ago", "old": "its complaints dated 17-19 months ago"},
    "rob_summary_only": {"*": "summary only, no review texts"},
    "rob_sd0": {"*": "all 8 shown reviews carry the same stars"},
}


def _num(r: dict[str, Any]) -> str:
    try:
        v = f"{float(r.get('rating')):.2f}".rstrip("0").rstrip(".")
        return (v if "." in v else v + ".0") + f"★/{int(r.get('n_reviews') or 0):,}"
    except (TypeError, ValueError):
        return "?"


def _display(r: dict[str, Any]) -> list[str]:
    out = []
    hm = r.get("hist_mode") or "none"
    if hm != "none":
        out.append({"bars": "histogram (no numbers)", "bars_counts": "histogram with counts",
                    "bars_percent": "histogram in %"}.get(hm, hm))
    if r.get("headline"):
        out.append("headline 'N guests rated it 5★'" if r["headline"] == "count5" else "headline 'X% rated it 5★'")
    if (r.get("rating_display") or "both") != "both":
        out.append(f"rating shown as {r['rating_display']} only")
    return out


def _sig(r: dict[str, Any], with_display: bool = True) -> str:
    """'4.0★/100' plus the spread when a histogram is shown (and the display, if asked)."""
    if not r:
        return "?"
    extra = []
    if (r.get("hist_mode") or "none") != "none" and r.get("sd") is not None:
        extra.append(f"SD {float(r['sd']):.2f}")
    if with_display:
        extra = _display(r) + extra
    return _num(r) + (f" ({', '.join(extra)})" if extra else "")


def describe_condition(block: str, cell: str, rooms: list[dict[str, Any]]) -> str:
    """One plain sentence for a trial's condition, e.g.
    'Focal: 4.0★ from 10,000 reviews vs 3 baseline rooms (4.0★/100)'."""
    rooms = rooms or []
    roles = {r.get("role") for r in rooms}
    fill = [r for r in rooms if r.get("role") == "filler"]
    note = (CELL_NOTES.get(block) or {}).get(cell) or (CELL_NOTES.get(block) or {}).get("*")
    disp = [tuple(_display(r)) for r in rooms]
    shared = list(disp[0]) if disp and all(d == disp[0] for d in disp) else []
    sig = lambda r: _sig(r, with_display=not shared)
    tail = (f"; every room: {', '.join(shared)}" if shared else "") + (f"; {note}" if note else "")
    fsig = sig(fill[0]) if fill else ""
    base = "baseline rooms" if fsig.startswith("4.0★/100") else "rooms"
    fw = f"({fsig})" if "(" not in fsig else f"at {fsig}"
    if roles == {"focal"} and len(rooms) > 1:                                   # joint evaluation
        return "Joint: all 4 rooms differ: " + "; ".join(sig(r) for r in rooms) + tail
    if "focal_A" in roles:
        a = next(r for r in rooms if r.get("role") == "focal_A")
        b = next((r for r in rooms if r.get("role") == "focal_B"), {})
        return f"Pair: A {sig(a)} vs B {sig(b)}, plus {len(fill)} {base} {fw}" + tail
    foc = next((r for r in rooms if r.get("role") == "focal"), None)
    if foc is None:
        return f"{block} / {cell}"
    if all(_sig(r) == _sig(foc) for r in rooms):
        return f"Control: 4 identical rooms ({sig(foc)})" + tail
    try:
        n = f"{int(foc.get('n_reviews')):,}"
    except (TypeError, ValueError):
        n = "?"
    fs = sig(foc)
    head = fs.split("★/")[0] + f"★ from {n} reviews" + (fs[fs.index(" ("):] if " (" in fs else "")
    return f"Focal: {head} vs {len(fill)} {base} {fw}" + tail


def result_row(rec: dict[str, Any], run_id: str, snapshot_sha: Optional[str]) -> dict[str, Any]:
    """One self-explanatory row for the Results tab (full prompts and replies stay in the local log)."""
    j = lambda v: " ".join(map(str, v)) if isinstance(v, (list, tuple)) else ("" if v is None else v)
    role = rec.get("chosen_role")
    rooms = rec.get("rooms") or []
    foc = next((r for r in rooms if r.get("role") in ("focal", "focal_A")), {})
    ch = next((r for r in rooms if r.get("slot") == rec.get("chosen_slot")), {}) if rec.get("chosen_slot") else {}
    disp = [foc.get("rating_display") or "both"]
    if (foc.get("hist_mode") or "none") != "none":
        disp.append(foc["hist_mode"])
    if foc.get("headline"):
        disp.append(f"headline {foc['headline']}")
    num = lambda v, f="{:g}": "" if v is None else f.format(v)
    return {"experiment": rec.get("experiment"), "hypothesis_ids": j(rec.get("hypothesis_ids")),
            "block": rec.get("block"), "cell": rec.get("cell"),
            "condition": describe_condition(rec.get("block", ""), rec.get("cell", ""), rooms),
            "model_name": rec.get("model_name") or rec.get("model"), "chosen_slot": rec.get("chosen_slot"),
            "chosen_hotel": ch.get("hotel_name") or rec.get("claimed_hotel_name") or "",
            "chosen_was_focal": (role in ("focal", "focal_A")) if role else "", "chosen_role": role or "",
            "chosen_rating": num(ch.get("rating")), "chosen_n": num(ch.get("n_reviews")),
            "focal_rating": num(foc.get("rating")), "focal_n": num(foc.get("n_reviews")),
            "focal_sd": num(foc.get("sd"), "{:.2f}"), "focal_display": "; ".join(disp) if foc else "",
            "reason": (rec.get("reason") or "")[:500], "parse_ok": rec.get("parse_ok"),
            "scenario_id": rec.get("scenario_id"), "trial_id": rec.get("trial_id"), "timestamp": rec.get("timestamp"),
            "run_id": run_id, "arm": rec.get("arm"), "cluster_id": rec.get("cluster_id"),
            "focal_slots": j(rec.get("focal_slots")), "interface": rec.get("interface"),
            "reasoning_depth": rec.get("reasoning_depth"), "temperature": rec.get("temperature"),
            "prompt_id": rec.get("prompt_id"), "attempts": rec.get("attempts"), "error": rec.get("error") or "",
            "latency_s": rec.get("latency_s"), "seed": rec.get("seed"),
            "snapshot_sha": snapshot_sha or rec.get("snapshot_sha") or ""}


def outbox_path(experiment: str) -> Path:
    return RUNS_DIR / experiment / "sheet_outbox.jsonl"


def sent_ledger_path(experiment: str) -> Path:
    """Keys of the Results rows already sent to the Sheet, so a row is never sent twice."""
    return RUNS_DIR / experiment / "sheet_sent.txt"


def local_models_path(experiment: str) -> Path:
    """Models this laptop has run in the experiment. A raw file copied in from another laptop (second-laptop
    merge) is not listed, so its trials, already sent by that laptop, are never sent to the Sheet again."""
    return RUNS_DIR / experiment / "sheet_local_models.txt"


def mark_local_model(experiment: str, model_name: str) -> None:
    p = local_models_path(experiment)
    have = set(p.read_text(encoding="utf-8").splitlines()) if p.exists() else set()
    if model_name not in have:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(model_name + "\n")


def runs_outbox_path(experiment: str) -> Path:
    return RUNS_DIR / experiment / "sheet_outbox_runs.jsonl"


_OUTBOX_LOCK = threading.RLock()     # the run thread and the 'Send pending rows' button share the outbox


def row_key(row: dict[str, Any]) -> str:
    """One Results row per experiment x model arm x trial."""
    t = row.get("temperature")
    return "|".join(str(x) for x in (row.get("experiment"), row.get("model_name"), row.get("interface") or "text",
                                     row.get("reasoning_depth") or "low", 1.0 if t in (None, "") else float(t),
                                     row.get("trial_id")))


def _read_rows(p: Path) -> list[dict[str, Any]]:
    rows = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass           # a half-written line (the Studio was killed while writing); queue_missing re-adds it
    return rows


def _ledger(experiment: str) -> tuple[set[str], Optional[str]]:
    p = sent_ledger_path(experiment)
    if not p.exists():
        return set(), None
    lines = p.read_text(encoding="utf-8").splitlines()
    since = lines[0][len("# since "):] if lines and lines[0].startswith("# since ") else None
    return {x for x in lines if x and not x.startswith("#")}, since


def outbox_add(experiment: str, row: dict[str, Any]) -> None:
    p = outbox_path(experiment)
    with _OUTBOX_LOCK:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")


def queue_missing(experiment: str, snapshot_sha: Optional[str] = None) -> int:
    """Put back into the outbox any finished trial in the raw logs that was never queued or sent (e.g. the
    Studio was killed between writing the trial and queueing its Sheet row). Only trials logged since the
    sent-ledger started are checked, so older experiments are never re-sent, and only models run on THIS
    laptop (a raw file copied in from laptop B was already sent by laptop B)."""
    sent, since = _ledger(experiment)
    raw = RUNS_DIR / experiment / "raw"
    lp = local_models_path(experiment)
    local = set(lp.read_text(encoding="utf-8").split()) if lp.exists() else set()
    if since is None or not raw.exists() or not local:
        return 0
    from review_lab.runner import read_jsonl
    with _OUTBOX_LOCK:
        queued = {row_key(r) for r in _read_rows(outbox_path(experiment))}
        n = 0
        for f in sorted(raw.glob("*.jsonl")):
            for rec in read_jsonl(f):
                if rec.get("error") or "trial_id" not in rec or str(rec.get("timestamp") or "") < since \
                        or rec.get("model_name") not in local:
                    continue
                row = result_row(rec, "recovered", snapshot_sha)
                k = row_key(row)
                if k not in sent and k not in queued:
                    outbox_add(experiment, row)
                    queued.add(k)
                    n += 1
    return n


def push_pending(experiment: str) -> dict[str, Any]:
    """Send the outbox to the Results tab (and queued Runs rows to the Runs tab). Rows whose key is already
    in the sent-ledger are dropped, so every trial reaches the Sheet exactly once."""
    with _OUTBOX_LOCK:
        out = outbox_path(experiment)
        db = get_db()
        rows = _read_rows(out)
        if db is None:
            return {"pushed": 0, "pending": len(rows)}
        res = {"pushed": 0, "pending": 0}
        ro = runs_outbox_path(experiment)
        if ro.exists():
            try:
                db.append("Runs", _read_rows(ro))
                ro.unlink()
            except Exception as e:
                res["error"] = str(e)
        if not out.exists():
            return res
        sent, since = _ledger(experiment)
        led = sent_ledger_path(experiment)
        if since is None:
            led.write_text(f"# since {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n", encoding="utf-8")
        todo, seen = [], set(sent)
        for r in rows:
            k = row_key(r)
            if k not in seen:
                seen.add(k)
                todo.append(r)
        for i in range(0, len(todo), 200):
            batch = todo[i:i + 200]
            try:
                res["pushed"] += db.append("Results", batch)
            except Exception as e:
                rest = todo[i:]
                out.write_text("".join(json.dumps(r, default=str, ensure_ascii=False) + "\n" for r in rest),
                               encoding="utf-8")
                res.update(pending=len(rest), error=str(e))
                return res
            with open(led, "a", encoding="utf-8") as f:
                f.write("".join(row_key(r) + "\n" for r in batch))
        out.unlink()
        return res


def outbox_runs_add(experiment: str, row: dict[str, Any]) -> None:
    p = runs_outbox_path(experiment)
    with _OUTBOX_LOCK:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")


class SheetPusher:
    """Writes every Results row to a local outbox first, then sends batches to the Sheet."""

    def __init__(self, experiment: str, run_id: str, snapshot_sha: Optional[str], enabled: bool, batch: int = 25):
        self.experiment, self.run_id, self.sha, self.batch = experiment, run_id, snapshot_sha, batch
        self.db = get_db() if enabled else None
        self.enabled = enabled
        self.n = 0
        self.pushed = 0
        self.last_error: Optional[str] = None

    def add(self, rec: dict[str, Any]) -> None:
        # A trial with an API/connection error is run again later, so it is not sent (it would appear twice).
        if not self.enabled or rec.get("error"):
            return
        outbox_add(self.experiment, result_row(rec, self.run_id, self.sha))
        self.n += 1
        if self.n % self.batch == 0:
            self.flush()

    def flush(self) -> None:
        if self.db is None:
            return
        try:
            r = push_pending(self.experiment)
            self.pushed += r["pushed"]
            self.last_error = r.get("error")       # cleared again once the Sheet is back
        except Exception as e:
            self.last_error = str(e)


# ============================================================================== results workbook (.xlsx)
def runs_log_path(experiment: str) -> Path:
    return RUNS_DIR / experiment / "runs.jsonl"


def log_run_locally(experiment: str, row: dict[str, Any]) -> None:
    p = runs_log_path(experiment)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")


def _jsonl(p: Path) -> list[dict[str, Any]]:
    out = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


WIDE = {"condition": 62, "reason": 60, "conclusion": 90, "plain_english": 90, "question": 60, "unit": 34,
        "chosen_hotel": 24, "focal_display": 26, "trial_id": 40, "notes": 30, "headline": 50, "pooled_over": 28,
        "models": 30, "blocks": 40, "hypothesis_ids": 14, "model_name": 22, "arm": 26, "ci95": 18}
RESULTS_README = [
    ["How AI Shopping Agents Read Product Reviews: results", ""],
    ["Summary", "START HERE. One row per hypothesis (pooled over the real models), one column per model, an OVERALL status row on top. Last column = conclusion."],
    ["Verdicts", "One row per hypothesis x test x model: estimate, 95% CI, p, q (Benjamini-Hochberg), equivalence test, verdict. Last column = conclusion."],
    ["Results", "One row per trial: the condition in plain words, the hotel the model chose (its rating and review count), whether it was the focal room, the focal room's signal, and the model's one-line reason."],
    ["Runs", "One row per run started from the Studio."],
    ["Numbers", "pp = percentage points of choice share. Logit = log-odds scale (P1b, P3a). p and q are rounded to 3 decimals."],
    ["Verdict words", "Effect = significant and not tiny. No meaningful effect = any effect is smaller than the margin (an informative null). Real but negligible = significant but tiny. Inconclusive = need more data. Pilot = descriptive only."],
]


def write_results_workbook(experiment: str, out: Optional[Path] = None, refresh: bool = True,
                           hypotheses: Optional[list[dict[str, Any]]] = None,
                           settings: Optional[dict[str, Any]] = None) -> Path:
    """runs/<exp>/analysis/results_workbook.xlsx with Summary, Verdicts, Results and Runs sheets, formatted like the
    Google Sheet (frozen header, filters, sensible widths, conclusion column last). refresh=True re-exports the raw
    logs and recomputes the analysis first."""
    import pandas as pd
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from review_lab import verdicts
    adir = RUNS_DIR / experiment / "analysis"
    if refresh:
        from review_lab import analysis
        from review_lab.export import export
        export(experiment)
        hyps = hypotheses or verdicts.default_hypotheses()
        res = analysis.compute(experiment, settings)
        analysis.analyze(experiment, settings)
        rows = verdicts.build_rows(res, hyps, settings or {}, experiment)
        verdicts.write_summary(res, rows, hyps, adir)
        pd.DataFrame(verdicts.round_rows(rows), columns=verdicts.VERDICT_COLUMNS).to_csv(
            adir / "verdicts.csv", index=False, encoding="utf-8-sig")
    read = lambda p: pd.read_csv(p, keep_default_na=False, na_values=[""], dtype=str) if p.exists() else pd.DataFrame()
    summary = read(adir / "00_summary.csv")
    verd = read(adir / "verdicts.csv")
    from review_lab.runner import read_jsonl
    res_rows = []
    for f in sorted((RUNS_DIR / experiment / "raw").glob("*.jsonl")):
        for rec in read_jsonl(f):
            res_rows.append(result_row(rec, "", rec.get("snapshot_sha")))
    results = pd.DataFrame(res_rows, columns=RESULT_COLUMNS)
    runs = pd.DataFrame(_jsonl(runs_log_path(experiment)), columns=RUN_COLUMNS)

    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for r in RESULTS_README + [["Experiment", experiment],
                               ["Made", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")]]:
        ws.append(r)
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 140
    ws["A1"].font = Font(bold=True, size=14)
    for row in ws.iter_rows(min_row=2):
        row[0].font = Font(bold=True)
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    head = PatternFill("solid", fgColor="2F55D4")
    overall = PatternFill("solid", fgColor="E8EEFD")

    def sheet(name: str, df: "pd.DataFrame", wrap: tuple[str, ...] = ()):
        sh = wb.create_sheet(name)
        cols = list(df.columns)
        if "conclusion" in cols:                      # conclusion always last
            cols = [c for c in cols if c != "conclusion"] + ["conclusion"]
        sh.append(cols)
        for rec in df[cols].itertuples(index=False):
            vals = []
            for v in rec:
                if v is None or (isinstance(v, float) and v != v):
                    vals.append("")
                    continue
                try:                                  # numbers stay numbers in Excel
                    vals.append(float(v) if isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?(e-?\d+)?", v.strip()) else v)
                except ValueError:
                    vals.append(v)
            sh.append(vals)
        for i, c in enumerate(cols, start=1):
            cell = sh.cell(row=1, column=i)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = head
            cell.alignment = Alignment(vertical="center")
            sh.column_dimensions[cell.column_letter].width = WIDE.get(c, max(10, min(18, len(c) + 3)))
        sh.freeze_panes = "B2" if name in ("Summary", "Verdicts") else "A2"
        if cols:
            sh.auto_filter.ref = sh.dimensions
        wrap_idx = [cols.index(c) + 1 for c in wrap if c in cols]
        if wrap_idx and sh.max_row <= 5000:
            for row in sh.iter_rows(min_row=2):
                for j in wrap_idx:
                    row[j - 1].alignment = Alignment(wrap_text=True, vertical="top")
        return sh

    s1 = sheet("Summary", summary, ("question", "conclusion"))
    if len(summary) and str(summary.iloc[0].get("hypothesis_id", "")) == "OVERALL":
        for c in s1[2]:
            c.fill = overall
            c.font = Font(bold=True)
    sheet("Verdicts", verd, ("conclusion",))
    sheet("Results", results)
    sheet("Runs", runs)
    p = Path(out) if out else adir / "results_workbook.xlsx"
    p.parent.mkdir(parents=True, exist_ok=True)
    wb.save(p)
    return p
