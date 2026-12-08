"""Thin adapter between the Studio and the engine (Builder 1's design / conditions / prompts / runner /
export). The Studio only calls the functions below, so engine changes stay in one place."""
from __future__ import annotations

import json
import random
import shutil
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from review_lab import RUNS_DIR

PRIMARY_BLOCKS = ("aa_control", "p1_volume", "p2_valence", "p3_matched", "p3_market", "p4_composite", "p5_variance")

# Extra blocks a hypothesis needs besides its own block (the A-A control is always added).
EXTRA_BLOCKS = {"P3a": ["p1_volume"], "P3b": ["p1_volume"], "XR": ["p1_volume", "p2_valence"],
                "RR": ["p1_volume", "p2_valence", "p3_matched"], "S8": ["p1_volume", "p2_valence", "p5_variance"],
                "R2": ["p2_valence"]}

# Placeholder seconds per call, only for the Studio's rough estimates (prompts are about 4,200 tokens).
# Not measured: a short timing pilot on the user's own laptop gives the real figure. The values follow the
# README's "Apple M2-M4 Pro" row for the study's small models (qwen2.5 3B ~5 s, llama3.2 3B ~5 s, gemma3 4B
# ~7 s), so the Run tab's rough time for the lean plan (3 models) matches the README and the run guide (about 16 h).
# Larger models keep their older estimates in case someone adds one.
SECONDS_PER_CALL = [("12b", 20.0), ("13b", 21.0), ("14b", 23.0), ("8b", 13.5), ("7b", 12.0), ("4b", 7.0), ("3b", 5.0)]


def load_cfg() -> dict[str, Any]:
    """experiment.yaml (or the Sheet snapshot's), with the Settings tab's lean_repeats applied."""
    from review_lab import sheetdb
    from review_lab.design import load_config
    cfg = load_config()
    return sheetdb.apply_lean(cfg, sheetdb.tabs_to_settings(sheetdb.snapshot_tabs()))


def config_path() -> Path:
    from review_lab.design import default_config_path
    return default_config_path()


def load_stim():
    from review_lab.stimuli import load_stimuli
    return load_stimuli()


def experiment_name(cfg: Optional[dict] = None) -> str:
    return (cfg or load_cfg())["experiment_name"]


def blocks_for(h: dict[str, Any], cfg: dict[str, Any]) -> list[str]:
    enabled = [b["name"] for b in cfg["blocks"] if b.get("enabled", True)]
    want = ["aa_control", h.get("block", "")] + EXTRA_BLOCKS.get(h.get("hypothesis_id", ""), [])
    return [b for b in dict.fromkeys(want) if b in enabled]


def build_full_plan(cfg: dict[str, Any], stim) -> list[dict[str, Any]]:
    from review_lab.design import build_plan
    return build_plan(cfg, stim)


def plan_info(cfg: dict[str, Any], stim, blocks: Optional[list[str]] = None) -> dict[str, Any]:
    from review_lab.design import enabled_blocks, expected_trials_per_cell
    out = {"blocks": {}, "trials": 0}
    for b in enabled_blocks(cfg):
        if blocks and b["name"] not in blocks:
            continue
        cells = {c: expected_trials_per_cell(cfg, stim, b, c) for c in b["cells"]}
        out["blocks"][b["name"]] = {"arm": b.get("arm"), "cells": cells, "trials": sum(cells.values())}
        out["trials"] += sum(cells.values())
    out["n_cells"] = sum(len(v["cells"]) for v in out["blocks"].values())
    out["scenarios"] = len(stim.scenarios)
    return out


PILOT_SUFFIX = "_pilot"


def experiment_for(cfg: dict[str, Any], data: str = "main") -> str:
    """Pilots live in their own folder (runs/<name>_pilot), so pilot trials are never counted as done in
    the main run and never mixed into confirmatory results."""
    name = cfg["experiment_name"]
    return name + PILOT_SUFFIX if data == "pilot" else name


