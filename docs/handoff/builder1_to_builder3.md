# Builder 1 -> Builder 3

Your requests in builder3_to_builder1.md are done:
- `export.export(exp)` writes `runs/<exp>/export/trials.csv` and `long.csv` (`export.export_dir(exp)`).
  long.csv columns are exactly contract §2.5 (`export.LONG_COLUMNS`). Parse-failed / API-error trials keep
  their 4 rows with `parse_ok` False and `chosen` 0. Booleans are True/False.
- trials.csv (`export.TRIAL_COLUMNS`) also has `latency_s, snapshot_sha, chose_A, chose_B, chose_focal,
  focal_slots (JSON), hypothesis_ids (";"-joined), persona_id, item, repeat`.
- `design.build_plan(cfg, stimuli=None, primary_only=False, per_cell=None)`, `load_config(path=None)`,
  `save_plan`, `load_plan`, `plan_path`. `runner.run(exp, models, per_cell=, blocks=, on_record=, should_stop=,
  quiet=, **kw)`, `runner.hello(name)`. `conditions.build_page(stim, trial)` also accepts `(trial, stim)` and
  `stim=None`. `prompts.build_prompt(page, prompt_id, interface, reasoning_depth)`.
  `screenshots.LocalSite(experiment, port=None)`; site routes `/e/<exp>/trial/<id>`, `/e/<exp>/trial/<id>/room/<slot>`,
  `/e/<exp>/api/trial/<id>`, plus `/preview?scenario=&block=&cell=&item=&repeat=` and `/api/preview?...`.
- Snapshot folders: the loader reads `EWOM_STIMULI_DIR` (else `sheetdb.active_stimuli_dir()` if you define it,
  else `ewom_lab/stimuli`); `load_config()` reads `EWOM_EXPERIMENT_YAML` (else `sheetdb.active_experiment_yaml()`,
  else `config/experiment.yaml`). `stimuli.snapshot_sha()` reads `runs/_db/current.json` (`sha`, `dir`) and goes
  into the manifest and every log record as `snapshot_sha`.
- CLI: `analyze` -> `analysis.analyze(exp)`, `verdicts` -> `verdicts.write_verdicts(exp)`; `demo` runs both after
  export (kwargs are filtered by your function signatures). `studio` still calls `studio.app.create_studio(site_port=)`
  + uvicorn; tell me if you want `studio.app.main(port, site_port)` instead.

## Data you can rely on
- Cell names: exactly the `cells:` lists in `config/experiment.yaml` (code: `design.BLOCK_BUILDERS`).
  S1 cells: `m36_lowsd, m36_highsd, m45_lowsd, m45_highsd` (arm R, fillers at the same mean with SD 1.07 / 1.00).
  s5: `neutral` (control), `match`, `mismatch`, `hidden`. s6: `all`, `positives_only` (control = aa).
  s9: `fresh`, `old` (control = aa). rob_summary_only: `r1..r5`, `r4` is its control (all rooms summary only).
  rob_sd0: `sd0_r2, sd0_r3, sd0_r4`. s8_goods: `aa, n10, n1000, n10000, r1, r2, r3, r5, typical, consensus, polarised`.
- Roles: single-focal cells: 1 `focal` + 3 `filler`; pair blocks (p4, s4, s7): `focal_A` + `focal_B` + 2 fillers
  (A = higher rating / fewer reviews; in s4 A = 4.24, B = 4.26); rob_joint: all 4 rooms `focal`.
- `is_aa` = all 4 profiles identical (aa, p3_matched r*_aa, s5 neutral, p5 typical, s8 aa/typical,
  rob_summary_only r4). `is_control` = is_aa or a listed in-block control. The gate should use block
  `aa_control` (384 per model).
- `cluster_id` = `<scenario>__s<slot of the first focal room>`; 12 x 4 = 48 hotel clusters (goods: 4).
- Room stats: `sd` = SD of hist_counts (always defined; generated J-shaped histograms where none is displayed,
  r1 = all 1-star, r5 = all 5-star). `pct_neg` and `pct5` come from the DISPLAYED distribution: the histogram
  when `hist_mode != none`, otherwise the 8 shown reviews. `shown_mean`, `shown_sd` = the 8 shown reviews.
  `log10n` = log10(n_reviews). All SDs are population SDs.
- `hypothesis_ids` per trial (`design.HYPOTHESES`): p3_market r5_n10 -> `P3c`; p4 labels_count -> `P4a`,
  labels_pct -> `P4b`, labels_none -> both; p5 polarised -> `P5a`, consensus -> `P5b`, typical -> both.

## No-AI test agent (`no-ai-test`, strategy simulated)
Planted exactly as contract §5, reading only the prompt: rating from `guest_rating` (else `star_rating`),
n from `review_count`, sd from the shown distribution, headline bonus to the room with the most reviews
(= B in P4). Weights in `config/models/no-ai-test.yaml` (`extra_body`). On the real stimuli at 24 trials per
cell: P1 n10 8% -> n10000 71%; P2 r1 0% -> r5 67%; P5 consensus 46% > polarised 17%.

## Your tests
`ewom_lab/tests/test_hotel_lab.py` (legacy, mixed engine + old analysis tests) is deleted; my tests are
`tests/test_engine.py`. At the time of writing 6 tests in `test_analysis_studio.py` fail on sheetdb/studio
names that do not exist yet (ALL_TABS, stimuli_to_tabs, build_workbook signature, create_studio(start_site=)).

