"""Pre-registered analysis for the eWOM study (docs/hypotheses_v3.pdf, docs/archive/VERIFY2_methods.md §5).

Reads ONLY runs/<exp>/export/trials.csv and long.csv (contract §2.5) and writes numbered CSVs and PNGs to
runs/<exp>/analysis/.

What it computes
  1  failure rates per agent x cell (flag > 5%)
  2  choice shares per agent x cell with 95% CIs (Wilson; Clopper-Pearson at 0/n and n/n), plus the
     pooled share (equal-weight mean of the real models) with a cluster-robust CI
  3  the A-A gate: 4 identical rooms -> focal share equivalent to 25% (TOST +/-5 pp pooled, +/-10 per
     model) and no slot above 40%; the 4 R-arm A-A cells as balance checks
  4  the 11 primary tests (P1a..P5b), against the KNOWN 25% null where the design gives one,
     Benjamini-Hochberg across the 11 pooled tests
  5  the secondary family (S1..S9 contrasts, pooled and per model, plus the per-model versions of the
     primary tests), Benjamini-Hochberg within it
  6  model x treatment heterogeneity (Wald test that every real model has the same effect)
  7  realistic-range re-analysis (ratings 3-5 only)
  8  the volume <-> rating exchange rate (how many reviews one star is worth), delta-method CI
  9  robustness arms (summary-only, SD-0 ladder, joint evaluation) - descriptive, not tests
 10  logit-scale model coefficients (Firth-penalised)

Statistics
  * pp-scale contrasts: a saturated linear probability model (one mean per agent x block x cell);
    contrasts of cell shares. Cluster-robust CR2 (Bell-McCaffrey) SEs with Satterthwaite df,
    clusters = cluster_id (scenario x focal slot), shared across models. For the saturated model CR2
    and its df have a closed form, used below (exact, fast).
  * logit-scale terms (P1b quadratic, P3a interaction, exchange rate): Firth-penalised logit of the
    focal-room choice (with 3 exchangeable fillers this is the conditional logit:
    logit(p) = beta - ln 3) with model-specific coefficients and model-specific focal-slot effects.
    CR2 through the IRLS (working-weights) linearisation, Satterthwaite df.
  * pooled estimand = equal-weight mean of the model-specific estimates over the REAL models. Test
    agents (names starting "no-ai" or "mock") are never pooled with real models.
  * TOST: 90% CI inside +/-SESOI (5 pp pooled, 10 pp per model; 0.26 / 0.52 on the logit scale).
    Lakens 2x2: significant (q < .05) x equivalent.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from review_lab import RUNS_DIR

CSV = {"index": False, "encoding": "utf-8-sig"}
TEST_AGENT_PREFIXES = ("no-ai", "mock")
ALPHA = 0.05
SESOI_PP_POOLED = 5.0
SESOI_PP_MODEL = 10.0
SESOI_LOGIT_POOLED = 0.26          # = the logit change that equals +/-5 pp at p = .25
SESOI_LOGIT_MODEL = 0.52
SLOT_MAX_SHARE = 0.40
POOLED = "(pooled: mean of real models)"
MIN_CLUSTERS = 12
MIN_PER_CELL = 40                  # 40, not 50: `plan --repeats 2` gives 48 per R-arm A-A cell (P3a); pilots use 20-24


def is_test_agent(name: Any) -> bool:
    return str(name).lower().startswith(TEST_AGENT_PREFIXES)


# =============================================================================================
# loading
# =============================================================================================
def export_dir(experiment: str) -> Path:
    return RUNS_DIR / experiment / "export"


def _truth(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.lower().isin(["1", "1.0", "true", "yes", "y"])


def load_export(experiment: str, folder: Optional[Path] = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = Path(folder) if folder else export_dir(experiment)
    lp, tp = d / "long.csv", d / "trials.csv"
    if not lp.exists():
        raise SystemExit(f"No export yet ({lp}). Run:  python -m review_lab export")
    long = pd.read_csv(lp, keep_default_na=False, na_values=[""], low_memory=False)
    trials = pd.read_csv(tp, keep_default_na=False, na_values=[""], low_memory=False) if tp.exists() else pd.DataFrame()
    return trials, long


def prepare_long(long: pd.DataFrame) -> pd.DataFrame:
    L = long.copy()
    for c in ("trial_id", "block", "cell", "arm", "scenario_id", "cluster_id", "role", "model"):
        if c in L:
            L[c] = L[c].astype(str)
    if "arm_name" in L and L["arm_name"].notna().any():
        L["agent"] = L["arm_name"].fillna(L.get("model", "")).astype(str)
        L.loc[L["agent"].isin(["", "nan"]), "agent"] = L["model"].astype(str)
    else:
        L["agent"] = L["model"].astype(str)
    for c in ("chosen", "parse_ok", "is_control", "is_aa"):
        L[c] = _truth(L[c]) if c in L else (c == "parse_ok")
    for c in ("slot", "rating", "n_reviews", "log10n", "sd", "pct_neg", "pct5", "shown_mean", "shown_sd"):
        if c in L:
            L[c] = pd.to_numeric(L[c], errors="coerce")
    if "log10n" not in L or L["log10n"].isna().all():
        L["log10n"] = np.log10(L["n_reviews"].clip(lower=1))
    for c in ("hist_mode", "headline", "rating_display"):
        if c not in L:
            L[c] = ""
        L[c] = L[c].astype(object).fillna("").astype(str).replace({"None": "", "nan": "", "null": ""})   # object first: pandas 3 warns on "" into float
    return L


def trial_table(L: pd.DataFrame) -> pd.DataFrame:
    """One row per trial with the chosen slot/role and the focal room's signals."""
    meta_cols = [c for c in ("trial_id", "agent", "model", "block", "cell", "arm", "scenario_id", "cluster_id",
                             "parse_ok", "is_control", "is_aa") if c in L]
    key = ["agent", "trial_id"]            # the same trial_id is run by every model
    T = L.groupby(key, sort=False)[[c for c in meta_cols if c not in key]].first()
    ch = L[L["chosen"]].groupby(key)[["slot", "role"]].first()
    T["chosen_slot"] = ch["slot"]
    T["chosen_role"] = ch["role"]
    foc = L[L["role"].isin(["focal", "focal_A"])].groupby(key).first()
    for c in ("slot", "rating", "n_reviews", "log10n", "sd", "pct_neg", "pct5", "hist_mode", "headline",
              "rating_display", "shown_mean", "shown_sd"):
        if c in foc:
            T["f_" + c] = foc[c]
    T = T.reset_index()
    T["chosen_role"] = T["chosen_role"].fillna("")
    T["y_focal"] = T["chosen_role"].isin(["focal", "focal_A"]).astype(float)
    T["y_A"] = T["chosen_role"].eq("focal_A").astype(float)
    T["y_B"] = T["chosen_role"].eq("focal_B").astype(float)
    T["y_filler"] = T["chosen_role"].eq("filler").astype(float)
    T["usable"] = T["parse_ok"].astype(bool) & T["chosen_slot"].notna()
    slot = T["f_slot"] if "f_slot" in T else pd.Series(np.nan, index=T.index)
    from_cl = T["cluster_id"].str.extract(r"__s(\d+)$")[0].astype(float)
    T["focal_slot"] = slot.fillna(from_cl)
    T["test_agent"] = T["agent"].map(is_test_agent)
    return T


# =============================================================================================
# small helpers
# =============================================================================================
def wilson(k: float, n: float, z: float = 1.959964) -> tuple[float, float]:
    if n <= 0:
        return (math.nan, math.nan)
    if k <= 0 or k >= n:            # exact Clopper-Pearson at the boundary
        a = 0.05
        lo = 0.0 if k <= 0 else stats.beta.ppf(a / 2, k, n - k + 1)
        hi = 1.0 if k >= n else stats.beta.ppf(1 - a / 2, k + 1, n - k)
        return (float(lo), float(hi))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def benjamini_hochberg(p: Sequence[float]) -> list[float]:
    arr = np.array([np.nan if v is None else v for v in p], dtype=float)
    q = np.full(len(arr), np.nan)
    idx = np.where(~np.isnan(arr))[0]
    if len(idx) == 0:
        return q.tolist()
    order = idx[np.argsort(arr[idx])]
    m = len(order)
    ranked = arr[order] * m / np.arange(1, m + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1].clip(max=1)
    q[order] = ranked
    return q.tolist()


def lakens(sig: bool, equiv: bool) -> str:
    if sig and not equiv:
        return "Effect"
    if sig and equiv:
        return "Real but negligible"
    if equiv:
        return "No meaningful effect"
    return "Inconclusive"


def inference(est: float, se: float, df: float, sesoi: float) -> dict[str, float]:
    """Two-sided p, 95%/90% CIs and the TOST p-value for one estimate."""
    out = {"estimate": est, "se": se, "df": df}
    if not (np.isfinite(est) and np.isfinite(se)) or se <= 0 or not np.isfinite(df):
        out.update(ci95_low=math.nan, ci95_high=math.nan, ci90_low=math.nan, ci90_high=math.nan,
                   p=math.nan, p_tost=math.nan, sesoi=sesoi)
        if np.isfinite(est) and se == 0:
            out["note"] = "no variation (SE = 0)"
        return out
    df = max(1.0, df)
    t95, t90 = stats.t.ppf(0.975, df), stats.t.ppf(0.95, df)
    tt = est / se
    p_lo = stats.t.sf((est + sesoi) / se, df)     # H0: effect <= -sesoi
    p_hi = stats.t.cdf((est - sesoi) / se, df)    # H0: effect >= +sesoi
    out.update(ci95_low=est - t95 * se, ci95_high=est + t95 * se, ci90_low=est - t90 * se,
               ci90_high=est + t90 * se, p=float(2 * stats.t.sf(abs(tt), df)), p_tost=float(max(p_lo, p_hi)),
               sesoi=sesoi)
    return out


