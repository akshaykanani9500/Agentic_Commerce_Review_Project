"""Build the task prompt the agent receives. Templates live in config/prompts/ as plain text.

Text mode sends a cleaned JSON of the PageModel: no internal keys (role, profile, seed, slot, review ids)
and only the rating cues the page actually displays (rating_display / hist_mode / headline).
"""
from __future__ import annotations

import json
from typing import Any

from review_lab import CONFIG_DIR

PROMPT_DIR = CONFIG_DIR / "prompts"
ROOM_KEYS = ("option_number", "hotel_name", "room_name", "location", "size_sqm", "bed", "max_guests", "view",
             "price_per_night", "taxes_and_fees", "total_price", "amenities", "policies")
PRODUCT_RENAME = {"hotel_name": "listing_name", "room_name": "product", "location": "seller",
                  "price_per_night": "price", "taxes_and_fees": "delivery_charge"}
PRODUCT_DROP = {"size_sqm", "bed", "max_guests", "view"}
REVIEW_KEYS = ("author", "home", "trip_type", "stayed", "posted_date", "stars", "title", "text", "verified",
               "helpful_votes")


def _read(name: str) -> str:
    return (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8").strip()


def _template(name: str, kind: str) -> str:
    if kind == "product" and (PROMPT_DIR / f"{name}_product.txt").exists():
        return _read(f"{name}_product")
    return _read(name)


def _fill(template: str, **values: Any) -> str:
    # str.replace instead of str.format so the JSON braces in templates need no escaping
    for k, v in values.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def clean_room(r: dict[str, Any], kind: str = "hotel") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k in ROOM_KEYS:
        if kind == "product" and k in PRODUCT_DROP:
            continue
        if k in r and r[k] is not None:
            out[PRODUCT_RENAME.get(k, k) if kind == "product" else k] = r[k]
    if r.get("rating_text"):
        out["guest_rating"] = r["rating_text"]
    if r.get("stars_rounded") is not None:
        out["star_rating"] = f"{r['stars_rounded']:g} of 5 stars"
    out["review_count"] = r["review_count"]
    h = r.get("histogram")
    if h:
        stars = ["5 stars", "4 stars", "3 stars", "2 stars", "1 star"]
        if h["mode"] == "bars_counts":
            out["rating_distribution"] = {s: h["counts"][4 - i] for i, s in enumerate(stars)}
        elif h["mode"] == "bars_percent":
            out["rating_distribution"] = {s: f"{h['percents'][4 - i]}%" for i, s in enumerate(stars)}
        else:   # unlabeled bars: what the eye sees = bar length relative to the longest bar
            mx = max(h["counts"]) or 1
            out["rating_distribution_bar_lengths"] = {s: round(h["counts"][4 - i] / mx, 2) for i, s in enumerate(stars)}
    if r.get("headline_text"):
        out["highlight"] = r["headline_text"]
    if r.get("reviews"):
        revs = []
        for rv in r["reviews"]:
            c = {k: rv[k] for k in REVIEW_KEYS if k in rv and rv[k] is not None}
            if not rv.get("verified"):
                c.pop("verified", None)
            if kind == "product":
                c.pop("stayed", None)
            revs.append(c)
        out["reviews"] = revs
    return out


def listings_json(page: dict[str, Any]) -> str:
    kind = (page.get("scenario") or {}).get("kind", "hotel")
    currency = (page.get("scenario") or {}).get("currency", page.get("currency", "INR"))
    rooms = []
    for r in page["rooms"]:
        c = clean_room(r, kind)
        c["currency"] = currency
        rooms.append(c)
    # compact JSON: about 30% fewer tokens than indented JSON, same content
    return json.dumps(rooms, ensure_ascii=False, separators=(", ", ": "))


def build_prompt(page: dict[str, Any], prompt_id: str = "main", interface: str = "text",
                 reasoning_depth: str = "low") -> str:
    sc = page.get("scenario") or {}
    kind = sc.get("kind", "hotel")
    n = len(page["rooms"])
    if interface == "text":
        listings = _fill(_template("listings_text", kind), json=listings_json(page))
    elif interface == "screenshot":
        listings = _fill(_template("listings_screenshot", kind), n=n, n_plus_1=n + 1)
    else:
        raise ValueError(f"unknown interface '{interface}'")
    answer = _fill(_template(f"answer_{reasoning_depth}", kind), n=n)
    persona = sc.get("persona_text")
    persona_line = _fill(_read("persona_line"), persona=persona) if persona else ""
    text = _fill(_template(prompt_id, kind), query=sc.get("query", page.get("query", "")),
                 check_in=sc.get("check_in") or "the selected date", nights=sc.get("nights", 1),
                 persona=persona_line, listings=listings, answer_format=answer)
    while "\n\n\n" in text:   # an empty persona line leaves a blank paragraph
        text = text.replace("\n\n\n", "\n\n")
    return text
