"""python -m review_lab.studio.report [--experiment NAME] [--pilot]

Writes runs/<exp>/analysis/results_workbook.xlsx (Summary, Verdicts, Results, Runs), the same file as the Studio's
"Download results (.xlsx)" button. `python -m review_lab report` calls the same function.
"""
from __future__ import annotations

import argparse


def main(argv=None) -> int:
    from review_lab import sheetdb
    from review_lab.studio import engine
    ap = argparse.ArgumentParser(prog="python -m review_lab report", description=__doc__)
    ap.add_argument("--experiment", default=None, help="default: experiment_name from the Settings / experiment.yaml")
    ap.add_argument("--pilot", action="store_true", help="the pilot experiment (<name>_pilot)")
    a = ap.parse_args(argv)
    exp = a.experiment or engine.experiment_for(engine.load_cfg(), "pilot" if a.pilot else "main")
    settings = sheetdb.tabs_to_settings(sheetdb.snapshot_tabs())
    p = sheetdb.write_results_workbook(exp, settings=settings)
    print(f"Results workbook written to {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
