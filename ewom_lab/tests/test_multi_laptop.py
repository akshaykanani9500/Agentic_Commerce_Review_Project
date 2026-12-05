"""Safety checks for the run sequence and for splitting models over several laptops
(docs/SEQUENCE_AND_SECOND_LAPTOP.md)."""
from __future__ import annotations

import json

import pytest


def _aa_only(cfg, name):
    return {**cfg, "experiment_name": name,
            "blocks": [dict(b, enabled=(b["name"] == "aa_control")) for b in cfg["blocks"]]}


def test_changed_settings_archive_the_old_pilot_but_block_the_main_run(tmp_path, monkeypatch):
    from ewom_lab import design
    from ewom_lab.studio import engine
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
    from ewom_lab import sheetdb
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
    from ewom_lab.export import provenance
    rows, warn = provenance([_rec("ollama-qwen2.5-7b", "aaa"), _rec("ollama-llama3.1-8b", "aaa")])
    assert len(rows) == 2 and warn == []
    _, warn = provenance([_rec("ollama-qwen2.5-7b", "aaa"), _rec("ollama-llama3.1-8b", "bbb")])
    assert any("different Sheet snapshots" in w for w in warn)
    _, warn = provenance([_rec("ollama-qwen2.5-7b", "aaa", digest="d1"), _rec("ollama-qwen2.5-7b", "aaa", digest="d2")])
    assert any("more than one model_digest" in w for w in warn)
    _, warn = provenance([_rec("ollama-qwen2.5-7b", "aaa", man="m1"), _rec("ollama-llama3.1-8b", "aaa", man="m2")])
    assert any("git commit" in w for w in warn)
