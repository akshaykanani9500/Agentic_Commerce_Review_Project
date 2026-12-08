"""Builder 2 tests: stimulus content (review banks, reviewer pool, scenarios).

These read the YAML files directly (format: review_lab/stimuli/SCHEMA.md), so they do not depend on the
loader's API. One test also runs the loader's `validate` if it is available.
"""
from __future__ import annotations

import itertools
import re
from collections import Counter
from pathlib import Path
from statistics import mean, pstdev

import pytest
import yaml

STIM = Path(__file__).resolve().parents[1] / "stimuli"
SCEN_DIR = STIM / "scenarios"
PLACEHOLDERS = {"city", "landmark", "area"}
TRIP_TYPES = {"Business", "Couple", "Family", "Solo", "Friends"}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿️]")
TRIP_CUES = re.compile(r"\b(we|us|our|colleagues?|kids?|children|wife|husband|meetings?|honeymoon|"
                       r"boyfriend|girlfriend)\b", re.I)


def _load(p: Path):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def hotel_bank():
    return _load(STIM / "review_bank.yaml")


@pytest.fixture(scope="module")
def goods_bank():
    return _load(STIM / "review_bank_goods.yaml")


@pytest.fixture(scope="module")
def scenarios():
    return {p.stem: _load(p) for p in sorted(SCEN_DIR.glob("*.yaml"))}


def _by_star(bank):
    out = {s: [] for s in range(1, 6)}
    for r in bank["reviews"]:
        out[int(r["stars"])].append(r)
    return out


BANKS = [("review_bank.yaml", 40, "hotel"), ("review_bank_goods.yaml", 25, "product")]


@pytest.mark.parametrize("fname,min_per_star,kind", BANKS)
def test_bank_sizes_and_fields(fname, min_per_star, kind):
    bank = _load(STIM / fname)
    assert bank["kind"] == kind
    topics = set(bank["topics"])
    groups = _by_star(bank)
    for s, rs in groups.items():
        assert len(rs) >= min_per_star, f"{fname}: only {len(rs)} reviews at {s} stars"
    ids = [r["review_id"] for r in bank["reviews"]]
    assert len(ids) == len(set(ids)), "duplicate review_id"
    for r in bank["reviews"]:
        for k in ("review_id", "stars", "title", "text", "topics", "word_count"):
            assert k in r, f"{r.get('review_id')}: missing {k}"
        assert r["review_id"].startswith(("h" if kind == "hotel" else "k") + str(r["stars"]) + "_")
        assert 1 <= len(r["topics"]) <= 5 and set(r["topics"]) <= topics, r["review_id"]
        assert r["word_count"] == len(r["text"].split()), f"{r['review_id']}: word_count is stale"
        assert 20 <= r["word_count"] <= 95, f"{r['review_id']}: {r['word_count']} words"
        assert not EMOJI.search(r["text"] + r["title"]), f"{r['review_id']}: emoji"


@pytest.mark.parametrize("fname,min_per_star,kind", BANKS)
def test_length_balanced_across_stars(fname, min_per_star, kind):
    groups = _by_star(_load(STIM / fname))
    means = {s: mean(r["word_count"] for r in rs) for s, rs in groups.items()}
    sds = {s: pstdev([r["word_count"] for r in rs]) for s, rs in groups.items()}
    grand = mean(means.values())
    for s, m in means.items():
        assert abs(m - grand) / grand <= 0.10, f"{fname}: {s}-star mean {m:.1f} vs grand {grand:.1f}"
    assert max(sds.values()) / min(sds.values()) <= 1.5, f"{fname}: SDs too different {sds}"
    if kind == "hotel":
        allw = [r["word_count"] for rs in groups.values() for r in rs]
        assert min(allw) >= 24 and max(allw) <= 90


@pytest.mark.parametrize("fname,min_per_star,kind", BANKS)
def test_no_duplicate_or_near_duplicate_texts(fname, min_per_star, kind):
    bank = _load(STIM / fname)
    texts = [r["text"].strip().lower() for r in bank["reviews"]]
    assert len(texts) == len(set(texts)), "exact duplicate review text"
    titles = [r["title"].strip().lower() for r in bank["reviews"]]
    dups = [t for t, c in Counter(titles).items() if c > 1]
    assert not dups, f"duplicate titles {dups}"

    def shingles(t, k=3):
        w = re.findall(r"[a-z']+", t)
        return {tuple(w[i:i + k]) for i in range(len(w) - k + 1)}

    sh = [shingles(t) for t in texts]
    for i, j in itertools.combinations(range(len(sh)), 2):
        jac = len(sh[i] & sh[j]) / max(1, len(sh[i] | sh[j]))
        assert jac < 0.5, f"near-duplicates: {bank['reviews'][i]['review_id']} {bank['reviews'][j]['review_id']}"