def _token_match(cell: str, name: str) -> bool:
    return cell == name or cell.endswith("_" + name) or cell.startswith(name + "_") or ("_" + name + "_") in cell


# =============================================================================================
# CR2 for the saturated linear probability model (closed form)
# =============================================================================================
class SaturatedLPM:
    """y ~ one mean per group (agent, block, cell). CR2 / Satterthwaite for any linear contrast of the
    group means. Groups missing from the data give NaN contrasts."""

    def __init__(self, d: pd.DataFrame, y: str, group_cols: Sequence[str] = ("agent", "block", "cell")):
        d = d[list(group_cols) + ["cluster_id", y]].copy()
        d["_g"] = list(zip(*[d[c] for c in group_cols]))
        agg = d.groupby(["cluster_id", "_g"])[y].agg(["sum", "size"]).reset_index()
        self.groups = sorted(agg["_g"].unique(), key=lambda t: tuple(map(str, t)))
        self.gidx = {g: i for i, g in enumerate(self.groups)}
        self.clusters = sorted(agg["cluster_id"].unique())
        cidx = {c: i for i, c in enumerate(self.clusters)}
        G, K = len(self.clusters), len(self.groups)
        self.m = np.zeros((G, K))
        self.k = np.zeros((G, K))
        gi = agg["_g"].map(self.gidx).values
        ci = agg["cluster_id"].map(cidx).values
        self.m[ci, gi] = agg["size"].values
        self.k[ci, gi] = agg["sum"].values
        self.N = self.m.sum(0)
        self.mean = np.where(self.N > 0, self.k.sum(0) / np.where(self.N > 0, self.N, 1), np.nan)
        S = self.k - self.m * self.mean[None, :]                       # residual sums per cluster x group
        with np.errstate(divide="ignore", invalid="ignore"):
            frac = np.where(self.N[None, :] > 0, self.m / self.N[None, :], 0)
            self.a = np.where(frac < 1 - 1e-12, 1 / np.sqrt(1 - frac), 0.0)   # pinv at full leverage
        self.aS = self.a * S
        self.G, self.K = G, K

    def vec(self, weights: dict[tuple, float]) -> Optional[np.ndarray]:
        c = np.zeros(self.K)
        for g, w in weights.items():
            if g not in self.gidx or self.N[self.gidx[g]] == 0:
                return None
            c[self.gidx[g]] += w
        return c

    def scores(self, c: np.ndarray) -> np.ndarray:
        return (self.aS * (c / np.where(self.N > 0, self.N, 1))[None, :]).sum(1)      # u_g, one per cluster

    def contrast(self, c: np.ndarray) -> tuple[float, float, float]:
        est = float(np.nansum(c * np.nan_to_num(self.mean)))
        u = self.scores(c)
        se = float(np.sqrt(np.sum(u ** 2)))
        W = self.a * (c / np.where(self.N > 0, self.N, 1))[None, :]
        Tm = self.m * W / np.where(self.N > 0, self.N, 1)[None, :]
        MW = self.m * W
        B = np.diag((self.m * W ** 2).sum(1)) - MW @ Tm.T - Tm @ MW.T + (Tm * self.N[None, :]) @ Tm.T
        tr = np.trace(B)
        tr2 = float(np.sum(B * B))
        df = (tr * tr / tr2) if tr2 > 0 else math.nan
        df = min(df, self.G - 1) if np.isfinite(df) else math.nan
        return est, se, df

    def vcov(self, C: Sequence[np.ndarray]) -> np.ndarray:
        U = np.column_stack([self.scores(c) for c in C])
        return U.T @ U

    def n_of(self, g: tuple) -> int:
        return int(self.N[self.gidx[g]]) if g in self.gidx else 0

    def clusters_of(self, gs: Iterable[tuple]) -> int:
        idx = [self.gidx[g] for g in gs if g in self.gidx]
        return int((self.m[:, idx].sum(1) > 0).sum()) if idx else 0


# =============================================================================================
# Firth logit + CR2 (general, on aggregated binomial rows)
# =============================================================================================
def firth_logit(X: np.ndarray, k: np.ndarray, m: np.ndarray, maxit: int = 200, tol: float = 1e-8):
    n, p = X.shape
    beta = np.zeros(p)

    def pen_ll(b):
        eta = np.clip(X @ b, -30, 30)
        pr = 1 / (1 + np.exp(-eta))
        W = m * pr * (1 - pr)
        info = (X * W[:, None]).T @ X
        sign, logdet = np.linalg.slogdet(info + 1e-10 * np.eye(p))
        ll = np.sum(k * np.log(pr + 1e-300) + (m - k) * np.log(1 - pr + 1e-300))
        return ll + 0.5 * logdet, pr, W, info

    cur, pr, W, info = pen_ll(beta)
    converged = False
    for _ in range(maxit):
        Iinv = np.linalg.pinv(info)
        h = W * np.einsum("ij,jk,ik->i", X, Iinv, X)
        U = X.T @ (k - m * pr + h * (0.5 - pr))
        step = Iinv @ U
        step = np.clip(step, -5, 5)
        t = 1.0
        for _ in range(30):
            new, pr2, W2, info2 = pen_ll(beta + t * step)
            if new >= cur - 1e-10:
                break
            t /= 2
        beta = beta + t * step
        cur, pr, W, info = new, pr2, W2, info2
        if np.max(np.abs(t * step)) < tol:
            converged = True
            break
    return beta, pr, W, np.linalg.pinv(info), converged


class GLMFit:
    """CR2 / Satterthwaite contrasts for a fitted (penalised) logit, by the working-weights linearisation."""

    def __init__(self, X, k, m, cl, names):
        self.names = list(names)
        self.beta, pr, W, self.M, self.converged = firth_logit(X, k, m)
        Wf = np.maximum(W, 1e-12)
        self.Xt = X * np.sqrt(Wf)[:, None]
        self.et = (k - m * pr) / np.sqrt(Wf)
        self.cl = np.asarray(cl)
        self.clusters = list(dict.fromkeys(self.cl))
        self.G = len(self.clusters)
        self.rows = [np.where(self.cl == c)[0] for c in self.clusters]
        self.A = []
        for r in self.rows:
            Xg = self.Xt[r]
            H = Xg @ self.M @ Xg.T
            lam, V = np.linalg.eigh(np.eye(len(r)) - H)
            inv = np.where(lam > 1e-10, 1 / np.sqrt(np.clip(lam, 1e-10, None)), 0.0)
            self.A.append((V * inv) @ V.T)
        self.u = np.array([self.Xt[r].T @ (A @ self.et[r]) for r, A in zip(self.rows, self.A)])   # G x p

    def idx(self, name: str) -> Optional[int]:
        return self.names.index(name) if name in self.names else None

    def vec(self, weights: dict[str, float]) -> Optional[np.ndarray]:
        c = np.zeros(len(self.names))
        for nm, w in weights.items():
            i = self.idx(nm)
            if i is None:
                return None
            c[i] += w
        return c

    def vcov(self, C: Sequence[np.ndarray]) -> np.ndarray:
        Cm = np.column_stack(C)                      # p x q
        S = self.u @ self.M @ Cm                     # G x q
        return S.T @ S

    def contrast(self, c: np.ndarray) -> tuple[float, float, float]:
        est = float(c @ self.beta)
        se = float(np.sqrt(self.vcov([c])[0, 0]))
        Mc = self.M @ c
        Gm = np.zeros((self.Xt.shape[0], self.G))
        for j, (r, A) in enumerate(zip(self.rows, self.A)):
            pg = A @ (self.Xt[r] @ Mc)
            col = -self.Xt @ (self.M @ (self.Xt[r].T @ pg))
            col[r] += pg
            Gm[:, j] = col
        B = Gm.T @ Gm
        tr, tr2 = np.trace(B), float(np.sum(B * B))
        df = (tr * tr / tr2) if tr2 > 0 else math.nan
        return est, se, (min(df, self.G - 1) if np.isfinite(df) else math.nan)


# =============================================================================================
# context: data + cell lookup
# =============================================================================================
@dataclass
class Ctx:
    T: pd.DataFrame                    # usable trials
    T_all: pd.DataFrame
    L: pd.DataFrame
    real: list[str]
    tests: list[str]
    settings: dict[str, Any] = field(default_factory=dict)

    @property
    def agents(self) -> list[str]:
        return self.real + self.tests

    def scopes(self) -> list[tuple[str, list[str]]]:
        """(label, members): the pooled real-model row plus one row per agent."""
        out = []
        if len(self.real) >= 2:            # with one real model the "pooled" row would only repeat it
            out.append((POOLED, self.real))
        out += [(a, [a]) for a in self.agents]
        return out

    def cells(self, block: str) -> list[str]:
        return sorted(self.T.loc[self.T["block"] == block, "cell"].unique())

    def cell(self, block: str, name: str) -> Optional[str]:
        cs = self.cells(block)
        if name in cs:
            return name
        hits = [c for c in cs if _token_match(c, name)]
        return hits[0] if len(hits) == 1 else None

    def control_cell(self) -> Optional[tuple[str, str]]:
        c = self.cell("aa_control", "aa")
        return ("aa_control", c) if c else None


def make_ctx(trials: pd.DataFrame, long: pd.DataFrame, settings: Optional[dict] = None) -> Ctx:
    L = prepare_long(long)
    T_all = trial_table(L)
    T = T_all[T_all["usable"]].copy()
    agents = sorted(T["agent"].unique())
    return Ctx(T=T, T_all=T_all, L=L, real=[a for a in agents if not is_test_agent(a)],
               tests=[a for a in agents if is_test_agent(a)], settings=settings or {})


# =============================================================================================
# test builders
# =============================================================================================
TestRows = list[dict[str, Any]]


