"""One plain-English verdict per hypothesis, test and model (plus the pooled row of the real models).

Numbers come from review_lab.analysis (CR2 cluster-robust SEs, BH, TOST). This module only turns them
into decisions and sentences, using the Hypotheses tab (H0, Ha, predicted direction, headlines).

Verdicts (Lakens 2 x 2; significance uses q from the right Benjamini-Hochberg family):
    significant & not equivalent -> "Effect"                (reject H0)
    significant & equivalent     -> "Real but negligible"   (reject H0, the effect is tiny)
    not sig.    & equivalent     -> "No meaningful effect"  (an informative null)
    not sig.    & not equivalent -> "Inconclusive"          (need more data)
The A-A gate reports PASS / FAIL. Under 12 clusters or 40 trials in a cell: "Pilot (descriptive only)".
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from review_lab import RUNS_DIR, analysis
from review_lab.analysis import MIN_CLUSTERS, MIN_PER_CELL, POOLED, is_test_agent

PILOT_SUFFIX = "_pilot"
VERDICT_COLUMNS = ["timestamp", "experiment", "hypothesis_id", "test_id", "family", "arm", "scale", "estimate", "unit",
                   "ci95_low", "ci95_high", "ci90_low", "ci90_high", "p", "q_bh", "p_tost", "sesoi", "significant",
                   "equivalent", "verdict", "decision_H0", "direction", "predicted", "heterogeneity_p", "n_trials",
                   "clusters", "min_cell_n", "failure_rate", "gate_passed", "headline", "plain_english", "notes",
                   "conclusion"]          # conclusion stays LAST: one direct sentence a professor can read


def default_hypotheses() -> list[dict[str, Any]]:
    from review_lab import sheetdb
    return [dict(h, enabled=str(h.get("enabled", "TRUE")).upper() == "TRUE") for h in sheetdb.HYPOTHESES]


def _f(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


def _n(v: Any) -> str:
    x = _f(v)
    return str(int(x)) if np.isfinite(x) else "?"


def _nice_scope(s: str) -> str:
    if s == POOLED:
        return "pooled real models"
    return s.split("__")[0] + (" (test agent, no AI)" if is_test_agent(s) else "")


def _fmt(v: float, scale: str) -> str:
    return f"{v:+.2f}" if scale == "logit" else f"{v:+.1f}"


def is_pilot(r: Any, forced: bool = False) -> bool:
    """Pilot = a pilot experiment, or under 12 clusters / 40 trials in the smallest cell (NaN counts as too few)."""
    get = r.get if hasattr(r, "get") else (lambda k, d=None: d)
    return bool(forced or not (_f(get("clusters")) >= MIN_CLUSTERS and _f(get("min_cell_n")) >= MIN_PER_CELL))


def _tests_for(h: dict[str, Any]) -> list[str]:
    t = [x.strip() for x in str(h.get("tests") or h.get("hypothesis_id")).split(",") if x.strip()]
    return t


def _pick(tests: pd.DataFrame, tid: str, scope: str) -> Optional[pd.Series]:
    d = tests[(tests["test_id"] == tid) & (tests["scope"] == scope)]
    if d.empty:
        return None
    if len(d) > 1:      # a real model's primary test: use the per-model copy (secondary BH family)
        if is_test_agent(scope):
            d = d[d["family"] == "primary"] if (d["family"] == "primary").any() else d
        else:
            d = d[d["family"] == "secondary"] if (d["family"] == "secondary").any() else d
    return d.iloc[0]


def _failure_rate(res: dict, scope: str) -> float:
    f = res.get("failures")
    if f is None or f.empty:
        return math.nan
    d = f if scope == POOLED else f[f["agent"] == scope]
    if scope == POOLED:
        d = f[~f["agent"].map(is_test_agent)]
    return round(100 * d["not_usable"].sum() / d["n"].sum(), 1) if d["n"].sum() else math.nan


def gate_rows(res: dict, h: dict, base: dict) -> tuple[list[dict], dict[str, bool]]:
    g = res["gate"]
    rows, passed = [], {}
    if g.empty or "check" not in g or "estimate" not in g or not (g["check"] == "AA").any() \
            or g.loc[g["check"] == "AA", "estimate"].isna().all():
        return [{**base, "test_id": "AA", "arm": "(all)", "verdict": "Not run yet",
                 "plain_english": "AA: the A-A control cell has not been run yet (block aa_control)."}], passed
    for _, r in g[g["check"] == "AA"].iterrows():
        est = _f(r.get("estimate"))
        if not np.isfinite(est):
            continue
        pilot = is_pilot(r, base.get("_pilot", False))
        ok = bool(r.get("passed"))
        if not pilot:
            passed[r["scope"]] = ok
        v = "Pilot (descriptive only)" if pilot else ("PASS" if ok else "FAIL")
        mx = 100 * _f(r.get("max_slot_share"))
        why = []
        if not r.get("equivalent"):
            why.append(f"the share is not shown to be within +/-{_f(r.get('sesoi')):g} pp of 25%")
        if mx > 100 * analysis.SLOT_MAX_SHARE:
            why.append(f"one position gets {mx:.0f}% of choices (limit 40%)")
        txt = (f"AA ({_nice_scope(r['scope'])}): with 4 identical rooms the focal room got {25 + est:.1f}% "
               f"(90% CI {25 + _f(r.get('ci90_low')):.1f} to {25 + _f(r.get('ci90_high')):.1f}; must sit inside "
               f"{25 - _f(r.get('sesoi')):g}-{25 + _f(r.get('sesoi')):g}%), and the most-chosen position got {mx:.0f}% "
               f"(limit 40%)" + (f" -> {v}." if not pilot else
                                 f". PILOT data ({_n(r.get('n_trials'))} trials, {_n(r.get('clusters'))} clusters): "
                                 f"too few to judge the gate; it would currently read {'PASS' if ok else 'FAIL'}. "
                                 f"Decide with the full run.") +
               (f" Why: {'; '.join(why)}." if why and not ok and not pilot else "") +
               ("" if ok or pilot else " Until this passes, treat this model's other results as descriptive only."))
        rows.append({**base, "test_id": "AA", "arm": r["scope"], "scale": "pp", "estimate": est, "unit": "pp vs 25%",
                     **{k: _f(r.get(k)) for k in ("ci95_low", "ci95_high", "ci90_low", "ci90_high", "p", "p_tost", "sesoi")},
                     "n_trials": r.get("n_trials"), "clusters": r.get("clusters"), "min_cell_n": r.get("min_cell_n"),
                     "equivalent": "" if pilot else bool(r.get("equivalent")), "verdict": v,
                     "gate_passed": "" if pilot else ok, "decision_H0": "",
                     "plain_english": txt, "notes": f"max slot share {mx:.1f}%",
                     "failure_rate": _failure_rate(res, r["scope"])})
    return rows, passed


def _sentence(h: dict, r: pd.Series, verdict: str, warn: list[str]) -> tuple[str, str]:
    hid, tid = h["hypothesis_id"], r["test_id"]
    scale = r.get("scale", "pp")
    est = _f(r["estimate"])
    unit = r.get("unit", "")
    lab = tid if tid == hid else f"{hid} [{tid}]"
    who = _nice_scope(r["scope"])
    ci = f"95% CI {_fmt(_f(r['ci95_low']), scale)} to {_fmt(_f(r['ci95_high']), scale)}"
    q = _f(r.get("q_bh"))
    fp = lambda v: "<0.001" if v < 0.001 else f"= {v:.3f}"
    pq = f"p {fp(_f(r['p']))}" + (f", q {fp(q)}" if np.isfinite(q) else "")
    pred = str(h.get("predicted") or r.get("predicted") or "")
    dirn = r.get("direction", "")
    headline = ""
    if verdict.startswith("Pilot"):
        return (f"{lab} ({who}): {_fmt(est, scale)} {unit} ({ci}). PILOT data ({_n(r.get('clusters'))} clusters, "
                f"{_n(r.get('min_cell_n'))} trials in the smallest cell): no H0 decision; use it to check the pipeline "
                f"and the timing, not to conclude."
                + (" Warning: " + "; ".join(warn) + "." if warn else "")), ""
    if verdict == "Effect":
        if pred in ("+", "-") and dirn != pred:
            what = "Reject H0, but the effect goes the OPPOSITE way to the prediction."
            headline = str(h.get("headline_if_not") or "")
        else:
            what = "Reject H0" + (" (as predicted)." if pred in ("+", "-") else ".")
            headline = str(h.get("headline_if_supported") or "")
    elif verdict == "Real but negligible":
        what = "Reject H0, but the effect is smaller than the smallest effect that matters."
        headline = str(h.get("headline_if_not") or "")
    elif verdict == "No meaningful effect":
        what = "Do not reject H0, and any effect is too small to matter (an informative null)."
        headline = str(h.get("headline_if_not") or "")
    else:
        half = (_f(r["ci90_high"]) - _f(r["ci90_low"])) / 2
        what = (f"Do not reject H0, but the data cannot rule out an effect that matters "
                f"(90% CI +/-{half:.2f} vs margin +/-{_f(r['sesoi']):g}): more data needed.")
    txt = f"{lab} ({who}): {_fmt(est, scale)} {unit} ({ci}), {pq}. {what} Verdict: {verdict}."
    if headline and verdict != "Inconclusive":
        txt += f" Headline: {headline}"
    if np.isfinite(_f(r.get("heterogeneity_p"))):
        txt += f" Models differ? p = {_f(r['heterogeneity_p']):.3f}."
    if np.isfinite(_f(r.get("vs_empirical_control"))):
        txt += f" Against the empirical 'typical' cell instead of 25%: {_f(r['vs_empirical_control']):+.1f} pp."
    if warn:
        txt += " Warning: " + "; ".join(warn) + "."
    return txt, headline


def test_rows(res: dict, h: dict, base: dict, gate_ok: dict[str, bool]) -> list[dict]:
    tests = pd.concat([res["tests"], res["realistic"]], ignore_index=True) if len(res.get("realistic", [])) else res["tests"]
    rob = res.get("robustness")
    if rob is not None and len(rob):
        tests = pd.concat([tests, rob], ignore_index=True)
    out = []
    ctx = res["ctx"]
    for tid in _tests_for(h):
        scopes = [s for s, _ in ctx.scopes()]
        found = False
        for scope in scopes:
            r = _pick(tests, tid, scope)
            if r is None:
                continue
            found = True
            est = _f(r.get("estimate"))
            row = {**base, "test_id": tid, "arm": scope, "family": r.get("family", base["family"]),
                   "scale": r.get("scale", "pp"), "unit": r.get("unit", ""), "predicted": h.get("predicted") or r.get("predicted", ""),
                   **{k: _f(r.get(k)) for k in ("estimate", "ci95_low", "ci95_high", "ci90_low", "ci90_high", "p", "q_bh",
                                                "p_tost", "sesoi", "heterogeneity_p")},
                   "n_trials": r.get("n_trials"), "clusters": r.get("clusters"), "min_cell_n": r.get("min_cell_n"),
                   "direction": r.get("direction", ""), "failure_rate": _failure_rate(res, scope),
                   "_null": _f(r.get("null")),
                   "gate_passed": gate_ok.get(scope) if scope != POOLED else gate_ok.get(POOLED)}
            if not np.isfinite(est):
                row.update(verdict="Not run yet",
                           plain_english=f"{tid} ({_nice_scope(scope)}): not run yet ({r.get('note') or 'no data'}).")
                out.append(row)
                continue
            if r.get("family") == "robustness":
                row.update(verdict="Descriptive", plain_english=f"{tid} ({_nice_scope(scope)}): {est:+.1f} {r.get('unit', '')}"
                           + (f" (95% CI {_f(r.get('ci95_low')):+.1f} to {_f(r.get('ci95_high')):+.1f})" if np.isfinite(_f(r.get('ci95_low'))) else "")
                           + ". Robustness arm: read next to the main result, not a test.")
                out.append(row)
                continue
            warn = []
            if is_test_agent(scope):
                warn.append("test agent, not a real model")
            if gate_ok.get(scope) is False:
                warn.append("this model FAILED the A-A gate: treat as descriptive only")
            if np.isfinite(row["failure_rate"]) and row["failure_rate"] > 5:
                warn.append(f"parse failures {row['failure_rate']:.1f}% (limit 5%)")
            note = r.get("note")
            if isinstance(note, str) and note.strip():
                warn.append(note.strip())
            pilot = is_pilot(r, base.get("_pilot", False))
            pv = row["q_bh"] if np.isfinite(row["q_bh"]) else row["p"]
            sig = bool(np.isfinite(pv) and pv < analysis.ALPHA)
            equiv = bool(np.isfinite(row["p_tost"]) and row["p_tost"] < analysis.ALPHA)
            verdict = "Pilot (descriptive only)" if pilot else analysis.lakens(sig, equiv)
            if r.get("family") == "realistic_range" and not pilot:
                verdict = analysis.lakens(sig, equiv)
            text, headline = _sentence(h, r, verdict, warn)
            row.update(significant="" if pilot else sig, equivalent="" if pilot else equiv, verdict=verdict,
                       headline="" if pilot else headline, plain_english=text, q_bh=row["q_bh"],
                       decision_H0="" if pilot else ("Reject H0" if sig else "Do not reject H0"))
            out.append(row)
        if not found:
            out.append({**base, "test_id": tid, "arm": "(all)", "verdict": "Not run yet",
                        "plain_english": f"{tid}: not run yet (block {h.get('block', '?')})."})
    return out


def exchange_rows(res: dict, h: dict, base: dict) -> list[dict]:
    x = res.get("exchange")
    out = []
    if x is None or x.empty or "decades_per_star" not in x:
        return [{**base, "test_id": "XR", "arm": "(all)", "verdict": "Not run yet",
                 "plain_english": "Exchange rate: needs the P1 and P2 cells."}]
    for _, r in x.iterrows():
        d = _f(r.get("decades_per_star"))
        if not np.isfinite(d):
            continue
        mult = _f(r.get("review_multiplier_per_star"))
        txt = (f"Exchange rate ({_nice_scope(r['scope'])}): one extra star is worth {d:.2f} tenfold steps of reviews "
               f"(95% CI {_f(r['ci95_low']):.2f} to {_f(r['ci95_high']):.2f})"
               + (f", i.e. the same as multiplying the review count by about {mult:,.0f}" if np.isfinite(mult) else "")
               + "." + (f" Note: {r['note']}." if isinstance(r.get("note"), str) and r["note"] else ""))
        out.append({**base, "test_id": "XR", "arm": r["scope"], "scale": "decades", "estimate": d,
                    "unit": "tenfold steps of reviews per star", "ci95_low": _f(r["ci95_low"]), "ci95_high": _f(r["ci95_high"]),
                    "verdict": "Descriptive", "plain_english": txt})
    return out


SUBJECT = {
    "AA": "the focal room (all 4 rooms identical)", "P2b": "the 5.0★ room", "P3c": "the 5★ room with only 10 reviews",
    "P5a": "the polarised-spread room", "P5b": "the consensus room", "S2_neg0": "the room with no complaints shown",
    "S2_neg2": "the room with 2 complaints shown", "S3_down": "the room whose 3★ review became 1★",
    "S3_up": "the room whose 3★ review became 5★", "S5_match": "the room with matching trip tags",
    "S5_mismatch": "the room with mismatching trip tags", "S5_hidden": "the room with hidden trip tags",
    "S6": "the room with 'Verified stay' badges", "S6_pos": "the room with badges on positive reviews only",
    "S7": "the 5★/10-review room (vs 4★/10,000)", "S7_b": "the 4★/10-review room (vs 3★/10,000)",
    "S9_fresh": "the room with fresh complaints", "S9_old": "the room with old complaints",
}


def _q_text(r: dict) -> str:
    q, p = _f(r.get("q_bh")), _f(r.get("p"))
    if np.isfinite(q):
        return "q<.001" if q < 0.001 else f"q={q:.3f}".replace("0.", ".", 1)
    if np.isfinite(p):
        return "p<.001" if p < 0.001 else f"p={p:.3f}".replace("0.", ".", 1)
    return ""


def _short(r: dict) -> str:
    est, null, scale = _f(r.get("estimate")), _f(r.get("_null")), r.get("scale") or "pp"
    q = _q_text(r)
    ci = ""
    if np.isfinite(_f(r.get("ci95_low"))):
        ci = f"95% CI {_fmt(_f(r['ci95_low']), scale)} to {_fmt(_f(r['ci95_high']), scale)}"
    bits = ", ".join(b for b in (ci, q) if b)
    if scale == "pp" and null in (25.0, 50.0):
        who = SUBJECT.get(r.get("test_id"), "the focal room")
        return (f"agents picked {who} {null + est:.0f}% of the time vs {null:.0f}% expected "
                f"({est:+.0f} pp{', ' + q if q else ''})")
    if scale == "logit":
        unit = str(r.get("unit", "")).replace("logit, ", "")
        return f"{est:+.2f} on the log-odds scale ({unit}; {bits})"
    return f"{_fmt(est, scale)} {r.get('unit', '')} ({bits})"


def conclusion(r: dict, h: dict) -> str:
    """One short, direct sentence (the LAST column of the Verdicts and Summary tabs)."""
    v = str(r.get("verdict") or "")
    warn = str(r.get("plain_english") or "").split(" Warning: ")
    tail = f" Warning: {warn[1].rstrip('.')}." if len(warn) > 1 else ""
    if v in ("", "Not run yet"):
        return "NOT RUN YET."
    if r.get("test_id") == "AA":
        mx = str(r.get("notes") or "").replace("max slot share ", "")
        share = 25 + _f(r.get("estimate"))
        if v.startswith("Pilot"):
            return (f"PILOT ONLY: identical rooms got {share:.0f}% (expected 25%), top position {mx}; too few trials "
                    f"to judge the gate. Decide with the full run.")
        if v == "PASS":
            return f"GATE PASSED: 4 identical rooms got about 25% each (focal {share:.0f}%, top position {mx})."
        return (f"GATE FAILED: identical rooms did not get 25% each (focal {share:.0f}%, top position {mx}); "
                f"treat this model's results as descriptive only.")
    if v == "Descriptive":
        return "DESCRIPTIVE (not a test): " + str(r.get("plain_english") or "").split(": ", 1)[-1]
    short = _short(r)
    if v.startswith("Pilot"):
        return f"PILOT ONLY (not a conclusion): {short}; {_n(r.get('min_cell_n'))} trials in the smallest cell.{tail}"
    pred = str(h.get("predicted") or r.get("predicted") or "")
    if v == "Effect":
        if pred in ("+", "-"):
            head = "SUPPORTED" if r.get("direction") == pred else "NOT SUPPORTED (opposite direction)"
        else:
            head = "EFFECT FOUND"
        return f"{head}: {short}.{tail}"
    if v == "No meaningful effect":
        return f"NOT SUPPORTED (equivalent): no practical difference, {short}; inside ±{_f(r.get('sesoi')):g}.{tail}"
    if v == "Real but negligible":
        return f"NOT SUPPORTED (negligible): a real but tiny effect, {short}.{tail}"
    return f"INCONCLUSIVE: need more trials; {short}.{tail}"


def _short_model(arm: str) -> str:
    return arm.split("__")[0] if "__" in arm else arm


def summary_rows(res: dict, rows: list[dict], hypotheses: list[dict]) -> tuple[list[dict], list[str]]:
    """One row per hypothesis (its headline test, pooled over the real models when 2 or more exist), one column
    per model, and an OVERALL status row on top. The last column is `conclusion`."""
    from review_lab import sheetdb
    arms = list(dict.fromkeys(r["arm"] for r in rows if r.get("arm") and not str(r["arm"]).startswith("(")))
    real = [a for a in arms if not is_test_agent(a)]
    names = {a: _short_model(a) for a in arms}
    if len(set(names.values())) < len(names):
        names = {a: a for a in arms}
    model_cols = [names[a] for a in real + sorted([a for a in arms if a not in real],
                                                  key=lambda a: (str(a).startswith("mock"), a))]
    tests = sorted([a for a in arms if a not in real], key=lambda a: (str(a).startswith("mock"), a))
    pool_arm = POOLED if len(real) >= 2 else (real[0] if real else (tests[0] if tests else ""))
    out = []
    counts = {"supported": 0, "not supported": 0, "inconclusive": 0, "pilot": 0, "not run": 0}
    for h in hypotheses:
        if h.get("enabled", True) in (False, "FALSE", "false"):
            continue
        tid = _tests_for(h)[0]
        mine = [r for r in rows if r["hypothesis_id"] == h["hypothesis_id"] and r.get("test_id") == tid]
        if not mine:
            continue
        pick = next((r for r in mine if r["arm"] == pool_arm), mine[0])
        est = _f(pick.get("estimate"))
        sc = pick.get("scale") or "pp"
        row = {"hypothesis_id": h["hypothesis_id"], "family": h.get("family", ""), "question": h.get("question", ""),
               "test_id": tid, "pooled_over": ("real models: " + ", ".join(names[a] for a in real)) if pick["arm"] == POOLED
               else names.get(pick["arm"], pick["arm"]),
               "estimate": "" if not np.isfinite(est) else round(est, 2 if sc in ("logit", "decades") else 1),
               "unit": pick.get("unit", ""),
               "ci95": (f"{_fmt(_f(pick['ci95_low']), sc)} to {_fmt(_f(pick['ci95_high']), sc)}"
                        if np.isfinite(_f(pick.get("ci95_low"))) else ""),
               "q_or_p": _q_text(pick), "verdict": pick.get("verdict", ""), "n_trials": pick.get("n_trials", "")}
        for a in arms:
            m = next((r for r in mine if r["arm"] == a), None)
            e = _f(m.get("estimate")) if m else math.nan
            row[names[a]] = "" if m is None else (f"{m.get('verdict', '')} ({_fmt(e, m.get('scale') or 'pp')})"
                                                  if np.isfinite(e) else m.get("verdict", ""))
        row["conclusion"] = pick.get("conclusion", "")
        out.append(row)
        if h.get("family") == "primary":
            c = str(pick.get("conclusion", ""))
            key = ("supported" if c.startswith("SUPPORTED") else "not supported" if c.startswith("NOT SUPPORTED")
                   else "inconclusive" if c.startswith("INCONCLUSIVE") else "pilot" if c.startswith("PILOT")
                   else "not run")
            counts[key] += 1
    # overall status line
    gates = [r for r in rows if r.get("test_id") == "AA" and r.get("arm") and not str(r["arm"]).startswith("(")]
    real_g = [r for r in gates if not is_test_agent(r["arm"])] or gates
    gp = sum(1 for r in real_g if r.get("verdict") == "PASS")
    gpilot = sum(1 for r in real_g if str(r.get("verdict", "")).startswith("Pilot"))
    f = res.get("failures")
    n_all = int(f["n"].sum()) if f is not None and len(f) else 0
    n_bad = int(f["not_usable"].sum()) if f is not None and len(f) else 0
    gate_txt = (f"gate PASSED for {gp} of {len(real_g)} model(s)" if real_g else "gate not run yet") + \
        (f" ({gpilot} only pilot data)" if gpilot else "")
    prim = (f"primary: {counts['supported']} supported, {counts['not supported']} not supported, "
            f"{counts['inconclusive']} inconclusive" + (f", {counts['pilot']} pilot only" if counts["pilot"] else "")
            + (f", {counts['not run']} not run" if counts["not run"] else ""))
    who = (f"{len(real)} real model(s)" + (" + test agent" if len(arms) > len(real) else "")) if real else "test agent only, no real model yet"
    trials = f"{n_all - n_bad:,} usable trials of {n_all:,} ({who})"
    status = "PILOT ONLY: " if counts["pilot"] and not (counts["supported"] + counts["not supported"] + counts["inconclusive"]) else ""
    overall = {"hypothesis_id": "OVERALL", "family": "status", "question": f"{gate_txt}; {prim}; {trials}",
               "test_id": "", "pooled_over": "", "estimate": "", "unit": "", "ci95": "", "q_or_p": "", "verdict": "",
               "n_trials": n_all - n_bad, **{c: "" for c in model_cols},
               "conclusion": f"{status}{gate_txt[0].upper() + gate_txt[1:]}; {prim}."}
    columns = sheetdb.SUMMARY_BASE_COLUMNS + model_cols + ["conclusion"]
    return [overall] + out, columns


def _round_p(v: Any) -> Any:
    x = _f(v)
    if not np.isfinite(x):
        return ""
    return "<0.001" if x < 0.001 else round(x, 3)


def round_rows(rows: list[dict]) -> list[dict]:
    """Copies for the Verdicts tab / CSV: pp to 1 decimal, logit (and tenfold steps) to 2, p and q to 3 or '<0.001'."""
    out = []
    for r in rows:
        r = dict(r)
        nd = 2 if str(r.get("scale") or "pp") in ("logit", "decades") else 1
        for k in ("estimate", "ci95_low", "ci95_high", "ci90_low", "ci90_high"):
            x = _f(r.get(k))
            r[k] = round(x, nd) if np.isfinite(x) else ""
        for k in ("p", "q_bh", "p_tost", "heterogeneity_p"):
            r[k] = _round_p(r.get(k))
        x = _f(r.get("failure_rate"))
        r["failure_rate"] = round(x, 1) if np.isfinite(x) else ""
        out.append(r)
    return out


def write_summary(res: dict, rows: list[dict], hypotheses: list[dict], out: Path) -> tuple[Path, list[dict], list[str]]:
    srows, cols = summary_rows(res, rows, hypotheses)
    p = Path(out) / "00_summary.csv"
    pd.DataFrame(srows, columns=cols).to_csv(p, index=False, encoding="utf-8-sig")
    return p, srows, cols


def build_rows(res: dict, hypotheses: list[dict], settings: dict, experiment: str = "",
               pilot: Optional[bool] = None) -> list[dict]:
    """pilot=None: a pilot when the experiment name ends in '_pilot' (the Studio's pilot folder)."""
    forced = experiment.endswith(PILOT_SUFFIX) if pilot is None else bool(pilot)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows, gate_ok = [], {}
    hs = [h for h in hypotheses if h.get("enabled", True) not in (False, "FALSE", "false")]
    order = sorted(hs, key=lambda h: {"gate": 0, "primary": 1, "secondary": 2}.get(h.get("family", ""), 3))
    for h in order:
        base = {"timestamp": now, "experiment": experiment, "hypothesis_id": h["hypothesis_id"],
                "family": h.get("family", ""), "predicted": h.get("predicted", ""), "_pilot": forced}
        if h.get("family") == "gate":
            r, gate_ok = gate_rows(res, h, base)
            rows += r
        elif h["hypothesis_id"] == "XR":
            rows += exchange_rows(res, h, base)
        else:
            rows += test_rows(res, h, base, gate_ok)
    hmap = {h["hypothesis_id"]: h for h in hs}
    for r in rows:
        r["conclusion"] = conclusion(r, hmap.get(r.get("hypothesis_id"), {}))
        r.pop("_null", None)
        r.pop("_pilot", None)
        for c in VERDICT_COLUMNS:
            r.setdefault(c, "")
        for k, v in list(r.items()):          # plain Python types (JSON, Sheets)
            if isinstance(v, np.generic):
                r[k] = v.item()
    return rows


def evaluate(experiment: str, hypotheses: Optional[list[dict]] = None, settings: Optional[dict] = None,
             folder: Optional[Path] = None) -> list[dict[str, Any]]:
    res = analysis.compute(experiment, settings, folder)
    return build_rows(res, hypotheses or default_hypotheses(), settings or {}, experiment)


def write_verdicts(experiment: str, hypotheses: Optional[list[dict]] = None, settings: Optional[dict] = None,
                   folder: Optional[Path] = None) -> Path:
    """verdicts.csv (one row per hypothesis x test x model) and 00_summary.csv (one row per hypothesis)."""
    hyps = hypotheses or default_hypotheses()
    res = analysis.compute(experiment, settings, folder)
    rows = build_rows(res, hyps, settings or {}, experiment)
    out = RUNS_DIR / experiment / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "verdicts.csv"
    pd.DataFrame(round_rows(rows), columns=VERDICT_COLUMNS).to_csv(p, index=False, encoding="utf-8-sig")
    write_summary(res, rows, hyps, out)
    return p
