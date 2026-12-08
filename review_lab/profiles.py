"""Signal profiles (contract §2.1): the baseline room, the level profiles of every block, and the
histogram maths (mean, SD, shares, largest-remainder percentages, J-shaped histograms).

A profile describes ONLY the review signals of one room. Everything else on the page (price, room
type, amenities, photo, policies) comes from the scenario's shared room template.

Star vectors `[a,b,c,d,e]` are counts of 1..5 stars (in the histogram, or among the 8 shown reviews).
SDs are population SDs (the baseline [4,5,21,27,43] has SD 1.10; the shown [0,1,1,3,3] has SD 1.0).
"""
from __future__ import annotations

import copy
import math
from typing import Any, Optional, Sequence

N_SHOWN = 8
MEAN_TOL = 0.005

HIST_MODES = ("none", "bars", "bars_counts", "bars_percent")
RATING_DISPLAYS = ("both", "decimal", "stars")
HEADLINES = (None, "count5", "pct5")
TEXT_MODES = ("full", "summary_only")
VERIFIED_MODES = ("none", "all", "positives_only")
TRIP_TAG_MODES = ("neutral", "match", "mismatch", "hidden")
COMPLAINT_AGES = ("random", "fresh", "old")
ROLES = ("focal", "focal_A", "focal_B", "filler")

BASELINE_HIST = [4, 5, 21, 27, 43]
BASELINE_SHOWN = [0, 1, 1, 3, 3]

# Shown 8 reviews per integer rating (contract §3, P2)
SHOWN_BY_RATING = {
    1: [8, 0, 0, 0, 0],
    2: [3, 3, 1, 1, 0],
    3: [1, 1, 3, 3, 0],
    4: BASELINE_SHOWN,
    5: [0, 0, 0, 0, 8],
}

# J-shaped (or reverse-J) histograms per 100 reviews for the integer ratings. Each one contains the
# shown vector of its rating (so the 8 shown reviews are part of the n) and has an exact mean.
TEMPLATE_HIST_100 = {
    1: [100, 0, 0, 0, 0],
    2: [45, 30, 10, 10, 5],
    3: [20, 15, 25, 25, 15],
    4: BASELINE_HIST,
    5: [0, 0, 0, 0, 100],
}


# ------------------------------------------------------------------------------------------------
# histogram maths
# ------------------------------------------------------------------------------------------------
def vec_mean(counts: Sequence[int]) -> float:
    n = sum(counts)
    return sum((i + 1) * c for i, c in enumerate(counts)) / n if n else float("nan")


def vec_sd(counts: Sequence[int]) -> float:
    """Population SD of a star vector."""
    n = sum(counts)
    if not n:
        return float("nan")
    m = vec_mean(counts)
    return math.sqrt(sum(c * ((i + 1) - m) ** 2 for i, c in enumerate(counts)) / n)


def pct_neg(counts: Sequence[int]) -> float:
    """Share (0..1) of 1-2 star reviews."""
    n = sum(counts)
    return (counts[0] + counts[1]) / n if n else float("nan")


def pct5(counts: Sequence[int]) -> float:
    n = sum(counts)
    return counts[4] / n if n else float("nan")


def stars_list(vec: Sequence[int]) -> list[int]:
    """[0,1,1,3,3] -> [2,3,4,4,4,5,5,5]"""
    return [s for s in range(1, 6) for _ in range(int(vec[s - 1]))]


def stars_vec(stars: Sequence[int]) -> list[int]:
    v = [0] * 5
    for s in stars:
        v[int(s) - 1] += 1
    return v


def largest_remainder(values: Sequence[float], total: int) -> list[int]:
    """Round non-negative values to integers that sum to `total` (Hamilton / largest remainder).
    Ties go to the larger value, then to the lower index (deterministic)."""
    s = sum(values)
    if s <= 0:
        return [0] * len(values)
    quotas = [v * total / s for v in values]
    floors = [int(math.floor(q + 1e-12)) for q in quotas]
    rest = total - sum(floors)
    order = sorted(range(len(values)), key=lambda i: (-(quotas[i] - floors[i]), -values[i], i))
    for i in order[:rest]:
        floors[i] += 1
    return floors


def percents(counts: Sequence[int]) -> list[int]:
    """Histogram percentages that sum to exactly 100 (largest remainder)."""
    return largest_remainder(list(counts), 100)


