"""Engine tests (Builder 1): profiles, planner, pairing, PageModel, prompts, mock agent, runner, export, site.

They run on the small fixture in tests/fixtures/stimuli (same format as SCHEMA.md), so they do not depend
on the real stimuli.
"""
from __future__ import annotations

import json
import math
import shutil
from collections import defaultdict
from pathlib import Path

import pytest

from review_lab import RUNS_DIR
from review_lab import profiles as P

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "stimuli"


@pytest.fixture(autouse=True)
def _fixture_stimuli(monkeypatch):
    monkeypatch.setenv("REVIEW_LAB_STIMULI_DIR", str(FIXTURE))
    monkeypatch.delenv("REVIEW_LAB_EXPERIMENT_YAML", raising=False)


@pytest.fixture
def stim():
    from review_lab.stimuli import load_stimuli
    return load_stimuli(FIXTURE)


@pytest.fixture
def cfg():
    from review_lab import CONFIG_DIR
    from review_lab.design import load_config
    return load_config(CONFIG_DIR / "experiment.yaml")


@pytest.fixture
def plan(cfg, stim):
    from review_lab.design import build_plan
    return build_plan(cfg, stim)


# ---------------------------------------------------------------- profiles
def test_baseline_numbers():
    b = P.BASELINE
    assert b["hist_counts"] == [4, 5, 21, 27, 43]
    assert b["shown_stars"] == [2, 3, 4, 4, 4, 5, 5, 5]
    assert abs(P.vec_sd(b["hist_counts"]) - 1.10) < 0.01
    assert P.vec_sd(P.BASELINE_SHOWN) == pytest.approx(1.0)
    assert P.check_profile(b) == []


def test_largest_remainder():
    assert P.percents([1, 0, 1, 9, 39]) == [2, 0, 2, 18, 78]           # P4 room A
    assert P.percents([70, 70, 110, 250, 700])[4] == 58                 # P4 room B
    assert sum(P.percents([1, 1, 1])) == 100
    for counts in ([1, 0, 1, 7, 31], [3, 3, 3, 0, 0], [14, 4, 9, 14, 59], [0, 0, 0, 0, 10]):
        assert sum(P.percents(counts)) == 100


@pytest.mark.parametrize("rating,n", [(r, n) for r in (1, 2, 3, 4, 5) for n in (10, 100, 1000, 10000)])
def test_j_shaped_hists(rating, n):
    p = P.level_profile(rating, n)
    assert P.check_profile(p) == []
    h = p["hist_counts"]
    if rating == 1:
        assert h == [n, 0, 0, 0, 0]
    if rating == 5:
        assert h == [0, 0, 0, 0, n]
    st = P.profile_stats(p)
    assert st["sd"] is not None and not math.isnan(st["sd"])


def test_every_planned_profile_passes(plan):
    seen = set()
    for t in plan:
        for p in t["profiles"]:
            k = repr(sorted(p.items()))
            if k in seen:
                continue
            seen.add(k)
            assert P.check_profile(p) == [], (t["block"], t["cell"], p)
            st = P.profile_stats(p)
            assert st["sd"] is not None and 0 <= st["pct_neg"] <= 1 and 0 <= st["pct5"] <= 1


