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


# ---- build_games: every bracket game, played or not ----
SEEDS = {f"s{i}": i for i in range(1, 9)}
ROUNDS = [[14, 15], [16, 17]]


def _brackets():
    return ph._seeded_bracket([f"s{i}" for i in range(1, 9)], 4)


def _dist(o, wk):
    return (100.0 + 10 * (9 - SEEDS[o]), 20.0)   # better seed projects higher


def _known(scores, kind="final"):
    """{week: {owner: (kind, value, sd, shown)}} from {week: {owner: pts}}."""
    return {w: {o: (kind, p, 0.0, p) for o, p in row.items()} for w, row in scores.items()}


def test_build_games_before_kickoff_has_round_one_set_and_round_two_open():
    wb, lb = _brackets()
    g = ph.build_games(wb, lb, ROUNDS, {}, _dist, SEEDS, {(0, 1, "s1"): 600}, 1000, 13)
    assert set(g) == {"sf1", "sf2", "final", "third", "c1", "c2", "fifth", "seventh"}
    assert (g["sf1"]["a"], g["sf1"]["b"]) == ("s1", "s4") and g["sf1"]["state"] == "future"
    assert g["sf1"]["p_a"] == 60.0
    assert [l["a"][0] for l in g["sf1"]["legs"]] == ["proj", "proj"]
    assert g["final"]["a"] is None and g["final"]["cands_a"] == ["s1", "s4"] and g["final"]["cands_b"] == ["s2", "s3"]
    assert g["seventh"]["cands_a"] == ["s5", "s8"] and g["fifth"]["state"] == "future"


def test_build_games_live_round_one_keeps_score_so_far_and_better_seed_first():
    wb, lb = _brackets()
    known = {14: {"s1": ("live", 120.0, 15.0, 30.0), "s4": ("live", 110.0, 15.0, 41.5)}}
    def dist(o, wk):     # like bracket_state's: a live week's projected final
        k = known.get(wk, {}).get(o)
        return (k[1], k[2]) if k else _dist(o, wk)
    g = ph.build_games(wb, lb, ROUNDS, known, dist, SEEDS, {}, 1000, 14)
    sf1 = g["sf1"]
    assert sf1["state"] == "live" and sf1["a"] == "s1"
    assert sf1["tot_a"] == 30.0 and sf1["tot_b"] == 41.5          # shown points, not the projection
    assert sf1["proj_a"] == 120.0 + _dist("s1", 15)[0]
    assert sf1["legs"][0]["a"] == ("live", 30.0) and sf1["legs"][1]["a"][0] == "proj"
    assert g["sf2"]["state"] == "future" and g["sf1"]["winner"] is None


def test_build_games_decided_round_one_fills_round_two_and_crowns_nobody_yet():
    wb, lb = _brackets()
    scores = {14: {f"s{i}": 100.0 for i in range(1, 9)}, 15: {f"s{i}": 100.0 for i in range(1, 9)}}
    scores[15].update({"s4": 130.0, "s2": 140.0, "s8": 150.0, "s6": 120.0})
    g = ph.build_games(wb, lb, ROUNDS, _known(scores), _dist, SEEDS, {}, 1000, 16)
    assert g["sf1"]["state"] == "final" and g["sf1"]["winner"] == "s4" and g["sf1"]["p_a"] == 0.0
    assert (g["final"]["a"], g["final"]["b"]) == ("s2", "s4")     # better seed first
    assert (g["third"]["a"], g["third"]["b"]) == ("s1", "s3")
    assert (g["fifth"]["a"], g["fifth"]["b"]) == ("s6", "s8")
    assert (g["seventh"]["a"], g["seventh"]["b"]) == ("s5", "s7")
    assert g["final"]["state"] == "future"


def test_build_games_half_decided_round_one_narrows_the_candidates():
    wb, lb = _brackets()
    scores = {14: {"s1": 100.0, "s4": 90.0}, 15: {"s1": 100.0, "s4": 90.0}}
    g = ph.build_games(wb, lb, ROUNDS, _known(scores), _dist, SEEDS, {}, 1000, 15)
    assert g["final"]["cands_a"] == ["s1"] and g["final"]["cands_b"] == ["s2", "s3"]
    assert g["third"]["cands_a"] == ["s2", "s3"] and g["third"]["cands_b"] == ["s4"]   # better seeds first


def test_build_games_tie_goes_to_sleepers_result_then_the_better_seed():
    wb, lb = _brackets()
    tie = {14: {"s2": 100.0, "s3": 100.0}, 15: {"s2": 100.0, "s3": 100.0}}
    g = ph.build_games(wb, lb, ROUNDS, _known(tie), _dist, SEEDS, {}, 1000, 16)
    assert g["sf2"]["winner"] == "s2"
    wb2 = [dict(m, w="s3") if m["m"] == 2 else m for m in wb]
    g = ph.build_games(wb2, lb, ROUNDS, _known(tie), _dist, SEEDS, {}, 1000, 16)
    assert g["sf2"]["winner"] == "s3"


