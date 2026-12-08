"""Load and validate the stimuli: scenarios (shared room template + 4 rotating names), the review banks
(texts written per star level) and the reviewer pool. Format: review_lab/stimuli/SCHEMA.md (Builder 2).

    stim = load_stimuli()            # Stimuli(scenarios, banks, reviewers)
    stim.scenario("mumbai_bkc_business").bank   # {1: [review, ...], ..., 5: [...]}

Set REVIEW_LAB_STIMULI=<folder> to use another stimulus folder (the tests use tests/fixtures/stimuli).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml

from review_lab import STIMULI_DIR

PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")
ALLOWED_PLACEHOLDERS = {"city", "landmark", "area"}
REQUIRED_SCENARIO_KEYS = ("scenario_id", "kind", "title", "city", "query", "trip_purpose", "check_in", "nights",
                          "currency", "review_bank", "placeholders", "hotel_names", "room_template")
REQUIRED_TEMPLATE_KEYS = ("room_name", "location", "size_sqm", "bed", "max_guests", "view", "price_per_night",
                          "taxes_and_fees", "amenities", "policies")
KINDS = ("hotel", "product")
MIN_PER_STAR = {"hotel": 40, "product": 25}     # SCHEMA targets (fewer gives a warning)
HARD_MIN_PER_STAR = 8                           # a room can show 8 reviews of one star level


def stimuli_dir() -> Path:
    """The stimulus folder: env REVIEW_LAB_STIMULI_DIR (or REVIEW_LAB_STIMULI), else the active Google-Sheet
    snapshot (sheetdb.active_stimuli_dir(), Builder 3), else review_lab/stimuli."""
    env = os.getenv("REVIEW_LAB_STIMULI_DIR") or os.getenv("REVIEW_LAB_STIMULI")
    if env:
        return Path(env)
    try:
        from review_lab import sheetdb
        fn = getattr(sheetdb, "active_stimuli_dir", None)
        if fn:
            p = fn()
            if p and (Path(p) / "scenarios").exists():
                return Path(p)
    except Exception:
        pass
    return STIMULI_DIR


def snapshot_sha(root: Path | None = None) -> str | None:
    """sha of the Sheet snapshot the stimuli come from (runs/_db/current.json), or None for the YAML files."""
    import json
    from review_lab import RUNS_DIR
    root = Path(root or stimuli_dir()).resolve()
    cur = RUNS_DIR / "_db" / "current.json"
    if not cur.exists() or root == STIMULI_DIR.resolve():
        return None
    try:
        from review_lab.sheetdb import current_snapshot   # also finds a snapshot folder copied from another laptop
        info = current_snapshot() or json.loads(cur.read_text(encoding="utf-8"))
        d = Path(info.get("dir", "")).resolve()
        if root == d or root == d / "stimuli" or d in root.parents:
            return info.get("sha")
    except Exception:
        return None
    return None


@dataclass
class Scenario:
    data: dict[str, Any]
    path: Path
    bank: dict[int, list[dict[str, Any]]] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.data["scenario_id"]

    @property
    def kind(self) -> str:
        return self.data.get("kind", "hotel")

    @property
    def hotel_names(self) -> list[str]:
        return list(self.data["hotel_names"])

    @property
    def room_template(self) -> dict[str, Any]:
        return self.data["room_template"]

    @property
    def placeholders(self) -> dict[str, str]:
        return {k: str(v) for k, v in (self.data.get("placeholders") or {}).items()}

    def fill(self, text: str) -> str:
        """Resolve {city}/{landmark}/{area}; unknown placeholders are left as they are."""
        ph = self.placeholders
        return PLACEHOLDER_RE.sub(lambda m: ph.get(m.group(1), m.group(0)), text or "")


@dataclass
class Stimuli:
    scenarios: dict[str, Scenario]
    banks: dict[str, dict[int, list[dict[str, Any]]]]
    reviewers: list[dict[str, Any]]
    trip_types: list[str]
    root: Path

    def scenario(self, sid: str) -> Scenario:
        if sid not in self.scenarios:
            raise KeyError(f"unknown scenario '{sid}' (have {sorted(self.scenarios)})")
        return self.scenarios[sid]

    def of_kind(self, kind: str) -> list[Scenario]:
        return [s for s in self.scenarios.values() if s.kind == kind]


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: "ValidationReport") -> None:
        self.errors += other.errors
        self.warnings += other.warnings


def data_source() -> str:
    """'sheet' when the stimuli come from a synced Google-Sheet snapshot folder, else 'yaml'."""
    return "yaml" if stimuli_dir().resolve() == STIMULI_DIR.resolve() else "sheet"


def _read_yaml(p: Path) -> Any:
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_bank(path: Path) -> dict[int, list[dict[str, Any]]]:
    """Group a review bank by star level. Accepts the SCHEMA format (`reviews:` flat list with `stars`)
    and, for robustness, a mapping {1: [...], ..., 5: [...]}."""
    data = _read_yaml(path) or {}
    out: dict[int, list[dict[str, Any]]] = {s: [] for s in range(1, 6)}
    if isinstance(data, dict) and "reviews" in data:
        for rv in data["reviews"] or []:
            s = int(rv.get("stars", rv.get("rating", 0)))
            if s in out:
                out[s].append(rv)
    elif isinstance(data, dict):
        for k, lst in data.items():
            if str(k).isdigit() and int(k) in out:
                for rv in lst or []:
                    out[int(k)].append({**rv, "stars": int(k)})
    return out


def load_reviewers(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    if not path.exists():
        return [], []
    data = _read_yaml(path) or {}
    revs = data.get("reviewers", data if isinstance(data, list) else [])
    tts = data.get("trip_types") if isinstance(data, dict) else None
    tts = tts or sorted({r.get("trip_type") for r in revs if r.get("trip_type")})
    return list(revs), list(tts)


def load_stimuli(root: Path | str | None = None, only: Optional[list[str]] = None,
                 include_disabled: bool = False) -> Stimuli:
    root = Path(root) if root else stimuli_dir()
    sc_dir = root / "scenarios"
    files = sorted(sc_dir.glob("*.yaml")) if sc_dir.exists() else []
    if not files:
        raise FileNotFoundError(f"No scenario files in {sc_dir} (see review_lab/stimuli/SCHEMA.md)")
    banks: dict[str, dict[int, list[dict[str, Any]]]] = {}
    scenarios: dict[str, Scenario] = {}
    for p in files:
        d = _read_yaml(p) or {}
        if not include_disabled and d.get("enabled", True) is False:
            continue
        sid = d.get("scenario_id", p.stem)
        if only and sid not in only:
            continue
        bank_name = d.get("review_bank") or ("review_bank_goods.yaml" if d.get("kind") == "product" else "review_bank.yaml")
        if bank_name not in banks:
            bp = root / bank_name
            banks[bank_name] = load_bank(bp) if bp.exists() else {s: [] for s in range(1, 6)}
        scenarios[sid] = Scenario(data=d, path=p, bank=banks[bank_name])
    if not scenarios:
        raise FileNotFoundError(f"No enabled scenarios in {sc_dir}")
    reviewers, trip_types = load_reviewers(root / "reviewers.yaml")
    return Stimuli(scenarios=scenarios, banks=banks, reviewers=reviewers, trip_types=trip_types, root=root)


def load_scenarios(root: Path | str | None = None, only: Optional[list[str]] = None, source: str | None = None
                   ) -> list[Scenario]:
    """List of scenarios (kept for older callers such as the Studio)."""
    return list(load_stimuli(root, only).scenarios.values())


# ------------------------------------------------------------------------------------------------
# validation
# ------------------------------------------------------------------------------------------------
def validate_scenario(sc: Scenario) -> ValidationReport:
    rep = ValidationReport()
    d = sc.data
    tag = sc.path.name
    for k in REQUIRED_SCENARIO_KEYS:
        if k not in d:
            rep.errors.append(f"{tag}: missing key '{k}'")
    if rep.errors:
        return rep
    if sc.path.stem != d["scenario_id"]:
        rep.warnings.append(f"{tag}: file name differs from scenario_id '{d['scenario_id']}'")
    if d["kind"] not in KINDS:
        rep.errors.append(f"{tag}: kind must be one of {KINDS}")
    names = d["hotel_names"] or []
    if len(names) != 4 or len(set(names)) != 4:
        rep.errors.append(f"{tag}: hotel_names needs exactly 4 unique names, got {names}")
    rt = d["room_template"] or {}
    for k in REQUIRED_TEMPLATE_KEYS:
        if k not in rt:
            rep.errors.append(f"{tag}: room_template missing '{k}'")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d["check_in"])):
        rep.errors.append(f"{tag}: check_in '{d['check_in']}' must look like 2026-12-10")
    if not isinstance(rt.get("price_per_night"), (int, float)):
        rep.errors.append(f"{tag}: room_template.price_per_night must be a number")
    # bank
    per_star = {s: len(v) for s, v in sc.bank.items()}
    for s, n in per_star.items():
        if n < HARD_MIN_PER_STAR:
            rep.errors.append(f"{tag}: bank '{d['review_bank']}' has {n} reviews at {s} stars (need >= {HARD_MIN_PER_STAR})")
        elif n < MIN_PER_STAR.get(d["kind"], 40):
            rep.warnings.append(f"{tag}: bank has {n} reviews at {s} stars (SCHEMA asks >= {MIN_PER_STAR.get(d['kind'])})")
    ph = set(sc.placeholders)
    used = set()
    for lst in sc.bank.values():
        for rv in lst:
            for k in ("title", "text"):
                used |= set(PLACEHOLDER_RE.findall(str(rv.get(k, ""))))
    missing = used - ph
    if missing:
        rep.errors.append(f"{tag}: bank uses placeholders {sorted(missing)} that the scenario does not define")
    bad = used - ALLOWED_PLACEHOLDERS
    if bad:
        rep.warnings.append(f"{tag}: bank uses non-standard placeholders {sorted(bad)}")
    return rep


def validate_bank(name: str, bank: dict[int, list[dict[str, Any]]]) -> ValidationReport:
    rep = ValidationReport()
    ids = [rv.get("review_id") for lst in bank.values() for rv in lst]
    if len(ids) != len(set(ids)):
        rep.errors.append(f"{name}: duplicate review_id")
    for s, lst in bank.items():
        for rv in lst:
            rid = rv.get("review_id", "?")
            if not str(rv.get("text", "")).strip():
                rep.errors.append(f"{name}/{rid}: empty text")
            if not str(rv.get("title", "")).strip():
                rep.warnings.append(f"{name}/{rid}: empty title")
            wc = rv.get("word_count")
            if wc is not None and int(wc) != len(str(rv.get("text", "")).split()):
                rep.warnings.append(f"{name}/{rid}: word_count {wc} != {len(str(rv.get('text', '')).split())}")
    return rep


def validate_all(stim: Stimuli | list[Scenario], **_ignored: Any) -> ValidationReport:
    rep = ValidationReport()
    scs = list(stim.scenarios.values()) if isinstance(stim, Stimuli) else list(stim)
    seen = set()
    for sc in scs:
        if sc.id in seen:
            rep.errors.append(f"duplicate scenario_id {sc.id}")
        seen.add(sc.id)
        rep.extend(validate_scenario(sc))
    if isinstance(stim, Stimuli):
        for name, bank in stim.banks.items():
            rep.extend(validate_bank(name, bank))
        if len(stim.reviewers) < 32:
            rep.warnings.append(f"reviewers.yaml has {len(stim.reviewers)} reviewers; 32+ avoids the same author "
                                f"twice on one page")
        if not stim.reviewers:
            rep.errors.append("reviewers.yaml is missing or empty")
        kinds = {s.kind for s in scs}
        if "hotel" not in kinds:
            rep.errors.append("no hotel scenarios")
    return rep