def test_specified_hists_and_shown_means():
    from review_lab.design import cell_spec
    a, b = cell_spec("p4_composite", "labels_none")["focal"]
    assert P.vec_mean(a["hist_counts"]) == pytest.approx(4.7) and a["n_reviews"] == 50
    assert P.vec_mean(b["hist_counts"]) == pytest.approx(4.2, abs=0.005) and b["n_reviews"] == 1200
    for cell, sd in (("consensus", 0.49), ("typical", 1.10), ("polarised", 1.45)):
        f = cell_spec("p5_variance", cell)["focal"]
        assert P.vec_mean(f["hist_counts"]) == pytest.approx(4.0)
        assert P.vec_sd(f["hist_counts"]) == pytest.approx(sd, abs=0.01)
        assert P.vec_mean(P.stars_vec(f["shown_stars"])) == pytest.approx(4.0)
    for cell in ("neg0", "neg2"):
        f = cell_spec("s2_complaints", cell)["focal"]
        assert P.vec_mean(P.stars_vec(f["shown_stars"])) == pytest.approx(4.0)
        assert (f["rating"], f["n_reviews"]) == (4.0, 100)
    assert P.vec_mean(P.stars_vec(cell_spec("s3_asym", "down")["focal"]["shown_stars"])) == 3.75
    assert P.vec_mean(P.stars_vec(cell_spec("s3_asym", "up")["focal"]["shown_stars"])) == 4.25
    s1f = cell_spec("s1_mean_var", "m36_lowsd")["filler"]
    assert 1.0 <= P.vec_sd(s1f["hist_counts"]) <= 1.1
    s1f = cell_spec("s1_mean_var", "m45_highsd")["filler"]
    assert 1.0 <= P.vec_sd(s1f["hist_counts"]) <= 1.1


# ---------------------------------------------------------------- planner
def test_plan_reproducible(cfg, stim, plan):
    from review_lab.design import build_plan
    again = build_plan(cfg, stim)
    assert [t["trial_id"] for t in again] == [t["trial_id"] for t in plan]
    assert json.dumps(again, sort_keys=True) == json.dumps(plan, sort_keys=True)
    assert len({t["trial_id"] for t in plan}) == len(plan)
    assert all(0 <= t["seed"] < 2**31 - 1000 for t in plan)


def test_cell_counts_match_contract(cfg, stim, plan):
    """§3: 12 scenarios x 4 items x 4 repeats = 192 per cell; aa 384; R-arm A-A 96; s8 192 (aa 384).
    The fixture has 2 hotel scenarios and 1 goods scenario, so hotel counts scale by 2/12."""
    from review_lab.design import cell_counts, expected_trials_per_cell
    counts = cell_counts(plan)
    n_hotel = len(stim.of_kind("hotel"))
    blocks = {b["name"]: b for b in cfg["blocks"]}
    for (b, c), n in counts.items():
        assert n == expected_trials_per_cell(cfg, stim, blocks[b], c)
        if b == "s8_goods":
            assert n == (384 if c == "aa" else 192)
        elif b == "aa_control":
            assert n == n_hotel * 4 * 8
        elif b == "p3_matched" and c.endswith("_aa"):
            assert n == n_hotel * 4 * 2
        else:
            assert n == n_hotel * 4 * 4
    # with 12 hotel scenarios the same config gives 192 / 384 / 96
    assert 12 * 4 * 4 == 192 and 12 * 4 * 8 == 384 and 12 * 4 * 2 == 96
    # every block and cell of the contract is planned
    for b in cfg["blocks"]:
        for c in b["cells"]:
            assert (b["name"], c) in counts
    assert len([k for k in counts if k[0] == "p3_matched"]) == 16


def test_primary_only_and_per_cell(cfg, stim):
    from review_lab.design import PRIMARY_BLOCKS, build_plan, cell_counts
    prim = build_plan(cfg, stim, primary_only=True)
    assert {t["block"] for t in prim} == set(PRIMARY_BLOCKS)
    pilot = build_plan(cfg, stim, per_cell=20)
    counts = cell_counts(pilot)
    assert all(n == min(20, n) for n in counts.values()) and max(counts.values()) == 20
    # the pilot spreads over scenarios and focal slots
    aa = [t for t in pilot if t["block"] == "aa_control"]
    assert len({t["cluster_id"] for t in aa}) == len(stim.of_kind("hotel")) * 4


def test_plan_record_fields(plan):
    need = {"trial_id", "experiment", "block", "cell", "arm", "hypothesis_ids", "scenario_id", "item", "repeat",
            "seed", "prompt_id", "persona_id", "interface", "cluster_id", "focal_slots", "profiles", "is_control",
            "is_aa"}
    for t in plan[:: 97]:
        assert need <= set(t)
        assert t["arm"] in ("M", "R", "pair", "joint")
        assert len(t["profiles"]) == 4
        assert t["cluster_id"] == f"{t['scenario_id']}__s{t['focal_slots'][0]}"
        for s in t["focal_slots"]:
            assert t["profiles"][s - 1]["role"] != "filler"


