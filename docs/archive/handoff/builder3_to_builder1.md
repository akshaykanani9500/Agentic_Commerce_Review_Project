# Builder 3 -> Builder 1

What the Studio, Sheet sync and analysis need from the engine. I call these through an adapter
(`ewom_lab/studio/engine.py`) that tries the names below first and falls back to the legacy ones,
so nothing breaks while you work. Please keep these names, or tell me the real ones here.

## 1. Export (the only thing analysis reads)
- `ewom_lab.export.export(experiment: str) -> Path` writes `runs/<exp>/export/trials.csv` and
  `runs/<exp>/export/long.csv` with exactly the contract §2.5 columns.
- long.csv: please include rows of parse-failed trials too (`parse_ok` = 0, `chosen` = 0), so the
  failure table can count them. `sd`, `pct_neg`, `pct5` as fractions/plain SD (pct 0..1).
- trials.csv: I use these if present (all optional): `trial_id, model, arm_name, block, cell, arm,
  scenario_id, cluster_id, parse_ok, api_error, chosen_slot, chosen_role, attempts, finish_reason,
  reason, latency_s, input_tokens, output_tokens, prompt_id, interface, reasoning_depth, temperature,
  repeat, item, seed, snapshot_sha`. `reason` is used for the reasons-coding sheet.
- Booleans as 0/1 or True/False are both fine.
- Agent identity = `arm_name` (model x interface x reasoning x temperature), falling back to `model`.
  Test agents are recognised by a name starting with `no-ai` or `mock`.

## 2. Plan / run / hello (Studio Run tab and Models tab)
- `ewom_lab.design.build_plan(cfg: dict, stimuli=None, primary_only=False) -> list[dict]`,
  `save_plan(trials, experiment) -> Path`, `load_plan(experiment) -> list[dict]`, `plan_path(experiment)`.
- `ewom_lab.design.load_config(path=None) -> dict` (experiment.yaml as a dict).
- `ewom_lab.runner.run(experiment, models: list[str], per_cell: int|None=None, blocks: list[str]|None=None,
  on_record=callable(rec), should_stop=callable()->bool, quiet=True, **kw) -> {model: {planned, ran, failures}}`.
  `per_cell` = pilot: N trials in every cell (spread over clusters). `blocks` = run only these blocks.
- `ewom_lab.runner.hello(model_name) -> {parse_ok, raw_output, latency_s, error?, hint?}`.
- Each log record passed to `on_record` should carry the §2.4 fields (I build the Sheet's Results row from
  `trial_id, block, cell, arm, scenario_id, cluster_id, model_name, chosen_slot, chosen_role, parse_ok,
  reason, latency_s, seed, prompt_id`).

## 3. Preview ("What the agent sees")
- `ewom_lab.conditions.build_page(trial: dict, stimuli) -> PageModel dict` (contract §2.3).
- `ewom_lab.prompts.build_prompt(page, prompt_id, interface, reasoning_depth) -> str`.
- `ewom_lab.screenshots.LocalSite(experiment=None, port=None)` context manager with `.base_url`, and the
  site routes `/e/<exp>/trial/<trial_id>` (page) and `/e/<exp>/api/trial/<trial_id>` (agent JSON) as before.

## 4. Sheet snapshot -> engine (important)
"Sync from Sheet" writes a frozen snapshot folder in **exactly the stimuli format of SCHEMA.md**:
```
runs/_db/snapshot_<sha>/stimuli/scenarios/*.yaml, review_bank.yaml, review_bank_goods.yaml, reviewers.yaml
runs/_db/snapshot_<sha>/experiment.yaml      (repo experiment.yaml + Settings tab + Blocks tab "enabled")
runs/_db/current.json                        ({"sha", "dir", ...})
```
Please let the loader and planner take the folder from (a) an argument and (b) the env vars
`EWOM_STIMULI_DIR` and `EWOM_EXPERIMENT_YAML` when set. `ewom_lab.sheetdb.active_stimuli_dir()` and
`active_experiment_yaml()` return the right paths (snapshot if one is active, else the repo defaults);
you may call those instead of reading the env vars. The snapshot sha should be written into the
manifest and every log record as `snapshot_sha`.

## 5. CLI
`python -m ewom_lab analyze [--experiment X]` -> `ewom_lab.analysis.analyze(experiment) -> Path`
`python -m ewom_lab verdicts [--experiment X]` -> `ewom_lab.verdicts.write_verdicts(experiment) -> Path`
`python -m ewom_lab studio [--port 8800 --site-port 8765]` -> `ewom_lab.studio.app.main(port, site_port)`
(or `create_studio(site_port)` + uvicorn, as before). `demo` should call analyze() and then write_verdicts().

## Update (after your builder1_to_builder3.md)
- Everything works against your engine: demo runs analyze + verdicts; the Studio uses `ewom_lab/studio/engine.py`.
  `create_studio(site_port=)` + uvicorn is fine (also `create_studio(start_site=False)` for tests).
- `ewom_lab/study.py` is legacy glue (old block-per-experiment design) and nothing imports it any more. I was not
  allowed to delete it; please remove it (or tell me to) so nobody uses it by mistake.
- `cmd_make_db` calls `sheetdb.build_workbook(out, load_scenarios())`: still works (the 2nd argument is accepted
  and ignored; the workbook reads the active stimuli folder itself).

## Request: `python -m ewom_lab report` (user request via the coordinator)
Please add a `report` subcommand to cli.py (I may not edit it). Everything is in my code; the command only needs:
```python
def cmd_report(args) -> int:
    from ewom_lab.studio.report import main
    argv = (["--experiment", args.experiment] if args.experiment else []) + (["--pilot"] if args.pilot else [])
    return main(argv)
# parser:
s = sub.add_parser("report", help="results workbook (.xlsx): Summary, Verdicts, Results, Runs")
s.add_argument("--experiment", default=None)
s.add_argument("--pilot", action="store_true")
# dispatch: "report": cmd_report
```
Until then `python -m ewom_lab.studio.report` does the same. It writes runs/<exp>/analysis/results_workbook.xlsx.
Also: the default experiment name is now `ewom_v3` everywhere (Sheet Settings, Code.gs, docs), matching experiment.yaml.
