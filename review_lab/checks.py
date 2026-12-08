"""Manipulation checks on the design and the stimuli (python -m review_lab checks).

Writes to runs/_checks/:
  profile_checks.csv     every distinct (block, cell, role) profile: hist sum, mean, SD, % 1-2 star, % 5 star,
                         shown vector, shown mean / SD, percents (largest remainder) and any error
  text_lengths_by_star.csv  words / characters / Flesch reading ease of the review bank per star level
                         (the bank is matched on length across star levels, SCHEMA §2.1)
  pairing_check.csv      for sampled (scenario, item, repeat, slot): do cells with the same shown stars show
                         the very same review texts? (contract §2.2)
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

import pandas as pd

from review_lab import RUNS_DIR
from review_lab import profiles as P


def count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith("le"):
        n -= 1
    return max(n, 1)


def text_stats(text: str) -> dict[str, Any]:
    words = re.findall(r"[A-Za-z']+", text)
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    syll = sum(count_syllables(w) for w in words)
    nw = max(len(words), 1)
    flesch = 206.835 - 1.015 * (nw / sentences) - 84.6 * (syll / nw)
    return {"words": len(text.split()), "chars": len(text), "sentences": sentences, "flesch": round(flesch, 1)}


def profile_rows(trials: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen, rows = set(), []
    for t in trials:
        for slot, p in enumerate(t["profiles"], start=1):
            key = (t["block"], t["cell"], p["role"], repr(sorted(p.items())))
            if key in seen:
                continue
            seen.add(key)
            h = p.get("hist_counts")
            sv = P.stars_vec(p["shown_stars"])
            errs = P.check_profile(p)
            rows.append({
                "block": t["block"], "cell": t["cell"], "role": p["role"], "rating": p["rating"],
                "n_reviews": p["n_reviews"], "hist_counts": " ".join(map(str, h)) if h else "",
                "hist_sum": sum(h) if h else None, "hist_mean": round(P.vec_mean(h), 4) if h else None,
                "hist_sd": round(P.vec_sd(h), 3) if h else None,
                "hist_pct_neg": round(P.pct_neg(h), 3) if h else None, "hist_pct5": round(P.pct5(h), 3) if h else None,
                "percents": " ".join(map(str, P.percents(h))) if h else "",
                "shown": " ".join(map(str, sv)), "shown_mean": round(P.vec_mean(sv), 3),
                "shown_sd": round(P.vec_sd(sv), 3), "hist_mode": p["hist_mode"], "headline": p["headline"],
                "rating_display": p["rating_display"], "text_mode": p["text_mode"],
                "verified_mode": p["verified_mode"], "trip_tag_mode": p["trip_tag_mode"],
                "complaint_age": p["complaint_age"], "ok": not errs, "errors": "; ".join(errs),
            })
    return rows


def text_length_rows(stim) -> list[dict[str, Any]]:
    rows = []
    for name, bank in stim.banks.items():
        for star in range(1, 6):
            st = [text_stats(str(rv.get("text", ""))) for rv in bank[star]]
            if not st:
                rows.append({"bank": name, "stars": star, "n_texts": 0})
                continue
            w = [s["words"] for s in st]
            rows.append({"bank": name, "stars": star, "n_texts": len(st), "words_mean": round(mean(w), 1),
                         "words_sd": round(pstdev(w), 1), "words_min": min(w), "words_max": max(w),
                         "chars_mean": round(mean(s["chars"] for s in st), 1),
                         "flesch_mean": round(mean(s["flesch"] for s in st), 1)})
        means = [r["words_mean"] for r in rows if r["bank"] == name and r.get("n_texts")]
        if means:
            grand = mean(means)
            for r in rows:
                if r["bank"] == name and r.get("n_texts"):
                    r["within_10pct_of_grand_mean"] = abs(r["words_mean"] - grand) <= 0.10 * grand
    return rows


def pairing_rows(stim, trials: list[dict[str, Any]], max_groups: int = 400) -> list[dict[str, Any]]:
    """Group rooms by (scenario, item, repeat, slot, shown vector, text_mode); within a group every cell
    must show the same bank review ids."""
    from review_lab.conditions import build_reviews
    groups: dict[tuple, dict[str, tuple]] = defaultdict(dict)
    for t in trials:
        if t["prompt_id"] != trials[0]["prompt_id"]:
            continue
        sc = stim.scenario(t["scenario_id"])
        for slot, p in enumerate(t["profiles"], start=1):
            key = (t["scenario_id"], t["item"], t["repeat"], slot, tuple(p["shown_stars"]), p["text_mode"])
            if len(groups) >= max_groups and key not in groups:
                continue
            ids = tuple(sorted(r["_bank_id"] for r in build_reviews(sc, stim, t, slot, p)))
            groups[key][f"{t['block']}/{t['cell']}"] = ids
    rows = []
    for key, cells in groups.items():
        if len(cells) < 2:
            continue
        rows.append({"scenario_id": key[0], "item": key[1], "repeat": key[2], "slot": key[3],
                     "shown": " ".join(map(str, P.stars_vec(key[4]))), "n_cells": len(cells),
                     "identical_texts": len(set(cells.values())) == 1})
    return rows


def run_checks(stim, trials: list[dict[str, Any]], out: Path | None = None) -> tuple[Path, dict[str, Any]]:
    out = out or RUNS_DIR / "_checks"
    out.mkdir(parents=True, exist_ok=True)
    prof = pd.DataFrame(profile_rows(trials))
    prof.to_csv(out / "profile_checks.csv", index=False, encoding="utf-8-sig")
    tl = pd.DataFrame(text_length_rows(stim))
    tl.to_csv(out / "text_lengths_by_star.csv", index=False)
    pr = pd.DataFrame(pairing_rows(stim, trials))
    pr.to_csv(out / "pairing_check.csv", index=False)
    summary = {
        "profiles": len(prof), "profiles_failing": int((~prof["ok"]).sum()) if len(prof) else 0,
        "pairing_groups": len(pr),
        "pairing_failures": int((~pr["identical_texts"]).sum()) if len(pr) else 0,
    }
    return out, summary
