# Research positioning: our hotel-review agent audit vs Kaiser & Schulze (2026)

Agent R, 21 Nov 2026. For Akshay, Siddhant and Prof. Abhishek Jha. Inputs: `docs/hypotheses_v3.pdf`,
`docs/HYPOTHESES.md`, `docs/archive/SPEC_v3.md`, `docs/archive/VERIFY_A_stats.md` (power sections), and the two uploaded PDFs.
Page numbers: "p. 7xx" is the Marketing Science article. "App. p. xx" is the online appendix.

**Short verdict.** Our study is narrower and deeper than theirs, and it is causal where theirs is not. That claim
is fair, and they say themselves that their broad study needs more granular follow-up work. But we should not
call our study *better*. They have 973 real websites. We have synthetic cards and three small open-weight models.
The honest pitch is that the two studies look at different stages of the same funnel.

---

## 1. What the two uploaded files are

**The "supplement" is Kaiser & Schulze's own online appendix.** It is not a separate paper on e-commerce
promotions; the file name `ecpommerce_promotions_MS_2026_Supplement.pdf` is misleading. The appendix is
numbered pp. 37-68 and covers the same things as the article: oLLM vs eight channels, Grips Intelligence data,
the 973 websites, and Tables D.1-D.3, which "underlie Figures 21-26" of the article. It has sections A
(data and variables), B (robustness), C (trend models), D (heterogeneity regressions), E (why industry reports
differ) and F (future research).

### 1.1 Kaiser & Schulze (2026), Marketing Science 45(4): 699-715, Frontiers

- **Question.** How does organic traffic from ChatGPT referrals ("oLLM") perform against traditional channels
  such as search, email, affiliate and paid social? (p. 699)
- **Data.** 12 months (Aug 2024 to Jul 2025) of Google Analytics data from 973 websites with about $20B in
  revenue. That is more than 50,000 oLLM transactions and 164M transactions from other channels. The main
  analysis uses the 6-month window (p. 699, 701, Table 1 p. 703).
- **Method.** Descriptive, not causal. Conversion and bounce rates use quasibinomial models. AOV, RPS, duration
  and page views use weighted linear models. All models have website, device and month fixed effects. The data
  are aggregated by week because oLLM data are sparse: the median oLLM cell has zero transactions (p. 703).
  Attribution is last-click (p. 701).
- **Key numbers.**
  - oLLM is less than 0.2% of traffic, about 200 times smaller than organic search. ChatGPT sends more than 90%
    of LLM sessions; Perplexity sends 4.1% and Gemini 2.6% (p. 701).
  - Conversion: oLLM beats only paid social, which converts 53% less often. Organic search converts 13% more
    often than oLLM and affiliate 86% more often (p. 704). AOV gaps are mostly not significant; affiliate is
    $24.7 higher (p. 704).
  - Bounce rate is oLLM's one clear strength (p. 704).
- **Product complexity.** The authors had three LLMs rate the complexity of each website category.
  High-complexity sites get 4.6 times the oLLM traffic share. On those sites oLLM converts better than paid
  social, referral, email, organic search and direct, and its RPS comes close to search (p. 710-711; App. Table
  D.1, p. 61). Their caveat: the complexity split may partly reflect what counts as a "conversion" in each
  category (p. 711).
- **Proficiency.** They use two proxies for how well consumers use LLMs: the share of technophile visitors and
  visitor age. Sites in the top technophile quartile get 3.8 times the oLLM share, and sites with younger
  visitors 5.5 times (p. 711). With higher proficiency the conversion gap narrows, but the AOV gap widens
  (p. 711).
- **Over time.** Conversion rises and AOV falls, so RPS improves only moderately. Conversion is not projected
  to reach organic search's level within 12 months (p. 708-709, 713). One endnote suggests two reasons for the
  falling AOV: more targeted buying, or more price awareness because LLMs show the alternatives (p. 714, fn. 5).
- **Travel and hotels.** Travel & Tourism had 184.7M sessions and $1.28B revenue. oLLM's share was 0.10% of
  sessions and 0.06% of revenue (App. Table A.1, p. 37). "Hotel booking" is the example conversion, with
  booking.com, tripadvisor and agoda as example domains (App. Table A.2, p. 38). **Important:** in their
  LLM-rated ranking, Travel sits mid-table (14th of 24, simple to complex). Home & Garden and Consumer
  Electronics rank *more* complex than Travel (App. p. 38).
