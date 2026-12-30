"""Gemeinsame Fixtures: die Mini-Instanz, die von Hand nachgerechnet ist."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def mini():
    """Vier Linien A bis D, zwei Teams, erlaubt AB, BC, AC (Paare) und D. Handrechnung in test_algorithm.py."""
    return ("D", "AB", "AC", "BC"), 2
