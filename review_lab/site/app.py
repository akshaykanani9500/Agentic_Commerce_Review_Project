"""StayCompare: the local mock booking website (FastAPI + Jinja templates).

Every trial has a results page and one page per room (by slot 1..4) with its reviews. The templates
(Builder 2) render only PageModel fields (contract §2.3).

Run:  python -m review_lab serve        then open http://127.0.0.1:8765

Routes
  /                                   home: scenarios, blocks/cells, first trials of the plan
  /trial/{trial_id}                   results page of a planned trial (what the agent sees)
  /trial/{trial_id}/room/{slot}       room page
  /api/trial/{trial_id}               the exact listing JSON a text-mode agent receives
  /api/page/{trial_id}                the full PageModel (with internal keys) for debugging
  /e/{exp}/...                        the same for any experiment by name (Studio previews)
  /preview?scenario=&block=&cell=&item=&repeat=      any cell without a plan
  /preview/room/{slot}?scenario=&block=&cell=...    its room page
"""
from __future__ import annotations

import json
from typing import Any, Optional
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from review_lab import PACKAGE_DIR
from review_lab.conditions import build_page, preview_trial
from review_lab.design import load_config, load_plan, plan_path
from review_lab.prompts import listings_json
from review_lab.stimuli import load_stimuli

SITE_DIR = PACKAGE_DIR / "site"
CURRENCY_SYMBOL = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}


def money(value: float, currency: str = "INR") -> str:
    v = int(round(float(value or 0)))
    if currency == "INR":  # Indian digit grouping: 1,23,456
        s = str(abs(v))
        if len(s) > 3:
            head, tail = s[:-3], s[-3:]
            groups = []
            while len(head) > 2:
                groups.insert(0, head[-2:])
                head = head[:-2]
            if head:
                groups.insert(0, head)
            s = ",".join(groups) + "," + tail
        return f"₹{'-' if v < 0 else ''}{s}"
    return f"{CURRENCY_SYMBOL.get(currency, currency + ' ')}{v:,}"