def test_hotel_texts_are_trip_type_neutral(hotel_bank):
    bad = [r["review_id"] for r in hotel_bank["reviews"] if TRIP_CUES.search(r["text"] + " " + r["title"])]
    assert not bad, f"trip-type cues in {bad}"


def test_placeholders_only_known_names(hotel_bank, goods_bank):
    for r in hotel_bank["reviews"]:
        assert set(re.findall(r"\{(\w+)\}", r["text"] + r["title"])) <= PLACEHOLDERS, r["review_id"]
    for r in goods_bank["reviews"]:
        assert "{" not in r["text"] + r["title"], r["review_id"]


def test_star_text_agreement_spot_checks(hotel_bank):
    """Cheap lexical check: very negative words never in 4-5 star, strong praise never in 1-2 star."""
    neg = re.compile(r"\b(avoid|terrible|worst|filthy|disgusting|never again|waste of money)\b", re.I)
    pos = re.compile(r"\b(excellent|superb|faultless|perfect|amazing|ten on ten)\b", re.I)
    for r in hotel_bank["reviews"]:
        t = r["title"] + " " + r["text"]
        if r["stars"] >= 4:
            assert not neg.search(t), f"{r['review_id']} reads negative"
        if r["stars"] <= 2:
            assert not pos.search(t), f"{r['review_id']} reads too positive"


def test_three_star_reviews_are_mixed(hotel_bank):
    """Every 3-star text has at least one praise cue and at least one complaint cue."""
    pos = re.compile(r"\b(good|nice|fine|okay|ok|decent|clean|comfortable|helpful|friendly|polite|tasty|"
                     r"quick|convenient|excellent|smooth|reasonable|fair|not bad|fixed|alright|liked|helped|works?)\b", re.I)
    neg = re.compile(r"\b(but|though|however|not|no|slow|noisy|noise|dust\w*|stain\w*|weak|old|small|"
                     r"problem|issues?|letdown|overpriced|average|limited|patchy|cold|dated|tired|confused|badly)\b", re.I)
    for r in _by_star(hotel_bank)[3]:
        assert pos.search(r["text"]) and neg.search(r["text"]), f"{r['review_id']} does not read as mixed"


def test_reviewers_pool():
    d = _load(STIM / "reviewers.yaml")
    assert set(d["trip_types"]) == TRIP_TYPES
    rv = d["reviewers"]
    assert len(rv) >= 32
    ids = [r["reviewer_id"] for r in rv]
    assert len(ids) == len(set(ids))
    for r in rv:
        for k in ("reviewer_id", "author", "home", "country", "domestic", "trip_type"):
            assert k in r, r
        assert r["trip_type"] in TRIP_TYPES
        assert r["home"].endswith(r["country"])
        assert r["domestic"] == (r["country"] == "India")
    dom = sum(r["domestic"] for r in rv)
    assert 0.4 * len(rv) <= dom <= 0.85 * len(rv), "want a mix of Indian and international guests"
    assert Counter(r["trip_type"] for r in rv).most_common()[-1][1] >= 5


REQ_TOP = ("scenario_id", "kind", "title", "city", "query", "trip_purpose", "check_in", "nights", "currency",
           "review_bank", "placeholders", "hotel_names", "room_template")
REQ_ROOM = ("room_name", "location", "size_sqm", "bed", "max_guests", "view", "price_per_night",
            "taxes_and_fees", "amenities", "policies")


def test_scenario_set(scenarios):
    kinds = Counter(s["kind"] for s in scenarios.values())
    assert kinds["hotel"] == 12 and kinds["product"] >= 1
    purposes = Counter(s["trip_purpose"] for s in scenarios.values() if s["kind"] == "hotel")
    assert set(purposes) == TRIP_TYPES
    cities = {s["city"] for s in scenarios.values() if s["kind"] == "hotel"}
    assert len(cities) == 12
    names = [n for s in scenarios.values() for n in s["hotel_names"]]
    assert len(names) == len(set(names)), "hotel names must be unique across scenarios"