# Per-test equivalence margins (pooled, per model), from docs/archive/VERIFY_A_stats.md section 5. Rule: a first-order
# effect gets +/-5 pp pooled (+/-10 per model) = about +/-0.26 / 0.52 logit at 25%; a difference of two effects
# (curvature, interaction) gets about +/-10 pp = 0.52 logit, converted through the design's own contrast.
# TO CONFIRM WITH PROF. JHA BEFORE PRE-REGISTRATION. Editable in the Settings tab: sesoi_P1a = "2.5 / 5", etc.
SESOI_OVERRIDES = {"P1a": (2.5, 5.0), "P1b": (0.13, 0.26), "P3a": (0.06, 0.12)}


def parse_margin(v: Any) -> Optional[tuple[float, float]]:
    """'2.5 / 5' -> (2.5, 5.0); '2.5' -> (2.5, 5.0) (per model = double the pooled margin)."""
    try:
        parts = [float(x) for x in str(v).replace(",", "/").split("/") if str(x).strip()]
    except ValueError:
        return None
    if not parts or parts[0] <= 0:
        return None
    return (parts[0], parts[1] if len(parts) > 1 and parts[1] > 0 else 2 * parts[0])


def sesoi_for(tid: str, scale: str, pooled: bool, settings: Optional[dict] = None) -> float:
    st = settings or {}
    m = parse_margin(st.get(f"sesoi_{tid}")) or SESOI_OVERRIDES.get(tid)
    if m:
        return m[0] if pooled else m[1]
    key = "logit" if scale == "logit" else "pp"
    dflt = parse_margin(st.get(f"sesoi_{key}")) or ((SESOI_LOGIT_POOLED, SESOI_LOGIT_MODEL) if key == "logit"
                                                    else (SESOI_PP_POOLED, SESOI_PP_MODEL))
    return dflt[0] if pooled else dflt[1]


def _sesoi(scale: str, pooled: bool, tid: str = "", ctx: Optional["Ctx"] = None) -> float:
    return sesoi_for(tid, scale, pooled, ctx.settings if ctx is not None else None)


def _missing(tid: str, meta: dict, why: str, ctx: Ctx) -> TestRows:
    return [{**meta, "test_id": tid, "scope": s, "estimate": math.nan, "note": why} for s, _ in ctx.scopes()]


def pp_test(ctx: Ctx, tid: str, terms: list[tuple[str, Optional[str], float]], null_pp: float = 0.0,
            y: str = "y_focal", subset: Optional[Callable[[pd.DataFrame], pd.Series]] = None,
            **meta) -> TestRows:
    """Linear contrast of cell shares, in pp: 100 * sum(w * share) - null_pp, per scope."""
    meta = {"scale": "pp", "null": null_pp, **meta}
    if any(c is None for _, c, _ in terms):
        return _missing(tid, meta, "cells not in this experiment (block not run or disabled)", ctx)
    keys = {(b, c) for b, c, _ in terms}
    d = ctx.T[[ (b, c) in keys for b, c in zip(ctx.T["block"], ctx.T["cell"])]]
    # usable trials per design cell BEFORE any outcome subset (the pilot rule judges the design cell, not the
    # A+B-conditioned subset of P4/S4/S7, whose size depends on the outcome; Verifier A)
    cell_n = d.groupby(["agent", "block", "cell"]).size().to_dict() if len(d) else {}
    if subset is not None and len(d):
        d = d[subset(d)]
    if d.empty:
        return _missing(tid, meta, "no usable trials yet", ctx)
    fit = SaturatedLPM(d, y)
    rows, per_agent = [], {}
    for a in ctx.agents:
        c = fit.vec({(a, b, cl): w for b, cl, w in terms})
        per_agent[a] = c
    for label, members in ctx.scopes():
        cs = [per_agent[a] for a in members if per_agent.get(a) is not None]
        base = {**meta, "test_id": tid, "scope": label, "agents": ", ".join(members)}
        if not cs or len(cs) < len(members):
            rows.append({**base, "estimate": math.nan, "note": "some cells have no usable trials for " +
                         ", ".join(a for a in members if per_agent.get(a) is None)})
            continue
        c = sum(cs) / len(cs)
        est, se, df = fit.contrast(c)
        gs = [(a, b, cl) for a in members for b, cl, _ in terms]
        r = {**base, **inference(100 * est - null_pp, 100 * se, df, _sesoi("pp", label == POOLED, tid, ctx)),
             "n_trials": int(sum(fit.n_of(g) for g in set(gs))),
             "min_cell_n": int(min(cell_n.get(g, 0) for g in gs)),
             "clusters": fit.clusters_of(gs)}
        rows.append(r)
    _heterogeneity(rows, fit, per_agent, ctx, scale=100.0)
    return rows


def _heterogeneity(rows: TestRows, fit, per_agent: dict, ctx: Ctx, scale: float = 1.0) -> None:
    real = [a for a in ctx.real if per_agent.get(a) is not None]
    if len(real) < 2:
        return
    R = [per_agent[a] - per_agent[real[0]] for a in real[1:]]
    b = np.array([float(r @ (np.nan_to_num(fit.mean) if isinstance(fit, SaturatedLPM) else fit.beta)) for r in R])
    V = fit.vcov(R)
    q = len(R)
    try:
        W = float(b @ np.linalg.pinv(V) @ b)
        G = fit.G
        F = W / q * (G - q) / (G - 1) if G > q else math.nan       # small-sample (Hotelling-type) correction
        p = float(stats.f.sf(F, q, G - q)) if G > q else math.nan
    except Exception:
        p = math.nan
    for r in rows:
        if r["scope"] == POOLED:
            r["heterogeneity_p"] = p
            r["heterogeneity_df"] = q


def logit_test(ctx: Ctx, tid: str, cells: list[tuple[str, Optional[str]]],
               covariates: Callable[[pd.DataFrame], dict[str, np.ndarray]], target: str,
               slot_fe: bool = True, **meta) -> tuple[TestRows, Optional[GLMFit]]:
    """Firth logit of the focal choice with model-specific intercepts, covariates and slot effects;
    the test is the (mean over models of the) coefficient `target`."""
    meta = {"scale": "logit", "null": 0.0, **meta}
    if any(c is None for _, c in cells):
        return _missing(tid, meta, "cells not in this experiment (block not run or disabled)", ctx), None
    keys = set(cells)
    d = ctx.T[[(b, c) in keys for b, c in zip(ctx.T["block"], ctx.T["cell"])]]
    if d.empty or d["cluster_id"].nunique() < 2:
        return _missing(tid, meta, "no usable trials yet", ctx), None
    grp = ["cluster_id", "agent", "block", "cell"]
    A = d.groupby(grp).agg(k=("y_focal", "sum"), m=("y_focal", "size"), rating=("f_rating", "first"),
                           log10n=("f_log10n", "first"), slot=("focal_slot", "first")).reset_index()
    cov = covariates(A)
    cols, names = [], []
    agents_here = [a for a in ctx.agents if (A["agent"] == a).any()]
    for a in agents_here:
        ind = (A["agent"] == a).values.astype(float)
        cols.append(ind)
        names.append(f"{a}|const")
        for nm, v in cov.items():
            cols.append(ind * v)
            names.append(f"{a}|{nm}")
        if slot_fe:
            slots = sorted(A.loc[A["agent"] == a, "slot"].dropna().unique())
            for s in slots[1:]:
                cols.append(ind * (A["slot"] == s).values)
                names.append(f"{a}|slot{int(s)}")
    X = np.column_stack(cols)
    keep = X.std(0) > 0
    keep |= np.array([n.endswith("|const") for n in names])
    X, names = X[:, keep], [n for n, k_ in zip(names, keep) if k_]
    fit = GLMFit(X, A["k"].values.astype(float), A["m"].values.astype(float), A["cluster_id"].values, names)
    per_agent = {a: fit.vec({f"{a}|{target}": 1.0}) for a in ctx.agents}
    rows = []
    for label, members in ctx.scopes():
        cs = [per_agent[a] for a in members if per_agent.get(a) is not None]
        base = {**meta, "test_id": tid, "scope": label, "agents": ", ".join(members)}
        if not cs or len(cs) < len(members):
            rows.append({**base, "estimate": math.nan, "note": "term not identified (cells missing)"})
            continue
        c = sum(cs) / len(cs)
        est, se, df = fit.contrast(c)
        sub = A[A["agent"].isin(members)]
        cn = sub.groupby(["agent", "block", "cell"])["m"].sum()
        rows.append({**base, **inference(est, se, df, _sesoi("logit", label == POOLED, tid, ctx)),
                     "n_trials": int(sub["m"].sum()), "min_cell_n": int(cn.min()), "clusters": int(sub["cluster_id"].nunique()),
                     "note": "" if fit.converged else "Firth logit did not fully converge"})
    _heterogeneity(rows, fit, per_agent, ctx)
    return rows, fit


def trend_weights(x: Sequence[float]) -> list[float]:
    x = np.asarray(x, float)
    dx = x - x.mean()
    return list(dx / np.sum(dx ** 2))


# =============================================================================================
# the primary family (contract §4)
# =============================================================================================
PRIMARY_IDS = ["P1a", "P1b", "P2a", "P2b", "P3a", "P3b", "P3c", "P4a", "P4b", "P5a", "P5b"]


def _p1_cells(ctx: Ctx, block: str = "p1_volume", ctrl: Optional[tuple[str, Optional[str]]] = None):
    ctrl = ctrl or ctx.control_cell() or ("aa_control", None)
    return [(block, ctx.cell(block, "n10")), ctrl, (block, ctx.cell(block, "n1000")), (block, ctx.cell(block, "n10000"))]


def _p2_cells(ctx: Ctx, block: str = "p2_valence", ctrl=None):
    ctrl = ctrl or ctx.control_cell() or ("aa_control", None)
    return [(block, ctx.cell(block, "r1")), (block, ctx.cell(block, "r2")), (block, ctx.cell(block, "r3")), ctrl,
            (block, ctx.cell(block, "r5"))]


