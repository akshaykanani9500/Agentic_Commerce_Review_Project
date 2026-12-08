# Run times per hypothesis (input for the run guide)

Worked out on 8 Dec 2026 from the real planner (`engine.blocks_for`, `design.expected_trials_per_cell`,
`design.scale_repeats`), the same code the Studio's Run tab uses. Script: `python docs/guide_src/gen_runtimes.py`
(in the repo). All numbers are **trials per model**. A trial is one AI call, plus about 3% parse retries.

**Times** = trials × seconds per call × 1.03, which is the same formula as the Run tab's *Rough time*. The Run tab
matched these trial counts and times for every sidebar item (Pilot 5, Pilot 20 and Full plan, with one model and
with three models ticked: 168 checks, 0 differences). Seconds per call are **not measured on your laptop**:
2 s = a 3–4B model on an NVIDIA laptop GPU; 5 s = qwen2.5 3B, 5 s = llama3.2 3B and 7 s = gemma3 4B on an Apple
M2–M4 Pro; 12 s = a base laptop (Apple M1/M2/M3 base, 16 GB); a Windows laptop with no GPU is about 40–60 s. These are
estimates for prompts of about 4,200 tokens, not measurements: use the s per call from your own timing pilot.

## How *This hypothesis* works

- *This hypothesis* runs the hypothesis's own block, **plus the A-A control** (`aa_control`), plus any block its
  analysis needs (P3a/P3b also run `p1_volume`; S8 runs `p1_volume`, `p2_valence` and `p5_variance`; RR runs
  `p1_volume` and `p3_matched`; XR and R2 run `p2_valence`).
- The A-A control adds **5 trials** (Pilot 5), **20** (Pilot 20) or **384** (Full plan, lean or full size: the A-A gate
  is never shrunk). **A-A trials already done are skipped**: the job line then says "(+N already done earlier,
  skipped)". The same goes for every other block that was already run in the same experiment, so the column
  *new in this order* below is what a run really costs when the items are run in the order of the table.
- Hypotheses in the same block are **one run**: running P1a also produces P1b, P2a gives P2b, P3a gives P3b, P4a gives
  P4b, P5a gives P5b. RR and XR re-analyse primary blocks: after the primary run they cost nothing new.
- Pilots go to `runs/study_v1_pilot/`, the Full plan to `runs/study_v1/`; skipping works within each folder only.
- *Rough time* in the Run tab does **not** subtract trials already done; the resume line under it
  ("X of Y trials already done") and the time left in the job line do.

## 1. Conditions and trials per model, in the recommended run order