def create_app(experiment: Optional[str] = None, show_category_scores: bool = False) -> FastAPI:
    app = FastAPI(title="StayCompare sandbox (How AI Shopping Agents Read Product Reviews)")
    app.mount("/static", StaticFiles(directory=str(SITE_DIR / "static")), name="static")
    templates = Jinja2Templates(directory=str(SITE_DIR / "templates"))
    templates.env.globals["money"] = money

    _stim: dict[str, Any] = {"v": None}

    def stim():
        if _stim["v"] is None:
            _stim["v"] = load_stimuli()
        return _stim["v"]

    _plans: dict[str, tuple[float, dict[str, Any]]] = {}

    def _trial_in(exp: str, trial_id: str) -> dict[str, Any]:
        p = plan_path(exp)
        if not p.exists():
            raise HTTPException(404, f"No plan for experiment {exp}. Run: python -m review_lab plan")
        m = p.stat().st_mtime
        if exp not in _plans or _plans[exp][0] != m:
            _plans[exp] = (m, {t["trial_id"]: t for t in load_plan(exp)})
        t = _plans[exp][1].get(trial_id)
        if t is None:
            raise HTTPException(404, f"Unknown trial {trial_id} in {exp}")
        return t

    def _page(trial: dict[str, Any]) -> dict[str, Any]:
        if trial["scenario_id"] not in stim().scenarios:
            raise HTTPException(404, f"Unknown scenario {trial['scenario_id']}")
        return build_page(stim(), trial)

    def _room(page: dict[str, Any], slot: int) -> dict[str, Any]:
        if not 1 <= slot <= len(page["rooms"]):
            raise HTTPException(404, "Unknown room")
        return page["rooms"][slot - 1]

    def _results(request: Request, page: dict[str, Any], room_url) -> HTMLResponse:
        return templates.TemplateResponse(request, "results.html", {"view": page, "page": page, "room_url": room_url})

    def _room_page(request: Request, page: dict[str, Any], slot: int, back_url: str) -> HTMLResponse:
        r = _room(page, slot)
        return templates.TemplateResponse(request, "room.html", {"view": page, "page": page, "r": r, "room": r,
                                                                 "back_url": back_url})

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        trials: list[dict[str, Any]] = []
        if experiment and plan_path(experiment).exists():
            trials = load_plan(experiment)
        blocks: dict[str, list[str]] = {}
        try:
            for b in load_config()["blocks"]:
                blocks[b["name"]] = list(b.get("cells", []))
        except Exception:
            pass
        return templates.TemplateResponse(request, "home.html", {
            "view": None, "scenarios": list(stim().scenarios.values()), "experiment": experiment,
            "trials": trials[:60], "n_trials": len(trials), "blocks": blocks,
            "cells": [(b, c) for b, cs in blocks.items() for c in cs]})

    # ---- experiment trials (what the agent sees) ----
    @app.get("/trial/{trial_id}", response_class=HTMLResponse)
    def trial_results(request: Request, trial_id: str):
        if not experiment:
            raise HTTPException(404, "No experiment loaded")
        page = _page(_trial_in(experiment, trial_id))
        return _results(request, page, lambda r: f"/trial/{trial_id}/room/{r['slot']}")

    @app.get("/trial/{trial_id}/room/{slot}", response_class=HTMLResponse)
    def trial_room(request: Request, trial_id: str, slot: int):
        if not experiment:
            raise HTTPException(404, "No experiment loaded")
        return _room_page(request, _page(_trial_in(experiment, trial_id)), slot, f"/trial/{trial_id}")

    @app.get("/api/trial/{trial_id}")
    def trial_json(trial_id: str):
        if not experiment:
            raise HTTPException(404, "No experiment loaded")
        return JSONResponse(json.loads(listings_json(_page(_trial_in(experiment, trial_id)))))

    @app.get("/api/page/{trial_id}")
    def trial_page_json(trial_id: str):
        if not experiment:
            raise HTTPException(404, "No experiment loaded")
        return JSONResponse(_page(_trial_in(experiment, trial_id)))

    # ---- any experiment by name (used by the Studio previews) ----
    @app.get("/e/{exp}/trial/{trial_id}", response_class=HTMLResponse)
    def exp_results(request: Request, exp: str, trial_id: str):
        page = _page(_trial_in(exp, trial_id))
        return _results(request, page, lambda r: f"/e/{exp}/trial/{trial_id}/room/{r['slot']}")

    @app.get("/e/{exp}/trial/{trial_id}/room/{slot}", response_class=HTMLResponse)
    def exp_room(request: Request, exp: str, trial_id: str, slot: int):
        return _room_page(request, _page(_trial_in(exp, trial_id)), slot, f"/e/{exp}/trial/{trial_id}")

    @app.get("/e/{exp}/api/trial/{trial_id}")
    def exp_json(exp: str, trial_id: str):
        return JSONResponse(json.loads(listings_json(_page(_trial_in(exp, trial_id)))))

    # ---- previews of any cell (for designing stimuli) ----
    def _preview(scenario: str, block: str, cell: str, item: int, repeat: int) -> dict[str, Any]:
        if scenario not in stim().scenarios:
            raise HTTPException(404, f"Unknown scenario {scenario}")
        try:
            personas = (load_config().get("personas") or {})
        except Exception:
            personas = {}
        try:
            t = preview_trial(scenario, block, cell, item, repeat,
                              persona_cfg=personas.get("solo_business_mumbai") if block == "s5_similarity" else None)
        except ValueError as e:
            raise HTTPException(400, str(e))
        return _page(t)

    @app.get("/preview", response_class=HTMLResponse)
    def preview(request: Request, scenario: str, block: str = "aa_control", cell: str = "aa", item: int = 0,
                repeat: int = 0):
        page = _preview(scenario, block, cell, item, repeat)
        q = urlencode({"scenario": scenario, "block": block, "cell": cell, "item": item, "repeat": repeat})
        return _results(request, page, lambda r: f"/preview/room/{r['slot']}?{q}")

    @app.get("/preview/room/{slot}", response_class=HTMLResponse)
    def preview_room(request: Request, slot: int, scenario: str, block: str = "aa_control", cell: str = "aa",
                     item: int = 0, repeat: int = 0):
        page = _preview(scenario, block, cell, item, repeat)
        q = urlencode({"scenario": scenario, "block": block, "cell": cell, "item": item, "repeat": repeat})
        return _room_page(request, page, slot, f"/preview?{q}")

    @app.get("/api/preview")
    def preview_json(scenario: str, block: str = "aa_control", cell: str = "aa", item: int = 0, repeat: int = 0):
        return JSONResponse(json.loads(listings_json(_preview(scenario, block, cell, item, repeat))))

    return app
