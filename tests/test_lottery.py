"""Unit tests for the draft-order lottery (kreeper/lottery.py)."""
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kreeper import lottery  # noqa: E402

WEIGHTS = {"A": 25, "B": 22, "C": 19, "D": 14, "E": 10, "F": 6, "G": 3, "H": 1}


def _rosters(owner_by_roster):
    return [{"roster_id": rid, "owner_id": o, "settings": {}} for rid, o in owner_by_roster.items()]


def _league_settings(playoff_week_start=13, playoff_round_type=0):
    return {"settings": {"playoff_week_start": playoff_week_start, "playoff_round_type": playoff_round_type}}


def _bracket_2round(r1, r2_p1, r2_p3, final=True):
    """A 2-round, 4-team bracket. Each arg is (t1, t2) roster_ids. With
    `final`, Sleeper has marked the placement games played: `w` is set, but
    deliberately to t1 every time, since winners come from real scores and
    only the presence of `w` (the game is over) is read."""
    out = [
        {"m": 1, "r": 1, "t1": r1[0][0], "t2": r1[0][1]},
        {"m": 2, "r": 1, "t1": r1[1][0], "t2": r1[1][1]},
        {"p": 1, "m": 3, "r": 2, "t1": r2_p1[0], "t2": r2_p1[1]},
        {"p": 3, "m": 4, "r": 2, "t1": r2_p3[0], "t2": r2_p3[1]},
    ]
    if final:
        for g in out:
            g["w"], g["l"] = g["t1"], g["t2"]
    return out


def _matchups_fn(week_scores):
    """week_scores: {week: {roster_id: points}} -> a get_matchups(league_id, week) stand-in."""
    def fn(league_id, week):
        return [{"roster_id": rid, "points": pts} for rid, pts in week_scores.get(week, {}).items()]
    return fn


# ---------------------------------------------------------- position_probabilities
def test_position_probabilities_sums_to_one_per_team():
    probs = lottery.position_probabilities(WEIGHTS)
    for o, dist in probs.items():
        assert abs(sum(dist) - 1.0) < 1e-9, (o, dist)


def test_position_probabilities_sums_to_one_per_position():
    probs = lottery.position_probabilities(WEIGHTS)
    n = len(WEIGHTS)
    for pos in range(n):
        total = sum(probs[o][pos] for o in WEIGHTS)
        assert abs(total - 1.0) < 1e-9, (pos, total)


def test_first_choice_probability_equals_weight_share():
    probs = lottery.position_probabilities(WEIGHTS)
    total_w = sum(WEIGHTS.values())
    for o, w in WEIGHTS.items():
        assert abs(probs[o][0] - w / total_w) < 1e-9, o


def test_heavier_weight_more_likely_to_pick_early():
    probs = lottery.position_probabilities(WEIGHTS)
    exp_pos = {o: sum(i * p for i, p in enumerate(dist)) for o, dist in probs.items()}
    ordered = sorted(WEIGHTS, key=lambda o: -WEIGHTS[o])  # heaviest first
    exp_ordered = [exp_pos[o] for o in ordered]
    assert all(exp_ordered[i] <= exp_ordered[i + 1] for i in range(len(exp_ordered) - 1)), exp_ordered


# ------------------------------------------------------------------------ draw_order
def test_draw_order_is_permutation():
    import random
    order = lottery.draw_order(WEIGHTS, rng=random.Random(1))
    assert sorted(order) == sorted(WEIGHTS)
    assert len(order) == len(WEIGHTS)


def test_draw_order_reproducible_with_seed():
    import random
    o1 = lottery.draw_order(WEIGHTS, rng=random.Random(99))
    o2 = lottery.draw_order(WEIGHTS, rng=random.Random(99))
    assert o1 == o2