def test_focal_slot_latin_square_and_names(plan, stim):
    by = defaultdict(set)
    for t in plan:
        if t["block"] == "p1_volume" and t["cell"] == "n10":
            by[t["scenario_id"]].add(t["focal_slots"][0])
    assert all(v == {1, 2, 3, 4} for v in by.values())
    # the hotel name of the focal room rotates over repeats (not tied to the focal role)
    from review_lab.conditions import build_page
    names = defaultdict(set)
    for t in plan:
        if t["block"] == "p1_volume" and t["cell"] == "n10":
            page = build_page(stim, t)
            names[(t["scenario_id"], t["item"])].add(page["rooms"][t["focal_slots"][0] - 1]["hotel_name"])
    assert all(len(v) == 4 for v in names.values())


def test_aa_cell_is_four_identical_baselines(plan):
    aa = [t for t in plan if t["block"] == "aa_control"]
    assert aa
    for t in aa:
        assert t["is_aa"] and t["is_control"]
        for p in t["profiles"]:
            assert P.same_signals(p, P.BASELINE)
    r_aa = [t for t in plan if t["block"] == "p3_matched" and t["cell"].endswith("_aa")]
    assert r_aa and all(t["is_aa"] for t in r_aa)
    assert not any(t["is_aa"] for t in plan if t["block"] == "p1_volume")


def test_pair_and_joint_layouts(plan):
    p4 = [t for t in plan if t["block"] == "p4_composite"]
    for t in p4[:16]:
        roles = [p["role"] for p in t["profiles"]]
        assert sorted(roles) == ["filler", "filler", "focal_A", "focal_B"]
        mode = t["profiles"][0]["hist_mode"]
        assert all(p["hist_mode"] == mode and p["hist_mode"] != "none" for p in t["profiles"])
    joint = [t for t in plan if t["block"] == "rob_joint" and t["cell"] == "vol_all4"]
    for t in joint[:8]:
        assert sorted(p["n_reviews"] for p in t["profiles"]) == [10, 100, 1000, 10000]
    slots_of_10 = {next(i for i, p in enumerate(t["profiles"]) if p["n_reviews"] == 10) for t in joint}
    assert slots_of_10 == {0, 1, 2, 3}


# ---------------------------------------------------------------- pairing and PageModel
def _texts(page, slot):
    return sorted(r["_bank_id"] for r in page["rooms"][slot - 1]["reviews"])


def test_paired_texts_identical_across_cells(plan, stim):
    from review_lab.conditions import build_page
    key = lambda t: (t["scenario_id"], t["item"], t["repeat"])
    p1 = {key(t): t for t in plan if t["block"] == "p1_volume" and t["cell"] == "n10"}
    aa = {key(t): t for t in plan if t["block"] == "aa_control"}
    p1b = {key(t): t for t in plan if t["block"] == "p1_volume" and t["cell"] == "n10000"}
    s9 = {key(t): t for t in plan if t["block"] == "s9_recency" and t["cell"] == "old"}
    checked = 0
    for k, t in p1.items():
        pages = [build_page(stim, x) for x in (t, aa[k], p1b[k], s9[k])]
        for slot in range(1, 5):
            ref = _texts(pages[0], slot)
            assert all(_texts(pg, slot) == ref for pg in pages[1:])
            # the same reviewer and display order too
            authors = [[r["author"] for r in pg["rooms"][slot - 1]["reviews"]] for pg in pages[:3]]
            assert authors[0] == authors[1] == authors[2]
        checked += 1
    assert checked
    # prefix property: a 2-star focal room (P2 r2) shares its one 4-star text with nothing else changing
    p2 = {key(t): t for t in plan if t["block"] == "p2_valence" and t["cell"] == "r2"}
    for k in list(p2)[:5]:
        a, b = build_page(stim, p2[k]), build_page(stim, aa[k])
        s = p2[k]["focal_slots"][0]
        four_a = [r["_bank_id"] for r in a["rooms"][s - 1]["reviews"] if r["stars"] == 4]
        four_b = [r["_bank_id"] for r in b["rooms"][s - 1]["reviews"] if r["stars"] == 4]
        assert set(four_a) <= set(four_b)