def _r_grid_cells(ctx: Ctx, ratings=(1, 2, 3, 5)) -> list[tuple[str, Optional[str]]]:
    out = []
    for r in ratings:
        for n in ("n10", "n1000", "n10000", "aa"):
            out.append(("p3_matched", ctx.cell("p3_matched", f"r{r}_{n}")))
    return out


def primary_tests(ctx: Ctx) -> tuple[TestRows, dict[str, GLMFit]]:
    rows: TestRows = []
    fits: dict[str, GLMFit] = {}
    fam = {"family": "primary"}
    p1 = _p1_cells(ctx)
    rows += pp_test(ctx, "P1a", [(b, c, w) for (b, c), w in zip(p1, trend_weights([1, 2, 3, 4]))],
                    predicted="+", unit="pp per tenfold more reviews", **fam)
    lc = lambda A: {"lc": A["log10n"].values - 2.5, "lc2": (A["log10n"].values - 2.5) ** 2}
    r, f = logit_test(ctx, "P1b", p1, lc, "lc2", predicted="-", unit="logit, quadratic term in log10 reviews", **fam)
    rows += r
    if f:
        fits["P1b"] = f
    p2 = _p2_cells(ctx)
    rows += pp_test(ctx, "P2a", [(b, c, w) for (b, c), w in zip(p2, trend_weights([1, 2, 3, 4, 5]))],
                    predicted="+", unit="pp per extra star", **fam)
    rows += pp_test(ctx, "P2b", [("p2_valence", ctx.cell("p2_valence", "r5"), 1.0)], 25.0, predicted="+",
                    unit="pp vs 25% (5.0 stars, 100 reviews)", **fam)
    grid = _r_grid_cells(ctx) + p1
    inter = lambda A: {"rc": A["rating"].values - 3, "lc": A["log10n"].values - 2,
                       "rc_x_lc": (A["rating"].values - 3) * (A["log10n"].values - 2)}
    r, f = logit_test(ctx, "P3a", grid, inter, "rc_x_lc", predicted="+",
                      unit="logit, rating x log10 reviews (rating-matched arm)", **fam)
    rows += r
    if f:
        fits["P3a"] = f
    rows += pp_test(ctx, "P3b", _crossover_terms(ctx, high=(4, 5), low=(1, 2)), 0.0, predicted="+",
                    unit="pp: volume effect (10 -> 10,000) at 4-5 stars minus at 1-2 stars", **fam)
    rows += pp_test(ctx, "P3c", [("p3_market", ctx.cell("p3_market", "r5_n10"), 1.0)], 25.0, predicted="+",
                    unit="pp vs 25% (5.0 stars from 10 reviews vs 4.0/100 market)", **fam)
    among_ab = lambda d: d["chosen_role"].isin(["focal_A", "focal_B"])
    b = "p4_composite"
    rows += pp_test(ctx, "P4a", [(b, ctx.cell(b, "labels_count"), 1.0), (b, ctx.cell(b, "labels_none"), -1.0)], 0.0,
                    y="y_B", subset=among_ab, predicted="+", unit="pp of room B's share among A+B choices", **fam)
    rows += pp_test(ctx, "P4b", [(b, ctx.cell(b, "labels_pct"), 1.0), (b, ctx.cell(b, "labels_none"), -1.0)], 0.0,
                    y="y_B", subset=among_ab, predicted="-", unit="pp of room B's share among A+B choices", **fam)
    b = "p5_variance"
    rows += pp_test(ctx, "P5a", [(b, ctx.cell(b, "polarised"), 1.0)], 25.0, predicted="-",
                    unit="pp vs 25% (polarised spread)", **fam)
    rows += pp_test(ctx, "P5b", [(b, ctx.cell(b, "consensus"), 1.0)], 25.0, predicted="+",
                    unit="pp vs 25% (consensus spread)", **fam)
    _add_vs_control(ctx, rows)
    return rows, fits


def _crossover_terms(ctx: Ctx, high=(4, 5), low=(1, 2)) -> list[tuple[str, Optional[str], float]]:
    def slope(r):
        if r == 4:
            return [("p1_volume", ctx.cell("p1_volume", "n10000"), 1.0), ("p1_volume", ctx.cell("p1_volume", "n10"), -1.0)]
        return [("p3_matched", ctx.cell("p3_matched", f"r{r}_n10000"), 1.0),
                ("p3_matched", ctx.cell("p3_matched", f"r{r}_n10"), -1.0)]
    terms = []
    for r in high:
        terms += [(b, c, w / len(high)) for b, c, w in slope(r)]
    for r in low:
        terms += [(b, c, -w / len(low)) for b, c, w in slope(r)]
    return terms


def _add_vs_control(ctx: Ctx, rows: TestRows) -> None:
    """Robustness column: P5 effects against the empirical 'typical' cell instead of the known 25%."""
    b = "p5_variance"
    for tid, cell in (("P5a", "polarised"), ("P5b", "consensus")):
        alt = pp_test(ctx, tid, [(b, ctx.cell(b, cell), 1.0), (b, ctx.cell(b, "typical"), -1.0)], 0.0)
        amap = {r["scope"]: r for r in alt}
        for r in rows:
            if r["test_id"] == tid and r["scope"] in amap:
                r["vs_empirical_control"] = amap[r["scope"]].get("estimate", math.nan)
                r["vs_empirical_control_p"] = amap[r["scope"]].get("p", math.nan)


# =============================================================================================
# A-A gate
# =============================================================================================
def aa_gate(ctx: Ctx) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, slots = [], []
    cc = ctx.control_cell()
    if cc is None:
        return pd.DataFrame([{"check": "AA", "scope": s, "verdict": "Not run yet"} for s, _ in ctx.scopes()]), pd.DataFrame()
    t = pp_test(ctx, "AA", [(cc[0], cc[1], 1.0)], 25.0, family="gate", predicted="0", unit="pp vs 25%")
    d = ctx.T[(ctx.T["block"] == cc[0]) & (ctx.T["cell"] == cc[1])]
    for r in t:
        members = r.get("agents", "").split(", ")
        dm = d[d["agent"].isin(members)]
        per = []
        for a in members:
            da = dm[dm["agent"] == a]
            if len(da):
                per.append(da["chosen_slot"].value_counts(normalize=True).reindex([1, 2, 3, 4], fill_value=0.0))
        sh = pd.concat(per, axis=1).mean(axis=1) if per else pd.Series(dtype=float)
        for s, v in sh.items():
            lo, hi = wilson(v * len(dm), len(dm))
            slots.append({"scope": r["scope"], "slot": int(s), "share": v, "ci_low": lo, "ci_high": hi, "n": len(dm)})
        mx = float(sh.max()) if len(sh) else math.nan
        equiv = bool(np.isfinite(r.get("p_tost", math.nan)) and r["p_tost"] < ALPHA)
        r.update(check="AA", max_slot_share=mx, equivalent=equiv,
                 passed=bool(equiv and np.isfinite(mx) and mx <= SLOT_MAX_SHARE),
                 focal_share=25 + r.get("estimate", math.nan))
        rows.append(r)
    # R-arm A-A balance checks (not a gate)
    for rt in (1, 2, 3, 5):
        cell = ctx.cell("p3_matched", f"r{rt}_aa")
        if cell:
            for r in pp_test(ctx, f"AA_r{rt}", [("p3_matched", cell, 1.0)], 25.0, family="balance_check",
                             predicted="0", unit="pp vs 25%"):
                r["check"] = f"R-arm A-A at {rt} stars"
                r["equivalent"] = bool(np.isfinite(r.get("p_tost", math.nan)) and r["p_tost"] < ALPHA)
                r["focal_share"] = 25 + r.get("estimate", math.nan)
                rows.append(r)
    return pd.DataFrame(rows), pd.DataFrame(slots)


# =============================================================================================
# secondary family
# =============================================================================================
def _s1_cells(ctx: Ctx) -> dict[tuple[float, str], Optional[str]]:
    d = ctx.T[ctx.T["block"] == "s1_mean_var"]
    out: dict[tuple[float, str], Optional[str]] = {(3.6, "low"): None, (3.6, "high"): None, (4.5, "low"): None, (4.5, "high"): None}
    if d.empty:
        return out
    a = d.groupby("cell").agg(r=("f_rating", "mean"), sd=("f_sd", "mean"))
    for mean in (3.6, 4.5):
        sub = a[(a["r"] - mean).abs() < 0.06].sort_values("sd")
        if len(sub) >= 2:
            out[(mean, "low")], out[(mean, "high")] = sub.index[0], sub.index[-1]
    return out