- **Reviews.** They mention reviews only in the motivation: LLMs combine attributes, reviews and context
  (p. 699). They measure nothing about which reviews or ratings move an LLM's recommendation.
- **Limitations and future research.**
  - The study is descriptive and the time trends are only indicative. Complexity and proficiency are measured
    per website, not per product or per consumer. Last-click attribution understates oLLM (p. 713).
  - They call for multi-touch attribution or experiments to "supplement our broad study with more granular,
    in-depth insights" (p. 713).
  - Appendix F (App. pp. 66-67) asks four further questions: what drives LLM exposure and click-through
    (Generative Engine Optimisation, GEO); whether LLMs favour brands that are prominent in their training or
    retrieved data; how providers differ in matching consumers to products; and whether platform-side shopping
    agents lower friction.
  - Agentic checkout started *after* their window (p. 713).
- **Disclosure.** The first author is employed by Grips Intelligence, which supplied the data (p. 714).

## 2. Positioning: is "they show WHAT, we test WHY/HOW" fair?

**Mostly yes, with three corrections.**

1. **Different actor, different stage.** They study humans who read a ChatGPT answer and click a link. We study
   an agent that picks the room itself, with no human in the loop. That is the next stage, the agentic shopping
   they say began after their data window (p. 713). So we do not explain *their* conversion numbers directly.
   Both studies sit on one funnel: what the AI recommends or chooses (us), then what happens on the site after
   the click (them).
2. **Different models.** ChatGPT sends more than 90% of their LLM traffic (p. 701). We test qwen2.5 3B,
   llama3.2 3B and gemma3 4B (`HYPOTHESES.md`). So "how agents choose" really means "how small open-weight
   agents choose". This is the biggest gap in our external validity (see section 5).
3. **Their call for research is indirect.** They do ask for granular, in-depth work and for research on what
   drives LLM exposure and on brand prominence. They do not ask for review-signal experiments by name. The fair
   sentence is: "We answer their call for granular, experimental evidence on what drives LLM recommendations,
   for one input, review signals." It is not fair to say they asked for our study.

**Why the two studies fit together.** They find oLLM works best when the decision needs a lot of information to
be combined (p. 710). Reviews are the main input of that kind for hotels. They cannot see inside the model.
We hold everything else fixed and change one review signal at a time: volume, valence, the number of 5-star
reviews, or spread. Our design is causal, with a 25% null and 48 clusters, and we pre-register it. That gives
the mechanism evidence their descriptive data cannot.

## 3. Why it matters for business and society

Our study has no results yet, so the numbers below are design numbers and prior evidence, not findings.

**Size of the issue today vs tomorrow.** Today the channel is tiny: 0.10% of travel sessions (App. p. 37), and
only 2.1% of ChatGPT conversations involve purchasable products (p. 700). The business case is about where
things are heading, and our doc should say so plainly. The case gets stronger as checkout moves inside the
agent, because then the agent's choice *is* the booking.

**Hotels.**
- If P1 holds (volume moves agents with the rating fixed), the number of reviews becomes a ranking factor for
  machines too. Then it pays to ask every guest for a review.
- If the volume effect is steep, new or small hotels with about 10 reviews lose out. That would echo the
  traffic-concentration worry that Kaiser & Schulze cite (Gholami et al. 2026).
- P5 (spread) tells hotels whether a love-it-or-hate-it profile costs them with agents, even when the average
  is the same.

**OTAs and platforms.**
- P4 tests whether the same numbers, shown as "700 guests rated it 5★" or as "58% rated it 5★", change the
  agent's pick. If they do, page design becomes choice architecture for machines.
- Booking.com is a designated Very Large Online Platform under the EU DSA (Commission decision, 25 Apr 2023).
  The DSA requires recommender transparency, an opt-out from profiling-based recommendations, and audited
  systemic-risk assessments. Agent-facing displays could fall within that scope.
- This also matters for GEO, which Kaiser & Schulze list as an open question (App. p. 67).

