"""Review Lab Studio: the local control panel for the whole study.

    python -m review_lab studio        ->  http://127.0.0.1:8800

Sidebar: every hypothesis (A-A gate, P1a-P5b, S1-S9, robustness) from the Sheet's Hypotheses tab.
Tabs:    Plan (H0/Ha, levels, held constant, human benchmark, headlines, size)
         What the agent sees (the hotel page, behind the scenes, the exact prompt)
         Models (3 Ollama models + the no-AI test agent, Test buttons)
         Run (pilot or full; this hypothesis' blocks, all primary blocks or everything)
         Results (one verdict per hypothesis and model, in plain English; figures)
Data:    the Google Sheet via the Apps Script web app (or an .xlsx), frozen into a local snapshot by "Sync".
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Optional

import yaml
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from review_lab import REPO_ROOT, RUNS_DIR, sheetdb
from review_lab.studio import engine

STATIC = Path(__file__).resolve().parent / "static"
ENV_FILE = REPO_ROOT / ".env"

PROVIDER_PRESETS = {
    "ollama": {"label": "Ollama (local, free)", "provider": "ollama", "base_url": "http://localhost:11434",
               "api_key_env": "", "example": "qwen2.5:3b", "serving": "ollama"},
    "lmstudio": {"label": "LM Studio (local, free)", "provider": "openai_compatible", "base_url": "http://localhost:1234/v1",
                 "api_key_env": "", "example": "qwen2.5-3b-instruct", "serving": "lmstudio"},
    "openrouter": {"label": "OpenRouter (many open models)", "provider": "openai_compatible",
                   "base_url": "https://openrouter.ai/api/v1", "api_key_env": "OPENROUTER_API_KEY",
                   "example": "meta-llama/llama-3.3-70b-instruct", "serving": "openrouter"},
    "groq": {"label": "Groq (fast open models)", "provider": "openai_compatible", "base_url": "https://api.groq.com/openai/v1",
             "api_key_env": "GROQ_API_KEY", "example": "llama-3.1-8b-instant", "serving": "groq"},
    "hf": {"label": "Hugging Face router", "provider": "openai_compatible", "base_url": "https://router.huggingface.co/v1",
           "api_key_env": "HF_TOKEN", "example": "Qwen/Qwen2.5-72B-Instruct", "serving": "hf"},
    "custom": {"label": "Other OpenAI-compatible server", "provider": "openai_compatible", "base_url": "http://localhost:8000/v1",
               "api_key_env": "", "example": "", "serving": "custom"},
}


# ----------------------------------------------------------------------------- .env helpers
def load_env() -> None:
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            v = v.strip().strip('"').strip("'")
            if v and "PLACEHOLDER" not in v:
                os.environ.setdefault(k.strip(), v)


def save_env_key(name: str, value: str) -> None:
    """API keys go to .env (git-ignored) only, never to the Sheet."""
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,60}", name):
        raise HTTPException(400, "Key name must look like OPENROUTER_API_KEY")
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    lines = [l for l in lines if not l.strip().startswith(name + "=")]
    lines.append(f'{name}="{value}"')
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ[name] = value


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True,
                              text=True, timeout=5).stdout.strip()
    except Exception:
        return "(git not found)"


def _clean(v: Any) -> Any:
    if isinstance(v, float) and v != v:
        return None
    return v


# ----------------------------------------------------------------------------- study state
def hypotheses() -> list[dict[str, Any]]:
    tabs = sheetdb.snapshot_tabs()
    hs = sheetdb.tabs_to_hypotheses(tabs) if tabs.get("Hypotheses") else []
    if not hs:
        hs = [dict(h, enabled=str(h.get("enabled", "TRUE")).upper() == "TRUE") for h in sheetdb.HYPOTHESES]
    return hs


def settings() -> dict[str, str]:
    return sheetdb.tabs_to_settings(sheetdb.snapshot_tabs())


def source_info() -> dict[str, Any]:
    snap = sheetdb.current_snapshot()
    if snap:
        typ = "Google Sheet" if snap["source"] == "google_sheet" else "uploaded " + snap["source"].replace("xlsx:", "")
        return {"type": typ, "sha": snap["sha"], "fetched_at": snap["fetched_at"],
                "errors": snap.get("errors", []), "warnings": snap.get("warnings", [])[:20]}
    return {"type": "repo YAML (review_lab/stimuli)", "sha": None, "fetched_at": None, "errors": [], "warnings": []}


# ----------------------------------------------------------------------------- job runner
class Job:
    def __init__(self, label: str, blocks: list[str], models: list[str], mode: str, per_cell: Optional[int]):
        self.id = time.strftime("run_%Y%m%d_%H%M%S", time.gmtime())
        self.label, self.blocks, self.models, self.mode, self.per_cell = label, blocks, models, mode, per_cell
        self.status = "starting"
        self.done = self.failures = self.planned = self.pushed = self.skipped = 0
        self.total = 0
        self.current_model = ""
        self.last_error = ""
        self.log: list[str] = []
        self.started = time.time()
        self.finished: Optional[float] = None
        self.stop = False
        self.interrupted = False
        self.experiment = ""

    def say(self, msg: str) -> None:
        self.log.append(time.strftime("%H:%M:%S ") + msg)
        self.log = self.log[-300:]

    def as_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if k != "stop"}
        d["elapsed_s"] = round((self.finished or time.time()) - self.started, 1)
        return d


JOB: dict[str, Optional[Job]] = {"current": None}


def _run_job(job: Job, interface: str, reasoning: str) -> None:
    try:
        cfg = engine.load_cfg()
        stim = engine.load_stim()
        snap = sheetdb.current_snapshot()
        info = engine.prepare(cfg, stim, snap["sha"] if snap else None, pilot=job.mode == "pilot")
        job.experiment = info["experiment"]
        if info.get("archived"):
            job.say(f"The settings or data changed since the last pilot, so the old pilot trials were moved to "
                    f"{info['archived']} (nothing deleted) and a fresh pilot starts.")
        st = settings()
        push = str(st.get("push_results", "TRUE")).upper() == "TRUE"
        pusher = sheetdb.SheetPusher(job.experiment, job.id, snap["sha"] if snap else None, enabled=push)
        if push and pusher.db is None:
            job.say("No Sheet linked: results are saved locally and wait in the outbox until a Sheet is linked.")
        for m in job.models:
            sheetdb.mark_local_model(job.experiment, m)     # this laptop runs m (merged-in files are not re-sent)
        if push:
            try:
                n_rec = sheetdb.queue_missing(job.experiment, snap["sha"] if snap else None)
                if n_rec:
                    job.say(f"{n_rec} finished trial(s) had not reached the Sheet (the Studio was closed mid-run); "
                            f"they are queued again.")
            except Exception as e:
                job.say(f"Could not check for unsent rows: {e}")
            pusher.flush()       # rows left over from an earlier run go first
            job.pushed = pusher.pushed
        pi = engine.plan_info(cfg, stim, job.blocks)
        per_model = sum(min(n, job.per_cell) if job.per_cell else n
                        for b in pi["blocks"].values() for n in b["cells"].values())
        job.total = per_model * len(job.models)
        job.say(f"Experiment '{job.experiment}' ({'plan reused' if info.get('reused') else 'new plan saved'}). "
                f"This run: {per_model:,} trials per model in {pi['n_cells']} cells ({', '.join(job.blocks)}). "
                f"Mode: {job.mode}.")
        job.status = "running"
        for m in job.models:
            if job.stop:
                break
            job.current_model = m
            job.say(f"Running {m} ...")

            def on_record(rec: dict[str, Any]) -> None:
                job.done += 1
                if not rec.get("parse_ok"):
                    job.failures += 1
                if rec.get("error"):
                    job.last_error = str(rec["error"])[:300]
                pusher.add(rec)
                job.pushed = pusher.pushed

            try:
                r = engine.run(job.experiment, m, job.per_cell, job.blocks, interface, reasoning,
                               int(st.get("parse_retries", 1) or 1), on_record, lambda: job.stop)
                job.planned += r.get("planned", 0)
                skipped = max(0, per_model - int(r.get("planned", per_model)))   # finished in an earlier run
                job.skipped += skipped
                job.total -= skipped
                job.say(f"{m}: {r.get('ran', 0)} of {r.get('planned', 0)} trials run, {r.get('failures', 0)} not usable"
                        + (f", {skipped} already done earlier (skipped)." if skipped else "."))
            except SystemExit as e:
                job.say(f"{m} stopped: {e}")
                job.last_error = str(e)
                job.interrupted = True
            pusher.flush()
            job.pushed = pusher.pushed
            if job.interrupted:
                break
        if pusher.last_error:
            job.say(f"Some rows could not be sent to the Sheet ({pusher.last_error}); they wait in the outbox.")
        job.status = "stopped" if (job.stop or job.interrupted) else "finished"
        job.say("Stopped. Press Run again to continue where it stopped; finished trials are skipped."
                if job.status == "stopped" else "Done. Press 'Analyse all results' to update the verdicts.")
    except ValueError as e:
        job.status, job.last_error = "error", str(e)
        job.say(job.last_error)
    except Exception as e:
        job.status, job.last_error = "error", f"{type(e).__name__}: {e}"
        job.say(job.last_error)
        print(traceback.format_exc())
    finally:
        job.finished = time.time()
        if job.experiment:
            snap = sheetdb.current_snapshot()
            row = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "run_id": job.id,
                   "experiment": job.experiment, "blocks": ", ".join(job.blocks), "models": ", ".join(job.models),
                   "mode": job.mode, "trials_planned": job.total, "trials_done": job.done, "failures": job.failures,
                   "snapshot_sha": snap["sha"] if snap else "yaml", "git_commit": _git_commit(),
                   "status": job.status, "notes": job.label}
            try:
                sheetdb.log_run_locally(job.experiment, row)
            except Exception as e:
                job.say(f"Could not write runs.jsonl: {e}")
            db = sheetdb.get_db()
            if db is not None:
                try:
                    db.append("Runs", [row])
                except Exception as e:
                    sheetdb.outbox_runs_add(job.experiment, row)
                    job.say(f"Could not write the Runs tab ({e}); the row waits and goes with 'Send pending rows'.")


# ----------------------------------------------------------------------------- request models
class SourceIn(BaseModel):
    sheet_url: str
    sheet_token: str


class StarterIn(BaseModel):
    overwrite: bool = False


class PreviewIn(BaseModel):
    hypothesis_id: str
    cell: Optional[str] = None
    block: Optional[str] = None
    seed: Optional[int] = None


class ModelIn(BaseModel):
    name: str
    preset: str = "ollama"
    model: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    temperature: float = 1.0
    max_tokens: int = 400
    num_ctx: int = 16384
    supports_vision: bool = False
    family: str = ""
    size_b: Optional[float] = None


class RunIn(BaseModel):
    hypothesis_id: str
    scope: str = "hypothesis"     # hypothesis | primary | all
    models: list[str]
    mode: str = "pilot"           # pilot | full
    per_cell: int = 20
    interface: str = "text"
    reasoning: str = "low"


# ----------------------------------------------------------------------------- app
def create_studio(site_port: Optional[int] = None, start_site: bool = True) -> FastAPI:
    load_env()
    app = FastAPI(title="How AI Shopping Agents Read Product Reviews · Studio")
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="studio_static")
    site = None
    if start_site:
        from review_lab.screenshots import LocalSite
        try:
            site = LocalSite(experiment=None, port=site_port).__enter__()
        except Exception as e:
            raise SystemExit(f"Could not start the hotel website on port {site_port}: {e}\nAnother 'python -m review_lab "
                             f"serve' or Studio is probably still running. Close it, or start with another port: "
                             f"python -m review_lab studio --site-port 8790")
    site_url = site.base_url if site else ""

    def hyp(hid: str) -> dict[str, Any]:
        for h in hypotheses():
            if h["hypothesis_id"] == hid:
                return h
        raise HTTPException(404, f"Unknown hypothesis {hid}")

    def models_list() -> list[dict[str, Any]]:
        from review_lab.models import MODELS_DIR, ModelConfig, is_test_agent
        out = []
        for p in sorted(MODELS_DIR.glob("*.yaml")):
            try:
                c = ModelConfig.load(str(p))
            except Exception as e:
                out.append({"name": p.stem, "error": str(e)})
                continue
            needs = c.api_key_env or ""
            test = is_test_agent(c.name, c.provider)
            out.append({"name": c.name, "provider": c.provider, "model": c.model, "base_url": c.base_url,
                        "serving": c.serving, "vision": c.supports_vision, "temperature": c.temperature,
                        "key_env": needs, "key_set": (not needs) or bool(os.getenv(needs)), "test_agent": test,
                        "size_b": c.size_b, "local": p.stem.startswith("local-"),
                        "sec_per_call": engine.seconds_per_call(c.model or c.name, c.provider, test)})
        out.sort(key=lambda m: (bool(m.get("test_agent")), m["name"]))
        return out

    @app.get("/", response_class=HTMLResponse)
    def index():
        return HTMLResponse((STATIC / "index.html").read_text(encoding="utf-8"))

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():      # no icon: answer 204 so the browser console stays free of 404 errors
        from fastapi import Response
        return Response(status_code=204)

    @app.get("/api/state")
    def state():
        local = sheetdb.load_local_settings()
        try:
            cfg = engine.load_cfg()
            exp = cfg["experiment_name"]
            blocks = [{"name": b["name"], "enabled": b.get("enabled", True), "arm": b.get("arm"), "cells": b.get("cells", [])}
                      for b in cfg["blocks"]]
            cfg_err = ""
        except Exception as e:
            exp, blocks, cfg_err = "", [], f"{type(e).__name__}: {e}"
        counts = engine.raw_counts(exp) if exp else {}
        pilot_counts = engine.raw_counts(exp + engine.PILOT_SUFFIX) if exp else {}
        return {"source": source_info(), "sheet_linked": bool(local.get("sheet_url")),
                "sheet_url_hint": (local.get("sheet_url", "")[:60] + "...") if local.get("sheet_url") else "",
                "sheet_name": sheetdb.SHEET_NAME, "sheet_doc_url": sheetdb.SHEET_URL, "script_expected": sheetdb.EXPECTED_SCRIPT_VERSION,
                "settings": {k: v for k, v in settings().items() if k != "api_token"}, "experiment": exp,
                "config_error": cfg_err, "blocks": blocks, "hypotheses": hypotheses(), "raw_counts": counts, "pilot_counts": pilot_counts,
                "pilot_experiment": exp + engine.PILOT_SUFFIX if exp else "",
                "models": models_list(), "presets": PROVIDER_PRESETS, "site_url": site_url,
                "job": JOB["current"].as_dict() if JOB["current"] else None}

    # ---- data source ----
    @app.post("/api/source")
    def set_source(body: SourceIn):
        db = sheetdb.AppsScriptDB(body.sheet_url, body.sheet_token)
        try:
            tabs = db.read_all()
        except Exception as e:
            raise HTTPException(400, f"Could not read the Sheet: {e}")
        sheetdb.save_local_settings(sheet_url=body.sheet_url.strip(), sheet_token=body.sheet_token.strip())
        missing = [t for t in sheetdb.ALL_TABS if t not in tabs and t not in ("README", "Results", "Verdicts", "Summary", "Runs")]
        # (doGet leaves out the output tabs, so they never count as missing)
        return {"ok": True, "tabs": {k: len(v) for k, v in tabs.items()}, "missing_tabs": missing,
                "empty": not tabs.get("Scenarios"), "script": sheetdb.script_status(db.script_version)}

    @app.post("/api/push_starter")
    def push_starter(body: StarterIn):
        try:
            return {"ok": True, "tabs": sheetdb.push_starter(overwrite=body.overwrite)}
        except Exception as e:
            raise HTTPException(400, str(e))

    @app.post("/api/sync")
    def sync():
        try:
            out = sheetdb.sync_from_sheet()
        except Exception as e:
            raise HTTPException(400, str(e))
        out["models_tab"] = sheetdb.push_models()
        return out

    @app.post("/api/sync_xlsx")
    async def sync_xlsx(file: UploadFile = File(...)):
        tmp = RUNS_DIR / "_db" / "upload.xlsx"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(await file.read())
        try:
            return sheetdb.sync_from_xlsx(tmp)
        except Exception as e:
            raise HTTPException(400, f"Could not read that file: {e}")

    @app.post("/api/use_yaml")
    def use_yaml():
        sheetdb.use_repo_yaml()
        return {"ok": True}

    @app.get("/api/workbook")
    def workbook():
        p = RUNS_DIR / "_db" / "review_lab_database.xlsx"
        sheetdb.build_workbook(p)
        return FileResponse(p, filename="review_lab_database.xlsx")

    # ---- plan + preview ----
    @app.get("/api/plan_info")
    def plan_info(hypothesis_id: str):
        h = hyp(hypothesis_id)
        try:
            cfg, stim = engine.load_cfg(), engine.load_stim()
        except Exception as e:
            raise HTTPException(400, f"Cannot load the design: {e}")
        own = engine.blocks_for(h, cfg)
        return {"own": engine.plan_info(cfg, stim, [h.get("block")] if h.get("block") else own),
                "hypothesis_blocks": own, "with_needed": engine.plan_info(cfg, stim, own),
                "primary": engine.plan_info(cfg, stim, list(engine.PRIMARY_BLOCKS)), "all": engine.plan_info(cfg, stim),
                "experiment": cfg["experiment_name"]}

    @app.post("/api/preview")
    def preview(body: PreviewIn):
        h = hyp(body.hypothesis_id)
        cfg = engine.load_cfg()
        blocks = {b["name"]: b for b in cfg["blocks"]}
        block = body.block or h.get("block")
        if block not in blocks:
            raise HTTPException(400, f"Block '{block}' is not in experiment.yaml")
        cells = blocks[block]["cells"]
        cell = body.cell if body.cell in cells else cells[0]
        try:
            p = engine.preview(block, cell, seed=body.seed)
        except Exception as e:
            raise HTTPException(400, f"{type(e).__name__}: {e}")
        p["cells"] = cells
        p["page_url"] = site_url + p["site_path"] if site_url else ""
        p["json_url"] = site_url + p["json_path"] if site_url else ""
        return p

    # ---- models ----
    @app.post("/api/models")
    def save_model(body: ModelIn):
        from review_lab.models import MODELS_DIR
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,60}", body.name):
            raise HTTPException(400, "Short name: letters, numbers, - _ . only")
        if not body.model.strip():
            raise HTTPException(400, "Model name is empty: type the model id, e.g. qwen2.5:3b")
        pre = PROVIDER_PRESETS.get(body.preset)
        if pre is None:
            raise HTTPException(400, "Unknown provider")
        key_env = pre["api_key_env"]
        if body.api_key:
            key_env = key_env or f"REVIEW_LAB_KEY_{re.sub(r'[^A-Z0-9]', '_', body.name.upper())}"
            save_env_key(key_env, body.api_key.strip())
        cfg = {"provider": pre["provider"], "base_url": body.base_url or pre["base_url"], "model": body.model,
               "family": body.family, "size_b": body.size_b, "serving": pre["serving"], "temperature": body.temperature,
               "max_tokens": body.max_tokens, "supports_vision": body.supports_vision}
        if pre["provider"] == "ollama":
            cfg["num_ctx"] = body.num_ctx
        if key_env:
            cfg["api_key_env"] = key_env
        path = MODELS_DIR / f"local-{body.name}.yaml"
        if (MODELS_DIR / f"{body.name}.yaml").exists() or path.exists():
            raise HTTPException(409, f"A model called '{body.name}' already exists. Pick another short name.")
        for m in models_list():
            if m.get("provider") == cfg["provider"] and str(m.get("model", "")).lower() == body.model.lower() \
                    and float(m.get("temperature") or 0) == body.temperature:
                raise HTTPException(409, f"This is the same model as '{m['name']}'. Use that one instead.")
        path.write_text("# Added from the Review Lab Studio. API keys are NOT stored here (see .env).\n" +
                        yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        return {"ok": True, "name": path.stem, "sheet": sheetdb.push_models()}

    @app.delete("/api/models/{name}")
    def delete_model(name: str):
        from review_lab.models import MODELS_DIR
        stored = name if name.startswith("local-") else f"local-{name}"     # accept the short name too
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,70}", stored):
            raise HTTPException(400, "Not a model name")
        p = MODELS_DIR / f"{stored}.yaml"
        if not p.exists():
            raise HTTPException(400, f"No model '{name}' added from the Studio. Only those (local-...) can be removed here; "
                                     f"the built-in models live in review_lab/config/models/.")
        p.unlink()
        return {"ok": True, "sheet": sheetdb.push_models()}

    @app.post("/api/models/{name}/test")
    def test_model(name: str):
        try:
            return engine.hello(name)
        except Exception as e:
            return {"parse_ok": False, "error": f"{type(e).__name__}: {e}"}

    # ---- runs ----
    @app.post("/api/run")
    def start_run(body: RunIn):
        cur = JOB["current"]
        if cur and cur.status in ("starting", "running"):
            raise HTTPException(409, "A run is already in progress")
        if not body.models:
            raise HTTPException(400, "Tick at least one model on the Models tab")
        cfg = engine.load_cfg()
        enabled = [b["name"] for b in cfg["blocks"] if b.get("enabled", True)]
        if body.scope == "primary":
            blocks, label = [b for b in engine.PRIMARY_BLOCKS if b in enabled], "all primary blocks"
        elif body.scope == "all":
            blocks, label = enabled, "all enabled blocks"
        else:
            h = hyp(body.hypothesis_id)
            blocks = engine.blocks_for(h, cfg)
            label = h["hypothesis_id"] + (" (A-A gate)" if blocks == ["aa_control"] else " (+ A-A control)")
        if not blocks:
            raise HTTPException(400, "None of the needed blocks is enabled (Blocks tab / experiment.yaml).")
        per_cell = max(1, body.per_cell) if body.mode == "pilot" else None
        job = Job(label, blocks, body.models, body.mode, per_cell)
        JOB["current"] = job
        threading.Thread(target=_run_job, args=(job, body.interface, body.reasoning), daemon=True).start()
        return job.as_dict()

    @app.post("/api/progress")
    def progress(body: RunIn):
        """How many trials of this exact selection are already done (so the Run tab can say 'press Run to
        continue' after a stop, a crash or a closed terminal)."""
        cfg = engine.load_cfg()
        enabled = [b["name"] for b in cfg["blocks"] if b.get("enabled", True)]
        if body.scope == "primary":
            blocks = [b for b in engine.PRIMARY_BLOCKS if b in enabled]
        elif body.scope == "all":
            blocks = enabled
        else:
            blocks = engine.blocks_for(hyp(body.hypothesis_id), cfg)
        exp = engine.experiment_for(cfg, "pilot" if body.mode == "pilot" else "main")
        per_cell = max(1, body.per_cell) if body.mode == "pilot" else None
        return {"experiment": exp, **engine.progress(exp, body.models, blocks, per_cell, body.interface, body.reasoning)}

    @app.post("/api/stop")
    def stop():
        if JOB["current"]:
            JOB["current"].stop = True
        return {"ok": True}

    @app.get("/api/job")
    def job():
        return JOB["current"].as_dict() if JOB["current"] else {}

    # ---- results ----
    def _exp(data: str = "main") -> str:
        if data not in ("main", "pilot"):
            raise HTTPException(400, "data must be main or pilot")
        return engine.experiment_for(engine.load_cfg(), data)

    def _analysis_dir(data: str = "main") -> Path:
        return RUNS_DIR / _exp(data) / "analysis"

    @app.get("/api/verdicts")
    def last_verdicts(data: str = "main"):
        import pandas as pd
        p = _analysis_dir(data) / "verdicts.csv"
        if not p.exists():
            return {"rows": [], "figures": [], "data": data, "experiment": _exp(data)}
        df = pd.read_csv(p, keep_default_na=False, na_values=[""])
        rows = [{k: _clean(v) for k, v in r.items()} for r in df.to_dict("records")]
        figs = sorted(f.name for f in _analysis_dir(data).glob("fig_*.png"))
        sp = _analysis_dir(data) / "00_summary.csv"
        summary, scols = [], []
        if sp.exists():
            sd = pd.read_csv(sp, keep_default_na=False, na_values=[""])
            summary, scols = [{k: _clean(v) for k, v in r.items()} for r in sd.to_dict("records")], list(sd.columns)
        return {"rows": rows, "csv": str(p), "figures": figs, "data": data, "experiment": _exp(data),
                "summary": summary, "summary_columns": scols,
                "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))}

    @app.get("/api/figure/{name}")
    def figure(name: str, data: str = "main"):
        if not re.fullmatch(r"fig_[A-Za-z0-9_]+\.png", name):
            raise HTTPException(404, "no such figure")
        p = _analysis_dir(data) / name
        if not p.exists():
            raise HTTPException(404, "no such figure")
        return FileResponse(p)

    @app.post("/api/analyze")
    def analyze(data: str = "main"):
        import pandas as pd
        from review_lab import analysis, verdicts
        from review_lab.export import provenance_warnings
        exp = _exp(data)
        raw = RUNS_DIR / exp / "raw"
        if not raw.exists() or not any(raw.glob("*.jsonl")):
            raise HTTPException(400, f"No results yet for '{exp}'." + (" Run a pilot first." if data == "pilot" else
                                     " The main run is empty: pilots are kept separately (choose 'Pilot data')."))
        try:
            engine.export(exp)
            res = analysis.compute(exp, settings())
            out = analysis.analyze(exp, settings())
            rows = verdicts.build_rows(res, hypotheses(), settings(), exp, pilot=(data == "pilot"))
        except SystemExit as e:
            raise HTTPException(400, str(e))
        except Exception as e:
            print(traceback.format_exc())
            raise HTTPException(500, f"Analysis failed: {type(e).__name__}: {e}")
        _, srows, scols = verdicts.write_summary(res, rows, hypotheses(), out)
        rows = verdicts.round_rows(rows)
        pd.DataFrame(rows, columns=verdicts.VERDICT_COLUMNS).to_csv(out / "verdicts.csv", index=False, encoding="utf-8-sig")
        pushed = None
        db = sheetdb.get_db()
        if db is not None and data == "pilot":
            pushed = "pilot verdicts stay local (the Verdicts tab holds the main run only)"
        elif db is not None:
            try:
                clean = [{k: ("" if _clean(v) is None else v) for k, v in r.items()} for r in rows]
                pushed = db.replace("Verdicts", clean, verdicts.VERDICT_COLUMNS)
                db.replace("Summary", [{k: ("" if _clean(v) is None else v) for k, v in r.items()} for r in srows], scols)
            except Exception as e:
                pushed = f"failed: {e}"
        return {"rows": [{k: _clean(v) for k, v in r.items()} for r in rows], "pushed": pushed,
                "summary": [{k: _clean(v) for k, v in r.items()} for r in srows], "summary_columns": scols,
                "figures": sorted(f.name for f in out.glob("fig_*.png")), "folder": str(out), "data": data,
                "experiment": exp,
                "models_tab": sheetdb.push_models() if db is not None else None,
                "warnings": provenance_warnings(exp)}

    @app.get("/api/results_workbook")
    def results_workbook(data: str = "main"):
        exp = _exp(data)
        raw = RUNS_DIR / exp / "raw"
        if not raw.exists() or not any(raw.glob("*.jsonl")):
            raise HTTPException(400, f"No results yet for '{exp}'.")
        try:
            p = sheetdb.write_results_workbook(exp, hypotheses=hypotheses(), settings=settings())
        except Exception as e:
            print(traceback.format_exc())
            raise HTTPException(500, f"Could not build the workbook: {type(e).__name__}: {e}")
        return FileResponse(p, filename=f"{exp}_results.xlsx")

    @app.post("/api/push_pending")
    def push_pending():
        try:
            out = {"pushed": 0, "pending": 0}
            for d in ("main", "pilot"):
                snap = sheetdb.current_snapshot()
                sheetdb.queue_missing(_exp(d), snap["sha"] if snap else None)
                r = sheetdb.push_pending(_exp(d))
                out["pushed"] += r.get("pushed", 0)
                out["pending"] += r.get("pending", 0)
                if r.get("error"):
                    out["error"] = r["error"]
            return out
        except Exception as e:
            raise HTTPException(400, str(e))

    def _shutdown():
        if site is not None:
            site.__exit__(None, None, None)

    app.router.on_shutdown.append(_shutdown)

    return app


def main(port: int = 8800, site_port: Optional[int] = None) -> None:
    import uvicorn
    uvicorn.run(create_studio(site_port=site_port), host="127.0.0.1", port=port, log_level="warning")
