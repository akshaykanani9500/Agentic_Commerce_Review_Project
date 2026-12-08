"""Safety checks for the run sequence and for splitting models over several laptops
(docs/SEQUENCE_AND_SECOND_LAPTOP.md)."""
from __future__ import annotations

import json

import pytest


def _aa_only(cfg, name):
    return {**cfg, "experiment_name": name,
            "blocks": [dict(b, enabled=(b["name"] == "aa_control")) for b in cfg["blocks"]]}


def test_changed_settings_archive_the_old_pilot_but_block_the_main_run(tmp_path, monkeypatch):
    from review_lab import design
    from review_lab.studio import engine
    monkeypatch.setattr(engine, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(design, "RUNS_DIR", tmp_path)
    stim = engine.load_stim()
    cfg = _aa_only(engine.load_cfg(), "seq_v1")
    for pilot in (True, False):
        info = engine.prepare(cfg, stim, None, pilot=pilot)
        raw = tmp_path / info["experiment"] / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        (raw / "m__text__low.jsonl").write_text('{"trial_id": "x"}\n', encoding="utf-8")
    changed = {**cfg, "parse_retries": 2}
    # pilot: the old pilot is moved aside (not deleted) and a fresh pilot plan is made
    info = engine.prepare(changed, stim, None, pilot=True)
    assert info["experiment"] == "seq_v1_pilot" and info.get("archived")
    old = list((tmp_path / "_old_pilots").glob("seq_v1_pilot_*"))
    assert len(old) == 1 and (old[0] / "raw" / "m__text__low.jsonl").exists()
    assert not (tmp_path / "seq_v1_pilot" / "raw").exists()
    # main run: still refused, so old and new data never mix
    with pytest.raises(ValueError, match="experiment_name"):
        engine.prepare(changed, stim, None)
    assert (tmp_path / "seq_v1" / "raw" / "m__text__low.jsonl").exists()


def test_snapshot_folder_copied_from_another_laptop_is_found(tmp_path, monkeypatch):
    from review_lab import sheetdb
    db = tmp_path / "_db"
    snap = db / "snapshot_abc123"
    (snap / "stimuli").mkdir(parents=True)
    (snap / "experiment.yaml").write_text("x: 1\n", encoding="utf-8")
    info = {"sha": "abc123", "dir": "C:\\Users\\someone\\code\\repo\\runs\\_db\\snapshot_abc123",
            "stimuli_dir": "C:\\Users\\someone\\code\\repo\\runs\\_db\\snapshot_abc123\\stimuli",
            "experiment_yaml": "C:\\Users\\someone\\code\\repo\\runs\\_db\\snapshot_abc123\\experiment.yaml"}
    (db / "current.json").write_text(json.dumps(info), encoding="utf-8")
    monkeypatch.setattr(sheetdb, "DB_DIR", db)
    monkeypatch.setattr(sheetdb, "CURRENT", db / "current.json")
    got = sheetdb.current_snapshot()
    assert got and got["sha"] == "abc123" and got["stimuli_dir"] == str(snap / "stimuli")
    assert got["experiment_yaml"] == str(snap / "experiment.yaml")


def _rec(model, sha, man="m1", digest="d1"):
    return {"trial_id": "t", "arm_name": f"{model}__text__low", "snapshot_sha": sha, "manifest_sha": man,
            "model_version": {"digest": digest}, "num_ctx": 16384, "max_tokens": 400, "timestamp": "2026"}


def test_provenance_warns_when_laptops_used_different_snapshots():
    from review_lab.export import provenance
    rows, warn = provenance([_rec("ollama-qwen2.5-3b", "aaa"), _rec("ollama-llama3.2-3b", "aaa")])
    assert len(rows) == 2 and warn == []
    _, warn = provenance([_rec("ollama-qwen2.5-3b", "aaa"), _rec("ollama-llama3.2-3b", "bbb")])
    assert any("different Sheet snapshots" in w for w in warn)
    _, warn = provenance([_rec("ollama-qwen2.5-3b", "aaa", digest="d1"), _rec("ollama-qwen2.5-3b", "aaa", digest="d2")])
    assert any("more than one model_digest" in w for w in warn)
    _, warn = provenance([_rec("ollama-qwen2.5-3b", "aaa", man="m1"), _rec("ollama-llama3.2-3b", "aaa", man="m2")])
    assert any("git commit" in w for w in warn)


# ---------------------------------------------------------------- Sheet recording and resume
class FakeDB:
    """Stands in for the Apps Script web app; can be switched offline."""
    def __init__(self):
        self.tabs, self.offline = {"Results": [], "Runs": []}, False

    def append(self, tab, rows):
        if self.offline:
            raise RuntimeError("Sheet link returned HTTP 503")
        self.tabs.setdefault(tab, []).extend(rows)
        return len(rows)


def _small_exp(name):
    from review_lab import RUNS_DIR
    from review_lab.design import build_plan, load_config, save_plan
    import shutil
    shutil.rmtree(RUNS_DIR / name, ignore_errors=True)
    cfg = {**load_config(), "experiment_name": name}
    save_plan(build_plan(cfg, primary_only=True, per_cell=2), name)
    return RUNS_DIR / name


def test_sheet_rows_exactly_once_with_offline_errors_and_crash(monkeypatch):
    import shutil
    from review_lab import runner, sheetdb
    db = FakeDB()
    monkeypatch.setattr(sheetdb, "get_db", lambda: db)
    exp = "_pytest_sheet_once"
    folder = _small_exp(exp)
    try:
        real = runner.run_trial
        calls = {"n": 0}

        def flaky(client, trial, *a, **k):          # trials 6-7 hit a connection error (Ollama down)
            calls["n"] += 1
            rec = real(client, trial, *a, **k)
            return {**rec, "error": "ConnectError: refused", "parse_ok": False} if calls["n"] in (6, 7) else rec

        monkeypatch.setattr(runner, "run_trial", flaky)
        pusher = sheetdb.SheetPusher(exp, "r1", "sha", enabled=True, batch=5)
        state = {"i": 0}

        def on_record(rec):
            state["i"] += 1
            db.offline = 10 <= state["i"] < 30        # the Sheet goes offline for a while
            pusher.add(rec)
        res = runner.run(exp, ["no-ai-test"], quiet=True, on_record=on_record, limit=40)
        pusher.flush()
        assert res["no-ai-test"]["api_errors"] == 2
        # the Studio is killed after a trial was logged but before its Sheet row was queued
        monkeypatch.setattr(runner, "run_trial", real)
        runner.run(exp, ["no-ai-test"], quiet=True, limit=45)      # 2 error trials re-run + 5 new, none queued
        assert sheetdb.queue_missing(exp, "sha") == 0             # no model marked as run on this laptop yet
        sheetdb.mark_local_model(exp, "no-ai-test")                # the Studio marks each model it runs
        assert sheetdb.queue_missing(exp, "sha") == 7
        assert sheetdb.push_pending(exp)["pending"] == 0
        assert sheetdb.push_pending(exp)["pushed"] == 0           # sending again never duplicates
        keys = [r["trial_id"] for r in db.tabs["Results"]]
        assert len(keys) == len(set(keys)) == 45 and not any(r["error"] for r in db.tabs["Results"])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_raw_file_merged_from_laptop_b_is_not_sent_to_the_sheet_again(monkeypatch):
    """Final verification 3: after copying laptop B's raw file into laptop A (page 5 of the run guide), the next
    run or 'Send pending rows' on laptop A re-queued all of B's trials, which B had already sent: every
    gemma row appeared twice in the Results tab. Only models run on this laptop are recovered now."""
    import shutil
    from review_lab import runner, sheetdb
    db = FakeDB()
    monkeypatch.setattr(sheetdb, "get_db", lambda: db)
    exp = "_pytest_merge_once"
    folder = _small_exp(exp)
    try:
        pusher = sheetdb.SheetPusher(exp, "rA", "sha", enabled=True, batch=5)
        sheetdb.mark_local_model(exp, "no-ai-test")
        runner.run(exp, ["no-ai-test"], quiet=True, on_record=pusher.add, limit=20)
        pusher.flush()
        assert len(db.tabs["Results"]) == 20
        # laptop B's file (same trials, another model, sent to the Sheet by laptop B) is copied in
        recs = runner.read_jsonl(runner.raw_path(exp, "no-ai-test"))
        b = runner.raw_path(exp, "ollama-gemma3-4b")
        b.write_text("".join(json.dumps({**r, "model_name": "ollama-gemma3-4b"}) + "\n" for r in recs),
                     encoding="utf-8")
        assert sheetdb.queue_missing(exp, "sha") == 0
        assert sheetdb.push_pending(exp)["pushed"] == 0
        assert len(db.tabs["Results"]) == 20
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_runner_stops_when_the_model_server_dies_and_resumes(monkeypatch):
    import shutil
    from review_lab import runner
    from review_lab.studio import engine
    exp = "_pytest_resume"
    folder = _small_exp(exp)
    try:
        real = runner.run_trial
        calls = {"n": 0}

        def dies(client, trial, *a, **k):            # the server dies after 20 good calls
            calls["n"] += 1
            if calls["n"] > 20:
                return {**real(client, trial, *a, **k), "error": "ConnectError: refused", "parse_ok": False}
            return real(client, trial, *a, **k)
        monkeypatch.setattr(runner, "run_trial", dies)
        with pytest.raises(SystemExit, match="press Run again"):
            runner.run(exp, ["no-ai-test"], quiet=True)
        assert calls["n"] == 20 + runner.STOP_AFTER_API_ERRORS     # it did not burn through the whole plan
        plan_n = len(runner.load_plan(exp))
        p = engine.progress(exp, ["no-ai-test"], [], None)
        assert p == {"planned": plan_n, "done": 20, "per_model": {"no-ai-test": 20}}
        monkeypatch.setattr(runner, "run_trial", real)
        r = runner.run(exp, ["no-ai-test"], quiet=True)
        assert r["no-ai-test"]["planned"] == plan_n - 20
        assert engine.progress(exp, ["no-ai-test"], [], None)["done"] == plan_n
        from review_lab.export import load_raw
        assert len(load_raw(exp)) == plan_n and not any(x.get("error") for x in load_raw(exp))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_run_tab_shows_resume_line():
    from pathlib import Path
    html = (Path(__file__).parents[1] / "studio" / "static" / "index.html").read_text(encoding="utf-8")
    assert "/api/progress" in html and "press Run to continue where it stopped" in html


def test_progress_endpoint_answers():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab.studio import app as studio_app
    c = TestClient(studio_app.create_studio(start_site=False))
    r = c.post("/api/progress", json={"hypothesis_id": "P1a", "scope": "primary", "models": ["no-ai-test"],
                                      "mode": "full", "per_cell": 20})
    assert r.status_code == 200 and {"planned", "done", "per_model"} <= set(r.json())
