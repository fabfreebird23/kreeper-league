"""Unit tests for the playoff Home's bracket helpers (kreeper/playoff_home.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kreeper import playoff_home as ph  # noqa: E402


def test_round_weeks_for_two_week_rounds():
    assert ph._round_weeks({"start": 14, "round_weeks": [2, 2]}) == [[14, 15], [16, 17]]


def test_seeded_bracket_is_1v4_2v3_and_5v8_6v7():
    wb, lb = ph._seeded_bracket(["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"], 4)
    r1 = [(m["t1"], m["t2"]) for m in wb if m["r"] == 1]
    assert r1 == [("s1", "s4"), ("s2", "s3")]
    assert [(m["t1"], m["t2"]) for m in lb if m["r"] == 1] == [("s5", "s8"), ("s6", "s7")]
    final = next(m for m in wb if m.get("p") == 1)
    assert final["t1_from"] == {"w": 1} and final["t2_from"] == {"w": 2}