def test_build_games_whole_bracket_final():
    wb, lb = _brackets()
    pts = {o: 100.0 + 10 * (9 - n) for o, n in SEEDS.items()}   # better seeds always win
    g = ph.build_games(wb, lb, ROUNDS, _known({w: pts for w in (14, 15, 16, 17)}), _dist, SEEDS, {}, 1000, 18)
    assert all(x["state"] == "final" for x in g.values())
    assert g["final"]["winner"] == "s1" and g["final"]["loser"] == "s2"
    assert g["third"]["winner"] == "s3" and g["fifth"]["winner"] == "s5" and g["seventh"]["winner"] == "s7"


def test_nfl_week_is_not_clamped_to_the_regular_season(monkeypatch):
    monkeypatch.setattr(ph.sleeper, "get_nfl_state", lambda: {"season_type": "regular", "week": 16})
    assert ph.nfl_week() == 16
    monkeypatch.setattr(ph.sleeper, "get_nfl_state", lambda: {"season_type": "off", "week": 1})
    assert ph.nfl_week() == 0


# ---- bracket_state: finish chances, and what each result does to them ----
def _mock_league(monkeypatch, strength):
    from kreeper import playoffs, sleeper
    monkeypatch.setattr(playoffs, "_settings", lambda lid: {"start": 14, "round_weeks": [2, 2], "last_regular": 13,
                                                             "playoff_teams": 4, "slots": []})
    monkeypatch.setattr(sleeper, "get_rosters", lambda lid: [{"roster_id": i, "owner_id": f"s{i}"} for i in range(1, 9)])
    monkeypatch.setattr(sleeper, "get_winners_bracket", lambda lid: [])
    monkeypatch.setattr(sleeper, "get_losers_bracket", lambda lid: [])
    monkeypatch.setattr(sleeper, "get_players", lambda: {})
    monkeypatch.setattr(sleeper, "get_matchups", lambda *a, **k: [])
    monkeypatch.setattr(playoffs, "team_strength", lambda *a, **k: strength)


def test_bracket_state_conditional_finishes_follow_each_result(monkeypatch):
    strength = {f"s{i}": {"mean": 130.0 - 5 * i, "sd": 20.0, "weekly": {}} for i in range(1, 9)}
    _mock_league(monkeypatch, strength)
    st8 = ph.bracket_state("fake", 2026, 13, [f"s{i}" for i in range(1, 9)], n_sims=3000)
    c1 = st8["games"]["c1"]                         # 5 v 8
    assert (c1["a"], c1["b"]) == ("s5", "s8")
    s8 = c1["place_if"]["s8"]
    assert set(s8["win"]) <= {5, 6} and set(s8["lose"]) <= {7, 8}
    assert abs(sum(s8["win"].values()) - 100) < 1e-6 and abs(sum(s8["lose"].values()) - 100) < 1e-6
    # the unconditional chances are the mix of the two
    p = st8["place"]["s8"]
    assert abs(sum(p.values()) - 100) < 1e-6
    sf1 = st8["games"]["sf1"]["place_if"]["s1"]
    assert set(sf1["win"]) <= {1, 2} and set(sf1["lose"]) <= {3, 4}


def test_place_if_leaves_out_outcomes_no_simulation_produced():
    cond = {(4, 1, "a", True): [10, 0, 0, 0, 0, 6, 4, 0, 0, 0]}
    out = ph.place_if(cond, 4, 1, ("a", "b"))
    assert out == {"a": {"win": {5: 60.0, 6: 40.0}}}


def test_bracket_state_breaks_a_tie_like_build_games(monkeypatch):
    """Every game ties (each team scores exactly 100 every week). Sleeper
    lists the worse seed as t1 here, so a "t1 wins ties" simulation would
    crown the 4 seed; it must crown the better seed, as build_games does,
    or the finish chances and the cards disagree."""
    from kreeper import gameday, sleeper
    flat = {f"s{i}": {"mean": 100.0, "sd": 0.0, "weekly": {}} for i in range(1, 9)}
    _mock_league(monkeypatch, flat)
    def two_round(a, b, c, d):
        return [{"m": 1, "r": 1, "t1": a, "t2": b}, {"m": 2, "r": 1, "t1": c, "t2": d},
                {"m": 3, "r": 2, "p": 1, "t1_from": {"w": 1}, "t2_from": {"w": 2}},
                {"m": 4, "r": 2, "p": 3, "t1_from": {"l": 1}, "t2_from": {"l": 2}}]
    monkeypatch.setattr(sleeper, "get_winners_bracket", lambda lid: two_round(4, 1, 3, 2))
    monkeypatch.setattr(sleeper, "get_losers_bracket", lambda lid: two_round(8, 5, 7, 6))
    monkeypatch.setattr(gameday, "load_week", lambda *a: {})
    monkeypatch.setattr(gameday, "week_complete", lambda g: False)
    monkeypatch.setattr(gameday, "week_projections", lambda *a: {})
    st8 = ph.bracket_state("fake", 2026, 14, [f"s{i}" for i in range(1, 9)], n_sims=50)
    # the better seed wins every tie, so everyone finishes at their seed
    assert all(st8["place"][f"s{i}"][i] == 100.0 for i in range(1, 9))