# ------------------------------------------------------------------------ final_tiers
def test_season_is_complete_requires_both_brackets():
    rosters = _rosters({1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F", 7: "G", 8: "H"})
    complete_wb = _bracket_2round(r1=[(1, 2), (3, 4)], r2_p1=(1, 3), r2_p3=(2, 4))
    incomplete_lb = [{"p": 1, "m": 1, "r": 1, "t1": 5, "t2": 6}]  # round 2 unscheduled
    scores = {1: {1: 10, 2: 5, 3: 8, 4: 3}, 2: {1: 10, 2: 1, 3: 12, 4: 2}}

    with patch("kreeper.sleeper.get_rosters", return_value=rosters), \
         patch("kreeper.sleeper.get_winners_bracket", return_value=complete_wb), \
         patch("kreeper.sleeper.get_losers_bracket", return_value=incomplete_lb), \
         patch("kreeper.sleeper.get_league", return_value=_league_settings(playoff_week_start=1)), \
         patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(scores)):
        assert lottery.season_is_complete("fake") is False

    complete_lb = _bracket_2round(r1=[(5, 6), (7, 8)], r2_p1=(5, 7), r2_p3=(6, 8))
    scores2 = dict(scores)
    scores2[1] = {**scores[1], 5: 9, 6: 4, 7: 11, 8: 2}
    scores2[2] = {**scores[2], 5: 6, 6: 1, 7: 7, 8: 2}
    with patch("kreeper.sleeper.get_rosters", return_value=rosters), \
         patch("kreeper.sleeper.get_winners_bracket", return_value=complete_wb), \
         patch("kreeper.sleeper.get_losers_bracket", return_value=complete_lb), \
         patch("kreeper.sleeper.get_league", return_value=_league_settings(playoff_week_start=1)), \
         patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(scores2)):
        assert lottery.season_is_complete("fake") is True


def test_bracket_placements_ignore_bracket_api_and_use_real_scores():
    """The exact regression this fix targets: even if a game's t1/t2 pairing
    looks like a normal bracket, the WINNER must come from real points, not
    any w/l-style field (this module never reads one — this test just
    confirms swapping which team scores higher flips the placement)."""
    rosters = _rosters({1: "A", 2: "B", 3: "C", 4: "D"})
    bracket = _bracket_2round(r1=[(1, 2), (3, 4)], r2_p1=(1, 3), r2_p3=(2, 4))
    scores = {
        1: {1: 10, 2: 5, 3: 10, 4: 5},
        2: {1: 100, 2: 1, 3: 1, 4: 100},  # A crushes C in round 2 -> A takes placement 1
    }
    with patch("kreeper.sleeper.get_rosters", return_value=rosters), \
         patch("kreeper.sleeper.get_winners_bracket", return_value=bracket), \
         patch("kreeper.sleeper.get_losers_bracket", return_value=[]), \
         patch("kreeper.sleeper.get_league", return_value=_league_settings(playoff_week_start=1)), \
         patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(scores)):
        placements = lottery._resolve_bracket_placements(bracket, "fake")
    # Round1: A beats B, C beats D. Round2: A(100) beats C(1) -> A=1st, C=2nd;
    # D(100) beats B(1) in the losers' consolation game -> D=3rd, B=4th.
    assert placements == {1: 1, 2: 3, 3: 4, 4: 2}


# ------------------------------------------------------ playoff finish -> odds
W8 = [25, 22, 19, 14, 10, 6, 3, 1]

# roster_id -> owner, this league's real 2025 role mapping
R2O_2025 = {1: "jared", 2: "chase", 3: "brandon", 4: "ned",
            5: "mike", 6: "heath", 7: "branigan", 8: "tanner"}
# Championship: round1 chase v mike, tanner v jared; consolation: heath v
# brandon, ned v branigan, matching the REAL 2025 schedule.
WB_2025 = dict(r1=[(2, 5), (8, 1)], r2_p1=(5, 8), r2_p3=(2, 1))
LB_2025 = dict(r1=[(6, 3), (4, 7)], r2_p1=(7, 3), r2_p3=(6, 4))
# round1 winners = mike, tanner, brandon, branigan; round2: tanner beats mike,
# jared beats chase, brandon beats branigan, heath beats ned (narrowly).
# Weeks 14/16 are zero so each two-week round is decided by weeks 13/15.
SCORES_2025 = {
    13: {1: 10, 2: 10, 3: 20, 4: 10, 5: 15, 6: 8, 7: 14, 8: 18},
    14: {i: 0 for i in range(1, 9)},
    15: {1: 20, 2: 10, 3: 30, 4: 14, 5: 12, 6: 15, 7: 20, 8: 16},
    16: {i: 0 for i in range(1, 9)},
}