def prepare(cfg: dict[str, Any], stim, snapshot_sha: Optional[str], pilot: bool = False) -> dict[str, Any]:
    """Save the full plan for the experiment (all enabled blocks). Refuses if the data or config changed
    since the experiment already has results (old and new data must never mix). pilot=True uses the
    separate pilot experiment <name>_pilot."""
    from review_lab.design import manifest, plan_path, save_plan
    if pilot:
        cfg = {**cfg, "experiment_name": experiment_for(cfg, "pilot")}
    exp = cfg["experiment_name"]
    folder = RUNS_DIR / exp
    tmp = folder / "_new_experiment.yaml"
    folder.mkdir(parents=True, exist_ok=True)
    tmp.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
    new = manifest(tmp, stim)
    old_p = folder / "manifest.json"
    raw = folder / "raw"
    has_results = raw.exists() and any(p.stat().st_size > 0 for p in raw.glob("*.jsonl"))
    if old_p.exists() and has_results and plan_path(exp).exists():
        old = json.loads(old_p.read_text(encoding="utf-8"))
        changed = old.get("config_sha") != new.get("config_sha") or old.get("stimuli_sha") != new.get("stimuli_sha")
        if changed and pilot:
            # Pilots are throw-away: keep the old pilot data aside (nothing is deleted) and start a fresh pilot,
            # instead of asking for a new experiment_name (that would also move the main run).
            import time
            tmp.unlink()
            dest = RUNS_DIR / "_old_pilots" / f"{exp}_{time.strftime('%Y%m%d_%H%M%S')}"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(folder), str(dest))
            info = prepare({**cfg, "experiment_name": cfg["experiment_name"][:-len(PILOT_SUFFIX)]}, stim,
                           snapshot_sha, pilot=True)
            return {**info, "archived": str(dest)}
        if changed:
            tmp.unlink()
            raise ValueError(f"The reviews, scenarios, blocks or settings changed since '{exp}' started, and it already "
                             f"has results. Mixing them would spoil the experiment. Change experiment_name in the "
                             f"Settings tab (e.g. study_v2), Sync, and run again.")
        tmp.unlink()
        return {"experiment": exp, "reused": True}
    trials = build_full_plan(cfg, stim)
    save_plan(trials, exp)
    shutil.move(str(tmp), folder / "experiment.yaml")
    new["snapshot_sha"] = new.get("snapshot_sha") or snapshot_sha
    old_p.write_text(json.dumps(new, indent=2), encoding="utf-8")
    return {"experiment": exp, "reused": False, "trials": len(trials)}


def run(experiment: str, model: str, per_cell: Optional[int], blocks: Optional[list[str]], interface: str,
        reasoning: str, parse_retries: int, on_record: Callable, should_stop: Callable) -> dict[str, Any]:
    from review_lab.runner import run as _run
    res = _run(experiment, [model], interface=interface, reasoning_depth=reasoning, parse_retries=parse_retries,
               blocks=blocks or None, per_cell=per_cell, quiet=True, on_record=on_record, should_stop=should_stop)
    return res.get(model) or next(iter(res.values()), {})


def hello(name: str) -> dict[str, Any]:
    from review_lab.runner import hello as _hello
    return _hello(name)


def export(experiment: str):
    from review_lab.export import export as _export
    return _export(experiment)


def raw_counts(experiment: str) -> dict[str, dict[str, int]]:
    """{agent: {block: trials logged}} from the raw logs (block = first part of the trial id)."""
    out: dict[str, dict[str, int]] = {}
    raw = RUNS_DIR / experiment / "raw"
    if not raw.exists():
        return out
    for f in raw.glob("*.jsonl"):
        c: Counter = Counter()
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                i = line.find('"block": "')
                if i >= 0:
                    j = line.find('"', i + 10)
                    c[line[i + 10:j]] += 1
        out[f.stem] = dict(c)
    return out


