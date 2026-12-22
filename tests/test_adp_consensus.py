"""Unit tests for the ADP merge (kreeper/adp/consensus.py): one row per player
however a source spells him, and a position on every row."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kreeper import config, sleeper  # noqa: E402
from kreeper.adp import consensus, espn  # noqa: E402
from kreeper.adp.base import AdpRow  # noqa: E402

PLAYERS = {
    "1": {"full_name": "Kenneth Walker", "position": "RB", "team": "KC", "active": True},
    "2": {"full_name": "Kenneth Walker", "position": "WR", "team": None, "active": False},
    "3": {"full_name": "Jayden Higgins", "position": "WR", "team": "HOU", "active": True},
    "HOU": {"first_name": "Houston", "last_name": "Texans", "position": "DEF", "team": "HOU", "active": True},
}


@pytest.fixture(autouse=True)
def _scratch(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(sleeper, "get_players", lambda: PLAYERS)


def _build(monkeypatch, rows):
    monkeypatch.setattr(consensus, "collect_rows", lambda s, sc: (rows, {"espn": "ok"}))
    consensus.build(2026, "ppr")
    return consensus.load(2026)


def test_ken_walker_and_kenneth_walker_iii_are_one_player(monkeypatch):
    df = _build(monkeypatch, [AdpRow("Underdog", "Ken Walker", "", "", 13.0),
                              AdpRow("ESPN", "Kenneth Walker III", "RB", "", 15.0)])
    assert len(df) == 1
    r = df.iloc[0]
    assert (r["name"], r["position"], r["consensus_adp"], r["n_sources"]) == ("Kenneth Walker III", "RB", 14.0, 2)
    assert consensus.adp_lookup(2026)["kennethwalkeriii"] == 1.0


def test_positions_come_from_sleeper_when_no_source_has_one(monkeypatch):
    df = _build(monkeypatch, [AdpRow("Underdog", n, "", "", a) for n, a in
                              (("Ken Walker", 13.0), ("Jayden Higgins", 90.0), ("Houston Texans", 120.0),
                               ("Nobody Knows", 300.0))])
    assert dict(zip(df["name"], df["position"])) == {
        "Ken Walker": "RB", "Jayden Higgins": "WR", "Houston Texans": "DST", "Nobody Knows": ""}


def test_load_never_returns_nan_even_from_an_old_file_with_sleeper_down(monkeypatch, tmp_path):
    pd.DataFrame([{"key": "x", "name_key": "x", "name": "Ken Walker", "position": None,
                   "consensus_adp": 14.8, "consensus_rank": 1.0}]).to_csv(tmp_path / "adp_2026.csv", index=False)
    assert consensus.load(2026)["position"].tolist() == ["RB"]

    def down():
        raise RuntimeError("no network")
    monkeypatch.setattr(sleeper, "get_players", down)
    assert consensus.load(2026)["position"].tolist() == [""]


def test_movement_reads_old_snapshots_under_todays_names(tmp_path):
    hist = {"2026-07-01": {"kenwalker": [18, "Ken Walker", "nan"],
                           "kennethwalkeriii": [28, "Kenneth Walker III", "RB"]},
            "2026-07-05": {"kennethwalkeriii": [16, "Kenneth Walker III", "RB"]}}
    (tmp_path / "adp_history_2026.json").write_text(json.dumps(hist))
    assert consensus.adp_movement(2026)["moves"] == [
        {"name": "Kenneth Walker III", "pos": "RB", "now": 16, "was": 18, "delta": 2}]


def _espn(monkeypatch, adps):
    class R:
        def json(self):
            return {"players": [{"player": {"fullName": f"P{i}", "defaultPositionId": 2,
                                            "ownership": {"averageDraftPosition": a}}} for i, a in enumerate(adps)]}
    monkeypatch.setattr(espn, "http_get", lambda *a, **k: R())
    return espn.fetch(2026)


def test_espns_flat_out_of_season_adp_is_an_error_not_a_ranking(monkeypatch):
    with pytest.raises(ValueError, match="same ADP"):
        _espn(monkeypatch, [170.0, 170.0, 170.0])
    assert [r.adp for r in _espn(monkeypatch, [1.4, 2.2, 0, 170.0])] == [1.4, 2.2, 170.0]