def _tiers_2025(season, wb_final=True, lb_final=True):
    with patch("kreeper.sleeper.get_rosters", return_value=_rosters(R2O_2025)), \
         patch("kreeper.sleeper.get_winners_bracket", return_value=_bracket_2round(**WB_2025, final=wb_final)), \
         patch("kreeper.sleeper.get_losers_bracket", return_value=_bracket_2round(**LB_2025, final=lb_final)), \
         patch("kreeper.sleeper.get_league", return_value=_league_settings(playoff_week_start=13, playoff_round_type=2)), \
         patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(SCORES_2025)), \
         patch("kreeper.config.lottery_weights", return_value=W8):
        return lottery.final_tiers("fake", season=season)


def test_final_tiers_matches_2025_kreeper_league_result():
    """The real, human-confirmed 2025 lottery order under the rule in force
    then (5,6,7,8,1,2,3,4: consolation teams first, best finisher of each
    group first). Also the regression test for the real Sleeper bug: its
    bracket API had the wrong winner recorded for both round-1 consolation
    games, so winners must come from real per-round points. The fixture's
    `w` fields all name t1, which is wrong for several games here."""
    tiers = _tiers_2025(2025)
    expected = {  # owner -> (rank, weight)
        "brandon": (1, 25), "branigan": (2, 22), "heath": (3, 19), "ned": (4, 14),
        "tanner": (5, 10), "mike": (6, 6), "jared": (7, 3), "chase": (8, 1),
    }
    for owner, (rank, weight) in expected.items():
        assert tiers[owner]["rank"] == rank, (owner, tiers[owner])
        assert tiers[owner]["weight"] == weight, (owner, tiers[owner])
    assert all(tiers[o]["tier"] == "consolation" for o in ("brandon", "branigan", "heath", "ned"))
    assert all(tiers[o]["tier"] == "championship" for o in ("tanner", "mike", "jared", "chase"))


def test_2026_rule_runs_straight_off_playoff_finish_8_to_1():
    """The same 2025 brackets under the 2026 rule: 8th overall (ned, the
    loser of the 7th-place game) gets the most balls, the champion the
    fewest, in strict finish order."""
    tiers = _tiers_2025(2026)
    finish = {o: t["finish"] for o, t in tiers.items()}
    assert finish == {"tanner": 1, "mike": 2, "jared": 3, "chase": 4,
                      "brandon": 5, "branigan": 6, "heath": 7, "ned": 8}
    weight = {o: t["weight"] for o, t in tiers.items()}
    assert weight == {"ned": 25, "heath": 22, "branigan": 19, "brandon": 14,
                      "chase": 10, "jared": 6, "mike": 3, "tanner": 1}
    assert tiers["ned"]["rank"] == 1 and tiers["tanner"]["rank"] == 8


def test_finish_order_is_chosen_by_season():
    from kreeper import config
    assert config.lottery_finish_order(2024) == [5, 6, 7, 8, 1, 2, 3, 4]
    assert config.lottery_finish_order(2025) == [5, 6, 7, 8, 1, 2, 3, 4]
    assert config.lottery_finish_order(2026) == [8, 7, 6, 5, 4, 3, 2, 1]
    assert config.lottery_finish_order(2030) == [8, 7, 6, 5, 4, 3, 2, 1]


def test_odds_do_not_lock_until_both_brackets_are_final_per_sleeper():
    """Week 17 still being played: the scores exist (and even differ), but
    Sleeper hasn't marked the placement games, so the odds stay projected."""
    assert _tiers_2025(2026, wb_final=False, lb_final=True) is None
    assert _tiers_2025(2026, wb_final=True, lb_final=False) is None
    assert _tiers_2025(2026, wb_final=True, lb_final=True) is not None


def test_final_tiers_returns_none_when_brackets_are_empty():
    with patch("kreeper.sleeper.get_rosters", return_value=_rosters({1: "A"})), \
         patch("kreeper.sleeper.get_winners_bracket", return_value=[]), \
         patch("kreeper.sleeper.get_losers_bracket", return_value=[]):
        assert lottery.final_tiers("fake") is None


def test_weight_count_mismatch_raises():
    with patch("kreeper.config.lottery_weights", return_value=[3, 2, 1]):
        try:
            lottery.weight_by_finish(2026)
            assert False, "expected a ValueError for a weights/finish-order mismatch"
        except ValueError:
            pass