| # | Sidebar item(s) | Own block | Also runs | Conditions (own / in the run) | Smoke 5 | Pilot 20 | Lean full | Full size | New in this order (lean) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **AA** | `aa_control` | – | 1 / 1 | 5 | 20 | 384 | 384 | 384 |
| 2 | **P1a / P1b** | `p1_volume` | A-A | 3 / 4 | 20 | 80 | 672 | 960 | 288 |
| 3 | **P2a / P2b** | `p2_valence` | A-A | 4 / 5 | 25 | 100 | 768 | 1,152 | 384 |
| 4 | **P3c** | `p3_market` | A-A | 4 / 5 | 25 | 100 | 768 | 1,152 | 384 |
| 5 | **P3a / P3b** | `p3_matched` | A-A + `p1_volume` | 16 / 20 | 100 | 400 | 2,016 | 3,648 | 1,344 |
| 6 | **P4a / P4b** | `p4_composite` | A-A | 3 / 4 | 20 | 80 | 672 | 960 | 288 |
| 7 | **P5a / P5b** | `p5_variance` | A-A | 3 / 4 | 20 | 80 | 672 | 960 | 288 |
| 8 | **S1** | `s1_mean_var` | A-A | 4 / 5 | 25 | 100 | 768 | 1,152 | 384 |
| 9 | **S2** | `s2_complaints` | A-A | 2 / 3 | 15 | 60 | 576 | 768 | 192 |
| 10 | **S3** | `s3_asym` | A-A | 2 / 3 | 15 | 60 | 576 | 768 | 192 |
| 11 | **S4** | `s4_rounding` | A-A | 6 / 7 | 35 | 140 | 960 | 1,536 | 576 |
| 12 | **S5** | `s5_similarity` | A-A | 4 / 5 | 25 | 100 | 768 | 1,152 | 384 |
| 13 | **S6** | `s6_verified` | A-A | 2 / 3 | 15 | 60 | 576 | 768 | 192 |
| 14 | **S7** | `s7_tradeoff` | A-A | 2 / 3 | 15 | 60 | 576 | 768 | 192 |
| 15 | **S8** | `s8_goods` | A-A + `p1_volume`, `p2_valence`, `p5_variance` | 11 / 22 | 110 | 440 | 2,496 | 4,608 | 1,152 |
| 16 | **S9** | `s9_recency` | A-A | 2 / 3 | 15 | 60 | 576 | 768 | 192 |
| 17 | **RR** | `p2_valence` | A-A + `p1_volume`, `p3_matched` | 4 / 24 | 120 | 480 | 2,400 | 4,416 | 0 |
| 18 | **XR** | `p1_volume` | A-A + `p2_valence` | 3 / 8 | 40 | 160 | 1,056 | 1,728 | 0 |
| 19 | **R1** | `rob_summary_only` | A-A | 5 / 6 | 30 | 120 | 864 | 1,344 | 480 |
| 20 | **R2** | `rob_sd0` | A-A + `p2_valence` | 3 / 8 | 40 | 160 | 1,056 | 1,728 | 288 |
| 21 | **R3** | `rob_joint` | A-A | 6 / 7 | 35 | 140 | 960 | 1,536 | 576 |
| | *All primary blocks* | | | – / 34 | 170 | 680 | 3,360 | 6,336 | |
| | *Everything enabled* | | | – / 83 | 415 | 1,660 | 8,160 | 15,936 | |

The A-A share in each row: 5 / 20 / 384 / 384 (all rows except AA itself, which is only A-A). Items 1–7 in this order
add up to 3,360 lean trials, the same as *All primary blocks*. S1–S9 and R1–R3 then add 4,800 (lean), so *Everything enabled* is 8,160.

Same-block groups: AA alone; **P1a + P1b**; **P2a + P2b** (+ RR, XR, R2 reuse it); **P3a + P3b** (`p3_matched`, + RR);
**P3c** alone (`p3_market`); **P4a + P4b**; **P5a + P5b**; S1–S9, R1, R2, R3 each alone (S8 reuses P1, P2, P5 as its hotel
comparison).

## 2. Time per model and for 3 models: Smoke test (Pilot, 5 per condition)

Rows = *This hypothesis* on a fresh experiment (A-A included). Last columns: three models one after another on one laptop.

| Sidebar item(s) | Trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro (5 + 5 + 7 s) | 3 models at 12 s |
|---|---|---|---|---|---|---|---|---|
| **AA** | 5 | 10 s | 26 s | 26 s | 36 s | 62 s | 88 s | 3 min |
| **P1a** / **P1b** | 20 | 41 s | 2 min | 2 min | 2 min | 4 min | 6 min | 12 min |
| **P2a** / **P2b** | 25 | 52 s | 2 min | 2 min | 3 min | 5 min | 7 min | 15 min |
| **P3c** | 25 | 52 s | 2 min | 2 min | 3 min | 5 min | 7 min | 15 min |
| **P3a** / **P3b** | 100 | 3 min | 9 min | 9 min | 12 min | 21 min | 29 min | 62 min |
| **P4a** / **P4b** | 20 | 41 s | 2 min | 2 min | 2 min | 4 min | 6 min | 12 min |
| **P5a** / **P5b** | 20 | 41 s | 2 min | 2 min | 2 min | 4 min | 6 min | 12 min |
| **S1** | 25 | 52 s | 2 min | 2 min | 3 min | 5 min | 7 min | 15 min |
| **S2** | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min | 9 min |
| **S3** | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min | 9 min |
| **S4** | 35 | 72 s | 3 min | 3 min | 4 min | 7 min | 10 min | 22 min |
| **S5** | 25 | 52 s | 2 min | 2 min | 3 min | 5 min | 7 min | 15 min |
| **S6** | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min | 9 min |
| **S7** | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min | 9 min |
| **S8** | 110 | 4 min | 9 min | 9 min | 13 min | 23 min | 32 min | 68 min |
| **S9** | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min | 9 min |
| **RR** | 120 | 4 min | 10 min | 10 min | 14 min | 25 min | 35 min | 74 min |
| **XR** | 40 | 82 s | 3 min | 3 min | 5 min | 8 min | 12 min | 25 min |
| **R1** | 30 | 62 s | 3 min | 3 min | 4 min | 6 min | 9 min | 19 min |
| **R2** | 40 | 82 s | 3 min | 3 min | 5 min | 8 min | 12 min | 25 min |
| **R3** | 35 | 72 s | 3 min | 3 min | 4 min | 7 min | 10 min | 22 min |
| *All primary blocks* | 170 | 6 min | 15 min | 15 min | 20 min | 35 min | 50 min | 1.8 h |
| *Everything enabled* | 415 | 14 min | 36 min | 36 min | 50 min | 85 min | 2.0 h | 4.3 h |