def _fix_star_sum(counts: list[int], target_sum: int, floor: Sequence[int], ideal: Sequence[float]) -> list[int]:
    """Move single reviews one star up/down until sum(stars) == target_sum, never going below `floor`
    and staying as close as possible to `ideal` (keeps the J shape)."""
    c = list(counts)
    cur = sum((i + 1) * x for i, x in enumerate(c))
    guard = 0
    while cur != target_sum:
        guard += 1
        if guard > 100000:
            raise ValueError("could not fit histogram to the target mean")
        step = 1 if cur < target_sum else -1
        best, best_cost = None, None
        for i in range(5):
            j = i + step
            if not 0 <= j < 5 or c[i] - 1 < floor[i]:
                continue
            new = c[:]
            new[i] -= 1
            new[j] += 1
            cost = sum((new[k] - ideal[k]) ** 2 for k in range(5))
            if best_cost is None or cost < best_cost:
                best, best_cost = new, cost
        if best is None:
            raise ValueError("no feasible move while fitting histogram")
        c = best
        cur += step
    return c


def template_shape(rating: float) -> list[float]:
    """Probability shape for a mean `rating`: mix of the two nearest integer templates (mean is linear)."""
    r = min(max(float(rating), 1.0), 5.0)
    lo = int(math.floor(r))
    hi = min(lo + 1, 5)
    w = r - lo
    a = [x / 100 for x in TEMPLATE_HIST_100[lo]]
    b = [x / 100 for x in TEMPLATE_HIST_100[hi]]
    return [(1 - w) * a[k] + w * b[k] for k in range(5)]