@pytest.mark.parametrize("path", sorted(SCEN_DIR.glob("*.yaml")), ids=lambda p: p.stem)
def test_scenario_fields(path):
    s = _load(path)
    for k in REQ_TOP:
        assert k in s, f"{path.name}: missing {k}"
    assert s["scenario_id"] == path.stem
    assert (STIM / s["review_bank"]).exists()
    assert len(s["hotel_names"]) == 4 and len(set(s["hotel_names"])) == 4
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s["check_in"]))
    rt = s["room_template"]
    for k in REQ_ROOM:
        assert k in rt, f"{path.name}: room_template missing {k}"
    assert rt["price_per_night"] > 0 and isinstance(rt["amenities"], list) and isinstance(rt["policies"], dict)
    q = s["query"].lower()
    assert not re.search(r"\b(best|top|highly rated|well reviewed|cheap|cheapest|luxury)\b", q), "query not neutral"
    if s["kind"] == "hotel":
        assert s["trip_purpose"] in TRIP_TYPES
        assert s["nights"] >= 1
        assert set(s["placeholders"]) >= PLACEHOLDERS
        assert all(str(v).strip() for v in s["placeholders"].values())
        for k in ("size_sqm", "bed", "max_guests", "view"):
            assert rt[k], f"{path.name}: hotel room_template.{k} empty"


def _resolve(text: str, ph: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(ph[m.group(1)]), text)


def test_placeholders_resolve_in_every_scenario(scenarios):
    for sid, s in scenarios.items():
        bank = _load(STIM / s["review_bank"])
        for r in bank["reviews"]:
            out = _resolve(r["title"], s["placeholders"]) + " " + _resolve(r["text"], s["placeholders"])
            assert "{" not in out and "}" not in out, f"{sid}/{r['review_id']}"


def test_loader_validate_if_available():
    stimuli = pytest.importorskip("review_lab.stimuli")
    if not hasattr(stimuli, "validate_all") or not hasattr(stimuli, "load_scenarios"):
        pytest.skip("loader API not available")
    try:
        scs = stimuli.load_scenarios(source="yaml")
    except TypeError:
        scs = stimuli.load_scenarios()
    try:
        rep = stimuli.validate_all(scs)
    except TypeError:
        pytest.skip("validate_all has a different signature")
    assert getattr(rep, "ok", True), getattr(rep, "errors", rep)


# ---------------- site templates (Builder 2) ----------------
FOOTER = "fictional site used for research"


def _render(template: str, path: str, **ctx):
    from types import SimpleNamespace
    from fastapi.templating import Jinja2Templates
    from review_lab.site.app import SITE_DIR, money
    tpl = Jinja2Templates(directory=str(SITE_DIR / "templates"))
    tpl.env.globals["money"] = money
    req = SimpleNamespace(url=SimpleNamespace(path=path))
    return tpl.env.get_template(template).render(request=req, **ctx)


def _preview_page():
    conditions = pytest.importorskip("review_lab.conditions")
    stimuli = pytest.importorskip("review_lab.stimuli")
    st = stimuli.load_stimuli()
    return conditions.build_page(st, conditions.preview_trial("mumbai_bkc_business", "aa_control", "aa", 0, 0))


@pytest.mark.parametrize("path,shown", [
    ("/trial/t1", False), ("/trial/t1/room/2", False), ("/e/exp/trial/t1", False),
    ("/e/exp/trial/t1/room/1", False), ("/preview", True), ("/preview/room/1", True)])
def test_research_footer_hidden_on_agent_pages(path, shown):
    page = _preview_page()
    if "/room/" in path:
        html = _render("room.html", path, view=page, page=page, r=page["rooms"][0], room=page["rooms"][0],
                       back_url="/")
    else:
        html = _render("results.html", path, view=page, page=page, room_url=lambda r: f"/x/{r['slot']}")
    assert (FOOTER in html) == shown


def test_home_and_preview_show_footer_via_app():
    from fastapi.testclient import TestClient
    from review_lab.site.app import create_app
    c = TestClient(create_app())
    assert FOOTER in c.get("/").text
    r = c.get("/preview", params={"scenario": "mumbai_bkc_business", "block": "aa_control", "cell": "aa"})
    assert r.status_code == 200 and FOOTER in r.text


def test_trial_page_never_renders_internal_fields():
    page = _preview_page()
    html = _render("room.html", "/trial/t1/room/1", view=page, page=page, r=page["rooms"][0],
                   room=page["rooms"][0], back_url="/")
    for bad in ("focal", "filler", "_bank_id", "rating_value"):
        assert bad not in html