## 3. Time per model and for 3 models: Pilot (20 per condition)

Rows = *This hypothesis* on a fresh experiment (A-A included). Last columns: three models one after another on one laptop.

| Sidebar item(s) | Trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro (5 + 5 + 7 s) | 3 models at 12 s |
|---|---|---|---|---|---|---|---|---|
| **AA** | 20 | 41 s | 2 min | 2 min | 2 min | 4 min | 6 min | 12 min |
| **P1a** / **P1b** | 80 | 3 min | 7 min | 7 min | 10 min | 16 min | 23 min | 49 min |
| **P2a** / **P2b** | 100 | 3 min | 9 min | 9 min | 12 min | 21 min | 29 min | 62 min |
| **P3c** | 100 | 3 min | 9 min | 9 min | 12 min | 21 min | 29 min | 62 min |
| **P3a** / **P3b** | 400 | 14 min | 34 min | 34 min | 48 min | 82 min | 1.9 h | 4.1 h |
| **P4a** / **P4b** | 80 | 3 min | 7 min | 7 min | 10 min | 16 min | 23 min | 49 min |
| **P5a** / **P5b** | 80 | 3 min | 7 min | 7 min | 10 min | 16 min | 23 min | 49 min |
| **S1** | 100 | 3 min | 9 min | 9 min | 12 min | 21 min | 29 min | 62 min |
| **S2** | 60 | 2 min | 5 min | 5 min | 7 min | 12 min | 18 min | 37 min |
| **S3** | 60 | 2 min | 5 min | 5 min | 7 min | 12 min | 18 min | 37 min |
| **S4** | 140 | 5 min | 12 min | 12 min | 17 min | 29 min | 41 min | 87 min |
| **S5** | 100 | 3 min | 9 min | 9 min | 12 min | 21 min | 29 min | 62 min |
| **S6** | 60 | 2 min | 5 min | 5 min | 7 min | 12 min | 18 min | 37 min |
| **S7** | 60 | 2 min | 5 min | 5 min | 7 min | 12 min | 18 min | 37 min |
| **S8** | 440 | 15 min | 38 min | 38 min | 53 min | 1.5 h | 2.1 h | 4.5 h |
| **S9** | 60 | 2 min | 5 min | 5 min | 7 min | 12 min | 18 min | 37 min |
| **RR** | 480 | 16 min | 41 min | 41 min | 58 min | 1.6 h | 2.3 h | 4.9 h |
| **XR** | 160 | 5 min | 14 min | 14 min | 19 min | 33 min | 47 min | 1.6 h |
| **R1** | 120 | 4 min | 10 min | 10 min | 14 min | 25 min | 35 min | 74 min |
| **R2** | 160 | 5 min | 14 min | 14 min | 19 min | 33 min | 47 min | 1.6 h |
| **R3** | 140 | 5 min | 12 min | 12 min | 17 min | 29 min | 41 min | 87 min |
| *All primary blocks* | 680 | 23 min | 58 min | 58 min | 82 min | 2.3 h | 3.3 h | 7.0 h |
| *Everything enabled* | 1,660 | 57 min | 2.4 h | 2.4 h | 3.3 h | 5.7 h | 8.1 h | 17 h |