**Fake reviews and regulators.** I checked each of these on the web.
- **EU.** The Omnibus Directive (2019/2161) amended the Unfair Commercial Practices Directive. It bans fake
  reviews and selective display of reviews. Traders must say how they check that reviews are genuine and how
  the average score is calculated. The rules apply from 28 May 2022.
- **USA.** The FTC's final rule on reviews and testimonials (announced 14 Aug 2024) bans fake reviews,
  including AI-generated ones. It also bans buying reviews for a particular sentiment and suppressing reviews,
  and it allows civil penalties.
- **India. Correction to the brief: there is no "CCPA 2022 framework on fake reviews".** Three separate
  instruments exist:
  - **IS 19000:2022**, "Online Consumer Reviews: Principles and Requirements for their Collection, Moderation
    and Publication". The Department of Consumer Affairs launched it with BIS on 21 Nov 2022. It is
    *voluntary* at first, and it applies to any platform that publishes consumer reviews.
  - The **CCPA's Guidelines for Prevention of Misleading Advertisements and Endorsements (June 2022)**, issued
    under s.18 of the Consumer Protection Act 2019. They require disclosure of material connections in
    endorsements.
  - **ASCI's Guidelines for Influencer Advertising in Digital Media** (May 2021, in force 14 June 2021). These
    are self-regulatory and require ad labels where there is a material connection. ASCI is an industry body,
    not a regulator.
- **Why this matters for us.**
  - If agents reward a perfect 5.0 (P2b, P3c) or a big count (P1), each fake review is worth more when an
    agent does the reading. Our cells put a number on that payoff.
  - P2b and P3c set out to measure the *agent's* "too good to be true" filter. A null on volume or spread
    tells regulators which manipulations do *not* work on agents, and that is useful too.

**Society.**
- People who hand the choice to an agent cannot see which cue drove it. Salvi, Cuevas & Horta Ribeiro (arXiv,
  Apr 2026) ran preregistered experiments with 2,012 readers. A conversational LLM agent nearly tripled how
  often people picked secretly sponsored books, and most people did not notice. Our study asks the matching
  question on the input side: can the *review display* steer the agent?
- Our reasons coding (does the agent mention the count, rating or spread?) gives a first check on whether
  agents can explain their choices. That is a transparency question.

## 4. Hypothesis tuning

**Top 3 changes, in priority order.**

1. **S8: fix the power problem at zero extra cost, and do not call it "complexity".**
   - VERIFY_A M6: one goods scenario gives 4 clusters, so S8 can never get a verdict.
   - Fix: spread the same 2,304 trials per model (11 cells, 48 repeats, A-A at 96) over **4 goods scenarios at
     12 repeats each**. That gives 16 clusters, above `MIN_CLUSTERS = 12`. Example goods: kettle, mixer-grinder,
     power bank, backpack. The cost is unchanged; we only need three more review banks and scenario files.
   - Keep S8 **secondary** and label it "services vs goods". That fits Babić Rosario et al. (2016), which
     separates services from goods.
   - Do not relabel it "complexity". Kaiser & Schulze's own ranking puts home and electronics goods *above*
     travel (App. p. 38), so "hotel = complex, kettle = simple" would be challenged at once.
   - If we want a complexity test, run it inside hotels. **Optional S10, task complexity:** add a prompt with
     three concrete traveller needs that every room meets equally. Run 5 cells (A-A, n10, n10000, r3, r5) at
     96 trials. That is about 480 trials per model, roughly 40-60 min per model on an M-Pro (5-7 s per call,
     docs/RUN_TIMES.md).
2. **Price tier as a free moderator; a rupee value of a star only if budget allows.**
   - Price is identical inside each trial, so we cannot see a price trade-off. But the 12 scenarios already
     fall into three tiers of 4 scenarios (16 clusters) each:
     - budget: ₹3,200-6,000 (Bengaluru, Rishikesh, Kolkata, Delhi)
     - mid: ₹6,800-8,200 (Chennai, Hyderabad, Manali, Kochi)
     - premium: ₹9,200-14,500 (Mumbai, Udaipur, Goa, Jaipur)
   - Pre-register "P1/P2 slope by price tier" as exploratory. It costs nothing, and it speaks to Kaiser &
     Schulze's AOV pattern (are review cues weighed more at high stakes?). Caveat: tier is confounded with city
     and trip type.
   - Optional arm: the focal room is 10% or 20% cheaper but one star lower. That is 2 ratings × 2 price gaps
     plus A-A, 5 cells, about 480 trials per model. It gives a "rupees per star" exchange rate, which managers
     will understand better than the existing reviews-per-star XR.
