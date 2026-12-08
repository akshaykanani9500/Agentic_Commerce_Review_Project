"""Review Lab: how open-weight AI shopping agents read eWOM signals (review volume, valence, composite
valence-volume and consistency; Babic Rosario et al., 2016, JMR) when choosing a hotel room.

Successor of Hotel Lab (legacy_reference/hotel_lab), which was built on ACES
(Allouah et al., 2025, arXiv:2508.02630, github.com/mycustomai/ACES).
"""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
STIMULI_DIR = PACKAGE_DIR / "stimuli"
CONFIG_DIR = PACKAGE_DIR / "config"
RUNS_DIR = REPO_ROOT / "runs"

__version__ = "0.3.0"
