"""Turn config/experiment.yaml into a reproducible trial plan (runs/<experiment>/plan.jsonl).

Vocabulary:
  block  - a group of cells that tests one hypothesis (contract §3)
  cell   - one level of the manipulated signal (e.g. p1_volume / n1000)
  item   - which slot (1..4) holds the focal room; items rotate the focal room over the 4 slots
  repeat - the same item and cell again; hotel names rotate over repeats
  cluster - scenario x focal slot ("<scenario_id>__s<slot>"), the unit for clustered SEs

Every trial carries the 4 signal profiles (contract §2.1) in slot order. Review texts are NOT in the
plan; conditions.build_page draws them with seeds from (scenario, item, repeat, slot, star), never
from the cell, so cells are paired.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from review_lab import CONFIG_DIR, RUNS_DIR
from review_lab import profiles as P

ARMS = ("M", "R", "pair", "joint")

# Hypothesis ids per block, with optional per-cell overrides (used by the analysis and the Studio)
HYPOTHESES: dict[str, Any] = {
    "aa_control": ["gate"],
    "p1_volume": ["P1a", "P1b"],
    "p2_valence": ["P2a", "P2b"],
    "p3_matched": ["P3a", "P3b"],
    "p3_market": {"r5_n10": ["P3c"], "_default": ["P3_market"]},
    "p4_composite": {"labels_count": ["P4a"], "labels_pct": ["P4b"], "_default": ["P4a", "P4b"]},
    "p5_variance": {"polarised": ["P5a"], "consensus": ["P5b"], "_default": ["P5a", "P5b"]},
    "s1_mean_var": ["S1"], "s2_complaints": ["S2"], "s3_asym": ["S3"], "s4_rounding": ["S4"],
    "s5_similarity": ["S5"], "s6_verified": ["S6"], "s7_tradeoff": ["S7"], "s8_goods": ["S8"],
    "s9_recency": ["S9"],
    "rob_joint": ["rob_joint"], "rob_summary_only": ["rob_summary_only"], "rob_sd0": ["rob_sd0"],
}

# Control cells inside a block (besides every A-A cell)
CONTROL_CELLS = {("p5_variance", "typical"), ("s5_similarity", "neutral"), ("rob_summary_only", "r4"),
                 ("s8_goods", "aa"), ("s8_goods", "typical")}

PRIMARY_BLOCKS = ("aa_control", "p1_volume", "p2_valence", "p3_matched", "p3_market", "p4_composite", "p5_variance")


# ------------------------------------------------------------------------------------------------
# config
# ------------------------------------------------------------------------------------------------
def default_config_path() -> Path:
    """env REVIEW_LAB_EXPERIMENT_YAML, else the active Sheet snapshot's experiment.yaml
    (sheetdb.active_experiment_yaml(), Builder 3), else config/experiment.yaml."""
    import os
    env = os.getenv("REVIEW_LAB_EXPERIMENT_YAML")
    if env:
        return Path(env)
    if not (os.getenv("REVIEW_LAB_STIMULI_DIR") or os.getenv("REVIEW_LAB_STIMULI")):
        try:
            from review_lab import sheetdb
            fn = getattr(sheetdb, "active_experiment_yaml", None)
            p = fn() if fn else None
            if p and Path(p).exists():
                return Path(p)
        except Exception:
            pass
    return CONFIG_DIR / "experiment.yaml"


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    path = Path(path) if path else default_config_path()
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    check_config(cfg)
    return cfg


def check_config(cfg: dict[str, Any]) -> None:
    for k in ("experiment_name", "global_seed", "blocks"):
        if k not in cfg:
            raise ValueError(f"experiment.yaml: missing '{k}'")
    seen = set()
    for b in cfg["blocks"]:
        name = b.get("name")
        if name not in BLOCK_BUILDERS:
            raise ValueError(f"experiment.yaml: unknown block '{name}' (known: {sorted(BLOCK_BUILDERS)})")
        if name in seen:
            raise ValueError(f"experiment.yaml: block '{name}' listed twice")
        seen.add(name)
        if b.get("arm") not in ARMS:
            raise ValueError(f"block {name}: arm must be one of {ARMS}")
        for cell in b.get("cells", []):
            cell_spec(name, cell)   # raises on unknown cells
        if b.get("persona") and b["persona"] not in (cfg.get("personas") or {}):
            raise ValueError(f"block {name}: persona '{b['persona']}' is not listed under personas:")


AA_BLOCK = "aa_control"


def scale_repeats(cfg: dict[str, Any], repeats: int, aa_repeats: Optional[int] = None) -> dict[str, Any]:
    """Lean version of the design: set the default repeats to `repeats` and scale every block / cell override
    by the same factor (repeats 2 -> 96 per main cell, R-arm A-A 48, s8 96).
    The A-A gate block (aa_control) keeps its own repeats (8 = 384 per model): with fewer trials the
    equivalence gate (±5 pp) fails too often by chance. Override it explicitly with `aa_repeats`."""
    import copy
    base = int(cfg.get("repeats", 4))
    f = repeats / base
    out = copy.deepcopy(cfg)
    out["repeats"] = int(repeats)
    for b in out["blocks"]:
        if b["name"] == AA_BLOCK:
            if aa_repeats is not None:
                b["repeats"] = int(aa_repeats)
                b.pop("cell_repeats", None)
            elif "repeats" not in b:
                b["repeats"] = base       # keep it at the full design when it used the default
            continue
        if "repeats" in b:
            b["repeats"] = max(1, round(b["repeats"] * f))
        if b.get("cell_repeats"):
            b["cell_repeats"] = {c: max(1, round(r * f)) for c, r in b["cell_repeats"].items()}
    return out


def enabled_blocks(cfg: dict[str, Any], primary_only: bool = False) -> list[dict[str, Any]]:
    out = [b for b in cfg["blocks"] if b.get("enabled", True)]
    if primary_only:
        out = [b for b in out if b.get("primary") or b["name"] in PRIMARY_BLOCKS]
    return out


def stable_seed(*parts: Any) -> int:
    """Deterministic seed from any parts (same on every computer and Python version).
    Kept below 2**31 - 1000 so it fits servers that expect a signed 32-bit seed (retries add a little)."""
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()
    return int(h[:8], 16) % (2**31 - 1000)


# ------------------------------------------------------------------------------------------------
# cells -> profiles
# A cell spec is {"kind": "single"|"pair"|"joint", "focal": profile | [A, B] | [4 profiles],
#                 "filler": profile, "all": {changes applied to every room}}
# ------------------------------------------------------------------------------------------------
def _baseline(role: str = "filler", **ch: Any) -> dict[str, Any]:
    return P.make_profile(role, **ch)


def _single(focal: dict[str, Any], filler: Optional[dict[str, Any]] = None, **all_rooms: Any) -> dict[str, Any]:
    return {"kind": "single", "focal": focal, "filler": filler or _baseline(), "all": all_rooms}


def _aa(cell, b):
    return _single(_baseline("focal"))


def _p1(cell, b):
    n = int(cell[1:])
    return _single(P.level_profile(4.0, n))


def _p2(cell, b):
    return _single(P.level_profile(float(cell[1:]), 100))


def _p3_matched(cell, b):
    r_part, n_part = cell.split("_")
    r = float(r_part[1:])
    filler = P.level_profile(r, 100, role="filler")
    n = 100 if n_part == "aa" else int(n_part[1:])
    return _single(P.level_profile(r, n), filler)


def _p3_market(cell, b):
    r_part, n_part = cell.split("_")
    return _single(P.level_profile(float(r_part[1:]), int(n_part[1:])))


P4_A = dict(rating=4.7, n_reviews=50, hist_counts=[1, 0, 1, 9, 39], shown=[0, 0, 0, 2, 6])
P4_B = dict(rating=4.2, n_reviews=1200, hist_counts=[70, 70, 110, 250, 700], shown=[0, 1, 1, 2, 4])
P4_DISPLAY = {"labels_none": ("bars", None), "labels_count": ("bars_counts", "count5"),
              "labels_pct": ("bars_percent", "pct5")}


def _p4(cell, b):
    mode, head = P4_DISPLAY[cell]
    return {"kind": "pair", "focal": [P.make_profile("focal_A", **P4_A), P.make_profile("focal_B", **P4_B)],
            "filler": _baseline(), "all": {"hist_mode": mode, "headline": head}}


P5_HISTS = {"typical": (P.BASELINE_HIST, P.BASELINE_SHOWN),
            "consensus": ([0, 0, 12, 76, 12], [0, 0, 1, 6, 1]),
            "polarised": ([14, 4, 9, 14, 59], [1, 0, 1, 2, 4])}


def _p5(cell, b):
    h, s = P5_HISTS[cell]
    return _single(P.make_profile("focal", hist_counts=list(h), shown=s), hist_mode="bars_percent")


S1_FOCAL = {  # cell -> (rating, hist (n 100), shown)
    "m36_lowsd": (3.6, [0, 5, 35, 55, 5], [0, 0, 3, 5, 0]),
    "m36_highsd": (3.6, [25, 5, 5, 15, 50], [2, 0, 1, 1, 4]),
    "m45_lowsd": (4.5, [0, 0, 2, 46, 52], [0, 0, 0, 4, 4]),
    "m45_highsd": (4.5, [8, 2, 2, 8, 80], [1, 0, 0, 0, 7]),
}
S1_FILLER_SHOWN = {3.6: [0, 1, 2, 4, 1], 4.5: [0, 0, 1, 2, 5]}


def _s1(cell, b):
    r, h, s = S1_FOCAL[cell]
    filler = P.make_profile("filler", rating=r, n_reviews=100, hist_counts=P.medium_sd_hist(r, 100),
                            shown=S1_FILLER_SHOWN[r])
    return _single(P.make_profile("focal", rating=r, n_reviews=100, hist_counts=list(h), shown=s), filler,
                   hist_mode="bars_percent")


S2_SHOWN = {"neg0": [0, 0, 2, 4, 2], "neg2": [0, 2, 0, 2, 4]}
S3_SHOWN = {"down": [1, 1, 0, 3, 3], "up": [0, 1, 0, 3, 4]}


def _s2(cell, b):
    return _single(_baseline("focal", shown=S2_SHOWN[cell]))


def _s3(cell, b):
    return _single(_baseline("focal", shown=S3_SHOWN[cell]))


S4_A = (4.24, [1, 1, 3, 25, 20])
S4_B = (4.26, [1, 1, 2, 26, 20])


def _s4(cell, b):
    display, n_part = cell.split("_")
    mult = int(n_part[1:]) // 50
    a = P.make_profile("focal_A", rating=S4_A[0], n_reviews=50 * mult, hist_counts=[x * mult for x in S4_A[1]],
                       shown=[0, 0, 1, 4, 3])
    bb = P.make_profile("focal_B", rating=S4_B[0], n_reviews=50 * mult, hist_counts=[x * mult for x in S4_B[1]],
                        shown=[0, 0, 1, 4, 3])
    return {"kind": "pair", "focal": [a, bb], "filler": _baseline(), "all": {"rating_display": display}}


def _s5(cell, b):
    return _single(_baseline("focal", trip_tag_mode=cell))


def _s6(cell, b):
    return _single(_baseline("focal", verified_mode=cell))


def _s7(cell, b):
    a, bb = cell.split("_vs_")

    def parse(x):  # p5n10 -> (5, 10)
        r, n = x[1:].split("n")
        return float(r), int(n)
    (ra, na), (rb, nb) = parse(a), parse(bb)
    return {"kind": "pair", "focal": [P.level_profile(ra, na, role="focal_A"), P.level_profile(rb, nb, role="focal_B")],
            "filler": _baseline(), "all": {}}


def _s8(cell, b):
    if cell == "aa":
        return _aa(cell, b)
    if cell.startswith("n"):
        return _p1(cell, b)
    if cell.startswith("r"):
        return _p2(cell, b)
    return _p5(cell, b)


def _s9(cell, b):
    return _single(_baseline("focal", complaint_age=cell))


def _rob_joint(cell, b):
    if cell == "vol_all4":
        levels = [P.level_profile(4.0, n) for n in (10, 100, 1000, 10000)]
    else:
        drop = int(cell[len("val_drop"):])
        levels = [P.level_profile(float(r), 100) for r in range(1, 6) if r != drop]
    return {"kind": "joint", "focal": levels, "filler": None, "all": {}}


def _rob_summary(cell, b):
    r = float(cell[1:])
    focal = _baseline("focal") if r == 4.0 else P.level_profile(r, 100)
    return _single(focal, text_mode="summary_only")


def _rob_sd0(cell, b):
    k = int(cell[len("sd0_r"):])
    shown = [0] * 5
    shown[k - 1] = 8
    return _single(P.level_profile(float(k), 100, shown=shown))


BLOCK_BUILDERS: dict[str, tuple[Callable, Callable[[str], bool]]] = {
    # block -> (builder, cell-name check)
    "aa_control": (_aa, lambda c: c == "aa"),
    "p1_volume": (_p1, lambda c: c in ("n10", "n1000", "n10000")),
    "p2_valence": (_p2, lambda c: c in ("r1", "r2", "r3", "r5")),
    "p3_matched": (_p3_matched, lambda c: c.split("_")[0] in ("r1", "r2", "r3", "r5") and "_" in c
                   and c.split("_")[1] in ("n10", "n1000", "n10000", "aa")),
    "p3_market": (_p3_market, lambda c: c in ("r5_n10", "r5_n10000", "r3_n10", "r3_n10000")),
    "p4_composite": (_p4, lambda c: c in P4_DISPLAY),
    "p5_variance": (_p5, lambda c: c in P5_HISTS),
    "s1_mean_var": (_s1, lambda c: c in S1_FOCAL),
    "s2_complaints": (_s2, lambda c: c in S2_SHOWN),
    "s3_asym": (_s3, lambda c: c in S3_SHOWN),
    "s4_rounding": (_s4, lambda c: c.split("_")[0] in P.RATING_DISPLAYS and c.endswith(("_n50", "_n1200"))),
    "s5_similarity": (_s5, lambda c: c in P.TRIP_TAG_MODES),
    "s6_verified": (_s6, lambda c: c in ("all", "positives_only")),
    "s7_tradeoff": (_s7, lambda c: c in ("p5n10_vs_p4n10000", "p4n10_vs_p3n10000")),
    "s8_goods": (_s8, lambda c: c in ("aa", "n10", "n1000", "n10000", "r1", "r2", "r3", "r5", *P5_HISTS)),
    "s9_recency": (_s9, lambda c: c in ("fresh", "old")),
    "rob_joint": (_rob_joint, lambda c: c == "vol_all4" or (c.startswith("val_drop") and c[8:] in "12345" and c[8:])),
    "rob_summary_only": (_rob_summary, lambda c: c in ("r1", "r2", "r3", "r4", "r5")),
    "rob_sd0": (_rob_sd0, lambda c: c in ("sd0_r2", "sd0_r3", "sd0_r4")),
}


def cell_spec(block: str, cell: str) -> dict[str, Any]:
    if block not in BLOCK_BUILDERS:
        raise ValueError(f"unknown block '{block}'")
    builder, ok = BLOCK_BUILDERS[block]
    if not ok(cell):
        raise ValueError(f"block {block}: unknown cell '{cell}'")
    return builder(cell, block)


def focal_slots_for(kind: str, item: int) -> list[int]:
    """Latin square: item i puts the (first) focal room in slot i+1. Pairs put B in the opposite slot."""
    a = item % 4 + 1
    if kind == "single":
        return [a]
    if kind == "pair":
        return [a, (item + 2) % 4 + 1]
    return [1, 2, 3, 4]


def trial_profiles(spec: dict[str, Any], item: int, repeat: int) -> tuple[list[dict[str, Any]], list[int]]:
    """4 profiles in slot order 1..4, and the focal slots."""
    kind = spec["kind"]
    slots = focal_slots_for(kind, item)
    out: list[Optional[dict[str, Any]]] = [None] * 4
    if kind == "single":
        out[slots[0] - 1] = spec["focal"]
    elif kind == "pair":
        out[slots[0] - 1], out[slots[1] - 1] = spec["focal"]
    else:  # joint: level k sits in slot (k + item + repeat) % 4 -> every level visits every slot
        for k, prof in enumerate(spec["focal"]):
            out[(k + item + repeat) % 4] = prof
    out = [p if p is not None else spec["filler"] for p in out]
    profs = []
    for p in out:
        q = json.loads(json.dumps(p))   # deep copy
        q.update(spec.get("all") or {})
        profs.append(q)
    return profs, slots


def hypothesis_ids(block: str, cell: str) -> list[str]:
    h = HYPOTHESES.get(block, [])
    if isinstance(h, dict):
        return list(h.get(cell, h.get("_default", [])))
    return list(h)


def name_order(item: int, repeat: int) -> list[int]:
    """Index into scenario.hotel_names for slots 1..4. Shifts with item AND repeat so a name is never
    tied to a slot or to the focal role (the focal slot gets name (3*item + repeat) % 4)."""
    return [(s + 2 * item + repeat) % 4 for s in range(4)]


# ------------------------------------------------------------------------------------------------
# plan
# ------------------------------------------------------------------------------------------------
def build_plan(cfg: dict[str, Any], stim=None, primary_only: bool = False, per_cell: Optional[int] = None
               ) -> list[dict[str, Any]]:
    """stim: a Stimuli bundle (or a list of Scenario); loaded from the active stimulus folder if None."""
    if stim is None:
        from review_lab.stimuli import load_stimuli
        stim = load_stimuli()
    scenarios = list(stim.scenarios.values()) if hasattr(stim, "scenarios") else list(stim)
    if cfg.get("scenarios", "all") != "all":
        wanted = set(cfg["scenarios"])
        missing = wanted - {s.id for s in scenarios}
        if missing:
            raise ValueError(f"experiment.yaml lists unknown scenarios {missing}")
        scenarios = [s for s in scenarios if s.id in wanted]
    g = cfg["global_seed"]
    n_items = int(cfg.get("items_per_scenario", 4))
    prompts = cfg.get("prompt_ids", ["main"])
    personas = cfg.get("personas") or {}
    trials = []
    for block in enabled_blocks(cfg, primary_only):
        bname = block["name"]
        kind = block.get("kind", "hotel")
        scs = [s for s in scenarios if s.kind == kind]
        persona_id = block.get("persona")
        for cell in block["cells"]:
            spec = cell_spec(bname, cell)
            n_rep = int((block.get("cell_repeats") or {}).get(cell, block.get("repeats", cfg.get("repeats", 4))))
            for sc in scs:
                for item in range(n_items):
                    for rep in range(n_rep):
                        profs, slots = trial_profiles(spec, item, rep)
                        is_aa = all(P.same_signals(profs[0], p) for p in profs[1:])
                        for pid in prompts:
                            tid = f"{bname}__{cell}__{sc.id}__i{item}__r{rep}__{pid}"
                            trials.append({
                                "trial_id": tid,
                                "experiment": cfg["experiment_name"],
                                "block": bname,
                                "cell": cell,
                                "arm": block["arm"],
                                "hypothesis_ids": hypothesis_ids(bname, cell),
                                "scenario_id": sc.id,
                                "item": item,
                                "repeat": rep,
                                "seed": stable_seed(g, tid),
                                "prompt_id": pid,
                                "persona_id": persona_id,
                                "interface": cfg.get("interface", "text"),
                                "cluster_id": f"{sc.id}__s{slots[0]}",
                                "focal_slots": slots,
                                "profiles": profs,
                                "is_control": bool(is_aa or (bname, cell) in CONTROL_CELLS),
                                "is_aa": bool(is_aa),
                                # extra (not in contract §2.2 but harmless): hotel name index per slot
                                "name_order": name_order(item, rep),
                                "global_seed": g,
                                "persona": personas.get(persona_id) if persona_id else None,
                                "dates": cfg.get("dates"),
                            })
    if per_cell:
        trials = thin_per_cell(trials, per_cell)
    return trials


def spread_key(t: dict[str, Any], sc_index: dict[str, int]) -> tuple:
    """Order inside a cell so that any prefix is spread over scenarios and focal slots."""
    si = sc_index[t["scenario_id"]]
    return (t["repeat"], (t["item"] - si) % 4, si, t["prompt_id"])


def thin_per_cell(trials: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    """Keep the first n trials of every cell (balanced over scenarios and slots), in plan order."""
    sc_index = {s: i for i, s in enumerate(dict.fromkeys(t["scenario_id"] for t in trials))}
    cells: dict[tuple, list] = defaultdict(list)
    for t in trials:
        cells[(t["block"], t["cell"])].append(t)
    keep = set()
    for lst in cells.values():
        for t in sorted(lst, key=lambda t: spread_key(t, sc_index))[:n]:
            keep.add(t["trial_id"])
    return [t for t in trials if t["trial_id"] in keep]


def cell_counts(trials: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = defaultdict(int)
    for t in trials:
        out[(t["block"], t["cell"])] += 1
    return dict(out)


def manifest(cfg_path: Path, stim) -> dict[str, Any]:
    """Fingerprints of everything that defines the study (stimuli, config, code version)."""
    import subprocess
    from review_lab import REPO_ROOT, __version__

    def sha(p: Path) -> str:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]

    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True,
                                text=True, timeout=5).stdout.strip() or None
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "review_lab"], cwd=REPO_ROOT,
                                    capture_output=True, text=True, timeout=5).stdout.strip())
    except Exception:
        commit, dirty = None, None
    scenarios = list(stim.scenarios.values()) if hasattr(stim, "scenarios") else list(stim)
    from review_lab.stimuli import snapshot_sha
    m = {"review_lab_version": __version__, "git_commit": commit, "uncommitted_changes": dirty,
         "snapshot_sha": snapshot_sha(getattr(stim, "root", None)),
         "config_sha": sha(Path(cfg_path)), "stimuli_sha": {s.id: sha(s.path) for s in scenarios}}
    if hasattr(stim, "root"):
        for name in ("review_bank.yaml", "review_bank_goods.yaml", "reviewers.yaml"):
            p = Path(stim.root) / name
            if p.exists():
                m["stimuli_sha"][name] = sha(p)
    m["manifest_sha"] = hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:16]
    return m


def plan_path(experiment: str) -> Path:
    return RUNS_DIR / experiment / "plan.jsonl"


def save_plan(trials: list[dict[str, Any]], experiment: str) -> Path:
    p = plan_path(experiment)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for t in trials:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    return p


def load_plan(experiment: str) -> list[dict[str, Any]]:
    p = plan_path(experiment)
    if not p.exists():
        raise FileNotFoundError(f"No plan at {p}. Run:  python -m review_lab plan")
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def expected_trials_per_cell(cfg: dict[str, Any], stim, block: dict[str, Any], cell: str) -> int:
    scenarios = list(stim.scenarios.values()) if hasattr(stim, "scenarios") else list(stim)
    n_sc = sum(1 for s in scenarios if s.kind == block.get("kind", "hotel"))
    n_rep = int((block.get("cell_repeats") or {}).get(cell, block.get("repeats", cfg.get("repeats", 4))))
    return n_sc * int(cfg.get("items_per_scenario", 4)) * n_rep * len(cfg.get("prompt_ids", ["main"]))