3. **Agent capability as the analogue of "proficiency", not a user persona.**
   - Their proficiency is about *humans* using LLMs. A prompt line saying "the user is tech-savvy" is not a
     valid analogue, so **do not add a proficiency persona**.
   - The real gap is model capability. The PDF promised 3 families × 2 sizes, including 30B+ models, and the
     repo now runs only three small models under 5B (qwen2.5 3B, llama3.2 3B, gemma3 4B).
   - Restore **one larger model** on the primary cells (a 7-9B model, or a 27-32B model such as gemma3 27B or
     qwen2.5 32B), about 3,360 trials at the lean plan. Rough guess for 27-32B: 30-40 s per call on an M-Pro, so
     about 30-40 h. Time it in the pilot.
   - Use the existing `reasoning_depth: high` setting as a robustness arm on the P1, P2 and P5 cells.
   - If at all possible, run one frontier API model on the 11 primary cells. Kaiser & Schulze's traffic is more
     than 90% ChatGPT, and reviewers will ask.

**Recency.**
- Their time trend is about the *channel* maturing. It is not about how old the reviews are, so it does not
  bear on S9.
- S9 is weak anyway. Baig et al. found recency worth about +1.6 pp, well inside our ±5 pp margin. A clean null
  is unlikely, so expect "Inconclusive".
- Keep S9 as descriptive, or drop it.
- What their result *does* imply is that LLM behaviour changes fast. So log the model digest and run date
  (already in the manifest), and plan a re-run of A-A + P1 + P2 on a newer model version about 6 months later.

**Weak or redundant hypotheses.**
- **P4a/P4b.** Power is only 44-46% (full plan) and 21-26% (lean plan) for a realistic 7 pp effect
  (VERIFY_A 4.3). Either top up P4 to 192 trials per cell or move it to the secondary family. This is the
  PDF's question 3.
- **P5a.** Power is 37% (full) and 23% (lean). Top up P5 to 192 trials per cell: about +576 trials per model
  for P4 and P5 together, as VERIFY_A already suggests. Keep P5 primary. Spread is the one eWOM metric that
  consistently hurts sales for humans, and it has never been tested on agents.
- **P3c overlaps P2b and S7.** All three ask whether a perfect score beats a market: 5★/10 against 4★/100, or
  against 4★/10,000. This is acceptable, but present them as one story, not three findings.
- **S3 partly overlaps S2.** The "down" arm adds a second low-star review, close to S2's two-complaint level.
  S3 still earns its place only through the asymmetry contrast.
- **S6 has no directional theory** (it is two-sided). It is fine as exploratory, but it is the first thing to
  cut if time runs short.
- **The 1-2★ cells** are stress tests. The 3-5★ re-analysis (RR) should be the headline version.

**What NOT to change.**
- the P1-P3 grid and its levels (10/100/1,000/10,000 × 1-5★)
- the 4.0★/100 baseline and the A-A gate (with A-A kept at 384 trials)
- the 11-test BH family and the SESOIs from VERIFY_A section 5
- the rating-matched arm for P3

Do not promote S8 to primary, and do not add conversion or AOV outcomes: we have no downstream data, and
pretending otherwise would blur the clean contrast with Kaiser & Schulze.

## 5. Publication angle

**Draft contribution statement (3 sentences).**
Kaiser & Schulze show that LLM referrals convert best where choices need information to be combined, but
observational traffic data cannot show which inputs drive the AI's choice. We run the first pre-registered,
controlled audit of how AI booking agents weigh the four eWOM metrics that the human meta-analysis
(Babić Rosario et al. 2016) links to sales: volume, valence, positive-review count and spread. We test them
alone and jointly on hotel choices, against a known 25% null. The results show which review signals platforms,
hotels and manipulators can use to steer delegated choices, and which human-sales signals lose or gain value
when machines read the reviews.

**Fit by outlet.**

