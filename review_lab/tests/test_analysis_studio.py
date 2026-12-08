"""Builder 3 tests: analysis recovers the planted no-AI agent preferences, the statistics are sane,
the Sheet <-> YAML mapping round-trips, Code.gs has setup(), and the Studio starts.

The synthetic export below follows contract §2.5 exactly (long.csv + trials.csv), so these tests do
not depend on the engine (Builder 1). Planted utility (contract §5):
  1.2*(rating-4) + 0.5*log10(n) + 0.25*(rating-3)*log10(n) - 0.8*(sd-1.1) [histogram shown]
  + 0.3 for B with headline count5, -0.3 for B with pct5, +0.3 position 1, Gumbel noise.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from review_lab import analysis

BASE_HIST = [4, 5, 21, 27, 43]
BASE_SHOWN = [0, 1, 1, 3, 3]
SHOWN_BY_R = {1: [8, 0, 0, 0, 0], 2: [3, 3, 1, 1, 0], 3: [1, 1, 3, 3, 0], 4: BASE_SHOWN, 5: [0, 0, 0, 0, 8]}


def _sd(v):
    n = sum(v)
    m = sum((i + 1) * c for i, c in enumerate(v)) / n
    return math.sqrt(sum(c * ((i + 1) - m) ** 2 for i, c in enumerate(v)) / n)


def prof(role="filler", rating=4.0, n=100, hist=None, hist_mode="none", headline="", shown=None):
    shown = shown or SHOWN_BY_R.get(int(round(rating)), BASE_SHOWN)
    h = hist if hist is not None else (BASE_HIST if rating == 4.0 else None)
    sd = _sd(h) if h else _sd(shown)
    sm = sum((i + 1) * c for i, c in enumerate(shown)) / 8
    pneg = (h[0] + h[1]) / sum(h) if h else (shown[0] + shown[1]) / 8
    p5 = h[4] / sum(h) if h else shown[4] / 8
    return dict(role=role, rating=rating, n_reviews=n, log10n=math.log10(n), sd=sd, pct_neg=pneg, pct5=p5,
                hist_mode=hist_mode, headline=headline, rating_display="both", shown_mean=sm, shown_sd=_sd(shown),
                _hist_shown=hist_mode != "none")


def design():
    """block -> (arm, {cell: (focal_profile(s), filler_profile)})."""
    F = prof()
    d = {"aa_control": ("M", {"aa": ([prof("focal")], F)}),
         "p1_volume": ("M", {f"n{n}": ([prof("focal", n=n)], F) for n in (10, 1000, 10000)}),
         "p2_valence": ("M", {f"r{r}": ([prof("focal", rating=float(r))], F) for r in (1, 2, 3, 5)})}
    cells = {}
    for r in (1, 2, 3, 5):
        fill = prof(rating=float(r))
        for n in (10, 1000, 10000):
            cells[f"r{r}_n{n}"] = ([prof("focal", rating=float(r), n=n)], fill)
        cells[f"r{r}_aa"] = ([prof("focal", rating=float(r))], fill)
    d["p3_matched"] = ("R", cells)
    d["p3_market"] = ("M", {f"r{r}_n{n}": ([prof("focal", rating=float(r), n=n)], F) for r in (5, 3) for n in (10, 10000)})
    p4 = {}
    for cell, mode, hl in (("labels_none", "bars", ""), ("labels_count", "bars_counts", "count5"), ("labels_pct", "bars_percent", "pct5")):
        A = prof("focal_A", rating=4.7, n=50, hist=[1, 0, 1, 9, 39], hist_mode=mode, headline=hl, shown=[0, 0, 0, 2, 6])
        B = prof("focal_B", rating=4.2, n=1200, hist=[70, 70, 110, 250, 700], hist_mode=mode, headline=hl, shown=[0, 1, 1, 2, 4])
        p4[cell] = ([A, B], prof(hist_mode=mode, headline=hl))
    d["p4_composite"] = ("pair", p4)
    fh = prof(hist_mode="bars_percent")
    d["p5_variance"] = ("M", {
        "typical": ([prof("focal", hist_mode="bars_percent")], fh),
        "consensus": ([prof("focal", hist=[0, 0, 12, 76, 12], hist_mode="bars_percent", shown=[0, 0, 1, 6, 1])], fh),
        "polarised": ([prof("focal", hist=[14, 4, 9, 14, 59], hist_mode="bars_percent", shown=[1, 0, 1, 2, 4])], fh)})
    d["s2_complaints"] = ("M", {"neg0": ([prof("focal", shown=[0, 0, 2, 4, 2])], F), "neg2": ([prof("focal", shown=[0, 2, 0, 2, 4])], F)})
    d["s7_tradeoff"] = ("pair", {"p5n10_vs_p4n10000": ([prof("focal_A", rating=5.0, n=10), prof("focal_B", rating=4.0, n=10000)], F)})
    return d


def planted_utility(p, slot):
    u = 1.2 * (p["rating"] - 4) + 0.5 * p["log10n"] + 0.25 * (p["rating"] - 3) * p["log10n"]
    if p["_hist_shown"]:
        u -= 0.8 * (p["sd"] - 1.1)
    if p["role"] == "focal_B":
        u += 0.3 if p["headline"] == "count5" else -0.3 if p["headline"] == "pct5" else 0.0
    return u + (0.3 if slot == 1 else 0.0)


def simulate_export(folder: Path, agents=("no-ai-test",), repeats=4, seed=7, fail_rate=0.0) -> Path:
    rng = np.random.default_rng(seed)
    long_rows, trial_rows = [], []
    scen = [f"sc{i:02d}" for i in range(12)]
    for agent in agents:
        planted = agent.startswith("no-ai")
        for block, (arm, cells) in design().items():
            for cell, (focals, filler) in cells.items():
                for s in scen:
                    for fslot in (1, 2, 3, 4):
                        for rep in range(repeats):
                            tid = f"{block}.{cell}.{s}.{fslot}.{rep}"
                            rooms = [dict(filler) for _ in range(4)]
                            for j, fp in enumerate(focals):
                                rooms[(fslot - 1 + j) % 4] = dict(fp)
                            u = np.array([planted_utility(r, i + 1) if planted else 0.0 for i, r in enumerate(rooms)])
                            u = u + rng.gumbel(size=4)
                            ch = int(np.argmax(u))
                            ok = rng.random() >= fail_rate
                            for i, r in enumerate(rooms):
                                long_rows.append({
                                    "trial_id": tid, "model": agent, "arm_name": f"{agent}__text__low", "block": block,
                                    "cell": cell, "arm": arm, "scenario_id": s, "cluster_id": f"{s}__s{fslot}", "slot": i + 1,
                                    "role": r["role"], "chosen": int(ok and i == ch), **{k: v for k, v in r.items() if not k.startswith("_") and k != "role"},
                                    "is_control": int(cell in ("aa", "typical", "labels_none")), "is_aa": int(cell.endswith("aa")),
                                    "parse_ok": int(ok)})
                            trial_rows.append({"trial_id": tid, "model": agent, "arm_name": f"{agent}__text__low",
                                               "block": block, "cell": cell, "arm": arm, "scenario_id": s,
                                               "cluster_id": f"{s}__s{fslot}", "parse_ok": int(ok), "api_error": 0,
                                               "chosen_slot": ch + 1 if ok else "", "chosen_role": rooms[ch]["role"] if ok else "",
                                               "reason": "Planted test choice."})
    out = folder / "export"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(long_rows).to_csv(out / "long.csv", index=False)
    pd.DataFrame(trial_rows).to_csv(out / "trials.csv", index=False)
    return out


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    folder = tmp_path_factory.mktemp("exp")
    simulate_export(folder, agents=("no-ai-test", "fake-a", "fake-b"), repeats=6, fail_rate=0.01)
    return analysis.compute("synthetic", folder=folder / "export"), folder


def _est(res, tid, scope="no-ai-test__text__low"):
    t = res["tests"]
    r = t[(t["test_id"] == tid) & (t["scope"] == scope) & (t["family"] == "primary")]
    assert len(r) == 1, (tid, scope)
    return r.iloc[0]


# ------------------------------------------------------------------ planted signs (contract §5)
@pytest.mark.parametrize("tid,sign", [("P1a", +1), ("P2a", +1), ("P3a", +1), ("P5a", -1), ("P4a", +1), ("P4b", -1),
                                      ("P3b", +1), ("P2b", +1), ("P5b", +1)])
def test_planted_signs_recovered(planted, tid, sign):
    res, _ = planted
    r = _est(res, tid)
    assert np.sign(r["estimate"]) == sign, (tid, r["estimate"])


def test_strong_planted_effects_are_significant(planted):
    res, _ = planted
    for tid in ("P1a", "P2a", "P2b", "P3a", "P3b", "P5b"):
        r = _est(res, tid)
        assert r["significant"] and r["lakens"] in ("Effect", "Real but negligible"), (tid, r["estimate"], r["p"])


def test_random_agents_show_no_effects_and_pass_gate(planted):
    res, _ = planted
    t = res["tests"]
    pooled = t[(t["scope"] == analysis.POOLED) & (t["family"] == "primary") & (t["scale"] == "pp")]
    assert len(pooled) == 9
    # random agents: every pp effect is small; most tests should not be significant
    assert (pooled["estimate"].abs() < 8).all()
    assert pooled["significant"].sum() <= 2
    g = res["gate"]
    aa = g[(g["check"] == "AA") & (g["scope"] == analysis.POOLED)].iloc[0]
    assert abs(aa["estimate"]) < 5 and aa["max_slot_share"] < 0.40
    # heterogeneity is computed for pooled rows (2 real agents)
    assert pooled["heterogeneity_p"].notna().all()


def test_gate_with_position_bias(planted):
    res, _ = planted
    g = res["gate"]
    aa = g[(g["check"] == "AA") & (g["scope"] == "no-ai-test__text__low")].iloc[0]
    assert aa["max_slot_share"] < 0.40        # planted position-1 bias 0.3 -> about 31%
    assert abs(aa["estimate"]) < 6


def test_bh_families_and_exchange_rate(planted):
    res, _ = planted
    t = res["tests"]
    prim = t[(t["family"] == "primary") & (t["scope"] == analysis.POOLED)]
    assert prim["bh_family"].eq("primary:real").all() and len(prim) == 11
    assert (t[(t["family"] == "secondary") & t["p"].notna()]["bh_family"].str.startswith("secondary")).all()
    assert (t["q_bh"].dropna() >= t.loc[t["q_bh"].notna(), "p"] - 1e-12).all()
    x = res["exchange"]
    r = x[x["scope"] == "no-ai-test__text__low"].iloc[0]
    # planted: 1.2 + 0.25*log10(100)... slope per star 1.7 at n=100, per decade 0.75 at r=4 -> ~2.3 decades
    assert 1.2 < r["decades_per_star"] < 3.6, r["decades_per_star"]
    assert r["ci95_low"] < r["decades_per_star"] < r["ci95_high"]


def test_realistic_and_files(planted, tmp_path):
    res, folder = planted
    rr = res["realistic"]
    assert {"P2a_3to5", "P3a_3to5", "P3b_3to5"} <= set(rr["test_id"])
    out = analysis.analyze("synthetic", folder=folder / "export", out=tmp_path / "analysis")
    for f in ("1_failure_rates.csv", "2_shares_by_cell.csv", "3_aa_gate.csv", "4_primary_tests.csv",
              "5_secondary_tests.csv", "6_heterogeneity.csv", "7_realistic_range.csv", "8_exchange_rate.csv",
              "fig_02_p1_volume.png", "fig_07_primary_tests.png", "README.txt"):
        assert (out / f).exists(), f


# ------------------------------------------------------------------ statistics sanity
def test_cr2_matches_cluster_formula_for_one_share():
    rng = np.random.default_rng(1)
    rows = []
    for g in range(30):
        p = 0.25 + rng.normal(0, 0.05)
        for i in range(20):
            rows.append({"agent": "a", "block": "b", "cell": "c", "cluster_id": f"g{g}", "y": float(rng.random() < p)})
    d = pd.DataFrame(rows)
    fit = analysis.SaturatedLPM(d, "y")
    est, se, df = fit.contrast(fit.vec({("a", "b", "c"): 1.0}))
    cm = d.groupby("cluster_id")["y"].mean()
    se_cr1 = math.sqrt(((cm - cm.mean()) ** 2).sum() / (30 * 29))
    assert abs(est - d["y"].mean()) < 1e-12
    assert abs(se - se_cr1) / se_cr1 < 0.05
    assert 25 < df <= 29


def test_firth_handles_separation():
    X = np.column_stack([np.ones(4), [0, 0, 1, 1]])
    k, m = np.array([0.0, 0.0, 10.0, 10.0]), np.full(4, 10.0)
    beta, *_ = analysis.firth_logit(X, k, m)
    assert np.all(np.isfinite(beta)) and beta[1] > 2


def test_lakens_and_tost():
    assert analysis.lakens(True, False) == "Effect"
    assert analysis.lakens(False, True) == "No meaningful effect"
    r = analysis.inference(0.5, 1.0, 40, 5.0)
    assert r["p_tost"] < 0.05 and r["p"] > 0.5


# ------------------------------------------------------------------ verdicts
def test_verdicts_plain_english(planted):
    from review_lab import verdicts
    res, _ = planted
    rows = verdicts.build_rows(res, verdicts.default_hypotheses(), {})
    p1 = [r for r in rows if r["hypothesis_id"] == "P1a" and r["arm"].startswith("no-ai")]
    assert p1 and p1[0]["verdict"] == "Effect" and "P1a" in p1[0]["plain_english"]
    gate = [r for r in rows if r["hypothesis_id"] == "AA"]
    assert gate and all(r["verdict"].startswith(("PASS", "FAIL", "Pilot", "Not run")) for r in gate)


# ------------------------------------------------------------------ Sheet + Code.gs
def test_code_gs_has_setup_and_token_checks():
    from review_lab import PACKAGE_DIR
    gs = (PACKAGE_DIR / "apps_script" / "Code.gs").read_text(encoding="utf-8")
    for needle in ("function setup()", "function doGet(", "function doPost(", "checkToken_", "api_token", "'seed'"):
        assert needle in gs, needle
    from review_lab import sheetdb
    for tab in sheetdb.ALL_TABS:
        assert f"'{tab}'" in gs, tab


def test_hypotheses_tab_rows():
    from review_lab import sheetdb
    ids = [h["hypothesis_id"] for h in sheetdb.HYPOTHESES]
    for x in ["AA"] + analysis.PRIMARY_IDS + [f"S{i}" for i in range(1, 10)]:
        assert x in ids, x
    for h in sheetdb.HYPOTHESES:
        if h["family"] == "primary":
            assert h["H0"] and h["Ha"] and h["headline_if_supported"] and h["headline_if_not"] and h["levels"]


def test_tabs_yaml_roundtrip(tmp_path):
    from review_lab import sheetdb
    stim = {
        "scenarios": [{"scenario_id": "x_hotel", "kind": "hotel", "enabled": True, "title": "T", "city": "Pune",
                       "query": "a room", "trip_purpose": "Business", "check_in": "2026-12-10", "nights": 1,
                       "currency": "INR", "persona_text": None, "review_bank": "review_bank.yaml",
                       "placeholders": {"city": "Pune", "landmark": "FC Road", "area": "Shivajinagar"},
                       "hotel_names": ["A", "B", "C", "D"],
                       "room_template": {"room_name": "Deluxe", "location": "1 km", "size_sqm": 28, "bed": "King",
                                         "max_guests": 2, "view": "City", "price_per_night": 5000, "taxes_and_fees": 600,
                                         "amenities": ["Wi-Fi", "AC"], "policies": {"cancellation": "Free"}}}],
        "banks": {"review_bank.yaml": {"bank_id": "hotel_v1", "kind": "hotel", "topics": ["room", "staff"],
                                       "reviews": [{"review_id": "h5_001", "stars": 5, "title": "Great",
                                                    "text": "Lovely stay near {landmark}.", "topics": ["room"], "word_count": 4}]}},
        "reviewers": {"trip_types": ["Business", "Solo"],
                      "reviewers": [{"reviewer_id": "rv001", "author": "Rohan", "home": "Pune, India", "country": "India",
                                     "domestic": True, "trip_type": "Business"}]},
    }
    tabs = sheetdb.stimuli_to_tabs(stim)
    grid_tabs = {k: sheetdb.rows_from_grid([list(v[0].keys())] + [[str(r.get(c, "")) for c in v[0].keys()] for r in v])
                 for k, v in tabs.items() if v}
    back = sheetdb.tabs_to_stimuli(grid_tabs)
    sc = back["scenarios"][0]
    assert sc["hotel_names"] == ["A", "B", "C", "D"]
    assert sc["room_template"]["amenities"] == ["Wi-Fi", "AC"] and sc["room_template"]["price_per_night"] == 5000
    assert sc["placeholders"]["landmark"] == "FC Road" and sc["persona_text"] is None
    rv = back["banks"]["review_bank.yaml"]["reviews"][0]
    assert rv["stars"] == 5 and rv["topics"] == ["room"] and rv["word_count"] == 4
    assert back["reviewers"]["reviewers"][0]["domestic"] is True
    d = sheetdb.write_stimuli_dir(back, tmp_path / "stim")
    assert (d / "scenarios" / "x_hotel.yaml").exists() and (d / "review_bank.yaml").exists()


def test_workbook_builds(tmp_path):
    from review_lab import sheetdb
    p = sheetdb.build_workbook(tmp_path / "wb.xlsx")
    tabs = sheetdb.read_xlsx(p)
    assert {"Settings", "Hypotheses", "Blocks", "Results", "Verdicts", "Runs"} <= set(tabs)
    assert any(r["key"] == "api_token" and r["value"] == "" for r in tabs["Settings"])   # never ship a token


# ------------------------------------------------------------------ Studio
def test_studio_starts(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    app = studio_app.create_studio(start_site=False)
    c = TestClient(app)
    assert c.get("/").status_code == 200
    s = c.get("/api/state").json()
    assert any(h["hypothesis_id"] == "P1a" for h in s["hypotheses"])
    assert "models" in s


def test_studio_plan_and_preview():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    c = TestClient(studio_app.create_studio(start_site=False))
    i = c.get("/api/plan_info", params={"hypothesis_id": "P1a"}).json()
    assert i["primary"]["trials"] > 0 and "aa_control" in i["hypothesis_blocks"]
    p = c.post("/api/preview", json={"hypothesis_id": "P4a", "seed": 3}).json()
    assert {r["role"] for r in p["rooms"]} == {"filler", "focal_A", "focal_B"}
    assert len(p["prompt"]) > 1000 and p["cell"] in p["cells"]


def test_push_starter_seeds_user_tabs_and_keeps_token():
    from review_lab import sheetdb

    class FakeDB:
        def __init__(self):
            self.calls = []

        def seed(self, tab, rows, columns, overwrite=False):
            self.calls.append((tab, len(rows), tuple(columns), overwrite))
            return {"ok": True, "written": len(rows)}

        def replace(self, tab, rows, columns):
            return len(rows)

    db = FakeDB()
    out = sheetdb.push_starter(db)
    tabs = [c[0] for c in db.calls]
    assert tabs == sheetdb.USER_TABS
    assert all(c[1] > 0 for c in db.calls), db.calls
    assert all(v.startswith("written") for k, v in out.items() if k != "Models")


# ------------------------------------------------------------------ regressions (Builder 1's end-to-end review)
def test_pilot_runs_use_their_own_experiment_folder(tmp_path, monkeypatch):
    from review_lab import design
    from review_lab.studio import engine
    monkeypatch.setattr(engine, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(design, "RUNS_DIR", tmp_path)
    cfg = engine.load_cfg()
    cfg = {**cfg, "experiment_name": "regr_v1",
           "blocks": [dict(b, enabled=(b["name"] == "aa_control")) for b in cfg["blocks"]]}
    assert engine.experiment_for(cfg, "pilot") == "regr_v1_pilot" and engine.experiment_for(cfg) == "regr_v1"
    info = engine.prepare(cfg, engine.load_stim(), None, pilot=True)
    assert info["experiment"] == "regr_v1_pilot"
    assert (tmp_path / "regr_v1_pilot" / "plan.jsonl").exists()
    assert not (tmp_path / "regr_v1").exists()           # the main experiment is untouched
    info = engine.prepare(cfg, engine.load_stim(), None)
    assert info["experiment"] == "regr_v1" and (tmp_path / "regr_v1" / "plan.jsonl").exists()


def test_delete_model_accepts_short_and_stored_name(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab import models
    from review_lab.studio import app as studio_app
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    c = TestClient(studio_app.create_studio(start_site=False))
    for name, url in (("foo", "foo"), ("bar", "local-bar")):
        (tmp_path / f"local-{name}.yaml").write_text("provider: ollama\nmodel: x\n", encoding="utf-8")
        r = c.delete(f"/api/models/{url}")
        assert r.status_code == 200, r.text
        assert not (tmp_path / f"local-{name}.yaml").exists()
    assert c.delete("/api/models/nothing-here").status_code == 400


def test_pilot_verdicts_are_labelled_and_have_no_h0_decision(tmp_path):
    from review_lab import verdicts
    out = simulate_export(tmp_path, agents=("no-ai-test",), repeats=1)     # 48 trials per cell
    for f in ("long.csv", "trials.csv"):           # keep focal slots 1-2 only: 24 trials per cell, below 40
        d = pd.read_csv(out / f)
        d[d["cluster_id"].str[-1].astype(int) <= 2].to_csv(out / f, index=False)
    res = analysis.compute("tiny", folder=tmp_path / "export")
    rows = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "tiny")
    run = [r for r in rows if r.get("verdict") not in ("Not run yet", "Descriptive")]
    assert run and all(r["verdict"] == "Pilot (descriptive only)" for r in run), {r["verdict"] for r in run}
    assert all(r["decision_H0"] == "" and r["significant"] == "" for r in run)
    gate = [r for r in rows if r["hypothesis_id"] == "AA"][0]
    assert gate["verdict"] == "Pilot (descriptive only)" and "PILOT" in gate["plain_english"]
    prim = res["tests"][res["tests"]["family"] == "primary"]
    assert (prim.loc[prim["estimate"].notna(), "lakens"] == "Pilot (descriptive only)").all()


def test_pilot_experiment_is_always_pilot(planted):
    from review_lab import verdicts
    res, _ = planted                                                 # full-size data ...
    rows = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1_pilot")   # ... but a pilot folder
    run = [r for r in rows if r.get("verdict") not in ("Not run yet", "Descriptive")]
    assert run and all(r["verdict"] == "Pilot (descriptive only)" for r in run)
    full = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1")
    assert any(r["verdict"] == "Effect" for r in full)


def test_studio_page_needs_no_internet():
    from review_lab.studio.app import STATIC
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "fonts.googleapis" not in html and "fonts.gstatic" not in html
    assert not re.search(r'<(link|script)[^>]+(href|src)="https?://', html)


def test_reasons_coding_sheet(planted):
    res, _ = planted
    rs = analysis.reasons_sheet(res["trials"])
    assert len(rs) > 0 and {"agent", "block", "reason", "auto_mentions_count", "coder1_count"} <= set(rs.columns)
    assert not rs["agent"].map(analysis.is_test_agent).any()      # real models only when they exist


# ------------------------------------------------------------------ Sheet output useful on its own (user request)
def _rec(block, cell, rooms, chosen_slot=1):
    role = next(r["role"] for r in rooms if r["slot"] == chosen_slot)
    return {"experiment": "x", "trial_id": "t1", "block": block, "cell": cell, "hypothesis_ids": ["P1a", "P1b"],
            "rooms": rooms, "chosen_slot": chosen_slot, "chosen_role": role, "model_name": "ollama-qwen2.5-3b",
            "reason": "More reviews, same rating.", "parse_ok": True}


def _room(slot, role, rating=4.0, n=100, sd=1.0954, hist="none", headline=None, name=None):
    return {"slot": slot, "role": role, "rating": rating, "n_reviews": n, "sd": sd, "hist_mode": hist,
            "headline": headline, "rating_display": "both", "hotel_name": name or f"Hotel {slot}"}


def test_results_row_is_self_explanatory():
    from review_lab import sheetdb
    rooms = [_room(1, "focal", n=10000, name="Kestrel Park"), _room(2, "filler"), _room(3, "filler"), _room(4, "filler")]
    r = sheetdb.result_row(_rec("p1_volume", "n10000", rooms), "run1", None)
    assert r["condition"] == "Focal: 4.0★ from 10,000 reviews vs 3 baseline rooms (4.0★/100)"
    assert r["chosen_hotel"] == "Kestrel Park" and r["chosen_was_focal"] is True
    assert r["focal_rating"] == "4" and r["focal_n"] == "10000" and r["chosen_n"] == "10000"
    assert r["focal_sd"] == "1.10" and r["focal_display"] == "both" and r["reason"]
    assert list(r)[:6] == ["experiment", "hypothesis_ids", "block", "cell", "condition", "model_name"]
    assert set(sheetdb.RESULT_COLUMNS) == set(r)
    aa = sheetdb.result_row(_rec("aa_control", "aa", [_room(i, "focal" if i == 1 else "filler") for i in range(1, 5)], 3), "r", None)
    assert aa["condition"].startswith("Control: 4 identical rooms") and aa["chosen_was_focal"] is False
    pair = [_room(1, "focal_A", 4.7, 50, 0.7, "bars_counts", "count5"), _room(2, "focal_B", 4.2, 1200, 1.18, "bars_counts", "count5"),
            _room(3, "filler", hist="bars_counts", headline="count5"), _room(4, "filler", hist="bars_counts", headline="count5")]
    p = sheetdb.result_row(_rec("p4_composite", "labels_count", pair, 2), "r", None)["condition"]
    assert p.startswith("Pair: A 4.7★/50") and "B 4.2★/1,200" in p and "N guests rated it 5★" in p


def test_verdicts_end_with_a_conclusion(planted):
    from review_lab import verdicts
    res, _ = planted
    rows = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1")
    assert verdicts.VERDICT_COLUMNS[-1] == "conclusion"
    assert all(r["conclusion"] for r in rows)
    by = {(r["hypothesis_id"], r["arm"]): r["conclusion"] for r in rows}
    p2b = by[("P2b", "no-ai-test__text__low")]
    assert p2b.startswith("SUPPORTED: agents picked the 5.0★ room") and "vs 25% expected" in p2b and "q<.001" in p2b
    assert by[("P1a", analysis.POOLED)].startswith(("NOT SUPPORTED (equivalent)", "INCONCLUSIVE"))
    assert by[("AA", "no-ai-test__text__low")].startswith("GATE PASSED")
    pil = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1_pilot")
    assert all(r["conclusion"].startswith(("PILOT ONLY", "NOT RUN", "DESCRIPTIVE")) for r in pil)


def test_summary_tab(planted, tmp_path):
    from review_lab import sheetdb, verdicts
    res, _ = planted
    hyps = verdicts.default_hypotheses()
    rows = verdicts.build_rows(res, hyps, {}, "main_v1")
    p, srows, cols = verdicts.write_summary(res, rows, hyps, tmp_path)
    assert p.name == "00_summary.csv" and p.exists()
    assert cols[-1] == "conclusion" and cols[:len(sheetdb.SUMMARY_BASE_COLUMNS)] == sheetdb.SUMMARY_BASE_COLUMNS
    assert {"fake-a", "fake-b", "no-ai-test"} <= set(cols)              # one column per model
    ov = srows[0]
    assert ov["hypothesis_id"] == "OVERALL" and "gate PASSED for 2 of 2" in ov["question"] and "primary:" in ov["question"]
    ids = [r["hypothesis_id"] for r in srows]
    assert ids.count("P1a") == 1 and "AA" in ids and "S2" in ids
    p1 = next(r for r in srows if r["hypothesis_id"] == "P1a")
    assert p1["pooled_over"].startswith("real models") and p1["conclusion"]
    gs = (__import__("review_lab").PACKAGE_DIR / "apps_script" / "Code.gs").read_text(encoding="utf-8")
    assert "'Summary': ['hypothesis_id'" in gs and "'conclusion']" in gs


# ------------------------------------------------------------------ Verifier A: margins and the recommended plan
def test_equivalence_margins_defaults_and_settings_override(planted, tmp_path):
    assert analysis.sesoi_for("P3a", "logit", True) == 0.06 and analysis.sesoi_for("P3a", "logit", False) == 0.12
    assert analysis.sesoi_for("P1b", "logit", True) == 0.13 and analysis.sesoi_for("P1b", "logit", False) == 0.26
    assert analysis.sesoi_for("P1a", "pp", True) == 2.5 and analysis.sesoi_for("P1a", "pp", False) == 5.0
    assert analysis.sesoi_for("P2b", "pp", True) == 5.0 and analysis.sesoi_for("S1", "pp", False) == 10.0
    assert analysis.sesoi_for("P3a", "logit", True, {"sesoi_P3a": "0.1 / 0.2"}) == 0.1
    assert analysis.sesoi_for("P1a", "pp", False, {"sesoi_P1a": "3"}) == 6.0          # per model = double
    res, folder = planted
    t = res["tests"]
    r = t[(t["test_id"] == "P3a") & (t["family"] == "primary") & (t["scope"] == "no-ai-test__text__low")].iloc[0]
    assert r["sesoi"] == 0.12 and r["lakens"] == "Effect"          # planted 0.25 is no longer "negligible"
    other = analysis.compute("s", {"sesoi_P1a": "1 / 2"}, folder / "export")["tests"]
    assert set(other.loc[(other["test_id"] == "P1a") & (other["scope"] == analysis.POOLED), "sesoi"]) == {1.0}
    from review_lab import sheetdb
    keys = {k for k, _, _ in sheetdb.DEFAULT_SETTINGS}
    assert {"sesoi_P1a", "sesoi_P1b", "sesoi_P3a", "lean_repeats"} <= keys


def test_recommended_lean_plan_is_3360_per_model():
    from review_lab import sheetdb
    from review_lab.design import load_config
    from review_lab.studio import engine
    cfg = sheetdb.apply_lean(load_config(sheetdb.repo_experiment_yaml()), {"lean_repeats": "2"})
    info = engine.plan_info(cfg, engine.load_stim(), list(engine.PRIMARY_BLOCKS))
    assert info["trials"] == 3360 and info["blocks"]["aa_control"]["trials"] == 384
    full = sheetdb.apply_lean(load_config(sheetdb.repo_experiment_yaml()), {"lean_repeats": ""})
    assert engine.plan_info(full, engine.load_stim(), list(engine.PRIMARY_BLOCKS))["trials"] == 6336


# ------------------------------------------------------------------ Verifier B open issues
def test_results_workbook(planted, tmp_path, monkeypatch):
    import json as _json
    from openpyxl import load_workbook
    from review_lab import sheetdb, verdicts
    res, _ = planted
    monkeypatch.setattr(sheetdb, "RUNS_DIR", tmp_path)
    exp = tmp_path / "wb_exp"
    (exp / "analysis").mkdir(parents=True)
    (exp / "raw").mkdir()
    hyps = verdicts.default_hypotheses()
    rows = verdicts.build_rows(res, hyps, {}, "wb_exp")
    verdicts.write_summary(res, rows, hyps, exp / "analysis")
    pd.DataFrame(verdicts.round_rows(rows), columns=verdicts.VERDICT_COLUMNS).to_csv(exp / "analysis" / "verdicts.csv", index=False)
    rooms = [_room(1, "focal", n=10000), _room(2, "filler"), _room(3, "filler"), _room(4, "filler")]
    (exp / "raw" / "m__text__low.jsonl").write_text(_json.dumps(_rec("p1_volume", "n10000", rooms)) + "\n", encoding="utf-8")
    sheetdb.log_run_locally("wb_exp", {"run_id": "run_1", "experiment": "wb_exp", "status": "finished"})
    p = sheetdb.write_results_workbook("wb_exp", refresh=False)
    assert p == exp / "analysis" / "results_workbook.xlsx"
    wb = load_workbook(p)
    assert wb.sheetnames == ["README", "Summary", "Verdicts", "Results", "Runs"]
    for name in ("Summary", "Verdicts"):
        sh = wb[name]
        header = [c.value for c in sh[1]]
        assert header[-1] == "conclusion" and sh.freeze_panes == "B2"
    res_sh = wb["Results"]
    assert [c.value for c in res_sh[1]][:5] == ["experiment", "hypothesis_ids", "block", "cell", "condition"]
    assert "10,000 reviews" in res_sh.cell(row=2, column=5).value
    v = wb["Verdicts"]
    hdr = [c.value for c in v[1]]
    est = [v.cell(row=i, column=hdr.index("estimate") + 1).value for i in range(2, v.max_row + 1)]
    assert any(isinstance(x, float) for x in est)                       # numbers stay numbers
    assert wb["Runs"].max_row == 2 and wb["Summary"].cell(row=2, column=1).value == "OVERALL"


def test_verdict_numbers_are_rounded(planted):
    from review_lab import verdicts
    res, _ = planted
    rows = verdicts.round_rows(verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1"))
    for r in rows:
        if r.get("estimate") == "":
            continue
        nd = 2 if r.get("scale") in ("logit", "decades") else 1
        assert round(r["estimate"], nd) == r["estimate"]
        for k in ("p", "q_bh", "p_tost"):
            assert r[k] == "" or r[k] == "<0.001" or (isinstance(r[k], float) and round(r[k], 3) == r[k])
    assert any(r["p"] == "<0.001" for r in rows)


def test_one_experiment_name_and_no_shipped_token(tmp_path):
    from review_lab import PACKAGE_DIR, sheetdb
    from review_lab.design import load_config
    name = dict((k, v) for k, v, _ in sheetdb.DEFAULT_SETTINGS)["experiment_name"]
    assert name == load_config(sheetdb.repo_experiment_yaml())["experiment_name"] == "study_v1"
    gs = (PACKAGE_DIR / "apps_script" / "Code.gs").read_text(encoding="utf-8")
    assert "['experiment_name', 'study_v1'" in gs
    assert f"var VERSION = {sheetdb.EXPECTED_SCRIPT_VERSION};" in gs
    tabs = sheetdb.read_xlsx(sheetdb.build_workbook(tmp_path / "wb.xlsx"))
    tok = [r for r in tabs["Settings"] if r["key"] == "api_token"][0]
    assert tok["value"] == "" and "setup()" in tok["meaning"]
    assert sheetdb.script_status(sheetdb.EXPECTED_SCRIPT_VERSION)["ok"]
    bad = sheetdb.script_status(4)
    assert not bad["ok"] and "New version" in bad["message"]


def test_user_facing_examples_use_the_study_names():
    """Final verification 4: the refusal names the study's next experiment (study_v2, not the old main_v2) and
    the Add-model presets do not suggest the old 7B-12B study models."""
    import inspect
    from review_lab.studio import app, engine
    src = inspect.getsource(engine)
    assert "e.g. study_v2" in src and "main_v2" not in src
    examples = " ".join(p["example"] for p in app.PROVIDER_PRESETS.values())
    for old in ("qwen2.5:7b", "qwen2.5-7b", "llama3.1:8b", "gemma3:12b"):
        assert old not in examples
    assert app.PROVIDER_PRESETS["ollama"]["example"] == "qwen2.5:3b"


def test_realistic_range_effect_in_predicted_direction_reads_supported(planted):
    """QA fix: the RR rows had no 'direction', so a positive 3-5 star effect read 'opposite direction'."""
    from review_lab import verdicts
    res, _ = planted
    rr = res["realistic"]
    assert rr["direction"].isin(["+", "-", "0"]).all()
    rows = verdicts.build_rows(res, verdicts.default_hypotheses(), {}, "main_v1")
    p2a = [r for r in rows if r["test_id"] == "P2a_3to5" and r["arm"] == "no-ai-test__text__low"][0]
    assert p2a["direction"] == "+"
    if p2a["verdict"] == "Effect":
        assert p2a["conclusion"].startswith("SUPPORTED"), p2a["conclusion"]
    assert "opposite" not in p2a["conclusion"]


def test_studio_run_counts_trials_done_earlier_as_skipped(monkeypatch, tmp_path):
    """QA fix: a run that skips finished trials ended as '1965 of 2040'; now total drops and skipped is shown.
    Final verification 4: the test writes into tmp_path, not into the user's real runs/ folder (it left runs/x_pilot)."""
    from review_lab import sheetdb
    monkeypatch.setattr(sheetdb, "RUNS_DIR", tmp_path)
    from review_lab.studio import app as studio_app
    eng = studio_app.engine
    monkeypatch.setattr(eng, "load_cfg", lambda: {"experiment_name": "x", "blocks": []})
    monkeypatch.setattr(eng, "load_stim", lambda: None)
    monkeypatch.setattr(eng, "prepare", lambda *a, **k: {"experiment": "x_pilot", "reused": True})
    monkeypatch.setattr(eng, "plan_info", lambda *a, **k: {"blocks": {"aa_control": {"cells": {"aa": 20}}}, "n_cells": 1})

    def fake_run(exp, model, per_cell, blocks, iface, reason, retries, on_record, stop):
        for _ in range(15):
            on_record({"parse_ok": True})
        return {"planned": 15, "ran": 15, "failures": 0}
    monkeypatch.setattr(eng, "run", fake_run)
    monkeypatch.setattr(studio_app, "settings", lambda: {"push_results": "FALSE"})
    monkeypatch.setattr(sheetdb, "current_snapshot", lambda: None)
    monkeypatch.setattr(sheetdb, "log_run_locally", lambda *a, **k: None)
    monkeypatch.setattr(sheetdb, "get_db", lambda: None)
    job = studio_app.Job("t", ["aa_control"], ["m1", "m2"], "pilot", 20)
    studio_app._run_job(job, "text", "low")
    assert job.status == "finished", job.log
    assert (job.done, job.total, job.skipped) == (30, 30, 10)
    assert any("5 already done earlier (skipped)" in line for line in job.log)
    assert (tmp_path / "x_pilot" / "sheet_local_models.txt").exists()


