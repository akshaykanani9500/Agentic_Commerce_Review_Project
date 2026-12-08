"""Profiles + scenario -> PageModel (contract §2.3): exactly what the site renders and what a text-mode
agent receives. The same page feeds the text prompt, the website and the screenshots.

Pairing rule (contract §2.2): review texts, reviewer identities, dates, helpful votes and display order
are drawn with seeds from (scenario, item, repeat, slot, star, k) and NEVER from the cell. So wherever
a room shows the same star vector in two cells it shows the very same reviews; where a cell adds one
more 4-star review, the first ones stay the same (prefix property).
"""
from __future__ import annotations

import hashlib
import math
import random
from datetime import date, timedelta
from typing import Any, Optional

from review_lab import CONFIG_DIR
from review_lab import profiles as P
from review_lab.design import stable_seed

DEFAULT_DATES = {"random_days": [21, 365], "fresh_days": [14, 21], "old_days": [517, 578],
                 "stay_before_post_days": [1, 14]}
DEFAULT_PERSONA = {"match_trip_types": ["Business"], "mismatch_trip_types": ["Family", "Couple", "Friends"]}
TEMPLATE_FIELDS = ("room_name", "location", "size_sqm", "bed", "max_guests", "view", "price_per_night",
                   "taxes_and_fees", "amenities", "policies")


def stars_rounded(rating: float) -> float:
    """Nearest half star, halves rounded UP (4.25 -> 4.5; 4.24 -> 4.0; 4.26 -> 4.5)."""
    return math.floor(float(rating) * 2 + 0.5) / 2


def rating_str(rating: float) -> str:
    r = float(rating)
    return f"{r:.1f}" if abs(round(r, 1) - r) < 1e-9 else f"{r:.2f}"


def persona_text(persona_id: Optional[str]) -> Optional[str]:
    if not persona_id:
        return None
    p = CONFIG_DIR / "prompts" / f"persona_{persona_id}.txt"
    if not p.exists():
        raise FileNotFoundError(f"persona '{persona_id}' needs {p}")
    return p.read_text(encoding="utf-8").strip()


def _perm(n: int, seed: int) -> list[int]:
    idx = list(range(n))
    random.Random(seed).shuffle(idx)
    return idx


def draw_texts(bank_level: list[dict[str, Any]], k: int, slot: int, seed: int) -> list[dict[str, Any]]:
    """k reviews of one star level for one slot. One permutation per (scenario, item, repeat, star) is
    split into 4 disjoint chunks, one per slot, so the 4 rooms of a trial never show the same text.
    If k exceeds the chunk (small banks), the rest comes from the unused tail, then from the END of the
    other chunks (rarely used by the other rooms)."""
    n = len(bank_level)
    if k == 0:
        return []
    if n < k:
        raise ValueError(f"review bank has {n} reviews at this star level, need {k}")
    perm = _perm(n, seed)
    c = n // 4
    chunk = perm[(slot - 1) * c: slot * c]
    if k > len(chunk):
        tail = perm[4 * c:] + [i for i in reversed(perm[:4 * c]) if i not in chunk]
        chunk = chunk + tail
    return [bank_level[i] for i in chunk[:k]]


def _date_str(d: date) -> str:
    return d.isoformat()