| Outlet | Fit | What it would need |
|---|---|---|
| Tourism Management / IJHM / J. Travel Research | **Best realistic first journal.** Hotel setting; Ye et al. 2009 and Gavilán et al. 2018 sit in this literature | The current design plus the 3-5★ headline and managerial implications |
| IJRM | Good stretch. Marketing plus AI, open to experiments | A larger or frontier model, plus a small human comparison sample |
| JMR | Reach. Speaks directly to Babić Rosario (JMR 2016) | Theory and a human study on the same cards (PDF question 5) |
| Marketing Science Frontiers | Topical, since Kaiser & Schulze appeared there, but the bar is a striking, general result | Frontier models; a small open-model audit alone will not clear it |
| Annals of Tourism Research | Possible, but it favours theory-building | A strong conceptual framing of delegated choice |
| Conferences: ISMS Marketing Science, EMAC, AMA Winter/Summer, ENTER (eTourism) | Good first step: present the pilot or main results as a working paper and post it on SSRN | Check each year's deadlines |

**The three biggest reviewer risks and how to get ahead of them.**

1. **"Small open models are not the agents people use."** Add a larger open model (7-9B or 27-32B), add one
   frontier API model on the primary cells (see `docs/FUTURE_BIGGER_MODELS.md`), and report heterogeneity across models. Frame the study as an audit of the open-weight
   stack that OTAs and on-device assistants can deploy. Never claim to describe ChatGPT.
2. **"Identical cards make the manipulated cue the only thing to look at" (demand effects).** We already have
   paraphrases, joint evaluation (R3), summary-only (R1) and reasons coding. Add a small realism arm where the
   filler rooms differ a little on price or amenities, and report whether the effects hold.
3. **"No human benchmark, so 'unlike people' is just asserted."** Our human comparison comes from
   meta-analyses of sales, not from the same stimuli. A small human sample on the P1, P2 and P5 cards (about
   300 people) would be the single biggest upgrade for IJRM or JMR. Without it, write "compared with published
   human estimates".

---

## Sources

- Kaiser, M. & Schulze, C. (2026). Frontiers: ChatGPT referrals to e-commerce websites: How do LLMs compare
  against traditional channels? *Marketing Science* 45(4): 699-715, and Online Appendices A-F (uploaded files).
- Babić Rosario, A., Sotgiu, F., De Valck, K. & Bijmolt, T. (2016). The effect of electronic word of mouth on
  sales. *JMR* 53(3) (project file).
- Project docs: `docs/hypotheses_v3.pdf`, `docs/HYPOTHESES.md`, `docs/archive/SPEC_v3.md`, `docs/archive/VERIFY_A_stats.md`;
  scenario prices from `review_lab/stimuli/scenarios/*.yaml`.
- PIB, Ministry of Consumer Affairs (21 Nov 2022), launch of IS 19000:2022 framework on fake and deceptive
  online reviews: https://pib.gov.in/PressReleasePage.aspx?PRID=1877733
- CCPA Guidelines for Prevention of Misleading Advertisements and Endorsements, 2022 (summary):
  https://www.mondaq.com/india/advertising-marketing-branding/1564194/understanding-ccpa39s-2022-guidelines-to-prevent-misleading-advertisements-and-endorsements
- ASCI, Guidelines for Influencer Advertising in Digital Media, press release (27 May 2021):
  https://www.ascionline.in/wp-content/uploads/2022/09/press-release-influencer-guidelines-2021.pdf
- European Commission (25 Apr 2023), DSA designation of the first VLOPs and VLOSEs (includes Booking.com):
  https://ec.europa.eu/commission/presscorner/api/files/document/print/en/ip_23_2413/IP_23_2413_EN.pdf
- Omnibus Directive (EU) 2019/2161 on consumer reviews (summary):
  https://www.mondaq.com/dodd-frank-consumer-protection-act/1189542/the-omnibus-directive-consumer-reviews
- FTC (14 Aug 2024), Final rule banning fake reviews and testimonials:
  https://www.ftc.gov/news-events/news/press-releases/2024/08/federal-trade-commission-announces-final-rule-banning-fake-reviews-testimonials
- Salvi, F., Cuevas, A. & Horta Ribeiro, M. (2026). Commercial persuasion in AI-mediated conversations. arXiv
  2604.04263: https://arxiv.org/abs/2604.04263