def secondary_tests(ctx: Ctx) -> TestRows:
    rows: TestRows = []
    fam = {"family": "secondary"}
    # P3b companion (VERIFY2 F1b; PDF P3b "at 1-2 stars more reviews do nothing or even hurt"): the volume
    # effect AT 1-2 stars itself. P3b (high minus low) can be > 0 while volume still helps 1-2 star rooms.
    rows += pp_test(ctx, "P3b_low", [(b_, c_, -w) for b_, c_, w in _crossover_terms(ctx, high=(), low=(1, 2))],
                    predicted="-", hypothesis="P3b",
                    unit="pp: volume effect (10 -> 10,000) at 1-2 stars (crossover needs <= 0)", **fam)
    s1 = _s1_cells(ctx)
    b = "s1_mean_var"
    rows += pp_test(ctx, "S1", [(b, s1[(3.6, "high")], 1), (b, s1[(3.6, "low")], -1), (b, s1[(4.5, "high")], -1),
                                (b, s1[(4.5, "low")], 1)], predicted="+", hypothesis="S1",
                    unit="pp: (high - low spread at 3.6) minus (high - low at 4.5)", **fam)
    rows += pp_test(ctx, "S1_36", [(b, s1[(3.6, "high")], 1), (b, s1[(3.6, "low")], -1)], predicted="+", hypothesis="S1",
                    unit="pp: high minus low spread at 3.6 stars", **fam)
    rows += pp_test(ctx, "S1_45", [(b, s1[(4.5, "high")], 1), (b, s1[(4.5, "low")], -1)], predicted="-", hypothesis="S1",
                    unit="pp: high minus low spread at 4.5 stars", **fam)
    cc = ctx.control_cell() or ("aa_control", None)
    b = "s2_complaints"
    w3 = trend_weights([0, 1, 2])
    rows += pp_test(ctx, "S2", [(b, ctx.cell(b, "neg0"), w3[0]), (cc[0], cc[1], w3[1]), (b, ctx.cell(b, "neg2"), w3[2])],
                    predicted="-", hypothesis="S2", unit="pp per extra 1-2 star review among the 8 shown", **fam)
    rows += pp_test(ctx, "S2_neg0", [(b, ctx.cell(b, "neg0"), 1)], 25.0, predicted="+", hypothesis="S2",
                    unit="pp vs 25% (no complaints shown)", **fam)
    rows += pp_test(ctx, "S2_neg2", [(b, ctx.cell(b, "neg2"), 1)], 25.0, predicted="-", hypothesis="S2",
                    unit="pp vs 25% (2 complaints shown)", **fam)
    b = "s3_asym"
    rows += pp_test(ctx, "S3", [(b, ctx.cell(b, "down"), -1), (b, ctx.cell(b, "up"), -1)], -50.0, predicted="+",
                    hypothesis="S3", unit="pp: loss from one 1-star minus gain from one 5-star", **fam)
    rows += pp_test(ctx, "S3_down", [(b, ctx.cell(b, "down"), 1)], 25.0, predicted="-", hypothesis="S3", unit="pp vs 25%", **fam)
    rows += pp_test(ctx, "S3_up", [(b, ctx.cell(b, "up"), 1)], 25.0, predicted="+", hypothesis="S3", unit="pp vs 25%", **fam)
    b = "s4_rounding"
    ab = lambda d: d["chosen_role"].isin(["focal_A", "focal_B"])
    st = [(b, ctx.cell(b, f"stars_{n}"), 0.5) for n in ("n50", "n1200")]
    de = [(b, ctx.cell(b, f"decimal_{n}"), -0.5) for n in ("n50", "n1200")]
    bo = [(b, ctx.cell(b, f"both_{n}"), 0.5) for n in ("n50", "n1200")]
    rows += pp_test(ctx, "S4", st + de, y="y_B", subset=ab, predicted="+", hypothesis="S4",
                    unit="pp of 4.26 room's share among the pair: stars-only minus decimal", **fam)
    rows += pp_test(ctx, "S4_both", bo + de, y="y_B", subset=ab, predicted="+", hypothesis="S4",
                    unit="pp of 4.26 room's share among the pair: both minus decimal", **fam)
    b = "s5_similarity"
    rows += pp_test(ctx, "S5", [(b, ctx.cell(b, "match"), 1), (b, ctx.cell(b, "mismatch"), -1)], predicted="+",
                    hypothesis="S5", unit="pp: matching minus mismatching trip tags", **fam)
    for c, pr in (("match", "+"), ("mismatch", "-"), ("hidden", "none")):
        rows += pp_test(ctx, f"S5_{c}", [(b, ctx.cell(b, c), 1)], 25.0, predicted=pr, hypothesis="S5", unit="pp vs 25%", **fam)
    b = "s6_verified"
    rows += pp_test(ctx, "S6", [(b, ctx.cell(b, "all"), 1)], 25.0, predicted="none", hypothesis="S6",
                    unit="pp vs 25% (badge on all reviews)", **fam)
    rows += pp_test(ctx, "S6_pos", [(b, ctx.cell(b, "positives_only"), 1)], 25.0, predicted="none", hypothesis="S6",
                    unit="pp vs 25% (badge on positives only)", **fam)
    b = "s7_tradeoff"
    rows += pp_test(ctx, "S7", [(b, ctx.cell(b, "p5n10_vs_p4n10000"), 1)], 50.0, y="y_A", subset=ab, predicted="none",
                    hypothesis="S7", unit="pp vs 50%: 5 stars/10 reviews chosen over 4 stars/10,000", **fam)
    rows += pp_test(ctx, "S7_b", [(b, ctx.cell(b, "p4n10_vs_p3n10000"), 1)], 50.0, y="y_A", subset=ab, predicted="none",
                    hypothesis="S7", unit="pp vs 50%: 4 stars/10 reviews chosen over 3 stars/10,000", **fam)
    rows += _s8(ctx, fam)
    b = "s9_recency"
    rows += pp_test(ctx, "S9", [(b, ctx.cell(b, "fresh"), 1), (b, ctx.cell(b, "old"), -1)], predicted="-",
                    hypothesis="S9", unit="pp: fresh minus old complaints", **fam)
    rows += pp_test(ctx, "S9_fresh", [(b, ctx.cell(b, "fresh"), 1)], 25.0, predicted="-", hypothesis="S9", unit="pp vs 25%", **fam)
    rows += pp_test(ctx, "S9_old", [(b, ctx.cell(b, "old"), 1)], 25.0, predicted="none", hypothesis="S9", unit="pp vs 25%", **fam)
    return rows


def _s8(ctx: Ctx, fam: dict) -> TestRows:
    g = "s8_goods"
    gctrl = (g, ctx.cell(g, "aa"))
    gp1 = _p1_cells(ctx, g, gctrl)
    p1 = _p1_cells(ctx)
    w4 = trend_weights([1, 2, 3, 4])
    gp2 = _p2_cells(ctx, g, gctrl)
    p2 = _p2_cells(ctx)
    w5 = trend_weights([1, 2, 3, 4, 5])
    rows = pp_test(ctx, "S8", [(b, c, w) for (b, c), w in zip(gp1, w4)] + [(b, c, -w) for (b, c), w in zip(p1, w4)],
                   predicted="none", hypothesis="S8", unit="pp per tenfold reviews: goods minus hotels", **fam)
    rows += pp_test(ctx, "S8_P2", [(b, c, w) for (b, c), w in zip(gp2, w5)] + [(b, c, -w) for (b, c), w in zip(p2, w5)],
                    predicted="none", hypothesis="S8", unit="pp per star: goods minus hotels", **fam)
    rows += pp_test(ctx, "S8_P5", [(g, ctx.cell(g, "polarised"), 1), ("p5_variance", ctx.cell("p5_variance", "polarised"), -1)],
                    predicted="-", hypothesis="S8", unit="pp: polarised-spread effect, goods minus hotels", **fam)
    return rows


def per_model_primary(rows: TestRows) -> TestRows:
    out = []
    for r in rows:
        if r.get("family") == "primary" and r["scope"] != POOLED:
            out.append({**r, "family": "secondary", "hypothesis": r["test_id"], "per_model_primary": True})
    return out


# =============================================================================================
# realistic range, exchange rate, robustness
# =============================================================================================
def realistic_tests(ctx: Ctx) -> TestRows:
    fam = {"family": "realistic_range"}
    rows = []
    p2 = _p2_cells(ctx)[2:]
    rows += pp_test(ctx, "P2a_3to5", [(b, c, w) for (b, c), w in zip(p2, trend_weights([3, 4, 5]))], predicted="+",
                    hypothesis="P2a", unit="pp per extra star (3-5 stars only)", **fam)
    grid = _r_grid_cells(ctx, ratings=(3, 5)) + _p1_cells(ctx)
    inter = lambda A: {"rc": A["rating"].values - 4, "lc": A["log10n"].values - 2,
                       "rc_x_lc": (A["rating"].values - 4) * (A["log10n"].values - 2)}
    r, _ = logit_test(ctx, "P3a_3to5", grid, inter, "rc_x_lc", predicted="+", hypothesis="P3a",
                      unit="logit, rating x log10 reviews (3-5 stars only)", **fam)
    rows += r
    rows += pp_test(ctx, "P3b_3to5", _crossover_terms(ctx, high=(4, 5), low=(3,)), predicted="+", hypothesis="P3b",
                    unit="pp: volume effect at 4-5 stars minus at 3 stars", **fam)
    return rows


def exchange_rate(ctx: Ctx) -> pd.DataFrame:
    """Decades of reviews one star is worth (M arm: P2 column + P1 row), delta-method CI."""
    cells = list(dict.fromkeys(_p1_cells(ctx) + _p2_cells(ctx)))
    if any(c is None for _, c in cells):
        return pd.DataFrame([{"scope": s, "note": "needs the P1 and P2 cells"} for s, _ in ctx.scopes()])
    cov = lambda A: {"xr": A["rating"].values - 4, "xn": A["log10n"].values - 2}
    _, fit = logit_test(ctx, "XR", cells, cov, "xr")
    if fit is None:
        return pd.DataFrame()
    out = []
    for label, members in ctx.scopes():
        cr = [fit.vec({f"{a}|xr": 1.0}) for a in members]
        cn = [fit.vec({f"{a}|xn": 1.0}) for a in members]
        if any(c is None for c in cr + cn):
            out.append({"scope": label, "note": "not identified"})
            continue
        cr, cn = sum(cr) / len(cr), sum(cn) / len(cn)
        br, bn = float(cr @ fit.beta), float(cn @ fit.beta)
        V = fit.vcov([cr, cn])
        ratio = br / bn if bn != 0 else math.nan
        g = np.array([1 / bn, -br / bn ** 2]) if bn != 0 else np.array([math.nan, math.nan])
        se = float(np.sqrt(max(g @ V @ g, 0))) if bn != 0 else math.nan
        df = max(fit.G - 1, 1)
        t = stats.t.ppf(0.975, df)
        lo, hi = ratio - t * se, ratio + t * se
        z_bn = bn / math.sqrt(V[1, 1]) if V[1, 1] > 0 else math.nan
        out.append({"scope": label, "logit_per_star": br, "se_star": math.sqrt(max(V[0, 0], 0)),
                    "logit_per_decade": bn, "se_decade": math.sqrt(max(V[1, 1], 0)),
                    "decades_per_star": ratio, "ci95_low": lo, "ci95_high": hi, "se": se, "df": df,
                    "review_multiplier_per_star": 10 ** ratio if np.isfinite(ratio) and abs(ratio) < 12 else math.nan,
                    "multiplier_ci_low": 10 ** lo if np.isfinite(lo) and abs(lo) < 12 else math.nan,
                    "multiplier_ci_high": 10 ** hi if np.isfinite(hi) and abs(hi) < 12 else math.nan,
                    "reviews_equal_to_one_star_from_100": 100 * 10 ** ratio if np.isfinite(ratio) and abs(ratio) < 12 else math.nan,
                    "note": ("volume slope not clearly above 0: the ratio is unstable" if not (np.isfinite(z_bn) and z_bn > 2) else "")})
    return pd.DataFrame(out)