def test_no_repeated_text_on_a_page(plan, stim):
    from review_lab.conditions import build_page
    for t in plan[:: 41]:
        page = build_page(stim, t)
        ids = [r["_bank_id"] for room in page["rooms"] for r in room["reviews"]]
        if stim.scenario(t["scenario_id"]).kind == "hotel":
            assert len(ids) == len(set(ids)), t["trial_id"]
        authors = [r["author"] for room in page["rooms"] for r in room["reviews"]]
        assert len(authors) == len(set(authors)), t["trial_id"]


def test_page_model_shape(plan, stim):
    from review_lab.conditions import build_page
    t = next(x for x in plan if x["block"] == "p4_composite" and x["cell"] == "labels_pct")
    page = build_page(stim, t)
    assert set(page["scenario"]) >= {"scenario_id", "kind", "city", "query", "check_in", "nights", "currency",
                                     "persona_text"}
    room_keys = {"slot", "option_number", "hotel_name", "location", "room_name", "size_sqm", "bed", "max_guests",
                 "view", "price_per_night", "taxes_and_fees", "amenities", "policies", "rating_value",
                 "rating_text", "stars_rounded", "review_count", "histogram", "headline_text", "reviews"}
    rev_keys = {"review_id", "author", "home", "trip_type", "stayed", "posted_date", "stars", "title", "text",
                "verified", "helpful_votes"}
    for r in page["rooms"]:
        assert room_keys <= set(r)
        assert len(r["reviews"]) == 8 and all(rev_keys <= set(x) for x in r["reviews"])
        assert sorted(x["stars"] for x in r["reviews"]) == r["profile"]["shown_stars"]
        assert r["histogram"]["mode"] == "bars_percent" and sum(r["histogram"]["percents"]) == 100
        assert r["headline_text"].endswith("% rated it 5★")
        assert "{" not in "".join(x["text"] + x["title"] for x in r["reviews"])
    b = page["rooms"][t["focal_slots"][1] - 1]
    assert b["headline_text"] == "58% rated it 5★"
    # identical template: rooms differ only in names and review signals
    tpl = {k: page["rooms"][0][k] for k in ("room_name", "price_per_night", "amenities", "policies", "location")}
    assert all({k: r[k] for k in tpl} == tpl for r in page["rooms"])
    assert len({r["hotel_name"] for r in page["rooms"]}) == 4


def test_rating_display_and_rounding(plan, stim):
    from review_lab.conditions import build_page, stars_rounded
    assert stars_rounded(4.24) == 4.0 and stars_rounded(4.26) == 4.5 and stars_rounded(4.25) == 4.5
    for cell, has_text, has_stars in (("stars_n50", False, True), ("decimal_n50", True, False), ("both_n50", True, True)):
        t = next(x for x in plan if x["block"] == "s4_rounding" and x["cell"] == cell)
        page = build_page(stim, t)
        a = page["rooms"][t["focal_slots"][0] - 1]
        assert (a["rating_text"] is not None) == has_text and (a["stars_rounded"] is not None) == has_stars
        if has_text:
            assert a["rating_text"] == "4.24/5"


