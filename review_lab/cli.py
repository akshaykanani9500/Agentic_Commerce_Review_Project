"""Command line for Review Lab.   python -m review_lab <command> --help

Typical order:
  validate -> plan -> checks -> serve (look at pages) -> hello (test a model)
  -> run (pilot with --per-cell 20) -> export -> analyze -> verdicts
  demo     -> the whole pipeline with the no-AI test agent (no AI model needed)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import Counter

from review_lab import CONFIG_DIR, RUNS_DIR


def _load_env() -> None:
    """Read KEY=VALUE lines from .env in the repo root (for OPENROUTER_API_KEY, HF_TOKEN ...)."""
    from review_lab import REPO_ROOT
    import os
    p = REPO_ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            v = v.split(" #")[0].strip().strip('"').strip("'")
            if v and "PLACEHOLDER" not in v and not v.startswith("{"):   # ignore unfilled template values
                os.environ.setdefault(k.strip(), v)


def _experiment(args, cfg=None) -> str:
    from review_lab.design import load_config
    return getattr(args, "experiment", None) or (cfg or load_config(args.config))["experiment_name"]


def cmd_validate(args) -> int:
    from review_lab.stimuli import load_stimuli, stimuli_dir, validate_all
    try:
        stim = load_stimuli()
    except FileNotFoundError as e:
        print(f"ERROR    {e}")
        return 1
    rep = validate_all(stim)
    for w in rep.warnings[:40]:
        print(f"WARNING  {w}")
    if len(rep.warnings) > 40:
        print(f"WARNING  ... and {len(rep.warnings) - 40} more warnings")
    for e in rep.errors:
        print(f"ERROR    {e}")
    kinds = Counter(s.kind for s in stim.scenarios.values())
    print(f"\nStimuli folder: {stimuli_dir()}")
    print(f"{len(stim.scenarios)} scenario(s) ({', '.join(f'{v} {k}' for k, v in kinds.items())}): "
          f"{', '.join(stim.scenarios)}")
    for name, bank in stim.banks.items():
        print(f"bank {name}: " + ", ".join(f"{s}★ {len(v)}" for s, v in bank.items()))
    print(f"reviewers: {len(stim.reviewers)}")
    print("Validation passed." if rep.ok else f"Validation FAILED with {len(rep.errors)} error(s).")
    return 0 if rep.ok else 1


def _build(args, cfg):
    from review_lab.design import build_plan, scale_repeats
    from review_lab.stimuli import load_stimuli
    stim = load_stimuli()
    if getattr(args, "repeats", None) or getattr(args, "aa_repeats", None):
        cfg = scale_repeats(cfg, args.repeats or int(cfg.get("repeats", 4)), getattr(args, "aa_repeats", None))
    trials = build_plan(cfg, stim, primary_only=getattr(args, "primary_only", False),
                        per_cell=getattr(args, "per_cell", None))
    return stim, trials


def _preflight(stim, trials) -> dict[str, str]:
    """Every trial must render and every profile must pass its checks."""
    from review_lab.conditions import build_page
    from review_lab.profiles import check_profile
    problems: dict[str, str] = {}
    checked = set()
    for t in trials:
        for p in t["profiles"]:
            k = repr(sorted(p.items()))
            if k not in checked:
                checked.add(k)
                for e in check_profile(p):
                    problems.setdefault(f"{t['block']}/{t['cell']}: {e}", t["trial_id"])
    seen = set()
    for t in trials:   # render one trial per (block, cell, scenario): catches small banks, bad placeholders
        key = (t["block"], t["cell"], t["scenario_id"])
        if key in seen:
            continue
        seen.add(key)
        try:
            build_page(stim, t)
        except (KeyError, ValueError, FileNotFoundError) as e:
            problems.setdefault(str(e), t["trial_id"])
    return problems


def cmd_plan(args) -> int:
    from review_lab.design import cell_counts, load_config, manifest, save_plan
    if cmd_validate(args) != 0:
        print("Fix the validation errors before planning.")
        return 1
    cfg = load_config(args.config)
    stim, trials = _build(args, cfg)
    problems = _preflight(stim, trials)
    if problems:
        for msg, tid in problems.items():
            print(f"ERROR    {msg}  (first seen in trial {tid})")
        print("Plan NOT saved. Fix the stimulus files or experiment.yaml.")
        return 1
    exp = args.experiment or cfg["experiment_name"]
    from review_lab.design import plan_path
    old_plan, raw_dir = plan_path(exp), RUNS_DIR / exp / "raw"
    if old_plan.exists() and raw_dir.exists() and any(f.stat().st_size for f in raw_dir.glob("*.jsonl")):
        old = {}
        for line in old_plan.read_text(encoding="utf-8").splitlines():
            if line.strip():
                t = json.loads(line)
                old[t["trial_id"]] = t["seed"]
        if old != {t["trial_id"]: t["seed"] for t in trials}:
            print(f"Plan NOT saved: '{exp}' already has results, and this plan is different from the one they were "
                  f"run with (other repeats, blocks, prompts or seed). Mixing them would spoil the experiment. Use "
                  f"--experiment <new name>, or the same options as before. (The Studio and `plan` must not be mixed "
                  f"for one experiment: the Studio plans all enabled blocks with lean_repeats.)")
            return 1
    p = save_plan(trials, exp)
    cfg_path = args.config or CONFIG_DIR / "experiment.yaml"
    shutil.copy(cfg_path, p.parent / "experiment.yaml")
    man = manifest(cfg_path, stim)
    (p.parent / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    if man.get("uncommitted_changes"):
        print("Note: review_lab has uncommitted changes. Commit before the main run so the manifest "
              "points to the exact code.")
    counts = cell_counts(trials)
    print(f"\nPlan for '{exp}': {len(trials):,} trials -> {p}")
    for b in dict.fromkeys(t["block"] for t in trials):
        cells = {c: n for (bb, c), n in counts.items() if bb == b}
        sizes = sorted(set(cells.values()))
        print(f"  {b:<18} {len(cells):>2} cells, {sum(cells.values()):>6,} trials "
              f"({'/'.join(map(str, sizes))} per cell)")
    print(f"Calls per model and interface: {len(trials):,} (+ parse retries). "
          f"3 models: ~{3 * len(trials):,} calls.")
    return 0


def cmd_checks(args) -> int:
    from review_lab.checks import run_checks
    from review_lab.design import load_config
    cfg = load_config(args.config)
    stim, trials = _build(args, cfg)
    out, summary = run_checks(stim, trials)
    print(f"Manipulation-check files written to {out}")
    print(json.dumps(summary, indent=2))
    tl = out / "text_lengths_by_star.csv"
    if tl.exists():
        print("\nReview text length by star level:")
        print(tl.read_text(encoding="utf-8"))
    return 0 if summary["profiles_failing"] == 0 and summary["pairing_failures"] == 0 else 1


def cmd_serve(args) -> int:
    import uvicorn
    from review_lab.site.app import create_app
    exp = _experiment(args)
    print(f"StayCompare running at http://127.0.0.1:{args.port}  (experiment: {exp}). Press Ctrl+C to stop.")
    uvicorn.run(create_app(exp), host="127.0.0.1", port=args.port, log_level="warning")
    return 0


def cmd_hello(args) -> int:
    from review_lab.runner import hello
    res = hello(args.model)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["parse_ok"] else 1


def cmd_run(args) -> int:
    from review_lab.design import load_config
    from review_lab.runner import run
    cfg = load_config(args.config)
    exp = args.experiment or cfg["experiment_name"]
    res = run(exp, args.models, interface=args.interface or cfg.get("interface", "text"),
              reasoning_depth=args.reasoning or cfg.get("reasoning_depth", "low"),
              parse_retries=cfg.get("parse_retries", 1) if args.retries is None else args.retries,
              blocks=args.blocks, scenarios=args.scenarios, limit=args.limit, per_cell=args.per_cell)
    bad = False
    for name, r in res.items():
        print(f"{name}: ran {r['ran']} trials, {r['failures']} not usable ({r['api_errors']} API errors)")
        if r["ran"] and r["failures"] == r["ran"]:
            bad = True
    if bad:
        print("Every trial failed for at least one model. Look at `raw_output` / `error` in the log file.")
        return 1
    print("Done. Next:  python -m review_lab export  &&  python -m review_lab analyze")
    return 0


def cmd_export(args) -> int:
    from review_lab.export import export
    t, l = export(_experiment(args))
    print(f"Wrote {t}\nWrote {l}")
    return 0


def _call_builder3(module: str, names: tuple[str, ...], *a, **kw):
    """Thin wrapper around Builder 3's analysis / verdicts modules."""
    import importlib
    mod = importlib.import_module(f"review_lab.{module}")
    import inspect
    for n in names:
        fn = getattr(mod, n, None)
        if callable(fn):
            try:
                params = inspect.signature(fn).parameters
                if not any(p.kind == p.VAR_KEYWORD for p in params.values()):
                    kw = {k: v for k, v in kw.items() if k in params}
            except (TypeError, ValueError):
                pass
            return fn(*a, **kw)
    raise SystemExit(f"review_lab/{module}.py has none of {names} yet (Builder 3).")