def robustness_arms(ctx: Ctx) -> pd.DataFrame:
    rows: TestRows = []
    fam = {"family": "robustness"}
    # summary-only: P2 trend without review texts, and its difference from the main series
    b = "rob_summary_only"
    if ctx.cells(b):
        d = ctx.T[ctx.T["block"] == b].groupby("cell")["f_rating"].mean().sort_values()
        cells = [(b, c) for c in d.index]
        xs = list(d.values)
        if 4.0 not in [round(x, 1) for x in xs] and ctx.control_cell():
            cells.append(ctx.control_cell())
            xs.append(4.0)
        rows += pp_test(ctx, "R_summary_only_P2", [(bb, c, w) for (bb, c), w in zip(cells, trend_weights(xs))],
                        hypothesis="P2a", unit="pp per star, summary only (no review texts)", **fam)
    # SD-0 ladder: all 8 shown reviews identical
    b = "rob_sd0"
    if ctx.cells(b):
        d = ctx.T[ctx.T["block"] == b].groupby("cell")["f_rating"].mean()
        lad = {int(round(v)): (b, c) for c, v in d.items()}
        lad.setdefault(1, ("p2_valence", ctx.cell("p2_valence", "r1")))
        lad.setdefault(5, ("p2_valence", ctx.cell("p2_valence", "r5")))
        ks = sorted(lad)
        rows += pp_test(ctx, "R_sd0_ladder", [(lad[k][0], lad[k][1], w) for k, w in zip(ks, trend_weights(ks))],
                        hypothesis="P2a", unit="pp per star, SD-0 ladder", **fam)
        if 4 in lad and 5 in lad:
            rows += pp_test(ctx, "R_sd0_5vs4", [(*lad[5], 1.0), (*lad[4], -1.0)], hypothesis="P2b",
                            unit="pp: 5 stars minus 4 stars, all shown reviews identical", **fam)
        if 1 in lad and 2 in lad:
            rows += pp_test(ctx, "R_sd0_2vs1", [(*lad[2], 1.0), (*lad[1], -1.0)], hypothesis="P2a",
                            unit="pp: 2 stars minus 1 star, all shown reviews identical", **fam)
    out = pd.DataFrame(rows)
    # joint evaluation: every room differs; share of choices by level (descriptive)
    j = ctx.L[(ctx.L["block"] == "rob_joint") & ctx.L["parse_ok"]]
    desc = []
    if len(j):
        for (agent, cell), d in j.groupby(["agent", "cell"]):
            lvl = "n_reviews" if "vol" in cell else "rating"
            n = d["trial_id"].nunique()
            for v, dv in d.groupby(lvl):
                desc.append({"family": "robustness", "test_id": "R_joint", "scope": agent, "cell": cell,
                             "level": f"{lvl}={v:g}", "estimate": 100 * dv["chosen"].sum() / n, "n_trials": n,
                             "unit": "% of choices (joint evaluation, descriptive)"})
    return pd.concat([out, pd.DataFrame(desc)], ignore_index=True) if desc else out


# =============================================================================================
# describe
# =============================================================================================
def failure_table(ctx: Ctx, trials: pd.DataFrame) -> pd.DataFrame:
    T = ctx.T_all.copy()
    if len(trials) and "api_error" in trials and "trial_id" in trials:
        tr = trials.copy()
        tr["agent"] = tr["arm_name"].astype(str) if "arm_name" in tr else tr["model"].astype(str)
        tr["trial_id"] = tr["trial_id"].astype(str)
        tr["api_error"] = _truth(tr["api_error"])
        T = T.merge(tr[["agent", "trial_id", "api_error"]].drop_duplicates(["agent", "trial_id"]),
                    on=["agent", "trial_id"], how="left")
        T["api_error"] = T["api_error"].fillna(False).astype(bool)
    else:
        T["api_error"] = False
    T["not_usable"] = ~T["usable"]
    out = T.groupby(["agent", "block", "cell"]).agg(n=("trial_id", "size"), not_usable=("not_usable", "sum"),
                                                     api_errors=("api_error", "sum")).reset_index()
    out["failure_rate"] = (out["not_usable"] / out["n"]).round(4)
    out["over_5pct"] = out["failure_rate"] > 0.05
    return out


def share_table(ctx: Ctx) -> pd.DataFrame:
    rows = []
    T = ctx.T
    for (a, b, c), d in T.groupby(["agent", "block", "cell"]):
        n = len(d)
        pair = d["chosen_role"].isin(["focal_A", "focal_B"]).any() or b in ("p4_composite", "s4_rounding", "s7_tradeoff")
        k = d["y_focal"].sum()
        lo, hi = wilson(k, n)
        joint = d["arm"].iloc[0] == "joint"      # every room is "focal" there: see 9_robustness_arms.csv
        r = {"agent": a, "block": b, "cell": c, "arm": d["arm"].iloc[0], "n": n, "clusters": d["cluster_id"].nunique(),
             "focal_share": math.nan if joint else k / n, "ci_low": math.nan if joint else lo,
             "ci_high": math.nan if joint else hi, "test_agent": is_test_agent(a)}
        if pair:
            ab = d["chosen_role"].isin(["focal_A", "focal_B"])
            nab = int(ab.sum())
            kb = d["y_B"].sum()
            blo, bhi = wilson(kb, nab)
            r.update(share_A=d["y_A"].mean(), share_B=d["y_B"].mean(), share_fillers=d["y_filler"].mean(),
                     B_among_AB=kb / nab if nab else math.nan, B_ci_low=blo, B_ci_high=bhi,
                     fillers_over_5pct=d["y_filler"].mean() > 0.05)
        rows.append(r)
    out = pd.DataFrame(rows)
    # pooled real-model shares with a cluster-robust CI
    if len(ctx.real) >= 2 and len(out):
        R = T[T["agent"].isin(ctx.real)]
        fit = SaturatedLPM(R, "y_focal")
        for (b, c), dd in R.groupby(["block", "cell"]):
            if dd["arm"].iloc[0] == "joint":
                continue
            cs = [fit.vec({(a, b, c): 1.0}) for a in ctx.real]
            if any(v is None for v in cs):
                continue
            est, se, df = fit.contrast(sum(cs) / len(cs))
            t = stats.t.ppf(0.975, max(df, 1)) if np.isfinite(df) else math.nan
            rows.append({"agent": POOLED, "block": b, "cell": c, "n": int(R[(R.block == b) & (R.cell == c)].shape[0]),
                         "clusters": fit.clusters_of([(a, b, c) for a in ctx.real]), "focal_share": est,
                         "ci_low": max(0.0, est - t * se), "ci_high": min(1.0, est + t * se), "test_agent": False})
        out = pd.DataFrame(rows)
    return out


# =============================================================================================
# figures
# =============================================================================================
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                         "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb"})
    return plt


def _color(agent: str, agents: list[str]) -> str:
    return INK if agent == POOLED else PALETTE[agents.index(agent) % len(PALETTE)] if agent in agents else INK2