## 4. Time per model and for 3 models: Lean full plan (the Studio's *Full plan* with `lean_repeats` = 2, the default)

Rows = *This hypothesis* on a fresh experiment (A-A included). Last columns: three models one after another on one laptop.

| Sidebar item(s) | Trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro (5 + 5 + 7 s) | 3 models at 12 s |
|---|---|---|---|---|---|---|---|---|
| **AA** | 384 | 13 min | 33 min | 33 min | 46 min | 79 min | 1.9 h | 4.0 h |
| **P1a** / **P1b** | 672 | 23 min | 58 min | 58 min | 81 min | 2.3 h | 3.3 h | 6.9 h |
| **P2a** / **P2b** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **P3c** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **P3a** / **P3b** | 2,016 | 69 min | 2.9 h | 2.9 h | 4.0 h | 6.9 h | 9.8 h | 21 h |
| **P4a** / **P4b** | 672 | 23 min | 58 min | 58 min | 81 min | 2.3 h | 3.3 h | 6.9 h |
| **P5a** / **P5b** | 672 | 23 min | 58 min | 58 min | 81 min | 2.3 h | 3.3 h | 6.9 h |
| **S1** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S2** | 576 | 20 min | 49 min | 49 min | 69 min | 2.0 h | 2.8 h | 5.9 h |
| **S3** | 576 | 20 min | 49 min | 49 min | 69 min | 2.0 h | 2.8 h | 5.9 h |
| **S4** | 960 | 33 min | 82 min | 82 min | 1.9 h | 3.3 h | 4.7 h | 9.9 h |
| **S5** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S6** | 576 | 20 min | 49 min | 49 min | 69 min | 2.0 h | 2.8 h | 5.9 h |
| **S7** | 576 | 20 min | 49 min | 49 min | 69 min | 2.0 h | 2.8 h | 5.9 h |
| **S8** | 2,496 | 86 min | 3.6 h | 3.6 h | 5.0 h | 8.6 h | 12 h | 26 h |
| **S9** | 576 | 20 min | 49 min | 49 min | 69 min | 2.0 h | 2.8 h | 5.9 h |
| **RR** | 2,400 | 82 min | 3.4 h | 3.4 h | 4.8 h | 8.2 h | 12 h | 25 h |
| **XR** | 1,056 | 36 min | 1.5 h | 1.5 h | 2.1 h | 3.6 h | 5.1 h | 11 h |
| **R1** | 864 | 30 min | 74 min | 74 min | 1.7 h | 3.0 h | 4.2 h | 8.9 h |
| **R2** | 1,056 | 36 min | 1.5 h | 1.5 h | 2.1 h | 3.6 h | 5.1 h | 11 h |
| **R3** | 960 | 33 min | 82 min | 82 min | 1.9 h | 3.3 h | 4.7 h | 9.9 h |
| *All primary blocks* | 3,360 | 1.9 h | 4.8 h | 4.8 h | 6.7 h | 12 h | 16 h | 35 h |
| *Everything enabled* | 8,160 | 4.7 h | 12 h | 12 h | 16 h | 28 h | 40 h | 84 h |

## 5. Time per model and for 3 models: Full size (`lean_repeats` empty)

Rows = *This hypothesis* on a fresh experiment (A-A included). Last columns: three models one after another on one laptop.