def cmd_analyze(args) -> int:
    out = _call_builder3("analysis", ("analyze",), _experiment(args), bootstrap_reps=args.bootstrap)
    print(f"Analysis written to {out}")
    return 0


def cmd_verdicts(args) -> int:
    out = _call_builder3("verdicts", ("write_verdicts", "compute_verdicts"), _experiment(args))
    print(f"Verdicts written to {out}")
    return 0


def cmd_studio(args) -> int:
    import socket
    import threading
    import webbrowser
    import uvicorn
    from review_lab.studio.app import create_studio
    for port, what in ((args.port, "--port"), (args.site_port, "--site-port")):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                print(f"Port {port} is already in use (another Studio or 'serve' is running?). Close it, or use "
                      f"{what} with another number, e.g. {what} {port + 20}")
                return 1
    app = create_studio(site_port=args.site_port)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Studio (How AI Shopping Agents Read Product Reviews) running at {url}  (press Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    try:
        uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    except KeyboardInterrupt:
        pass
    return 0


def cmd_make_db(args) -> int:
    from pathlib import Path
    from review_lab import sheetdb
    from review_lab.stimuli import load_scenarios
    out = Path(args.out)
    sheetdb.build_workbook(out, load_scenarios())
    print(f"Wrote {out}. Upload it to Google Drive and open it with Google Sheets (File -> Save as Google Sheets).")
    return 0


def cmd_sync(args) -> int:
    from review_lab import sheetdb
    try:
        res = sheetdb.sync_from_xlsx(args.xlsx) if args.xlsx else sheetdb.sync_from_sheet()
    except RuntimeError as e:      # e.g. no Sheet link saved yet: a plain message, not a traceback
        print(f"sync: {e}")
        return 1
    print(json.dumps({k: v for k, v in res.items() if k != "warnings"}, indent=2))
    return 0 if res["ok"] else 1


def cmd_models(args) -> int:
    from review_lab.models import MODELS_DIR, ModelConfig
    for p in sorted(MODELS_DIR.glob("*.yaml")):
        c = ModelConfig.load(str(p))
        print(f"{c.name:<28} {c.provider:<18} {c.model:<38} vision={c.supports_vision}")
    return 0


def cmd_report(args) -> int:
    from review_lab.studio.report import main
    argv = (["--experiment", args.experiment] if args.experiment else []) + (["--pilot"] if args.pilot else [])
    return main(argv) or 0


def cmd_demo(args) -> int:
    """End-to-end smoke test with the no-AI test agent: plan -> run -> export -> analyze -> verdicts."""
    import yaml
    from review_lab.design import load_config, save_plan
    from review_lab.export import export
    from review_lab.runner import run
    if cmd_validate(args) != 0:
        return 1
    cfg = load_config(args.config)
    exp = "demo_mock"
    cfg = {**cfg, "experiment_name": exp}
    out_dir = RUNS_DIR / exp
    if out_dir.exists():
        shutil.rmtree(out_dir)
    args.primary_only = getattr(args, "primary_only", False)
    stim, trials = _build(args, cfg)
    problems = _preflight(stim, trials)
    if problems:
        for msg, tid in problems.items():
            print(f"ERROR    {msg}  (first seen in trial {tid})")
        return 1
    p = save_plan(trials, exp)
    with open(p.parent / "experiment.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)
    print(f"Demo plan: {len(trials):,} trials ({args.per_cell} per cell)")
    run(exp, args.models, interface="text", quiet=False)
    t, l = export(exp)
    print(f"Wrote {t}\nWrote {l}")
    import pandas as pd
    long = pd.read_csv(l)
    foc = long[long["role"].isin(["focal", "focal_B"])]
    if not foc.empty:
        sh = (foc.groupby(["model", "block", "cell"])["chosen"].mean() * 100).round(1).rename("focal_share_pct")
        print("\nFocal (or B) share per cell, % (25 = chance):")
        print(sh.reset_index().to_string(index=False))
    for module, names in (("analysis", ("analyze",)), ("verdicts", ("write_verdicts", "compute_verdicts"))):
        try:
            kw = {"bootstrap_reps": 200} if module == "analysis" else {}
            out = _call_builder3(module, names, exp, **kw)
            print(f"{module}: written to {out}")
        except SystemExit as e:
            print(f"note: {e}")
        except Exception as e:  # Builder 3's modules may still be in progress
            print(f"note: {module} failed: {type(e).__name__}: {e}")
    print(f"\nDemo finished. Look at {out_dir}")
    return 0


def main(argv=None) -> None:
    # Windows consoles may not be UTF-8; never crash on printing ₹ or ★
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    _load_env()
    ap = argparse.ArgumentParser(prog="python -m review_lab", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="experiment YAML (default: review_lab/config/experiment.yaml)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="check the stimulus files")
    s = sub.add_parser("checks", help="manipulation checks: hist sums, means, SDs, shown means, text lengths, pairing")
    s.add_argument("--primary-only", action="store_true")
    s.add_argument("--per-cell", type=int, default=None)
    s = sub.add_parser("plan", help="build the trial plan from experiment.yaml")
    s.add_argument("--primary-only", action="store_true", help="only aa + P1-P5 blocks")
    s.add_argument("--per-cell", type=int, default=None, help="pilot: keep N trials of every cell (e.g. 20)")
    s.add_argument("--repeats", type=int, default=None,
                   help="lean design: repeats per cell (default 4 = 192/cell; 2 = 96/cell); block overrides scale "
                        "with it, except the A-A gate (aa_control stays at 384/model)")
    s.add_argument("--aa-repeats", type=int, default=None,
                   help="repeats of the aa_control gate cell (default 8 = 384/model; only change it deliberately)")
    s.add_argument("--experiment", default=None, help="save under this name instead of experiment_name")
    s = sub.add_parser("serve", help="open the mock booking website locally")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--experiment", default=None)
    s = sub.add_parser("hello", help="week-1 test: does a model return valid JSON?")
    s.add_argument("--model", required=True)
    s = sub.add_parser("run", help="run planned trials")
    s.add_argument("--models", nargs="+", required=True, help="model config names, e.g. ollama-qwen2.5-3b")
    s.add_argument("--experiment", default=None)
    s.add_argument("--interface", choices=["text", "screenshot"], default=None)
    s.add_argument("--reasoning", choices=["low", "high"], default=None)
    s.add_argument("--retries", type=int, default=None)
    s.add_argument("--blocks", nargs="+", default=None)
    s.add_argument("--scenarios", nargs="+", default=None)
    s.add_argument("--per-cell", type=int, default=None, help="pilot: the first N trials of EVERY cell")
    s.add_argument("--limit", type=int, default=None, help="at most N trials, spread across all cells")
    s = sub.add_parser("export", help="raw logs -> trials.csv and long.csv")
    s.add_argument("--experiment", default=None)
    s = sub.add_parser("analyze", help="primary family, A-A gate, figures (Builder 3)")
    s.add_argument("--experiment", default=None)
    s.add_argument("--bootstrap", type=int, default=1000)
    s = sub.add_parser("verdicts", help="Lakens verdicts per hypothesis (Builder 3)")
    s.add_argument("--experiment", default=None)
    s = sub.add_parser("studio", help="open the Review Lab Studio control panel in your browser")
    s.add_argument("--port", type=int, default=8800)
    s.add_argument("--site-port", type=int, default=8765, help="port of the booking website the agents see")
    s.add_argument("--no-browser", action="store_true", help="do not open the browser automatically")
    s = sub.add_parser("make-db", help="write the starter Google Sheet workbook (.xlsx)")
    s.add_argument("--out", default="runs/_db/review_lab_database.xlsx")
    s = sub.add_parser("sync", help="pull the Google Sheet (or an .xlsx copy) into a local snapshot")
    s.add_argument("--xlsx", default=None)
    sub.add_parser("models", help="list model configs")
    s = sub.add_parser("demo", help="whole pipeline with the no-AI test agent (no AI needed)")
    s.add_argument("--per-cell", type=int, default=24, help="trials per cell in the demo (default 24)")
    s.add_argument("--models", nargs="+", default=["no-ai-test", "mock"])
    s.add_argument("--primary-only", action="store_true")

    s = sub.add_parser("report", help="results workbook (.xlsx): Summary, Verdicts, Results, Runs")
    s.add_argument("--experiment", default=None)
    s.add_argument("--pilot", action="store_true")

    args = ap.parse_args(argv)
    handler = {"validate": cmd_validate, "checks": cmd_checks, "plan": cmd_plan, "serve": cmd_serve,
               "hello": cmd_hello, "run": cmd_run, "export": cmd_export, "analyze": cmd_analyze,
               "verdicts": cmd_verdicts, "models": cmd_models, "studio": cmd_studio, "make-db": cmd_make_db,
               "sync": cmd_sync, "demo": cmd_demo, "report": cmd_report}[args.cmd]
    sys.exit(handler(args))