def test_studio_favicon_and_ui_texts_match_the_code():
    """QA fixes: no favicon 404 in the console; the pilot threshold in the tooltips is the code's (40 trials);
    the Summary unit is shortened at a word; the pilot size follows the Settings tab's pilot_per_cell."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    c = TestClient(studio_app.create_studio(start_site=False))
    assert c.get("/favicon.ico").status_code == 204
    html = (studio_app.STATIC / "index.html").read_text(encoding="utf-8")
    assert "50 trials" not in html and "40 trials in a condition" in html
    assert analysis.MIN_PER_CELL == 40       # the number the tooltips quote
    assert "function shortUnit" in html and "pilot_per_cell" in html
    assert "192 per condition per model (A-A control 384)" not in html     # the default plan is lean (96)


def test_cli_sync_without_a_link_prints_a_message_not_a_traceback(tmp_path, monkeypatch, capsys):
    from review_lab import cli, sheetdb
    monkeypatch.setattr(sheetdb, "get_db", lambda: None)
    with pytest.raises(SystemExit) as e:
        cli.main(["sync"])
    assert e.value.code == 1 and "No Sheet link saved yet" in capsys.readouterr().out


def test_prepare_long_text_columns_give_no_pandas_warning():
    """QA fix: an all-empty text column (read as float NaN) made pandas 3 warn (an error in pandas 4)."""
    import warnings
    L = pd.DataFrame({"model": ["m", "m"], "n_reviews": [10, 100], "hist_mode": [np.nan, np.nan], "headline": [np.nan, "x"]})
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = analysis.prepare_long(L)
    assert list(out["hist_mode"]) == ["", ""] and list(out["headline"]) == ["", "x"]


def test_run_label_for_the_aa_gate(monkeypatch):
    """QA fix: 'This hypothesis' on AA read 'aa_control + the A-A control' / 'AA (+ A-A control)'."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    monkeypatch.setattr(studio_app, "_run_job", lambda *a, **k: None)
    monkeypatch.setitem(studio_app.JOB, "current", None)
    c = TestClient(studio_app.create_studio(start_site=False))
    r = c.post("/api/run", json={"hypothesis_id": "AA", "models": ["no-ai-test"], "mode": "pilot"}).json()
    assert r["label"] == "AA (A-A gate)" and r["blocks"] == ["aa_control"]
    monkeypatch.setitem(studio_app.JOB, "current", None)
    r = c.post("/api/run", json={"hypothesis_id": "P1a", "models": ["no-ai-test"], "mode": "pilot"}).json()
    assert r["label"] == "P1a (+ A-A control)"
    html = (studio_app.STATIC / "index.html").read_text(encoding="utf-8")
    assert "aa_control: the A-A gate only" in html


