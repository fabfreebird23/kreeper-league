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


def _bracket_2round(r1, r2_p1, r2_p3):
    """A 2-round, 4-team bracket. Each arg is (t1, t2) roster_ids — no w/l
    fields, since placements are now resolved from real scores, not from
    the bracket API's own (potentially stale) winner/loser labels."""
    return [
        {"m": 1, "r": 1, "t1": r1[0][0], "t2": r1[0][1]},
        {"m": 2, "r": 1, "t1": r1[1][0], "t2": r1[1][1]},
        {"p": 1, "m": 3, "r": 2, "t1": r2_p1[0], "t2": r2_p1[1]},
        {"p": 3, "m": 4, "r": 2, "t1": r2_p3[0], "t2": r2_p3[1]},
    ]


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


# --------------------------------------------------------------------- live_projection
def test_live_projection_returns_none_when_season_not_started():
    rosters = _rosters({1: "A", 2: "B"})
    for r in rosters:
        r["settings"] = {"wins": 0, "losses": 0, "fpts": 0, "fpts_decimal": 0}
    with patch("kreeper.sleeper.get_rosters", return_value=rosters):
        assert lottery.live_projection("fake", playoff_teams=1) is None


def test_live_projection_worst_record_gets_highest_projected_weight():
    rosters = [
        {"roster_id": 1, "owner_id": "worst", "settings": {"wins": 0, "losses": 6, "fpts": 500, "fpts_decimal": 0}},
        {"roster_id": 2, "owner_id": "best", "settings": {"wins": 6, "losses": 0, "fpts": 900, "fpts_decimal": 0}},
    ]
    with patch("kreeper.sleeper.get_rosters", return_value=rosters), \
         patch("kreeper.config.lottery_weights", return_value=[10, 1]):
        rows = lottery.live_projection("fake", playoff_teams=1)
    by_owner = {r["owner"]: r for r in rows}
    assert by_owner["worst"]["proj_weight"] > by_owner["best"]["proj_weight"]


def test_projection_favors_weakest_of_the_projected_consolation_group():
    """Under the 2026 inverted rule, WINNING your bracket costs you odds — so
    within the projected consolation four, the weakest team (most likely to
    finish last in that bracket, and most likely to be in it at all) should
    project a HIGHER expected weight than the team closest to the playoff
    cutoff. This is the exact mirror of the pre-2026 expectation, and still
    guards the underlying modeling: the projection must account for WHERE in
    the bracket a team is likely to finish, not just flat-average the group's
    weights."""
    power = {"weakest": 1.0, "b": 5.0, "c": 9.0, "closest_to_cutoff": 13.0,
             "e": 20.0, "f": 25.0, "g": 30.0, "h": 35.0}
    with patch("kreeper.config.lottery_weights", return_value=[25, 22, 19, 14, 10, 6, 3, 1]):
        rows = lottery.preseason_projection(power, playoff_teams=4)
    by_owner = {r["owner"]: r for r in rows}
    assert by_owner["weakest"]["proj_weight"] > by_owner["closest_to_cutoff"]["proj_weight"]


# ------------------------------------------------- regular-season standings odds
def _standing_rosters(rows):
    """rows: [(owner, wins, losses, points_for)]"""
    return [{"roster_id": i + 1, "owner_id": o, "settings": {"wins": w, "losses": l, "fpts": pf, "fpts_decimal": 0}}
            for i, (o, w, l, pf) in enumerate(rows)]


KREEPER_2026 = [("mike", 9, 3, 1884), ("brandon", 8, 4, 2052), ("chase", 8, 4, 2043), ("jared", 8, 4, 1873),
                ("tanner", 5, 7, 1830), ("heath", 5, 7, 1647), ("branigan", 4, 8, 1639), ("ned", 1, 11, 1294)]


def test_odds_run_worst_record_to_first_with_points_as_tiebreak():
    with patch("kreeper.sleeper.get_rosters", return_value=_standing_rosters(KREEPER_2026)), \
         patch("kreeper.config.lottery_weights", return_value=[25, 22, 19, 14, 10, 6, 3, 1]):
        tiers = lottery.standings_tiers("fake")
    weight = {o: v["weight"] for o, v in tiers.items()}
    assert weight == {"ned": 25, "branigan": 22, "heath": 19, "tanner": 14,
                      "jared": 10, "chase": 6, "brandon": 3, "mike": 1}
    assert tiers["mike"]["standing"] == 1 and tiers["ned"]["standing"] == 8


def test_final_tiers_waits_for_the_regular_season_to_finish():
    rows = [(o, w, l - 1, pf) for o, w, l, pf in KREEPER_2026]      # one game short
    league = {"settings": {"playoff_week_start": 13}}   # 12-game regular season
    with patch("kreeper.sleeper.get_rosters", return_value=_standing_rosters(rows)), \
         patch("kreeper.sleeper.get_league", return_value=league), \
         patch("kreeper.config.lottery_weights", return_value=[25, 22, 19, 14, 10, 6, 3, 1]):
        assert lottery.final_tiers("fake") is None
    with patch("kreeper.sleeper.get_rosters", return_value=_standing_rosters(KREEPER_2026)), \
         patch("kreeper.sleeper.get_league", return_value=league), \
         patch("kreeper.config.lottery_weights", return_value=[25, 22, 19, 14, 10, 6, 3, 1]):
        assert lottery.final_tiers("fake")["ned"]["weight"] == 25


def test_weight_count_mismatch_raises():
    with patch("kreeper.sleeper.get_rosters", return_value=_standing_rosters(KREEPER_2026)), \
         patch("kreeper.config.lottery_weights", return_value=[3, 2, 1]):
        try:
            lottery.standings_tiers("fake")
            assert False, "expected a ValueError for a weights/team-count mismatch"
        except ValueError:
            pass