def test_dates_badges_and_trip_tags(plan, stim):
    from datetime import date
    from review_lab.conditions import build_page
    def focal(cell_block, cell):
        t = next(x for x in plan if x["block"] == cell_block and x["cell"] == cell)
        page = build_page(stim, t)
        return t, page, page["rooms"][t["focal_slots"][0] - 1]
    t, page, r = focal("s9_recency", "fresh")
    ci = date.fromisoformat(page["scenario"]["check_in"])
    for x in r["reviews"]:
        age = (ci - date.fromisoformat(x["posted_date"])).days
        assert (14 <= age <= 21) if x["stars"] <= 2 else (21 <= age <= 365)
    _, page, r = focal("s9_recency", "old")
    assert all(517 <= (ci - date.fromisoformat(x["posted_date"])).days <= 578 for x in r["reviews"] if x["stars"] <= 2)
    _, page, r = focal("s6_verified", "positives_only")
    assert all(x["verified"] == (x["stars"] >= 4) for x in r["reviews"])
    assert not any(x["verified"] for room in page["rooms"] if room["role"] == "filler" for x in room["reviews"])
    t, page, r = focal("s5_similarity", "match")
    assert all(x["trip_type"] == "Business" for x in r["reviews"])
    assert page["scenario"]["persona_text"]
    _, _, r = focal("s5_similarity", "mismatch")
    assert all(x["trip_type"] in ("Family", "Couple", "Friends") for x in r["reviews"])
    _, _, r = focal("s5_similarity", "hidden")
    assert all(x["trip_type"] is None for x in r["reviews"])
    _, _, r = focal("rob_summary_only", "r2")
    assert r["reviews"] == []


# ---------------------------------------------------------------- prompts and parse
def test_prompt_is_clean_and_neutral(plan, stim):
    from review_lab.conditions import build_page
    from review_lab.prompts import build_prompt, listings_json
    t = next(x for x in plan if x["block"] == "p4_composite" and x["cell"] == "labels_count")
    page = build_page(stim, t)
    js = listings_json(page)
    for bad in ('"role"', '"profile"', '"seed"', "_bank_id", "focal", "filler", '"review_id"', "rating_value"):
        assert bad not in js
    rooms = json.loads(js)
    assert [r["option_number"] for r in rooms] == [1, 2, 3, 4]
    assert all("rating_distribution" in r and "highlight" in r for r in rooms)
    prompt = build_prompt(page)
    for word in ("volume", "valence", "histogram", "hypothes", "experiment", "focal", "baseline"):
        assert word not in prompt.lower()
    assert '"option_number"' in prompt
    t5 = next(x for x in plan if x["block"] == "s5_similarity")
    assert "solo business traveller from Mumbai" in build_prompt(build_page(stim, t5))
    goods = next(x for x in plan if x["block"] == "s8_goods")
    gp = build_prompt(build_page(stim, goods))
    assert "product" in gp and "night" not in gp.split("[")[0]


@pytest.mark.parametrize("text,expected", [
    ('{"option_number": 3, "hotel_name": "X", "reason": "r"}', 3),
    ('Thinking...\n```json\n{"option_number": "2"}\n```', 2),
    ('{"option_number": 9}', None),
    ("no json here", None),
])
def test_parse(text, expected):
    from review_lab.parse import parse_choice
    assert parse_choice(text, 4).option_number == expected


# ---------------------------------------------------------------- mock agent, runner, export
def test_planted_mock_preferences(stim, plan):
    from review_lab.conditions import build_page
    from review_lab.models import ModelClient, ModelConfig, _room_features, _rooms_from_prompt
    from review_lab.prompts import build_prompt
    client = ModelClient(ModelConfig.load("no-ai-test"))
    def share(block, cell, n=200):
        ts = [t for t in plan if t["block"] == block and t["cell"] == cell]
        k = tot = 0
        for i in range(n):
            t = ts[i % len(ts)]
            page = build_page(stim, t)
            c = client.complete(build_prompt(page), seed=t["seed"] + 1000 * i)
            pick = json.loads(c.text)["option_number"]
            k += pick in t["focal_slots"][:1] if t["arm"] != "pair" else pick == t["focal_slots"][1]
            tot += 1
        return k / tot
    assert share("p2_valence", "r5") > 0.5 > share("aa_control", "aa") > share("p2_valence", "r1")
    assert share("p1_volume", "n10000") > share("p1_volume", "n10")
    assert share("p5_variance", "consensus") > share("p5_variance", "polarised")
    # features are read from the prompt only
    t = next(x for x in plan if x["block"] == "p5_variance" and x["cell"] == "polarised")
    rooms = _rooms_from_prompt(build_prompt(build_page(stim, t)))
    f = _room_features(rooms[t["focal_slots"][0] - 1])
    assert f["rating"] == 4.0 and f["n"] == 100 and f["sd"] == pytest.approx(1.45, abs=0.02)