def test_projected_odds_are_the_finish_weighted_ball_share():
    place = {"cons": {5: 50.0, 6: 0, 7: 25.0, 8: 25.0},
             "champ": {1: 100.0}}
    with patch("kreeper.config.lottery_weights", return_value=W8):
        proj = lottery.project_from_finishes(place, season=2026)
    # 0.5*14 + 0.25*22 + 0.25*25 = 18.75 balls of 100
    assert abs(proj["cons"]["pick1"] - 18.75) < 1e-9
    assert abs(proj["cons"]["exp_weight"] - 18.75) < 1e-9
    assert proj["cons"]["likely_finish"] == 5 and proj["cons"]["likely_rank"] == 4
    assert proj["cons"]["by_rank"][1] == 25.0 and not proj["cons"]["locked"]
    assert proj["champ"]["pick1"] == 1.0 and proj["champ"]["locked"] and proj["champ"]["likely_rank"] == 8


def test_projected_odds_sum_to_one_hundred_across_the_league():
    finishes = list(range(1, 9))
    place = {f"t{i}": {f: (100.0 if f == p else 0.0) for f in finishes} for i, p in enumerate(finishes)}
    place["t0"] = {1: 50.0, 8: 50.0}
    place["t7"] = {1: 50.0, 8: 50.0}
    with patch("kreeper.config.lottery_weights", return_value=W8):
        proj = lottery.project_from_finishes(place, season=2026)
    assert abs(sum(r["pick1"] for r in proj.values()) - 100.0) < 1e-9
    assert proj["t0"]["pick1"] == proj["t7"]["pick1"] == 13.0


def test_losing_a_consolation_game_improves_2026_odds():
    with patch("kreeper.config.lottery_weights", return_value=W8):
        win = lottery.project_from_finishes({"x": {5: 60.0, 6: 40.0}}, season=2026)["x"]["pick1"]
        lose = lottery.project_from_finishes({"x": {7: 60.0, 8: 40.0}}, season=2026)["x"]["pick1"]
    assert lose > win


# --------------------------------------------------- pre-bracket projections
def test_live_projection_returns_none_when_season_not_started():
    rosters = _rosters({1: "A", 2: "B"})
    for r in rosters:
        r["settings"] = {"wins": 0, "losses": 0, "fpts": 0, "fpts_decimal": 0}
    with patch("kreeper.sleeper.get_rosters", return_value=rosters):
        assert lottery.live_projection("fake", playoff_teams=1) is None


def test_live_projection_worst_record_projects_the_most_balls():
    rows = [("mike", 9, 3, 1884), ("brandon", 8, 4, 2052), ("chase", 8, 4, 2043), ("jared", 8, 4, 1873),
            ("tanner", 5, 7, 1830), ("heath", 5, 7, 1647), ("branigan", 4, 8, 1639), ("ned", 1, 11, 1294)]
    rosters = [{"roster_id": i + 1, "owner_id": o, "settings": {"wins": w, "losses": l, "fpts": pf, "fpts_decimal": 0}}
               for i, (o, w, l, pf) in enumerate(rows)]
    with patch("kreeper.sleeper.get_rosters", return_value=rosters), \
         patch("kreeper.config.lottery_weights", return_value=W8):
        proj = lottery.live_projection("fake", season=2026)
    by = {r["owner"]: r["proj_weight"] for r in proj}
    assert max(by, key=by.get) == "ned" and min(by, key=by.get) == "mike"
    assert by["ned"] > by["tanner"] > by["jared"]


def test_preseason_projection_favors_the_weakest_team_under_the_2026_rule():
    """Under 8-to-1, losing your way to 8th is best, so the weakest of the
    projected consolation four projects more balls than the team nearest
    the cutoff (the likeliest to win the 5th-place game)."""
    power = {"weakest": 1.0, "b": 5.0, "c": 9.0, "closest_to_cutoff": 13.0,
             "e": 20.0, "f": 25.0, "g": 30.0, "h": 35.0}
    rows = lottery.preseason_projection(power, playoff_teams=4, weights=W8, season=2026)
    by = {r["owner"]: r for r in rows}
    assert by["weakest"]["proj_weight"] > by["closest_to_cutoff"]["proj_weight"]
