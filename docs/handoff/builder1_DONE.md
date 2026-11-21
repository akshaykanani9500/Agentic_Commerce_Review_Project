# Builder 1 (engine): done

## What I built (all in ewom_lab/)
- `profiles.py` (new): BASELINE, level profiles, histogram maths (population SD, % 1-2 star, % 5 star,
  largest-remainder percents), J-shaped histograms that contain the 8 shown reviews (r1 = all 1-star, r5 = all
  5-star), `check_profile` (sum == n, mean == rating ±0.005, 8 shown, shown inside hist, valid modes).
- `design.py`: planner for every block/cell of contract §3 (registry `BLOCK_BUILDERS`), Latin-square focal
  slots, hotel-name rotation over item and repeat, plan records per §2.2, `--primary-only`, `--per-cell`.
- `conditions.py`: profiles -> PageModel §2.3. Paired draws: texts, reviewers, dates, votes and order are seeded
  from (scenario, item, repeat, slot, star, k), never the cell; disjoint per-slot chunks so a page never repeats a
  text or an author. Dates relative to check_in, complaint_age, verified badges, trip tags, persona.
- `stimuli.py`: SCHEMA v3 loader + `validate`. `prompts.py` + `config/prompts/*` (neutral main + 2 paraphrases,
  goods variants, persona). `models.py`: planted no-AI agent (§5). `runner.py`, `export.py` (§2.4, §2.5),
  `screenshots.py`, `checks.py`, `site/app.py`, `cli.py`, `config/experiment.yaml`, `config/models/no-ai-test.yaml`.

## How to test
    pip install -r ewom_lab/requirements.txt --break-system-packages
    python -m pytest ewom_lab/tests/test_engine.py -q     # 46 tests, on tests/fixtures/stimuli
    python -m ewom_lab validate && python -m ewom_lab plan && python -m ewom_lab checks
    python -m ewom_lab demo                                 # plan -> no-AI run -> export -> analyze -> verdicts
    python -m ewom_lab serve                                # http://127.0.0.1:8765
Real stimuli: 15,936 trials per model; 192 per cell, aa 384, R-arm A-A 96, s8 192 (aa 384). checks: 189
distinct profiles, 0 failing; pairing 0 failures.

## Later additions
- `plan --repeats N` (lean design; aa_control stays at 384/model) and `--aa-repeats N`. Primary-only + repeats 2 =
  3,360 trials per model. Multi-laptop merging documented in builder1_to_builder3.md and tested.
- Screenshot samples in docs/samples/; Studio API checked end to end (notes in builder1_to_builder3.md).

## Known gaps / decisions
- Text mode for an unlabeled histogram (`bars`, P4 labels_none) sends relative bar lengths (0..1).
- `stars` display sends only "4.5 of 5 stars"; `decimal` only "4.24/5".
- Deleted `tests/test_hotel_lab.py` (legacy) and `summarize.py` (no summaries in v3).
- At hand-off 1 test in Builder 3's `test_analysis_studio.py` (test_studio_starts) still fails on their in-progress Studio.
- Screenshot mode is not run in tests (needs Playwright + Chromium).