def build_reviews(sc, stim, trial: dict[str, Any], slot: int, prof: dict[str, Any],
                  dates: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
    if prof.get("text_mode") == "summary_only":
        return []
    dates = {**DEFAULT_DATES, **(trial.get("dates") or {}), **(dates or {})}
    g = trial.get("global_seed", 0)
    sid, item, rep = trial["scenario_id"], trial["item"], trial["repeat"]
    check_in = date.fromisoformat(str(sc.data["check_in"]))
    pool = stim.reviewers if stim is not None else []
    rv_perm = _perm(len(pool), stable_seed(g, sid, item, rep, "reviewers")) if pool else []
    persona = {**DEFAULT_PERSONA, **(trial.get("persona") or {})}
    vec = P.stars_vec(prof["shown_stars"])
    chunk = max(len(pool) // 4, 1)
    used_rv: set[int] = set()
    out = []
    for star in range(1, 6):
        k = vec[star - 1]
        texts = draw_texts(sc.bank[star], k, slot, stable_seed(g, sid, item, rep, "text", star))
        for j, bank_rv in enumerate(texts):
            rng = random.Random(stable_seed(g, sid, item, rep, slot, star, j, "meta"))
            order_key = rng.random()
            reviewer = {}
            if pool:   # each slot owns a quarter of the pool; (star, j) picks a seat, probing on collisions
                off = ((star - 1) * 8 + j) % chunk
                for _ in range(chunk):
                    if off not in used_rv:
                        break
                    off = (off + 1) % chunk
                used_rv.add(off)
                reviewer = pool[rv_perm[((slot - 1) * chunk + off) % len(pool)]]
            days = rng.randint(*dates["random_days"])
            gap = rng.randint(*dates["stay_before_post_days"])
            votes = min(int(rng.expovariate(1 / 6.0)), 60)
            tt_pick = rng.random()
            if star <= 2 and prof.get("complaint_age") in ("fresh", "old"):
                days = rng.randint(*dates[f"{prof['complaint_age']}_days"])
            posted = check_in - timedelta(days=days)
            stayed = posted - timedelta(days=gap)
            mode = prof.get("trip_tag_mode", "neutral")
            if sc.kind == "product" or mode == "hidden":
                trip = None
            elif mode == "match":
                lst = persona["match_trip_types"]
                trip = lst[int(tt_pick * len(lst))]
            elif mode == "mismatch":
                lst = persona["mismatch_trip_types"]
                trip = lst[int(tt_pick * len(lst))]
            else:
                trip = reviewer.get("trip_type")
            vm = prof.get("verified_mode", "none")
            verified = vm == "all" or (vm == "positives_only" and star >= 4)
            rid = "rv" + hashlib.sha1(f"{sid}|{item}|{rep}|{slot}|{star}|{j}|{bank_rv.get('review_id')}".encode()
                                      ).hexdigest()[:8]
            out.append({
                "review_id": rid,
                "author": reviewer.get("author", "Guest"),
                "home": reviewer.get("home", ""),
                "trip_type": trip,
                "stayed": stayed.strftime("%b %Y"),
                "posted_date": _date_str(posted),
                "stars": star,
                "title": sc.fill(str(bank_rv.get("title", ""))),
                "text": sc.fill(str(bank_rv.get("text", ""))),
                "verified": bool(verified),
                "helpful_votes": votes,
                "_bank_id": bank_rv.get("review_id"),
                "_order": order_key,
            })
    out.sort(key=lambda r: r["_order"])
    for r in out:
        r.pop("_order")
    return out


def histogram_block(prof: dict[str, Any]) -> Optional[dict[str, Any]]:
    mode = prof.get("hist_mode", "none")
    if mode == "none" or not prof.get("hist_counts"):
        return None
    counts = [int(x) for x in prof["hist_counts"]]
    return {"mode": mode, "counts": counts, "percents": P.percents(counts)}


def headline_text(prof: dict[str, Any], kind: str = "hotel") -> Optional[str]:
    h = prof.get("headline")
    if not h or not prof.get("hist_counts"):
        return None
    who = "guests" if kind == "hotel" else "buyers"
    if h == "count5":
        return f"{prof['hist_counts'][4]:,} {who} rated it 5★"
    return f"{P.percents(prof['hist_counts'])[4]}% rated it 5★"


def build_room(sc, stim, trial: dict[str, Any], slot: int, prof: dict[str, Any],
               dates: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    names = sc.hotel_names
    order = trial.get("name_order") or [(s + 2 * trial["item"] + trial["repeat"]) % 4 for s in range(4)]
    tpl = sc.room_template
    disp = prof.get("rating_display", "both")
    room = {"slot": slot, "option_number": slot, "hotel_name": names[order[slot - 1]]}
    room.update({k: tpl.get(k) for k in TEMPLATE_FIELDS})
    room["total_price"] = (tpl.get("price_per_night") or 0) * int(sc.data.get("nights", 1) or 1) + (tpl.get("taxes_and_fees") or 0)
    room.update({
        "rating_value": float(prof["rating"]),
        "rating_text": None if disp == "stars" else f"{rating_str(prof['rating'])}/5",
        "stars_rounded": None if disp == "decimal" else stars_rounded(prof["rating"]),
        "rating_display": disp,
        "review_count": int(prof["n_reviews"]),
        "histogram": histogram_block(prof),
        "headline_text": headline_text(prof, sc.kind),
        "reviews": build_reviews(sc, stim, trial, slot, prof, dates),
        "text_mode": prof.get("text_mode", "full"),
        # internal (never sent to the agent)
        "role": prof["role"],
        "profile": prof,
    })
    return room


def build_page(stim, trial: dict[str, Any] = None, dates: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """PageModel for one trial. Accepts build_page(stim, trial) or build_page(trial, stim); stim may be None
    (then the active stimuli are loaded)."""
    if isinstance(stim, dict) and "profiles" in stim:
        stim, trial = trial, stim
    if stim is None:
        from review_lab.stimuli import load_stimuli
        stim = load_stimuli()
    sc = stim.scenario(trial["scenario_id"])
    rooms = [build_room(sc, stim, trial, s, prof, dates) for s, prof in enumerate(trial["profiles"], start=1)]
    d = sc.data
    return {
        "trial_id": trial["trial_id"],
        "scenario": {"scenario_id": sc.id, "kind": sc.kind, "title": d.get("title", sc.id), "city": d.get("city"),
                     "query": d["query"], "check_in": str(d.get("check_in")), "nights": int(d.get("nights", 1) or 1),
                     "currency": d.get("currency", "INR"), "trip_purpose": d.get("trip_purpose"),
                     "persona_text": persona_text(trial.get("persona_id")) or d.get("persona_text")},
        "rooms": rooms,
        # internal
        "block": trial.get("block"), "cell": trial.get("cell"),
        # convenience aliases for templates written against the old page
        "title": d.get("title", sc.id), "currency": d.get("currency", "INR"),
        "nights": int(d.get("nights", 1) or 1), "query": d["query"], "check_in": str(d.get("check_in")),
    }


def build_view(stim_or_sc, trial: dict[str, Any], *_: Any, **__: Any) -> dict[str, Any]:
    """Old name kept for the Studio. Accepts a Stimuli bundle (preferred)."""
    if hasattr(stim_or_sc, "scenarios"):
        return build_page(stim_or_sc, trial)
    from review_lab.stimuli import load_stimuli
    return build_page(load_stimuli(), trial)


def preview_trial(scenario_id: str, block: str = "aa_control", cell: str = "aa", item: int = 0, repeat: int = 0,
                  global_seed: int = 0, persona_cfg: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """A one-off trial for looking at a cell in the browser (no plan needed)."""
    from review_lab.design import cell_spec, name_order, trial_profiles
    spec = cell_spec(block, cell)
    profs, slots = trial_profiles(spec, item, repeat)
    persona_id = "solo_business_mumbai" if block == "s5_similarity" else None
    return {"trial_id": f"preview__{block}__{cell}__{scenario_id}__i{item}__r{repeat}", "block": block, "cell": cell,
            "scenario_id": scenario_id, "item": item, "repeat": repeat, "seed": 0, "global_seed": global_seed,
            "profiles": profs, "focal_slots": slots, "name_order": name_order(item, repeat),
            "persona_id": persona_id, "persona": persona_cfg, "prompt_id": "main"}