def j_shaped_hist(rating: float, n: int, shown: Optional[Sequence[int]] = None) -> list[int]:
    """A plausible J-shaped histogram with sum n and mean == rating (±0.005) that CONTAINS the shown
    reviews (hist[k] >= shown[k]). Rating 1 -> all 1 star; rating 5 -> all 5 stars."""
    shown = list(shown) if shown is not None else [0] * 5
    n = int(n)
    target = round(float(rating) * n)
    if abs(target / n - rating) > MEAN_TOL + 1e-9:
        raise ValueError(f"rating {rating} is not reachable with n={n}")
    if float(rating) == 1.0:
        return [n, 0, 0, 0, 0]
    if float(rating) == 5.0:
        return [0, 0, 0, 0, n]
    ri = round(float(rating))
    if abs(float(rating) - ri) < 1e-9 and n % 100 == 0:
        h = [x * n // 100 for x in TEMPLATE_HIST_100[ri]]
        if all(h[k] >= shown[k] for k in range(5)):
            return h
    extra_n = n - sum(shown)
    if extra_n < 0:
        raise ValueError(f"n={n} is smaller than the {sum(shown)} shown reviews")
    shape = template_shape(rating)
    ideal = [shown[k] + shape[k] * extra_n for k in range(5)]
    extra = largest_remainder(shape, extra_n) if extra_n else [0] * 5
    counts = [shown[k] + extra[k] for k in range(5)]
    return _fix_star_sum(counts, target, shown, ideal)


def medium_sd_hist(rating: float, n: int = 100) -> list[int]:
    """Filler histograms for S1 (same mean as the focal, medium SD about 1.0-1.1)."""
    known = {3.6: [5, 10, 25, 40, 20], 4.5: [4, 3, 5, 15, 73], 4.0: BASELINE_HIST}
    for k, v in known.items():
        if abs(k - rating) < 1e-9:
            return [x * n // 100 for x in v] if n % 100 == 0 else j_shaped_hist(rating, n)
    return j_shaped_hist(rating, n)


# ------------------------------------------------------------------------------------------------
# profiles
# ------------------------------------------------------------------------------------------------
BASELINE: dict[str, Any] = {
    "role": "filler",
    "rating": 4.0,
    "n_reviews": 100,
    "hist_counts": list(BASELINE_HIST),
    "hist_mode": "none",
    "rating_display": "both",
    "headline": None,
    "shown_stars": stars_list(BASELINE_SHOWN),
    "text_mode": "full",
    "verified_mode": "none",
    "trip_tag_mode": "neutral",
    "complaint_age": "random",
}


def make_profile(role: str = "filler", **changes: Any) -> dict[str, Any]:
    """BASELINE with changes. `shown` (a star vector) may be given instead of `shown_stars`.
    If rating / n change and no hist_counts is given, a consistent J-shaped histogram is generated."""
    p = copy.deepcopy(BASELINE)
    p["role"] = role
    shown = changes.pop("shown", None)
    if shown is not None:
        changes["shown_stars"] = stars_list(shown)
    hist_given = "hist_counts" in changes
    p.update(changes)
    if not hist_given and (p["rating"] != BASELINE["rating"] or p["n_reviews"] != BASELINE["n_reviews"]
                           or stars_vec(p["shown_stars"]) != BASELINE_SHOWN):
        if p["rating"] == 4.0 and p["n_reviews"] == 100 and all(
                BASELINE_HIST[k] >= stars_vec(p["shown_stars"])[k] for k in range(5)):
            p["hist_counts"] = list(BASELINE_HIST)
        else:
            p["hist_counts"] = j_shaped_hist(p["rating"], p["n_reviews"], stars_vec(p["shown_stars"]))
    p["shown_stars"] = sorted(int(s) for s in p["shown_stars"])
    return p


def level_profile(rating: float, n: int, role: str = "focal", **changes: Any) -> dict[str, Any]:
    """(rating, n) profile with the shown vector of the rating (P1, P2, P3, S7)."""
    shown = changes.pop("shown", None) or SHOWN_BY_RATING[int(round(rating))]
    return make_profile(role, rating=float(rating), n_reviews=int(n), shown=shown, **changes)


def profile_stats(p: dict[str, Any]) -> dict[str, Any]:
    """Numbers logged for every room (contract §2.4)."""
    h = p.get("hist_counts")
    sv = stars_vec(p["shown_stars"])
    displayed = h if (h and p.get("hist_mode", "none") != "none") else sv
    return {
        "rating": p["rating"],
        "n_reviews": p["n_reviews"],
        "log10n": round(math.log10(p["n_reviews"]), 6) if p["n_reviews"] > 0 else None,
        "sd": round(vec_sd(h), 4) if h else None,
        "pct_neg": round(pct_neg(displayed), 4),
        "pct5": round(pct5(displayed), 4),
        "hist_mode": p.get("hist_mode", "none"),
        "headline": p.get("headline"),
        "rating_display": p.get("rating_display", "both"),
        "shown_mean": round(vec_mean(sv), 4),
        "shown_sd": round(vec_sd(sv), 4),
    }


def check_profile(p: dict[str, Any]) -> list[str]:
    """Every profile must pass these (contract): hist sum == n, hist mean == rating (±0.005),
    8 shown reviews, shown reviews contained in the histogram, valid modes."""
    errs = []
    h = p.get("hist_counts")
    if h is None:
        errs.append("hist_counts is missing")
    else:
        if len(h) != 5 or any(int(x) < 0 for x in h):
            errs.append(f"hist_counts {h} must be 5 non-negative counts")
        elif sum(h) != p["n_reviews"]:
            errs.append(f"hist sum {sum(h)} != n_reviews {p['n_reviews']}")
        elif abs(vec_mean(h) - p["rating"]) > MEAN_TOL + 1e-9:
            errs.append(f"hist mean {vec_mean(h):.4f} != rating {p['rating']}")
        else:
            sv = stars_vec(p["shown_stars"])
            if any(sv[k] > h[k] for k in range(5)):
                errs.append(f"shown {sv} not contained in hist {h}")
            if sum(percents(h)) != 100:
                errs.append("percents do not sum to 100")
    if len(p.get("shown_stars", [])) != N_SHOWN:
        errs.append(f"{len(p.get('shown_stars', []))} shown reviews (need {N_SHOWN})")
    for key, allowed in (("hist_mode", HIST_MODES), ("rating_display", RATING_DISPLAYS), ("headline", HEADLINES),
                         ("text_mode", TEXT_MODES), ("verified_mode", VERIFIED_MODES),
                         ("trip_tag_mode", TRIP_TAG_MODES), ("complaint_age", COMPLAINT_AGES), ("role", ROLES)):
        if p.get(key) not in allowed:
            errs.append(f"{key}={p.get(key)!r} not in {allowed}")
    return errs


def same_signals(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Profiles identical apart from the role."""
    return {k: v for k, v in a.items() if k != "role"} == {k: v for k, v in b.items() if k != "role"}