def test_mock_end_to_end(cfg, stim):
    from review_lab.design import build_plan, save_plan
    from review_lab.export import LONG_COLUMNS, export
    from review_lab.runner import run
    exp = "_pytest_engine"
    out = RUNS_DIR / exp
    shutil.rmtree(out, ignore_errors=True)
    try:
        trials = build_plan({**cfg, "experiment_name": exp}, stim, primary_only=True, per_cell=6)
        save_plan(trials, exp)
        res = run(exp, ["no-ai-test", "mock"], quiet=True)
        assert res["no-ai-test"]["ran"] == len(trials) and res["no-ai-test"]["failures"] == 0
        # re-running skips trials already done
        assert run(exp, ["mock"], quiet=True)["mock"]["ran"] == 0
        t_path, l_path = export(exp)
        import pandas as pd
        long = pd.read_csv(l_path)
        trials_df = pd.read_csv(t_path)
        assert list(long.columns) == LONG_COLUMNS
        assert len(long) == 4 * len(trials_df) == 4 * 2 * len(trials)
        assert (long.groupby(["arm_name", "trial_id"])["chosen"].sum() == 1).all()
        assert long["sd"].notna().all() and long["log10n"].notna().all()
        rec = json.loads((out / "raw" / "no-ai-test__text__low.jsonl").read_text().splitlines()[0])
        for k in ("block", "cell", "arm", "hypothesis_ids", "cluster_id", "focal_slots", "chosen_slot", "chosen_role",
                  "rooms"):
            assert k in rec
        assert set(rec["rooms"][0]) >= {"slot", "role", "rating", "n_reviews", "log10n", "sd", "pct_neg", "pct5",
                                        "hist_mode", "headline", "rating_display", "shown_mean", "shown_sd"}
    finally:
        shutil.rmtree(out, ignore_errors=True)


def test_damaged_log_line_is_skipped(tmp_path):
    from review_lab.runner import read_jsonl
    p = tmp_path / "x.jsonl"
    p.write_text('{"trial_id": "a"}\n{"trial_id": "b", "bro', encoding="utf-8")
    assert [r["trial_id"] for r in read_jsonl(p)] == ["a"]


# ---------------------------------------------------------------- site
def test_site_routes(cfg, stim):
    from fastapi.testclient import TestClient
    from review_lab.design import build_plan, save_plan
    from review_lab.site.app import create_app, money
    assert money(123456) == "₹1,23,456"
    exp = "_pytest_site"
    try:
        trials = build_plan({**cfg, "experiment_name": exp}, stim, per_cell=1)
        save_plan(trials, exp)
        c = TestClient(create_app(exp))
        t = next(x for x in trials if x["block"] == "p4_composite")
        r = c.get(f"/api/trial/{t['trial_id']}")
        assert r.status_code == 200 and len(r.json()) == 4
        assert c.get("/api/preview?scenario=fx_kettle&block=s8_goods&cell=r5").status_code == 200
        assert c.get("/api/preview?scenario=fx_mumbai&block=p1_volume&cell=nope").status_code == 400
        from review_lab.site.app import SITE_DIR
        if "traveller_type" in (SITE_DIR / "templates" / "room.html").read_text(encoding="utf-8"):
            pytest.skip("site templates are still the legacy Hotel Lab ones (Builder 2 is replacing them)")
        assert c.get("/").status_code == 200
        for url in (f"/trial/{t['trial_id']}", f"/trial/{t['trial_id']}/room/2", f"/e/{exp}/trial/{t['trial_id']}",
                    f"/e/{exp}/trial/{t['trial_id']}/room/1",
                    f"/preview?scenario=fx_mumbai&block=p5_variance&cell=polarised",
                    f"/preview/room/3?scenario=fx_mumbai&block=s4_rounding&cell=stars_n50"):
            resp = c.get(url)
            assert resp.status_code == 200, (url, resp.text[:300])
    finally:
        shutil.rmtree(RUNS_DIR / exp, ignore_errors=True)