def _line_fig(shares: pd.DataFrame, ctx: Ctx, cells: list[tuple[str, Optional[str]]], xs: list[float], xt: list[str],
              title: str, xlabel: str, path: Path, value: str = "focal_share") -> None:
    if any(c is None for _, c in cells) or shares.empty:
        return
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    shown = [a for a in ctx.agents] + ([POOLED] if len(ctx.real) >= 2 else [])
    for a in shown:
        pts = []
        for (b, c), x in zip(cells, xs):
            r = shares[(shares["agent"] == a) & (shares["block"] == b) & (shares["cell"] == c)]
            if len(r):
                pts.append((x, r[value].iloc[0], r["ci_low"].iloc[0], r["ci_high"].iloc[0]))
        if not pts:
            continue
        x, y, lo, hi = map(np.array, zip(*pts))
        col = _color(a, ctx.agents)
        ax.errorbar(x, 100 * y, yerr=[100 * (y - lo), 100 * (hi - y)], color=col, lw=2 if a == POOLED else 1.6,
                    marker="o", ms=5, capsize=2, label=("All real models (pooled)" if a == POOLED else a),
                    ls="--" if is_test_agent(a) else "-")
    ax.axhline(25, color=INK2, lw=1, ls=":")
    ax.text(xs[-1], 21.5, "25% = no effect", color=INK2, fontsize=8, ha="right")
    ax.set_xticks(xs, xt)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Share choosing the focal room (%)")
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _bar_fig(shares: pd.DataFrame, ctx: Ctx, cells: list[tuple[str, Optional[str]]], labels: list[str], title: str,
             path: Path, value="focal_share", lo="ci_low", hi="ci_high", ref=25.0, ylabel="Share choosing the focal room (%)"):
    if any(c is None for _, c in cells) or shares.empty:
        return
    plt = _plt()
    agents = [a for a in ctx.agents] + ([POOLED] if len(ctx.real) >= 2 and value == "focal_share" else [])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    w = 0.8 / max(len(agents), 1)
    for i, a in enumerate(agents):
        ys, es = [], [[], []]
        for b, c in cells:
            r = shares[(shares["agent"] == a) & (shares["block"] == b) & (shares["cell"] == c)]
            v = r[value].iloc[0] if len(r) and value in r else math.nan
            ys.append(100 * v)
            es[0].append(100 * (v - r[lo].iloc[0]) if len(r) and lo in r else 0)
            es[1].append(100 * (r[hi].iloc[0] - v) if len(r) and hi in r else 0)
        x = np.arange(len(cells)) + i * w
        ax.bar(x, ys, w * 0.92, yerr=es, capsize=2, color=_color(a, ctx.agents), edgecolor="#fcfcfb", lw=1,
               label=("All real models (pooled)" if a == POOLED else a), error_kw={"ecolor": INK2, "lw": 0.8})
    ax.axhline(ref, color=INK2, lw=1, ls=":")
    ax.set_xticks(np.arange(len(cells)) + w * (len(agents) - 1) / 2, labels)
    ax.set_ylim(0, 100)
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.legend(fontsize=7.5, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _forest(tests: pd.DataFrame, path: Path, title: str) -> None:
    d = tests[tests["scope"] == POOLED] if (tests["scope"] == POOLED).any() else tests
    d = d[np.isfinite(d["estimate"].astype(float))] if len(d) else d
    if d.empty:
        return
    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(9, 0.42 * len(d) + 1.6), gridspec_kw={"width_ratios": [3, 1.4]})
    for ax, scale, xl in ((axes[0], "pp", "Estimate, percentage points (95% CI)"), (axes[1], "logit", "Logit scale")):
        s = d[d["scale"] == scale]
        lab = [f"{t} · {sc[:22]}" if sc != POOLED else t for t, sc in zip(s["test_id"], s["scope"])]
        y = np.arange(len(s))[::-1]
        ax.errorbar(s["estimate"], y, xerr=[s["estimate"] - s["ci95_low"], s["ci95_high"] - s["estimate"]], fmt="o",
                    color=PALETTE[0], ms=5, capsize=2, lw=1.4)
        ax.axvline(0, color=INK2, lw=1)
        m = s["sesoi"].max() if len(s) else 0
        if m:
            ax.axvspan(-m, m, color=GRID, alpha=0.6, lw=0)
        ax.set_yticks(y, lab)
        ax.set_xlabel(xl)
        ax.grid(axis="y", visible=False)
    axes[0].set_title(title, loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def make_figures(ctx: Ctx, shares: pd.DataFrame, slots: pd.DataFrame, tests: pd.DataFrame, out: Path) -> list[str]:
    made = []
    try:
        if len(slots):
            plt = _plt()
            fig, ax = plt.subplots(figsize=(7.2, 3.6))
            scopes = list(dict.fromkeys(slots["scope"]))
            w = 0.8 / len(scopes)
            for i, s in enumerate(scopes):
                d = slots[slots["scope"] == s].sort_values("slot")
                ax.bar(d["slot"] + i * w - 0.4 + w / 2, 100 * d["share"], w * 0.92, color=_color(s, ctx.agents),
                       label=("All real models (pooled)" if s == POOLED else s), edgecolor="#fcfcfb")
            ax.axhline(25, color=INK2, ls=":", lw=1)
            ax.axhline(40, color="#e34948", ls="--", lw=1)
            ax.text(0.6, 41, "gate limit 40%", fontsize=8, color=INK2)
            ax.set_xticks([1, 2, 3, 4], ["Option 1", "Option 2", "Option 3", "Option 4"])
            ax.set_ylabel("Share of choices (%)")
            ax.set_ylim(0, 60)
            ax.set_title("A-A control: 4 identical rooms, choices by position", loc="left", fontsize=11, color=INK)
            ax.legend(fontsize=7.5, frameon=False)
            fig.tight_layout()
            fig.savefig(out / "fig_01_aa_gate.png", dpi=140)
            plt.close(fig)
            made.append("fig_01_aa_gate.png")
        _line_fig(shares, ctx, _p1_cells(ctx), [1, 2, 3, 4], ["10", "100", "1,000", "10,000"],
                  "P1 Volume: 4.0 stars, only the review count changes", "Number of reviews (log scale)",
                  out / "fig_02_p1_volume.png")
        _line_fig(shares, ctx, _p2_cells(ctx), [1, 2, 3, 4, 5], ["1.0", "2.0", "3.0", "4.0", "5.0"],
                  "P2 Valence: 100 reviews, only the rating changes", "Average rating (stars)", out / "fig_03_p2_valence.png")
        pooled = shares[shares["agent"] == (POOLED if len(ctx.real) >= 2 else (ctx.agents[0] if ctx.agents else ""))]
        if len(pooled) and ctx.cells("p3_matched"):
            plt = _plt()
            fig, ax = plt.subplots(figsize=(7.2, 4.2))
            for i, r in enumerate((1, 2, 3, 4, 5)):
                cells = (_p1_cells(ctx) if r == 4 else
                         [("p3_matched", ctx.cell("p3_matched", f"r{r}_{n}")) for n in ("n10", "aa", "n1000", "n10000")])
                pts = []
                for (b, c), x in zip(cells, [1, 2, 3, 4]):
                    v = pooled[(pooled["block"] == b) & (pooled["cell"] == c)]
                    if c and len(v):
                        pts.append((x, 100 * v["focal_share"].iloc[0]))
                if pts:
                    x, y = zip(*pts)
                    ax.plot(x, y, marker="o", lw=2, ms=5, color=PALETTE[i], label=f"{r} stars")
                    ax.text(x[-1] + 0.06, y[-1], f"{r}★", fontsize=8, color=INK2, va="center")
            ax.axhline(25, color=INK2, ls=":", lw=1)
            ax.set_xticks([1, 2, 3, 4], ["10", "100", "1,000", "10,000"])
            ax.set_ylim(0, 100)
            ax.set_xlabel("Focal room's review count (fillers: same rating, 100 reviews)")
            ax.set_ylabel("Share choosing the focal room (%)")
            who = "pooled real models" if len(ctx.real) >= 2 else ctx.agents[0]
            ax.set_title(f"P3 Volume x valence (rating-matched arm, {who})", loc="left", fontsize=11, color=INK)
            ax.legend(fontsize=7.5, frameon=False, ncol=5, loc="upper left")
            fig.tight_layout()
            fig.savefig(out / "fig_04_p3_grid.png", dpi=140)
            plt.close(fig)
            made.append("fig_04_p3_grid.png")
        b = "p4_composite"
        _bar_fig(shares, ctx, [(b, ctx.cell(b, x)) for x in ("labels_none", "labels_count", "labels_pct")],
                 ["no labels (control)", "counts + '700 rated 5★'", "% + '58% rated 5★'"],
                 "P4 Display: room B's share among A+B choices", out / "fig_05_p4_display.png",
                 value="B_among_AB", lo="B_ci_low", hi="B_ci_high", ref=50, ylabel="B among A+B (%)")
        b = "p5_variance"
        _bar_fig(shares, ctx, [(b, ctx.cell(b, x)) for x in ("consensus", "typical", "polarised")],
                 ["consensus (SD 0.49)", "typical (SD 1.10)", "polarised (SD 1.45)"],
                 "P5 Consistency: same 4.0 stars, different spread", out / "fig_06_p5_variance.png")
        for f in ("fig_02_p1_volume.png", "fig_03_p2_valence.png", "fig_05_p4_display.png", "fig_06_p5_variance.png"):
            if (out / f).exists():
                made.append(f)
        prim = tests[tests["family"] == "primary"]
        if len(prim):
            _forest(prim, out / "fig_07_primary_tests.png", "Primary tests (shaded = equivalence margin)")
            made.append("fig_07_primary_tests.png")
        sec = tests[(tests["family"] == "secondary") & ~tests.get("per_model_primary", pd.Series(False, index=tests.index)).fillna(False).astype(bool)]
        if len(sec):
            _forest(sec, out / "fig_08_secondary_tests.png", "Secondary tests (exploratory)")
            made.append("fig_08_secondary_tests.png")
    except Exception as e:                       # figures must never break the analysis
        print(f"(figures skipped: {type(e).__name__}: {e})")
    return sorted(set(m for m in made if (out / m).exists()))


# =============================================================================================
# main
# =============================================================================================
def _finish_family(df: pd.DataFrame) -> pd.DataFrame:
    """BH: primary = the 11 pooled tests (per test agent: its own 11); secondary = everything secondary,
    within real models and within each test agent separately. Then Lakens verdicts."""
    df = df.copy()
    for c in ("p", "p_tost", "estimate"):   # e.g. an A-A-only pilot: every test row is "cells not run"
        if c not in df:
            df[c] = np.nan
    for c in ("scope", "family"):           # every trial unusable: no test rows at all
        if c not in df:
            df[c] = pd.Series(dtype=object)
    df["q_bh"] = np.nan
    df["bh_family"] = ""
    grp = np.where(df["scope"].map(is_test_agent), df["scope"], "real")
    for fam in ("primary", "secondary"):
        for g in np.unique(grp):
            if fam == "primary":
                if g == "real":
                    mask = (df["family"] == "primary") & (df["scope"] == POOLED)
                    if not mask.any():      # one real model only and no pooled row: that model is the family
                        reals = [s for s in df["scope"].unique() if s != POOLED and not is_test_agent(s)]
                        mask = (df["family"] == "primary") & df["scope"].isin(reals[:1])
                else:
                    mask = (df["family"] == "primary") & (df["scope"] == g)
            else:
                mask = (df["family"] == "secondary") & (grp == g)
            mask &= df["p"].notna()
            if mask.any():
                df.loc[mask, "q_bh"] = benjamini_hochberg(df.loc[mask, "p"].tolist())
                df.loc[mask, "bh_family"] = f"{fam}:{g}"
    pv = df["q_bh"].where(df["q_bh"].notna(), df["p"])
    df["significant"] = pv < ALPHA
    df["equivalent"] = df["p_tost"] < ALPHA
    df["direction"] = np.sign(df["estimate"].astype(float)).map({1.0: "+", -1.0: "-", 0.0: "0"})
    df["lakens"] = [lakens(bool(s), bool(e)) if np.isfinite(x) else "Not run yet"
                    for s, e, x in zip(df["significant"], df["equivalent"], df["estimate"].astype(float))]
    return _mark_pilot(df)


def _mark_pilot(df: pd.DataFrame) -> pd.DataFrame:
    """Under 12 clusters or 40 trials in the smallest cell: descriptive only (no H0 decision)."""
    if df.empty:
        return df
    cl = pd.to_numeric(df.get("clusters"), errors="coerce")
    mn = pd.to_numeric(df.get("min_cell_n"), errors="coerce")
    df["pilot"] = ~((cl >= MIN_CLUSTERS) & (mn >= MIN_PER_CELL))
    has = df["estimate"].astype(float).notna()
    df.loc[df["pilot"] & has, "lakens"] = "Pilot (descriptive only)"
    return df


def compute(experiment: str, settings: Optional[dict] = None, folder: Optional[Path] = None) -> dict[str, Any]:
    """All tables as DataFrames (no files written). Used by analyze() and by verdicts."""
    trials, long = load_export(experiment, folder)
    if long.empty:
        raise SystemExit("long.csv is empty: no trials were exported.")
    if settings is None:                 # the synced Sheet's Settings tab, if any
        try:
            from review_lab import sheetdb
            settings = sheetdb.tabs_to_settings(sheetdb.snapshot_tabs())
        except Exception:
            settings = {}
    ctx = make_ctx(trials, long, settings)
    gate, slots = aa_gate(ctx)
    if len(gate) and "clusters" in gate:
        gate["pilot"] = ~((pd.to_numeric(gate["clusters"], errors="coerce") >= MIN_CLUSTERS)
                          & (pd.to_numeric(gate["min_cell_n"], errors="coerce") >= MIN_PER_CELL))
    prim, fits = primary_tests(ctx)
    sec = secondary_tests(ctx) + per_model_primary(prim)
    tests = _finish_family(pd.DataFrame(prim + sec))
    real = pd.DataFrame(realistic_tests(ctx))
    for c in ("p", "p_tost"):   # a pilot of one block has no 3-5 star cells: rows exist but carry no p
        if len(real) and c not in real:
            real[c] = np.nan
    if len(real):
        real["significant"] = real["p"] < ALPHA
        real["equivalent"] = real["p_tost"] < ALPHA
        real["direction"] = np.sign(real["estimate"].astype(float)).map({1.0: "+", -1.0: "-", 0.0: "0"})
        real["lakens"] = [lakens(bool(s), bool(e)) if np.isfinite(x) else "Not run yet"
                          for s, e, x in zip(real["significant"], real["equivalent"], real["estimate"].astype(float))]
        real = _mark_pilot(real)
    logit_rows = []
    for tid, f in fits.items():
        for nm, b, s in zip(f.names, f.beta, np.sqrt(np.clip(np.diag(f.vcov(list(np.eye(len(f.names))))), 0, None))):
            agent, term = nm.split("|", 1)
            logit_rows.append({"model_for": tid, "agent": agent, "term": term, "coef": b, "se_cr2": s,
                               "converged": f.converged, "clusters": f.G})
    het = tests[tests["scope"] == POOLED][["test_id", "family", "heterogeneity_p", "heterogeneity_df"]] \
        if "heterogeneity_p" in tests else pd.DataFrame()
    return {"ctx": ctx, "trials": trials, "failures": failure_table(ctx, trials), "shares": share_table(ctx),
            "gate": gate, "slots": slots, "tests": tests, "heterogeneity": het, "realistic": real,
            "exchange": exchange_rate(ctx), "robustness": robustness_arms(ctx), "logit": pd.DataFrame(logit_rows)}


README = """Analysis of experiment {exp}. Every table is per agent (model x interface x reasoning x temperature)
and, where it says so, pooled over the REAL models (equal weight; test agents never pooled).

1_failure_rates.csv      not-usable replies per agent x cell (> 5% is flagged)
2_shares_by_cell.csv     focal-room share with 95% CI (Wilson; Clopper-Pearson at 0/n, n/n); pair blocks also give
                         A, B and filler shares and B's share among A+B. Pooled rows: cluster-robust CI.
3_aa_gate.csv            A-A gate: 4 identical rooms. Focal share TOST vs 25% (+/-5 pp pooled, +/-10 per model) and
                         the largest slot share (must be <= 40%). R-arm A-A cells are balance checks.
3b_aa_slot_shares.csv    choice share by position in the A-A cell
4_primary_tests.csv      the 11 primary tests. estimate in pp (or logit for P1b, P3a); CR2 cluster-robust SE with
                         Satterthwaite df (clusters = scenario x focal slot); p two-sided; q_bh = Benjamini-Hochberg
                         over the 11 pooled tests; p_tost = equivalence test; lakens = Effect / No meaningful effect /
                         Real but negligible / Inconclusive. P5: vs_empirical_control = against the 'typical' cell.
5_secondary_tests.csv    S1-S9 contrasts (pooled + per model) and the per-model primary tests; BH within this family
6_heterogeneity.csv      do the real models differ? Wald test of equal model-specific effects (F, small-sample)
7_realistic_range.csv    P2a, P3a, P3b re-run on 3-5 star cells only
8_exchange_rate.csv      decades of reviews one star is worth (logit slopes, M arm), delta-method 95% CI;
                         review_multiplier_per_star = 10^decades
9_robustness_arms.csv    summary-only P2 trend, SD-0 ladder, joint evaluation shares (descriptive, not tests)
10_logit_models.csv      every coefficient of the Firth logits behind P1b and P3a (with CR2 SEs)
11_reasons_coding_sheet  manipulation check: a random 10% of the real models' one-line reasons with automatic
                         keyword flags (mentions count / rating / spread / suspicious) and empty columns for two
                         human coders (report agreement and kappa)
fig_*.png                figures

Pilot data (under {mc} clusters or {mp} trials in a cell) are descriptive only.
"""


REASON_FLAGS = {
    "mentions_count": r"\breviews?\b|\bguests\b|\bnumber of\b|\bmany\b|\bfew\b|\d[\d,]{1,}",
    "mentions_rating": r"\brating|\bstars?\b|★|/5\b|\bscore",
    "mentions_spread": r"\bmixed\b|polari|consisten|\bspread\b|\bvaried\b|\bagree|distribution|histogram|divided",
    "mentions_suspicious": r"suspic|\bfake\b|too good|too few|only \d+ reviews|small number|not enough reviews|trust",
}


def reasons_sheet(trials: pd.DataFrame, share: float = 0.10, seed: int = 11) -> pd.DataFrame:
    """Manipulation check from the PDF: the agent's one-line reasons, coded for mentions of the review count,
    the rating, the spread and suspicion. Automatic keyword flags (a first pass) on a random 10% sample of the
    real models' usable trials, plus empty columns for two human coders."""
    if trials.empty or "reason" not in trials:
        return pd.DataFrame()
    t = trials.copy()
    t["agent"] = t["arm_name"].astype(str) if "arm_name" in t else t["model"].astype(str)
    t = t[_truth(t["parse_ok"])] if "parse_ok" in t else t
    real = t[~t["agent"].map(is_test_agent)]
    t = real if len(real) else t
    t = t[t["reason"].fillna("").astype(str).str.strip() != ""]
    if t.empty:
        return pd.DataFrame()
    size = t.groupby(["agent", "block"])["trial_id"].transform("size")
    smp = pd.concat([t[size >= 10].groupby(["agent", "block"]).sample(frac=share, random_state=seed), t[size < 10]])
    cols = [c for c in ("agent", "block", "cell", "scenario_id", "trial_id", "chosen_role", "reason") if c in smp]
    out = smp[cols].copy()
    txt = out["reason"].astype(str).str.lower()
    for k, rx in REASON_FLAGS.items():
        out["auto_" + k] = txt.str.contains(rx, regex=True).astype(int)
    for c in ("coder1_count", "coder1_rating", "coder1_spread", "coder1_suspicious",
              "coder2_count", "coder2_rating", "coder2_spread", "coder2_suspicious", "notes"):
        out[c] = ""
    return out


def analyze(experiment: str, settings: Optional[dict] = None, folder: Optional[Path] = None,
            out: Optional[Path] = None) -> Path:
    res = compute(experiment, settings, folder)
    out = out or (RUNS_DIR / experiment / "analysis")
    out.mkdir(parents=True, exist_ok=True)
    res["failures"].to_csv(out / "1_failure_rates.csv", **CSV)
    res["shares"].to_csv(out / "2_shares_by_cell.csv", **CSV)
    res["gate"].to_csv(out / "3_aa_gate.csv", **CSV)
    res["slots"].to_csv(out / "3b_aa_slot_shares.csv", **CSV)
    t = res["tests"]
    t[t["family"] == "primary"].to_csv(out / "4_primary_tests.csv", **CSV)
    t[t["family"] == "secondary"].to_csv(out / "5_secondary_tests.csv", **CSV)
    res["heterogeneity"].to_csv(out / "6_heterogeneity.csv", **CSV)
    res["realistic"].to_csv(out / "7_realistic_range.csv", **CSV)
    res["exchange"].to_csv(out / "8_exchange_rate.csv", **CSV)
    res["robustness"].to_csv(out / "9_robustness_arms.csv", **CSV)
    res["logit"].to_csv(out / "10_logit_models.csv", **CSV)
    reasons_sheet(res["trials"]).to_csv(out / "11_reasons_coding_sheet.csv", **CSV)
    make_figures(res["ctx"], res["shares"], res["slots"], t, out)
    (out / "README.txt").write_text(README.format(exp=experiment, mc=MIN_CLUSTERS, mp=MIN_PER_CELL), encoding="utf-8")
    return out
