"""Unit tests for the ADP merge (kreeper/adp/consensus.py): one row per player
however a source spells him, and a position on every row."""
import json
import random
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kreeper import config, sleeper  # noqa: E402
from kreeper.adp import consensus, espn  # noqa: E402
from kreeper.adp.base import AdpRow  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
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


def test_days_saved_before_sites_were_recorded_load_but_are_never_compared(tmp_path, monkeypatch):
    flat = {"2026-07-01": {"a": [18, "A", "nan"]}, "2026-07-04": {"a": [16, "A", "RB"]}}
    (tmp_path / "adp_history_2026.json").write_text(json.dumps(flat))
    mv = consensus.adp_movement(2026, today="2026-07-05")
    assert (mv["moves"], mv["latest"], mv["mismatch"]) == ([], "2026-07-04", True)
    # and the daily job still adds to and prunes that file
    _build(monkeypatch, [AdpRow(s, "A", "RB", "", 1.0) for s in ("CBS", "MFL", "NFFC")])
    assert consensus.snapshot(2026, day="2026-07-05", keep_days=2) == 2
    days = json.loads((tmp_path / "adp_history_2026.json").read_text())["days"]
    assert {d: v["sites"] for d, v in days.items()} == {"2026-07-04": None, "2026-07-05": ["CBS", "MFL", "NFFC"]}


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


def _history(tmp_path, *days):
    (tmp_path / "adp_history_2026.json").write_text(json.dumps(
        {"players": {"a": ["A", "RB"]},
         "days": {d: {"sites": ["CBS", "MFL", "NFFC"], "adp": {"a": [10 - i] * 3}} for i, d in enumerate(days)}}))


def test_movement_never_reaches_outside_its_window(tmp_path):
    # the June/July gap that was shown as "Last 7 days"
    _history(tmp_path, "2026-06-10", "2026-06-15", "2026-07-28")
    mv = consensus.adp_movement(2026, 7, today="2026-07-28")
    assert (mv["moves"], mv["latest"], mv["stale"]) == ([], "2026-07-28", False)


def test_movement_is_empty_when_the_newest_snapshot_is_old(tmp_path):
    _history(tmp_path, "2026-07-27", "2026-07-28")
    assert len(consensus.adp_movement(2026, 7, today="2026-07-29")["moves"]) == 1
    mv = consensus.adp_movement(2026, 7, today="2026-12-22")
    assert (mv["moves"], mv["latest"], mv["stale"]) == ([], "2026-07-28", True)


def test_movement_reports_the_days_it_really_covers(tmp_path):
    _history(tmp_path, "2026-07-28", "2026-12-20", "2026-12-21", "2026-12-23")
    mv = consensus.adp_movement(2026, 7, today="2026-12-23")
    assert (mv["prior"], mv["latest"], mv["span"]) == ("2026-12-20", "2026-12-23", 3)
    assert consensus.adp_movement(2026, 2, today="2026-12-23")["prior"] == "2026-12-21"


def test_movement_with_no_history(tmp_path):
    assert consensus.adp_movement(2026)["moves"] == []
    _history(tmp_path)
    assert consensus.adp_movement(2026)["latest"] is None


def test_snapshots_are_capped(tmp_path):
    pd.DataFrame([{"name": "A", "position": "RB", "consensus_adp": 1.0, "consensus_rank": 1}]).to_csv(
        tmp_path / "adp_2026.csv", index=False)
    for i in range(1, 6):
        n = consensus.snapshot(2026, day=f"2026-12-0{i}", keep_days=3)
    assert n == 3
    assert sorted(json.loads((tmp_path / "adp_history_2026.json").read_text())["days"]) == ["2026-12-03", "2026-12-04", "2026-12-05"]


def test_the_daily_workflow_commits_the_history():
    root = Path(__file__).resolve().parent.parent
    added = [ln for ln in (root / ".github/workflows/adp.yml").read_text().splitlines() if "git add" in ln]
    assert "data/adp_history_*.json" in added[0]
    assert "data/adp_preseason_*.json" in added[0]