def test_studio_rough_time_matches_readme_for_the_lean_plan():
    """The Run tab's rough time for 3,360 trials x the 3 default models must match README/guide (about 16 h)."""
    from review_lab.studio import engine
    secs = [engine.seconds_per_call(m, "ollama") for m in ("qwen2.5:3b", "llama3.2:3b", "gemma3:4b")]
    assert secs == [5.0, 5.0, 7.0]          # README, "Apple M2-M4 Pro" row
    hours = sum(3360 * s * 1.03 for s in secs) / 3600     # same formula as index.html estimate()
    assert 15 <= hours <= 17.5


def test_download_results_without_data_shows_a_message_and_plan_tab_texts(tmp_path, monkeypatch):
    """Agent-1 sweep: 'Download results (.xlsx)' with no data navigated away from the Studio to a raw JSON
    error page; it now fetches first and shows the error as a toast. The Plan tab quoted the old 3-6 s per call
    placeholder, labelled the 'This hypothesis' size '+ A-A gate' even when extra blocks run (P3a also runs
    p1_volume), and computed the pilot as N x cells (wrong when N is above a cell's size). A tab opened
    from a scrolled tab kept the scroll, hiding its toolbar (Analyse, Download) under the tab bar."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    html = (studio_app.STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="dlres" href="/api/results_workbook?data=main" onclick="return dlResults(event)"' in html
    assert "async function dlResults" in html and "toast(d, true)" in html
    assert "3–6 s per call" not in html and "5–7 s per call" in html
    assert "pc * prim.n_cells" not in html and "function pilotN" in html
    assert 'if (prev && prev.id !== "p-" + t && mainEl) mainEl.scrollTop = 0' in html   # new tab opens at its top
    monkeypatch.setattr(studio_app, "RUNS_DIR", tmp_path)
    c = TestClient(studio_app.create_studio(start_site=False))
    r = c.get("/api/results_workbook?data=pilot")
    assert r.status_code == 400 and "No results yet" in r.json()["detail"]
    info = c.get("/api/plan_info", params={"hypothesis_id": "P3a"}).json()
    assert info["hypothesis_blocks"] == ["aa_control", "p3_matched", "p1_volume"]


def test_resume_line_ignores_a_stale_progress_answer():
    """Final verification 3: switching Pilot -> Full plan quickly let the older pilot answer overwrite the resume
    line ('All 20 trials of this selection are done.' under a 384-trial Full plan). Only the newest answer counts."""
    from review_lab.studio import app as studio_app
    html = (studio_app.STATIC / "index.html").read_text(encoding="utf-8")
    assert "const q = ++RESUMEQ;" in html and "if (q !== RESUMEQ || !el || !r.done) return;" in html
