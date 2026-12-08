"""Verifier A regression tests (statistics review, docs/archive/VERIFY_A_stats.md).

1. Pilot rule: a lean plan (`plan --repeats 2`: 48 trials per R-arm A-A cell) must not turn P3a into
   "Pilot (descriptive only)", and P4's A+B-conditioned subset must not make the cell look smaller than it is.
2. P3b companion test P3b_low (volume effect at 1-2 stars) exists and recovers the planted sign.
3. Independent check of the closed-form CR2 / Satterthwaite numbers against an explicit-matrix CR2.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from review_lab import analysis
from review_lab.tests.test_analysis_studio import simulate_export


def _row(res, tid, scope):
    t = res["tests"]
    r = t[(t["test_id"] == tid) & (t["scope"] == scope)]
    assert len(r) >= 1, (tid, scope)
    return r.iloc[0]


def test_lean_plan_is_not_pilot(tmp_path):
    # repeats=1 -> 12 scenarios x 4 slots = 48 trials in every cell (the R-arm A-A size under --repeats 2)
    simulate_export(tmp_path, agents=("fake-a", "fake-b"), repeats=1, seed=3)
    res = analysis.compute("lean", folder=tmp_path / "export")
    for tid in ("P3a", "P4a", "P4b"):
        r = _row(res, tid, analysis.POOLED)
        assert r["min_cell_n"] == 48, (tid, r["min_cell_n"])      # design cell size, not the A+B subset
        assert not bool(r["pilot"]), tid
        assert r["lakens"] != "Pilot (descriptive only)", tid


def test_p3b_low_companion(tmp_path):
    simulate_export(tmp_path, agents=("no-ai-test",), repeats=4, seed=11)
    res = analysis.compute("p3b", folder=tmp_path / "export")
    r = _row(res, "P3b_low", "no-ai-test__text__low")
    assert r["family"] == "secondary"
    # planted volume slope (logit) at 1 star = 0 and at 2 stars = +0.25/decade -> mean pp effect about +7
    assert 0 < r["estimate"] < 20


def _cr2_explicit(d: pd.DataFrame, y: str, weights: dict) -> tuple[float, float, float]:
    keys = sorted(d["key"].unique())
    X = pd.get_dummies(d["key"])[keys].values.astype(float)
    Y = d[y].values.astype(float)
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ Y
    e = Y - X @ b
    c = np.array([weights.get(k, 0.0) for k in keys])
    cl = d["cluster_id"].values
    meat = np.zeros((len(keys), len(keys)))
    cols = []
    for g in dict.fromkeys(cl):
        r = np.where(cl == g)[0]
        Xg = X[r]
        lam, Q = np.linalg.eigh(np.eye(len(r)) - Xg @ XtXi @ Xg.T)
        A = (Q * np.where(lam > 1e-10, 1 / np.sqrt(np.clip(lam, 1e-10, None)), 0.0)) @ Q.T
        u = Xg.T @ A @ e[r]
        meat += np.outer(u, u)
        v = A @ (Xg @ XtXi @ c)
        col = -X @ (XtXi @ (Xg.T @ v))
        col[r] += v
        cols.append(col)
    B = np.column_stack(cols).T @ np.column_stack(cols)
    df = min(np.trace(B) ** 2 / np.sum(B * B), len(set(cl)) - 1)
    return float(c @ b), float(np.sqrt(c @ XtXi @ meat @ XtXi @ c)), float(df)


def test_cr2_closed_form_matches_explicit(tmp_path):
    simulate_export(tmp_path, agents=("no-ai-test",), repeats=2, seed=5)
    res = analysis.compute("cr2", folder=tmp_path / "export")
    T = res["ctx"].T
    p1 = [("p1_volume", "n10"), ("aa_control", "aa"), ("p1_volume", "n1000"), ("p1_volume", "n10000")]
    d = T[[(b, c) in p1 for b, c in zip(T["block"], T["cell"])]].copy()
    d["key"] = d["block"] + "/" + d["cell"]
    w = dict(zip([f"{b}/{c}" for b, c in p1], analysis.trend_weights([1, 2, 3, 4])))
    est, se, df = _cr2_explicit(d, "y_focal", w)
    r = _row(res, "P1a", "no-ai-test__text__low")
    assert abs(100 * est - r["estimate"]) < 1e-8
    assert abs(100 * se - r["se"]) < 1e-6
    assert abs(df - r["df"]) < 1e-6