SITES = ("CBS", "DraftKings", "MFL", "NFFC")
NAMES = [f"Player {chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(40)]


def _run_day(monkeypatch, day, order=NAMES, sites=SITES, espn=None):
    """One daily run, from the sites' answers to the saved day. MFL sees the
    players the other way round, so its coming or going shakes every average."""
    def fg(season, scoring):
        return [AdpRow(s, n, "RB", "", float(i + 1 if s != "MFL" else 2 * len(order) - 2 * i))
                for s in sites for i, n in enumerate(order)]

    def sleeper_down(season, scoring):
        raise ValueError("no rows")
    monkeypatch.setattr(config, "adp_sources", lambda: {"espn": espn is not None, "footballguys": True, "sleeper": True})
    monkeypatch.setattr(consensus, "PROVIDERS", {
        "footballguys": fg, "sleeper": sleeper_down,
        "espn": lambda s, sc: [AdpRow("ESPN", n, "RB", "", a) for n, a in zip(NAMES, espn)]})
    consensus.build(2026, "ppr")
    consensus.snapshot(2026, day=day)
    return consensus.adp_movement(2026, 7, today=day)


def _moved(mv):
    return {m["name"]: m["delta"] for m in mv["moves"] if m["delta"]}


def _swapped():
    return [NAMES[1], NAMES[0], *NAMES[2:]]


def test_daily_run_with_the_same_sites_shows_real_moves(monkeypatch):
    _run_day(monkeypatch, "2026-08-01", sites=SITES[:2] + SITES[3:])
    mv = _run_day(monkeypatch, "2026-08-02", order=_swapped(), sites=SITES[:2] + SITES[3:])
    assert _moved(mv) == {NAMES[0]: -1, NAMES[1]: 1}
    assert (mv["sites"], mv["dropped"]) == (["CBS", "DraftKings", "NFFC"], [])


@pytest.mark.parametrize("first,second", [(SITES, ("CBS", "DraftKings", "NFFC")), (("CBS", "DraftKings", "NFFC"), SITES)],
                         ids=["dropped out", "came back"])
def test_a_site_coming_or_going_moves_nobody(monkeypatch, first, second):
    _run_day(monkeypatch, "2026-08-01", sites=first)
    before = consensus.load(2026).set_index("name")["consensus_adp"]
    mv = _run_day(monkeypatch, "2026-08-02", sites=second)
    assert (consensus.load(2026).set_index("name")["consensus_adp"] != before).any()  # the averages did change
    assert (mv["sites"], mv["dropped"]) == (["CBS", "DraftKings", "NFFC"], ["MFL"])
    assert len(mv["moves"]) == 40 and _moved(mv) == {}
    # and a real move that day still shows
    assert _moved(_run_day(monkeypatch, "2026-08-02", order=_swapped(), sites=second)) == {NAMES[0]: -1, NAMES[1]: 1}


def test_espn_junk_is_not_used_or_recorded(monkeypatch):
    good = [float(40 - i) for i in range(40)]
    _run_day(monkeypatch, "2026-08-01", espn=good)
    for junk in ([170.0] * 40, [1.0, 2.0] + [170.0] * 38):
        mv = _run_day(monkeypatch, "2026-08-02", espn=junk)
        assert "ESPN" not in consensus.load(2026).columns
        assert consensus.load_meta(2026)["status"]["ESPN"].startswith("IGNORED")
        assert (mv["dropped"], _moved(mv)) == (["ESPN"], {})


def test_one_players_listing_coming_or_going_does_not_move_him(tmp_path):
    adp = {"a": [1, 1, 1], "b": [2, 2, 2], "c": [3, 3, 3]}
    (tmp_path / "adp_history_2026.json").write_text(json.dumps({
        "players": {k: [k.upper(), "RB"] for k in "abc"},
        "days": {"2026-08-01": {"sites": ["CBS", "MFL", "NFFC"], "adp": {**adp, "a": [1, None, 1]}},
                 "2026-08-02": {"sites": ["CBS", "MFL", "NFFC"], "adp": {**adp, "a": [1, 90, 1]}}}}))
    assert _moved(consensus.adp_movement(2026, today="2026-08-02")) == {}


def test_too_few_shared_sites_is_said_not_shown(monkeypatch):
    _run_day(monkeypatch, "2026-08-01", sites=("CBS", "DraftKings", "NFFC"))
    mv = _run_day(monkeypatch, "2026-08-02", sites=("CBS", "MFL"))
    assert (mv["moves"], mv["mismatch"], mv["latest"]) == ([], True, "2026-08-02")
    # the next full day reaches past the thin one
    assert _run_day(monkeypatch, "2026-08-03", sites=("CBS", "DraftKings", "NFFC"))["prior"] == "2026-08-01"


def test_every_saved_day_names_its_sites():
    hist = json.loads((ROOT / "data" / "adp_history_2026.json").read_text())
    for day, d in hist["days"].items():
        assert len(d["sites"]) >= 1, day
        assert all(len(v) == len(d["sites"]) for v in d["adp"].values()), day
        assert "nan" not in d["adp"] and set(d["adp"]) <= set(hist["players"]), day
        if "2026-11-09" <= day <= "2026-12-22":  # rebuilt without ESPN and MFL
            assert d["sites"] == ["CBS", "DraftKings", "Drafters", "NFFC", "Underdog"], day


def _summer(monkeypatch, state=None):
    state = state or {"season": "2026", "season_start_date": "2026-09-09"}
    monkeypatch.setattr(sleeper, "get_nfl_state", lambda: state)

    def run(day, **kw):
        _run_day(monkeypatch, day, **kw)
        return consensus.update_preseason(2026, day=day)
    return run


def test_preseason_keeps_the_first_and_last_list_before_kickoff(monkeypatch):
    run = _summer(monkeypatch)
    assert not run("2026-05-31")
    assert run("2026-06-01") and consensus.preseason_movement(2026) == {}
    assert run("2026-07-04", order=NAMES[::-1])
    assert run("2026-09-08", order=_swapped())
    assert not run("2026-09-09", order=NAMES[::-1])  # the season's first day
    assert not run("2026-12-23", order=NAMES[::-1])
    mv = consensus.preseason_movement(2026)
    assert (mv["prior"], mv["latest"]) == ("2026-06-01", "2026-09-08")
    assert _moved(mv) == {NAMES[0]: -1, NAMES[1]: 1}


def test_preseason_passes_over_thin_days_and_an_unknown_kickoff(monkeypatch):
    run = _summer(monkeypatch)
    assert not run("2026-06-01", sites=("CBS", "MFL"))
    assert run("2026-06-02")
    assert run("2026-09-07")
    assert not run("2026-09-08", sites=("CBS", "MFL"))
    assert consensus.preseason_movement(2026)["latest"] == "2026-09-07"
    assert not _summer(monkeypatch, {"season": "2025", "season_start_date": "2025-09-04"})("2026-09-08")

    def down():
        raise RuntimeError("no network")
    monkeypatch.setattr(sleeper, "get_nfl_state", down)
    assert not consensus.update_preseason(2026, day="2026-09-08")


def test_one_sites_wild_swing_is_not_a_preseason_move(monkeypatch):
    run = _summer(monkeypatch)
    run("2026-06-01")
    # MFL alone turns its list upside down
    real = consensus.collect_rows
    monkeypatch.setattr(consensus, "collect_rows", lambda s, sc: (
        [AdpRow(r.source, r.name, r.position, "", 90 - r.adp if r.source == "MFL" else r.adp) for r in real(s, sc)[0]], {}))
    run("2026-09-08")
    assert _moved(consensus.adp_movement(2026, 7, today="2026-09-08")) == {}
    assert _moved(consensus.preseason_movement(2026)) == {}


def test_the_2026_preseason(monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", ROOT / "data")
    mv = consensus.preseason_movement(2026)
    assert (mv["prior"], mv["latest"], mv["dropped"]) == ("2026-06-05", "2026-09-08", ["CBS"])
    move = {m["name"]: (m["was"], m["now"]) for m in mv["moves"]}
    assert move["MarShawn Lloyd"] == (235, 90) and move["Josh Jacobs"] == (28, 86)


def test_ties_always_rank_the_same_way(monkeypatch):
    # forty players, tied in fours, arriving in any order
    rows = [AdpRow(s, n, "RB", "", float(i // 4 + 1)) for i, n in enumerate(NAMES) for s in ("CBS", "MFL", "NFFC")]
    orders = []
    for seed in range(5):
        random.Random(seed).shuffle(rows)
        df = _build(monkeypatch, rows)
        orders.append(dict(zip(df["name"], df["consensus_rank"])))
        consensus.snapshot(2026, day=f"2026-08-0{seed + 1}")
    assert all(o == orders[0] for o in orders)
    assert list(orders[0])[:4] == NAMES[:4]  # by name within a tie
    # and the day comparison puts everyone where the table does, unmoved
    mv = consensus.adp_movement(2026, 7, today="2026-08-05")
    assert {m["name"]: m["now"] for m in mv["moves"]} == orders[0]
    assert _moved(mv) == {}


def test_the_new_tie_order_is_not_shown_as_a_move(monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", ROOT / "data")
    for window in (7, 14, 30):
        assert _moved(consensus.adp_movement(2026, window, today="2026-12-23")) == {}