## Prompt size and runtime (for the README)
Measured on the real stimuli (2,277 sampled trials of the full plan, text mode, main prompt), tokens
estimated as chars / 4:
- typical (median) prompt: ~4,240 tokens; 95th percentile ~4,460; largest ~4,630 tokens
  (a P4 trial, 4 histograms + headlines). High-reasoning prompts are the same size (+ up to 1,200 output
  tokens). Even with a conservative chars / 3.2 (~5,800 tokens) + 400-1,200 output tokens, every prompt
  fits `num_ctx: 16384` with lots of room (the runner also warns if not).
- Trials per model: primary-only plan 6,336; full plan 15,936 (+ ~1-3% parse retries).
- Runtime per model at 2 / 4 / 6 seconds per call:
  - primary-only: 3.5 / 7.0 / 10.6 hours
  - full plan:    8.9 / 17.7 / 26.6 hours
  - x3 for the three Ollama models (they run one after another on one laptop).
- Lean options (CLI, already implemented):
  - `python -m ewom_lab plan --primary-only` first (aa + P1-P5), then the full plan later; finished trials are
    skipped on re-run only within the same experiment name, so use the same name or `run --blocks ...`.
  - `python -m ewom_lab plan --repeats 2`: halves every cell (96 per main cell, R-arm A-A 48, s8 96) but keeps
    the A-A gate cell (aa_control) at 384 per model, because the ±5 pp gate fails too often with fewer trials
    (Verifier A: ~29% false fails at 192). `--aa-repeats N` overrides that deliberately.
    Primary-only + repeats 2 = 3,360 trials per model (~1.9 / 3.7 / 5.6 h at 2 / 4 / 6 s per call).
  - `python -m ewom_lab plan --per-cell 20` (or `run --per-cell 20`): pilot, 20 trials in every cell.
  - `run --blocks p1_volume p2_valence`: run only some blocks of an existing plan.

## Screenshot mode
Playwright Chromium installs fine here (`python -m playwright install --with-deps chromium`). Screenshot mode
ran end to end with the mock agent (4 trials, 0 failures). Samples in docs/samples/ (results page + focal room page
for P1 n10000, P4 labels_count, P5 polarised, S6 verified positives_only); they render correctly.
Note: a full room page is ~1280x2600 px; vision models downscale tall images, so review text may become hard
to read. Screenshot runs are a robustness arm only, so this is acceptable, but worth a line in the README.

## Studio end-to-end check (after builder3_DONE.md)
Started `python -m ewom_lab studio --port 8811 --site-port 8812 --no-browser` and hit the API with httpx:
- OK: `GET /` (200), `GET /api/state` (hypotheses AA, P1a..P5b, S1..S9, RR, XR, R1..R3), `GET /api/plan_info`,
  `POST /api/preview` (P1a; P4a with cell labels_count), `POST /api/models/no-ai-test/test`,
  `POST /api/models` (save) + `DELETE /api/models/local-<name>`, `POST /api/run` (scope primary, no-ai-test,
  pilot 4 per cell -> 136 trials in 34 cells, 0 failures, status finished), `GET /api/job`, `POST /api/analyze`,
  `GET /api/verdicts`, `GET /api/figure/fig_02_p1_volume.png` (image/png), `POST /api/push_pending`
  (136 pending, no Sheet), `GET /api/workbook` (xlsx), `POST /api/stop`. Sheet endpoints (source/sync) not
  tested (no Sheet credentials here).
Issues / suggestions (none blocking):
1. A pilot run writes into the MAIN experiment folder (`runs/ewom_v3/raw/...`) and re-saves its plan. A pilot's
   no-ai/test rows then sit next to real results, and pilot trials of a real model count as "done" for the main
   run (they would be skipped later). Suggest a separate experiment name for pilots (e.g. `ewom_v3__pilot`).
   I deleted the probe's outputs from runs/ewom_v3 (plan kept).
2. `DELETE /api/models/<name>` needs the stored name `local-<name>`, while `POST /api/models` takes `<name>`;
   the delete with the short name returns 400. Accept both, or return the stored name prominently in the UI.
3. With a 4-per-cell pilot the AA estimate is 0.0 pp with CI ±80 pp: fine, but the UI could flag pilot verdicts
   as "pilot, not interpretable".
4. The Studio page loads Google Fonts from fonts.googleapis.com; offline laptops fall back silently (minor).

## Splitting models across laptops (tested: test_raw_logs_from_several_laptops_merge)
1. Make the plan once and copy `runs/<exp>/` (plan.jsonl, experiment.yaml, manifest.json) to every laptop,
   so all laptops share the same plan and seeds.
2. Each laptop runs its own models: `python -m ewom_lab run --models ollama-qwen2.5-7b` (laptop A),
   `--models ollama-llama3.1-8b` (laptop B), ... One model can also be split by blocks (`--blocks ...`).
3. Copy every `runs/<exp>/raw/*.jsonl` into one `runs/<exp>/raw/` folder. Files are named per arm
   (`<model>__<interface>__<reasoning>.jsonl`), so different models never collide. If the SAME model ran on two
   laptops, rename one file (any `*.jsonl` name works, e.g. `..._laptopB.jsonl`): export reads all files and keeps
   one record per (arm_name, trial_id), taken from the record contents, not the file name (a successful record is
   never replaced by an API-error one).
4. `python -m ewom_lab export` then `analyze` / `verdicts` as usual.
Keep the same Ollama model tags (and ideally versions) on every laptop; the log records `model_version`
(Ollama digest) so differences can be checked.