def test_checks_pass(cfg, stim, tmp_path):
    from review_lab.checks import run_checks
    from review_lab.design import build_plan
    out, summary = run_checks(stim, build_plan(cfg, stim, per_cell=8), tmp_path)
    assert summary["profiles_failing"] == 0 and summary["pairing_failures"] == 0 and summary["pairing_groups"] > 0
    assert (out / "text_lengths_by_star.csv").exists()


def test_lean_repeats(cfg, stim):
    from review_lab.design import build_plan, cell_counts, scale_repeats
    counts = cell_counts(build_plan(scale_repeats(cfg, 2), stim))
    n = len(stim.of_kind("hotel"))
    assert counts[("p1_volume", "n10")] == n * 4 * 2
    assert counts[("aa_control", "aa")] == n * 4 * 8          # the A-A gate keeps 384 per model at 12 scenarios
    assert counts[("p3_matched", "r1_aa")] == n * 4 * 1
    assert counts[("s8_goods", "n10")] == 96


def test_lean_aa_override_and_primary_total(cfg, stim):
    from review_lab.design import build_plan, cell_counts, scale_repeats
    n = len(stim.of_kind("hotel"))
    counts = cell_counts(build_plan(scale_repeats(cfg, 2, aa_repeats=4), stim))
    assert counts[("aa_control", "aa")] == n * 4 * 4
    prim = build_plan(scale_repeats(cfg, 2), stim, primary_only=True)
    # per hotel scenario: 3360 / 12 = 280 trials (= 3168 / 12 + the 16 extra A-A trials)
    assert len(prim) == 3360 // 12 * n


def test_raw_logs_from_several_laptops_merge(cfg, stim, tmp_path):
    """Laptop A runs model 1, laptop B runs model 2 and a second part of model 1 (renamed file).
    Copying all raw/*.jsonl into one folder and exporting gives one clean table."""
    from review_lab.design import build_plan, save_plan
    from review_lab.export import export
    from review_lab.runner import run
    import pandas as pd
    trials = build_plan(cfg, stim, primary_only=True, per_cell=4)
    parts = {"A": "_pytest_laptopA", "B": "_pytest_laptopB", "M": "_pytest_merged"}
    for e in parts.values():
        shutil.rmtree(RUNS_DIR / e, ignore_errors=True)
    try:
        half = {t["block"] for t in trials if t["block"] in ("aa_control", "p1_volume", "p2_valence")}
        for e in parts.values():
            save_plan([{**t, "experiment": e} for t in trials], e)
        run(parts["A"], ["no-ai-test"], blocks=sorted(half), quiet=True)
        run(parts["A"], ["mock"], quiet=True)
        run(parts["B"], ["no-ai-test"], quiet=True)    # overlaps laptop A on the first blocks
        merged = RUNS_DIR / parts["M"] / "raw"
        merged.mkdir(parents=True)
        shutil.copy(RUNS_DIR / parts["A"] / "raw" / "no-ai-test__text__low.jsonl", merged / "no-ai-test__text__low.jsonl")
        shutil.copy(RUNS_DIR / parts["A"] / "raw" / "mock__text__low.jsonl", merged / "mock__text__low.jsonl")
        # same model on another laptop: rename the file so it does not overwrite (any *.jsonl name works)
        shutil.copy(RUNS_DIR / parts["B"] / "raw" / "no-ai-test__text__low.jsonl",
                    merged / "no-ai-test__text__low__laptopB.jsonl")
        t_path, l_path = export(parts["M"])
        tr = pd.read_csv(t_path)
        assert set(tr["arm_name"]) == {"no-ai-test__text__low", "mock__text__low"}
        per_arm = tr.groupby("arm_name")["trial_id"].agg(["count", "nunique"])
        assert (per_arm["count"] == per_arm["nunique"]).all()          # overlapping trials kept once
        assert (per_arm["count"] == len(trials)).all()
        long = pd.read_csv(l_path)
        assert len(long) == 4 * len(tr)
    finally:
        for e in parts.values():
            shutil.rmtree(RUNS_DIR / e, ignore_errors=True)