# ---- the masthead line, who plays whom this week, and the title odds ----
def _at_week(monkeypatch, wk, kind="regular"):
    from kreeper import playoffs
    monkeypatch.setattr(playoffs, "_settings", lambda lid: {"start": 14, "round_weeks": [2, 2], "last_regular": 13})
    monkeypatch.setattr(ph.sleeper, "get_nfl_state", lambda: {"season_type": kind, "week": wk})


def test_week_line_through_the_season(monkeypatch):
    for wk, line, po in ((0, "", False), (4, "Week 4 of 13", False), (13, "Week 13 of 13", False),
                         (14, "Playoffs · Week 14 of 17", True), (16, "Playoffs · Week 16 of 17", True),
                         (17, "Playoffs · Week 17 of 17", True), (18, "Playoffs · final", True)):
        _at_week(monkeypatch, wk)
        assert ph.week_line("fake") == line and ph.in_playoffs("fake") is po
    _at_week(monkeypatch, 1, "post")
    assert ph.week_line("fake") == "Playoffs · final"
    _at_week(monkeypatch, 1, "off")
    assert ph.week_line("fake") == "" and ph.in_playoffs("fake") is False


def _state(known, cur, place=None):
    wb, lb = _brackets()
    g = ph.build_games(wb, lb, ROUNDS, known, _dist, SEEDS, {(0, 3, "s2"): 680, (0, 3, "s4"): 320}, 1000, cur)
    return {"games": g, "place": place or {o: {1: 12.5} for o in SEEDS}}


# s4, s2, s8, s6 win round 1
_R1 = {14: {o: 100.0 for o in SEEDS}, 15: {**{o: 100.0 for o in SEEDS}, "s4": 130.0, "s2": 140.0, "s8": 150.0, "s6": 120.0}}


def test_week_games_come_from_the_brackets_title_games_first():
    st8 = _state(_known(_R1), 16)
    assert [(g["key"], g["a"], g["b"]) for g in ph.week_games(st8, 16)] == [
        ("final", "s2", "s4"), ("third", "s1", "s3"), ("fifth", "s6", "s8"), ("seventh", "s5", "s7")]
    assert [g["key"] for g in ph.week_games(st8, 14)] == ["sf1", "sf2", "c1", "c2"]
    assert ph.week_games(st8, 13) == [] and ph.week_games(None, 16) == []
    # round 1 undecided: nobody's round-2 opponent is known yet
    assert ph.week_games(_state({}, 14), 16) == []


def test_title_odds_are_zero_for_everyone_who_cannot_win_it():
    place = {o: {1: 0.0} for o in SEEDS}
    place["s2"], place["s4"] = {1: 68.0}, {1: 32.0}
    odds = ph.title_odds(_state(_known(_R1), 16, place))
    assert {o for o, v in odds.items() if v["alive"]} == {"s2", "s4"}
    assert odds["s2"]["pct"] == 68.0 and odds["s4"]["pct"] == 32.0
    assert all(odds[o]["pct"] == 0 for o in SEEDS if o not in ("s2", "s4"))
    # in round 1 the whole title bracket is alive, the consolation bracket never
    odds = ph.title_odds(_state({}, 14))
    assert {o for o, v in odds.items() if v["alive"]} == {"s1", "s2", "s3", "s4"}
    assert odds["s8"] == {"pct": 0.0, "alive": False}
    assert ph.title_odds(None) == {}


def test_title_odds_after_the_final():
    pts = {o: 100.0 + 10 * (9 - n) for o, n in SEEDS.items()}
    place = {o: {n: 100.0} for o, n in SEEDS.items()}
    odds = ph.title_odds(_state(_known({w: pts for w in (14, 15, 16, 17)}), 18, place))
    assert odds["s1"] == {"pct": 100.0, "alive": True} and odds["s2"] == {"pct": 0.0, "alive": False}
