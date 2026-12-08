"""Verifier B regression tests (end-to-end check, docs/archive/VERIFY_B_e2e.md).

1. Analysing a pilot of ONE block (the Studio's "This hypothesis" scope, or STUDIO_GUIDE B2 step 1 "AA only")
   must not crash: before the fix, an A-A-only export crashed in _finish_family (no 'p' column), a P1-only
   export in compute() (realistic-range rows without 'p'), and a P2/P4/P5-only export in verdicts.gate_rows
   (gate table without 'estimate').
"""
from __future__ import annotations

import pandas as pd
import pytest

from review_lab import analysis, verdicts
from review_lab.tests.test_analysis_studio import simulate_export


@pytest.fixture(scope="module")
def full_export(tmp_path_factory):
    folder = tmp_path_factory.mktemp("vb_full")
    return simulate_export(folder, agents=("no-ai-test",), repeats=1, seed=5)


@pytest.mark.parametrize("blocks", [["aa_control"], ["p1_volume"], ["aa_control", "p1_volume"], ["p2_valence"],
                                    ["p4_composite"], ["p5_variance"]])
def test_one_block_pilot_analyses_without_error(full_export, tmp_path, blocks):
    out = tmp_path / "export"
    out.mkdir()
    for name in ("trials.csv", "long.csv"):
        df = pd.read_csv(full_export / name)
        df[df["block"].isin(blocks)].to_csv(out / name, index=False)
    res = analysis.compute("one_block", folder=out)
    assert len(res["tests"])
    rows = verdicts.evaluate("one_block", folder=out)
    assert rows and all("verdict" in r for r in rows)
    aa = [r for r in rows if r.get("test_id") == "AA"]
    if "aa_control" not in blocks:
        assert aa and aa[0]["verdict"] == "Not run yet"


def test_landmark_is_never_the_subject_of_a_singular_verb():
    """2. Kochi's landmark is plural ("the Chinese fishing nets"), so a bank text like "{landmark} is just a short
    ride away" rendered as "the Chinese fishing nets is ...". Texts may use {landmark} only after a preposition
    ("near {landmark}", "from {landmark}") or as "{landmark} {area}"."""
    import re
    import yaml
    from review_lab import STIMULI_DIR
    bank = yaml.safe_load((STIMULI_DIR / "review_bank.yaml").read_text(encoding="utf-8"))
    rows = bank["reviews"] if isinstance(bank, dict) else bank
    bad = [r["review_id"] for r in rows
           if re.search(r"(^|[.,;!?]\s*)\{landmark\}\s+(is|was|has)\b", f"{r.get('title', '')}. {r.get('text', '')}")]
    assert not bad, bad


def test_save_and_test_does_not_report_output_tabs_as_missing(monkeypatch):
    """3. Code.gs v4 doGet leaves out Results, Verdicts, Summary and Runs; 'Save and test' then told the user
    "Missing tabs: Summary (run setup() in Apps Script)" right after a fresh setup()."""
    import re
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from review_lab import PACKAGE_DIR, sheetdb
    from review_lab.studio import app as studio_app
    gs = (PACKAGE_DIR / "apps_script" / "Code.gs").read_text(encoding="utf-8")
    protected = re.findall(r"'(\w+)'", re.search(r"PROTECTED_READ\s*=\s*\[([^\]]*)\]", gs).group(1))
    tabs = {t: [] for t in sheetdb.ALL_TABS if t not in protected}       # what doGet returns after setup()
    monkeypatch.setattr(sheetdb.AppsScriptDB, "read_all", lambda self: tabs)
    monkeypatch.setattr(sheetdb, "save_local_settings", lambda **kw: None)
    c = TestClient(studio_app.create_studio(start_site=False))
    r = c.post("/api/source", json={"sheet_url": "https://script.google.com/macros/s/x/exec", "sheet_token": "t"})
    assert r.status_code == 200
    assert r.json()["missing_tabs"] == []


def test_code_gs_default_settings_match_sheetdb():
    """4. setup() writes Code.gs's DEFAULT_SETTINGS and 'Push starter data' then keeps the Settings tab (it has rows).
    Code.gs lacked lean_repeats and the sesoi_* margins, so the guided Sheet route planned the FULL design with
    default margins while the .xlsx route planned the lean design: the two routes gave different plans."""
    import json
    import shutil
    import subprocess
    from review_lab import PACKAGE_DIR, sheetdb
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    gs = PACKAGE_DIR / "apps_script" / "Code.gs"
    js = ("const vm=require('vm'),fs=require('fs');const c={};vm.createContext(c);"
          f"vm.runInContext(fs.readFileSync({json.dumps(str(gs))},'utf8')+';this.__d=DEFAULT_SETTINGS',c);"
          "process.stdout.write(JSON.stringify(c.__d))")
    got = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout)
    assert [r[:2] for r in got] == [list(r[:2]) for r in sheetdb.DEFAULT_SETTINGS]
