"""Turn raw JSONL logs into the two tidy tables the analysis reads (contract §2.5).

trials.csv : one row per (arm_name, trial)
long.csv   : one row per (arm_name, trial, room) - for shares and the conditional logit (chosen = 0/1);
             parse-failed trials are kept with parse_ok False and chosen 0 (filter on parse_ok)
Both go to runs/<experiment>/export/.

arm_name = model x interface x reasoning depth (e.g. ollama-qwen2.5-3b__text__low). Not to be confused
with `arm`, the design arm of the block (M | R | pair | joint).
Files are written as UTF-8 with BOM so Excel shows ₹ and ★ correctly.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from review_lab import RUNS_DIR
from review_lab.runner import arm_name as make_arm_name, read_jsonl

LONG_COLUMNS = ["trial_id", "model", "arm_name", "block", "cell", "arm", "scenario_id", "cluster_id", "slot", "role",
                "chosen", "rating", "n_reviews", "log10n", "sd", "pct_neg", "pct5", "hist_mode", "headline",
                "rating_display", "shown_mean", "shown_sd", "is_control", "is_aa", "parse_ok"]
TRIAL_COLUMNS = ["trial_id", "model", "arm_name", "family", "size_b", "serving", "interface", "reasoning_depth",
                 "temperature", "block", "cell", "arm", "hypothesis_ids", "scenario_id", "cluster_id", "item",
                 "repeat", "prompt_id", "persona_id", "focal_slots", "is_control", "is_aa", "api_error", "parse_ok",
                 "attempts", "first_attempt_ok", "chosen_slot", "chosen_role", "chose_focal", "chose_A", "chose_B",
                 "name_mismatch", "finish_reason", "possible_truncation", "input_tokens", "output_tokens", "reason",
                 "error", "latency_s", "seed", "manifest_sha", "snapshot_sha"]


def export_dir(experiment: str) -> Path:
    return RUNS_DIR / experiment / "export"


def load_raw(experiment: str) -> list[dict]:
    raw_dir = RUNS_DIR / experiment / "raw"
    files = sorted(raw_dir.glob("*.jsonl"))
    if not files:
        raise SystemExit(f"No raw logs in {raw_dir}. Run trials first:  python -m review_lab run --models ...")
    latest: dict[tuple, dict] = {}
    for p in files:
        for rec in read_jsonl(p):
            if "trial_id" not in rec:
                continue
            t = rec.get("temperature")
            arm = make_arm_name(rec["model_name"], rec.get("interface", "text"), rec.get("reasoning_depth", "low"),
                                t if t is not None else 1.0)
            rec["arm_name"] = arm
            key = (arm, rec["trial_id"])
            # keep the latest record; a successful record is never replaced by an API-error record
            if key in latest and rec.get("error") and not latest[key].get("error"):
                continue
            latest[key] = rec
    return list(latest.values())


def provenance(recs: list[dict]) -> tuple[list[dict], list[str]]:
    """One row per arm: which snapshot, code (manifest), model version and settings its trials used.
    Warnings when logs that should match do not (e.g. raw files copied from two laptops with different
    snapshots, or a model re-pulled in the middle of a run)."""
    by_arm: dict[str, list[dict]] = {}
    for r in recs:
        by_arm.setdefault(r["arm_name"], []).append(r)

    def vals(rs, f):
        return sorted({str(f(r)) for r in rs if f(r) not in (None, "")})

    rows, warn = [], []
    for arm, rs in sorted(by_arm.items()):
        row = {"arm_name": arm, "trials": len(rs),
               "snapshot_sha": " | ".join(vals(rs, lambda r: r.get("snapshot_sha"))),
               "manifest_sha": " | ".join(vals(rs, lambda r: r.get("manifest_sha"))),
               "model_digest": " | ".join(vals(rs, lambda r: (r.get("model_version") or {}).get("digest"))),
               "num_ctx": " | ".join(vals(rs, lambda r: r.get("num_ctx"))),
               "max_tokens": " | ".join(vals(rs, lambda r: r.get("max_tokens"))),
               "review_lab_version": " | ".join(vals(rs, lambda r: r.get("review_lab_version"))),
               "first": min((r.get("timestamp") or "" for r in rs), default=""),
               "last": max((r.get("timestamp") or "" for r in rs), default="")}
        rows.append(row)
        for k in ("snapshot_sha", "manifest_sha", "model_digest", "num_ctx", "max_tokens"):
            if " | " in row[k]:
                warn.append(f"{arm}: its trials used more than one {k} ({row[k]}).")
    real = [r for r in rows if not r["arm_name"].startswith(("no-ai-test", "mock"))]
    snaps = {r["snapshot_sha"] for r in real}
    if len(snaps) > 1:
        warn.append("The models' raw logs come from different Sheet snapshots ("
                    + ", ".join(f"{r['arm_name']}: {r['snapshot_sha'] or 'repo YAML'}" for r in real)
                    + "). All laptops must run the same snapshot code.")
    mans = {r["manifest_sha"] for r in real}
    if len(mans) > 1 and len(snaps) <= 1:
        warn.append("The models' raw logs come from different code versions or settings (manifest_sha differs). "
                    "Check that every laptop used the same git commit.")
    return rows, warn


def export(experiment: str) -> tuple[Path, Path]:
    recs = load_raw(experiment)
    prov, warn = provenance(recs)
    trial_rows, long_rows = [], []
    for r in recs:
        api_error = bool(r.get("error"))
        ok = bool(r.get("parse_ok")) and not api_error
        role = r.get("chosen_role")
        trial_rows.append({
            "trial_id": r["trial_id"], "model": r.get("model_name"), "arm_name": r["arm_name"],
            "family": r.get("family"), "size_b": r.get("size_b"), "serving": r.get("serving"),
            "interface": r.get("interface"), "reasoning_depth": r.get("reasoning_depth"),
            "temperature": r.get("temperature"), "block": r.get("block"), "cell": r.get("cell"), "arm": r.get("arm"),
            "hypothesis_ids": ";".join(r.get("hypothesis_ids") or []), "scenario_id": r.get("scenario_id"),
            "cluster_id": r.get("cluster_id"), "item": r.get("item"), "repeat": r.get("repeat"),
            "prompt_id": r.get("prompt_id"), "persona_id": r.get("persona_id"),
            "focal_slots": json.dumps(r.get("focal_slots")), "is_control": bool(r.get("is_control")),
            "is_aa": bool(r.get("is_aa")), "api_error": api_error, "parse_ok": ok, "attempts": r.get("attempts"),
            "first_attempt_ok": r.get("first_attempt_ok"), "chosen_slot": r.get("chosen_slot"),
            "chosen_role": role, "chose_focal": r.get("chose_focal"),
            "chose_A": (role == "focal_A") if ok else None, "chose_B": (role == "focal_B") if ok else None,
            "name_mismatch": r.get("name_mismatch"), "finish_reason": r.get("finish_reason"),
            "possible_truncation": r.get("possible_truncation"), "input_tokens": r.get("input_tokens"),
            "output_tokens": r.get("output_tokens"), "reason": r.get("reason"), "error": r.get("error"),
            "latency_s": r.get("latency_s"), "seed": r.get("seed"), "manifest_sha": r.get("manifest_sha"),
            "snapshot_sha": r.get("snapshot_sha"),
        })
        # parse-failed trials keep their rows (parse_ok False, chosen 0) so failure rates can be counted
        for room in r.get("rooms") or []:
            long_rows.append({
                "trial_id": r["trial_id"], "model": r.get("model_name"), "arm_name": r["arm_name"],
                "block": r.get("block"), "cell": r.get("cell"), "arm": r.get("arm"),
                "scenario_id": r.get("scenario_id"), "cluster_id": r.get("cluster_id"),
                "slot": room["slot"], "role": room["role"], "chosen": int(ok and room["slot"] == r.get("chosen_slot")),
                **{k: room.get(k) for k in ("rating", "n_reviews", "log10n", "sd", "pct_neg", "pct5", "hist_mode",
                                            "headline", "rating_display", "shown_mean", "shown_sd")},
                "is_control": bool(r.get("is_control")), "is_aa": bool(r.get("is_aa")), "parse_ok": ok,
            })
    out_dir = export_dir(experiment)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_path, l_path = out_dir / "trials.csv", out_dir / "long.csv"
    pd.DataFrame(trial_rows, columns=TRIAL_COLUMNS).to_csv(t_path, index=False, encoding="utf-8-sig")
    pd.DataFrame(long_rows, columns=LONG_COLUMNS).to_csv(l_path, index=False, encoding="utf-8-sig")
    pd.DataFrame(prov).to_csv(out_dir / "provenance.csv", index=False, encoding="utf-8-sig")
    (out_dir / "provenance_warnings.txt").write_text("\n".join(warn), encoding="utf-8")
    for w in warn:
        print(f"  WARNING: {w}")
    return t_path, l_path


def provenance_warnings(experiment: str) -> list[str]:
    """The warnings written by the last export (empty list if none)."""
    p = export_dir(experiment) / "provenance_warnings.txt"
    return [w for w in p.read_text(encoding="utf-8").splitlines() if w.strip()] if p.exists() else []