def preview(block: str, cell: str, scenario: Optional[str] = None, item: Optional[int] = None,
            repeat: Optional[int] = None, seed: Optional[int] = None, interface: str = "text",
            reasoning: str = "low") -> dict[str, Any]:
    from review_lab.conditions import build_page, preview_trial
    from review_lab.prompts import build_prompt
    stim = load_stim()
    cfg = load_cfg()
    kind = next((b.get("kind", "hotel") for b in cfg["blocks"] if b["name"] == block), "hotel")
    scs = sorted(s.id for s in stim.scenarios.values() if s.kind == kind)
    rng = random.Random(seed)
    scenario = scenario if scenario in scs else rng.choice(scs)
    item = rng.randrange(4) if item is None else item
    repeat = rng.randrange(4) if repeat is None else repeat
    persona = (cfg.get("personas") or {}).get("solo_business_mumbai") if block == "s5_similarity" else None
    t = preview_trial(scenario, block, cell, item, repeat, global_seed=cfg.get("global_seed", 0), persona_cfg=persona)
    if cfg.get("dates"):
        t["dates"] = cfg["dates"]
    page = build_page(stim, t)
    prompt = build_prompt(page, "main", interface, reasoning)
    rooms = []
    for r, prof in zip(page["rooms"], t["profiles"]):
        rooms.append({"option": r.get("option_number", r.get("slot")), "hotel_name": r.get("hotel_name"),
                      "role": prof.get("role"), "rating": prof.get("rating"), "n_reviews": prof.get("n_reviews"),
                      "hist": prof.get("hist_counts"), "hist_mode": prof.get("hist_mode"),
                      "headline": r.get("headline_text"), "display": prof.get("rating_display"),
                      "shown_stars": [rv.get("stars") for rv in r.get("reviews", [])],
                      "text_mode": prof.get("text_mode"), "verified": prof.get("verified_mode"),
                      "trip_tags": prof.get("trip_tag_mode"), "complaint_age": prof.get("complaint_age")})
    return {"block": block, "cell": cell, "scenario": scenario, "item": item, "repeat": repeat,
            "query": page["scenario"]["query"], "prompt": prompt, "rooms": rooms,
            "persona": page["scenario"].get("persona_text"),
            "site_path": f"/preview?scenario={scenario}&block={block}&cell={cell}&item={item}&repeat={repeat}",
            "json_path": f"/api/preview?scenario={scenario}&block={block}&cell={cell}&item={item}&repeat={repeat}"}


def seconds_per_call(model_name: str, provider: str = "", test_agent: bool = False) -> float:
    if test_agent or provider == "mock":
        return 0.01
    n = model_name.lower()
    for key, s in SECONDS_PER_CALL:
        if key in n:
            return s
    return 4.0 if provider == "ollama" else 3.0


_DONE_CACHE: dict[str, tuple[float, int, set]] = {}


def progress(experiment: str, models: list[str], blocks: list[str], per_cell: Optional[int],
             interface: str = "text", reasoning: str = "low") -> dict[str, Any]:
    """Trials of this selection already done per model (finished trials are skipped when Run is pressed)."""
    from review_lab.design import load_plan, plan_path
    from review_lab.models import ModelConfig
    from review_lab.runner import done_trial_ids, raw_path, select_trials
    if not plan_path(experiment).exists():
        return {"planned": 0, "done": 0, "per_model": {}}
    ids = [t["trial_id"] for t in select_trials(load_plan(experiment), blocks or None, per_cell=per_cell)]
    per_model = {}
    for m in models:
        try:
            temp = ModelConfig.load(m).temperature
        except Exception:
            temp = 1.0
        p = raw_path(experiment, m, interface, reasoning, temp)
        done: set = set()
        if p.exists():
            st = p.stat()
            hit = _DONE_CACHE.get(str(p))
            if hit and hit[0] == st.st_mtime and hit[1] == st.st_size:
                done = hit[2]
            else:
                done = done_trial_ids(p)
                _DONE_CACHE[str(p)] = (st.st_mtime, st.st_size, done)
        per_model[m] = sum(1 for i in ids if i in done)
    return {"planned": len(ids) * len(models), "done": sum(per_model.values()), "per_model": per_model}