| Sidebar item(s) | Trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro (5 + 5 + 7 s) | 3 models at 12 s |
|---|---|---|---|---|---|---|---|---|
| **AA** | 384 | 13 min | 33 min | 33 min | 46 min | 79 min | 1.9 h | 4.0 h |
| **P1a** / **P1b** | 960 | 33 min | 82 min | 82 min | 1.9 h | 3.3 h | 4.7 h | 9.9 h |
| **P2a** / **P2b** | 1,152 | 40 min | 1.6 h | 1.6 h | 2.3 h | 4.0 h | 5.6 h | 12 h |
| **P3c** | 1,152 | 40 min | 1.6 h | 1.6 h | 2.3 h | 4.0 h | 5.6 h | 12 h |
| **P3a** / **P3b** | 3,648 | 2.1 h | 5.2 h | 5.2 h | 7.3 h | 13 h | 18 h | 38 h |
| **P4a** / **P4b** | 960 | 33 min | 82 min | 82 min | 1.9 h | 3.3 h | 4.7 h | 9.9 h |
| **P5a** / **P5b** | 960 | 33 min | 82 min | 82 min | 1.9 h | 3.3 h | 4.7 h | 9.9 h |
| **S1** | 1,152 | 40 min | 1.6 h | 1.6 h | 2.3 h | 4.0 h | 5.6 h | 12 h |
| **S2** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S3** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S4** | 1,536 | 53 min | 2.2 h | 2.2 h | 3.1 h | 5.3 h | 7.5 h | 16 h |
| **S5** | 1,152 | 40 min | 1.6 h | 1.6 h | 2.3 h | 4.0 h | 5.6 h | 12 h |
| **S6** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S7** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **S8** | 4,608 | 2.6 h | 6.6 h | 6.6 h | 9.2 h | 16 h | 22 h | 47 h |
| **S9** | 768 | 26 min | 66 min | 66 min | 1.5 h | 2.6 h | 3.7 h | 7.9 h |
| **RR** | 4,416 | 2.5 h | 6.3 h | 6.3 h | 8.8 h | 15 h | 21 h | 45 h |
| **XR** | 1,728 | 59 min | 2.5 h | 2.5 h | 3.5 h | 5.9 h | 8.4 h | 18 h |
| **R1** | 1,344 | 46 min | 1.9 h | 1.9 h | 2.7 h | 4.6 h | 6.5 h | 14 h |
| **R2** | 1,728 | 59 min | 2.5 h | 2.5 h | 3.5 h | 5.9 h | 8.4 h | 18 h |
| **R3** | 1,536 | 53 min | 2.2 h | 2.2 h | 3.1 h | 5.3 h | 7.5 h | 16 h |
| *All primary blocks* | 6,336 | 3.6 h | 9.1 h | 9.1 h | 13 h | 22 h | 31 h | 65 h |
| *Everything enabled* | 15,936 | 9.1 h | 23 h | 23 h | 32 h | 55 h | 78 h | 164 h |

## 6. The recommended sequence in numbers (per model)

| Step | New trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro |
|---|---|---|---|---|---|---|---|
| Smoke test: *All primary blocks*, Pilot 5 | 170 | 6 min | 15 min | 15 min | 20 min | 35 min | 50 min |
| A-A pilot: *AA*, *This hypothesis*, Pilot 20 (the 5 smoke A-A trials are skipped) | 15 | 31 s | 77 s | 77 s | 2 min | 3 min | 4 min |
| Primary pilot: *All primary blocks*, Pilot 20 (smoke and A-A pilot trials skipped) | 495 | 17 min | 42 min | 42 min | 59 min | 1.7 h | 2.4 h |
| Main run, step 1: *AA*, *This hypothesis*, Full plan | 384 | 13 min | 33 min | 33 min | 46 min | 79 min | 1.9 h |
| Main run, step 2: *All primary blocks*, Full plan (384 A-A skipped) | 2,976 | 1.7 h | 4.3 h | 4.3 h | 6.0 h | 10 h | 14 h |
| Secondary: *Everything enabled*, Full plan (primary skipped) | 4,800 | 2.7 h | 6.9 h | 6.9 h | 9.6 h | 16 h | 23 h |
| **Pilots + main run (no secondary)** | **4,040** | 2.3 h | 5.8 h | 5.8 h | 8.1 h | 14 h | **20 h** |

The smoke test runs on one model only (qwen2.5 3B, see STEP_SETTINGS.md), so its 3-model column is only for comparison.
For the other two models nothing is skipped in the pilots: the A-A pilot is 20 new trials and the primary pilot 660.

The *Rough time* the Run tab shows before step 2 is for 3,360 trials (it does not subtract the 384 A-A trials already
done), so it is about 13% higher than the real time (4.8 h instead of 4.3 h at 5 s); the time left in the job line is right once the run starts.