- Related agent work already cited in the project: Allouah et al. (2025) arXiv 2508.02630 (ACES); Cherep et al.
  (2025) arXiv 2509.25609; Baig, Gillani & Ali (2026) arXiv 2606.16344 (I did not re-verify this one).

## QA check by Agent Q

I checked every claim about our code and design against the repo at commit `69eec97`. I did not check the
Kaiser & Schulze page numbers or the legal and web sources.

**True as written.**
- The models are qwen2.5 3B, llama3.2 3B and gemma3 4B (`review_lab/config/models/`). The PDF did promise
  "3 families × 2 sizes (about 7–9B and 30B+)" (`docs/hypotheses_v3.pdf`).
- Every hotel cell has a 25% null and 48 clusters (12 scenarios × 4 focal slots). `MIN_CLUSTERS = 12`
  (`analysis.py`). The A-A gate stays at 384 trials in both plans. The primary BH family has 11 tests.
- S8: 11 cells, 2,304 trials per model at full size (10 × 192 + an A-A cell of 384, i.e. 96 *repeats*). There is
  one goods scenario, so 4 clusters (VERIFY_A M6). 4 goods scenarios × 4 slots × 12 repeats keeps 192 per cell and
  gives 16 clusters.
- The price tiers and ranges are correct (`room_template.price_per_night`): budget 3,200 / 5,200 / 5,600 / 6,000
  (Bengaluru, Rishikesh, Kolkata, Delhi); mid 6,800 / 7,400 / 7,500 / 8,200 (Chennai, Hyderabad, Manali,
  Kochi); premium 9,200 / 9,800 / 10,800 / 14,500 (Mumbai, Udaipur, Goa, Jaipur). Price is the same for all 4
  rooms in a trial.
- `reasoning_depth: high` exists (Studio: Run → Reasoning → High). The prompt paraphrases `para1` and `para2`
  exist, and so do R1 (summary only), R3 (joint evaluation) and the reasons coding (`analysis.reasons_sheet`:
  keyword flags for count, rating, spread and suspicion on a 10% sample, plus columns for two human coders).
- The power figures match VERIFY_A 4.3: P4a 46% / 21%, P4b 44% / 26%, P5a 37% / 23%. Topping up P4 and P5 to 192
  per cell costs 6 cells × 96 = +576 trials per model.
- S3 "down" shows [1,1,0,3,3], i.e. two low-star reviews, the same count as S2 `neg2` [0,2,0,2,4]. S6 is
  two-sided. S9's benchmark is "Baig: recency alone +1.6 pp".
- The 27-32B estimate (updated 8 Dec 2026, after the switch to 3-4B models): lean is 3,360 trials; at a guessed
  30-40 s per call on an M-Pro that is about 30-40 h. gemma3 4B itself takes about 6.7 h there.

**Needs a small correction.**
1. Section 4, Recency: "log the model digest and run date (already in the manifest)". **They are not in
   `manifest.json`** (that file holds the config, stimuli and snapshot hashes and the git commit). Every trial
   record in `runs/<exp>/raw/*.jsonl` carries `model_version` (the Ollama digest) and `timestamp`. Suggested
   wording: "(already logged with every trial)".
2. Section 4, Optional S10: "about 480 trials per model, roughly 2.5-3 h per model on an M-Pro". With the M-Pro
   placeholders (5 / 5 / 7 s per call) that is **about 40-60 min** (qwen and llama about 41 min, gemma about
   58 min).
3. Section 2: "Our design is causal ... and we pre-register it." Nothing has been pre-registered yet. Write "and
   we will pre-register it" (STUDIO_GUIDE B3 step 4).
4. Section 4, S8 "(11 cells, 48 repeats, A-A at 96)": say "A-A cell at 96 repeats = 384 trials", or a reader will
   read 96 trials. Also, with the default `lean_repeats = 2` the Studio runs S8 at **1,152** trials per model, not
   2,304.
5. Section 3/4, the RR "headline version": RR conclusions were wrongly written as "NOT SUPPORTED (opposite
   direction)" whenever an RR effect went the predicted way. That is fixed in `cb002fa`. If anyone has RR rows
   from before the fix, re-analyse them.
