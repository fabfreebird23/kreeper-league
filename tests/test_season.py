"""Unit tests for live in-season state (kreeper/season.py)."""
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kreeper import season  # noqa: E402


def _rosters(r2o):
    return [{"roster_id": rid, "owner_id": o} for rid, o in r2o.items()]


R2O = {1: "alice", 2: "bob", 3: "carol", 4: "dave"}
ROSTERS = _rosters(R2O)


def _league(playoff_week_start=4):
    return {"settings": {"playoff_week_start": playoff_week_start}}


def _matchups_fn(by_week):
    """by_week: {week: [(roster_id, matchup_id, points), ...]}"""
    def fn(league_id, week):
        return [{"roster_id": rid, "matchup_id": mid, "points": pts}
                for rid, mid, pts in by_week.get(week, [])]
    return fn


# Weeks 1-3 are the regular season (playoff_week_start=4).
# wk1: alice 100 > bob 90 ; carol 120 > dave 80
# wk2: alice 80 < carol 110 ; bob 95 > dave 70
# wk3: alice 105 > dave 100 ; bob 60 < carol 130
PLAYED = {
    1: [(1, 1, 100), (2, 1, 90), (3, 2, 120), (4, 2, 80)],
    2: [(1, 1, 80), (3, 1, 110), (2, 2, 95), (4, 2, 70)],
    3: [(1, 1, 105), (4, 1, 100), (2, 2, 60), (3, 2, 130)],
}


def _patched(by_week=None):
    by_week = PLAYED if by_week is None else by_week
    return [
        patch("kreeper.sleeper.get_rosters", return_value=ROSTERS),
        patch("kreeper.sleeper.get_league", return_value=_league()),
        patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(by_week)),
        # no Sleeper clock -> every week with scores counts (week_is_final's
        # fallback); the finality rules have their own tests below
        patch("kreeper.sleeper.get_nfl_state", return_value={}),
    ]


def _run(fn, by_week=None):
    ctxs = _patched(by_week)
    for c in ctxs:
        c.start()
    try:
        return fn()
    finally:
        for c in ctxs:
            c.stop()


# ------------------------------------------------------------- week_results
def test_week_results_pairs_by_matchup_id_and_picks_winner():
    res = _run(lambda: season.week_results("fake", 1))
    assert len(res) == 2
    first = next(r for r in res if r["matchup_id"] == 1)
    assert {first["home"]["owner"], first["away"]["owner"]} == {"alice", "bob"}
    assert first["winner"] == "alice"
    assert first["margin"] == 10
    assert first["tie"] is False


def test_week_results_skips_unplayed_week():
    """Both sides at 0 means the week hasn't been scored — not a real 0-0 game."""
    unplayed = {1: [(1, 1, 0), (2, 1, 0)]}
    assert _run(lambda: season.week_results("fake", 1), unplayed) == []


def test_week_results_skips_unpaired_matchup():
    """A matchup with only one side (bye / removed roster) is skipped, not guessed."""
    lonely = {1: [(1, 1, 100)]}
    assert _run(lambda: season.week_results("fake", 1), lonely) == []


def test_week_results_marks_tie_with_no_winner():
    tied = {1: [(1, 1, 100), (2, 1, 100)]}
    res = _run(lambda: season.week_results("fake", 1), tied)
    assert res[0]["tie"] is True
    assert res[0]["winner"] is None
    assert res[0]["margin"] == 0


# --------------------------------------------------------------- standings
def test_standings_tallies_record_and_points():
    table = _run(lambda: season.standings("fake"))
    by_owner = {r["owner"]: r for r in table}
    # carol: beat dave, beat alice, beat bob -> 3-0, PF 120+110+130
    assert (by_owner["carol"]["wins"], by_owner["carol"]["losses"]) == (3, 0)
    assert by_owner["carol"]["points_for"] == 360
    # alice: beat bob, lost to carol, beat dave -> 2-1
    assert (by_owner["alice"]["wins"], by_owner["alice"]["losses"]) == (2, 1)
    # dave: lost all three -> 0-3
    assert (by_owner["dave"]["wins"], by_owner["dave"]["losses"]) == (0, 3)
    # dave faced carol (120), bob (95), alice (105)
    assert by_owner["dave"]["points_against"] == 120 + 95 + 105


def test_standings_sorted_by_wins_then_points_for():
    table = _run(lambda: season.standings("fake"))
    assert [r["owner"] for r in table] == ["carol", "alice", "bob", "dave"]
    assert [r["rank"] for r in table] == [1, 2, 3, 4]


def test_standings_streak_counts_trailing_run():
    table = _run(lambda: season.standings("fake"))
    by_owner = {r["owner"]: r for r in table}
    assert by_owner["carol"]["streak"] == "W3"
    assert by_owner["dave"]["streak"] == "L3"
    assert by_owner["alice"]["streak"] == "W1"   # W, L, W


def test_standings_empty_season_is_all_zeros_not_an_error():
    table = _run(lambda: season.standings("fake"), {})
    assert len(table) == 4
    assert all(r["wins"] == 0 and r["weeks_played"] == 0 for r in table)
    assert all(r["streak"] == "" for r in table)


# --------------------------------------------------------------------- luck
def test_luck_expected_wins_uses_whole_league_each_week():
    """Week 1 carol scored 120, the highest of four -> beat 3 of 3 others = 1.0
    expected win. Dave scored 80, lowest -> 0.0."""
    rows = _run(lambda: season.luck("fake"))
    by_owner = {r["owner"]: r for r in rows}
    # carol was top scorer all 3 weeks -> 3.0 expected wins, actual 3 -> luck 0
    assert by_owner["carol"]["expected_wins"] == 3.0
    assert by_owner["carol"]["luck"] == 0.0
    # bob went 1-2 but scored poorly; expected should be below his actual or close
    assert by_owner["bob"]["expected_wins"] < 2.0


def test_luck_flags_a_lucky_team_as_positive():
    """alice went 2-1 while being out-scored on aggregate by bob's week-2 95
    and others — her luck should exceed the least-lucky team's."""
    rows = _run(lambda: season.luck("fake"))
    by_owner = {r["owner"]: r for r in rows}
    assert by_owner["alice"]["luck"] > by_owner["dave"]["luck"]


# ----------------------------------------------------------- power_rankings
def test_power_rankings_empty_before_any_games():
    assert _run(lambda: season.power_rankings("fake"), {}) == []


def test_power_rankings_puts_undefeated_top_scorer_first():
    ranks = _run(lambda: season.power_rankings("fake"))
    assert ranks[0]["owner"] == "carol"
    assert ranks[0]["rank"] == 1
    assert all("rank_delta" in r for r in ranks)


def test_power_rankings_rank_delta_is_vs_standings():
    ranks = _run(lambda: season.power_rankings("fake"))
    table = _run(lambda: season.standings("fake"))
    s_rank = {r["owner"]: r["rank"] for r in table}
    for r in ranks:
        assert r["rank_delta"] == s_rank[r["owner"]] - r["rank"]


# -------------------------------------------------------- remaining_schedule
def test_remaining_schedule_lists_only_unplayed_weeks():
    """Week 3 unplayed (0-0) but scheduled -> it should show up as remaining."""
    partial = {
        1: PLAYED[1],
        2: PLAYED[2],
        3: [(1, 1, 0), (4, 1, 0), (2, 2, 0), (3, 2, 0)],
    }
    rest = _run(lambda: season.remaining_schedule("fake"), partial)
    assert list(rest) == [3]
    pairs = {frozenset(p) for p in rest[3]}
    assert pairs == {frozenset(("alice", "dave")), frozenset(("bob", "carol"))}


def test_remaining_schedule_empty_when_season_complete():
    assert _run(lambda: season.remaining_schedule("fake")) == {}


# ------------------------------------------------------------- playoff_odds
def test_playoff_odds_empty_before_any_games():
    assert _run(lambda: season.playoff_odds("fake"), {}) == []


def test_playoff_odds_complete_season_is_deterministic_top_half():
    """With no games left, the odds collapse to the actual standings — the top
    2 of 4 are in at 100%, everyone else 0%."""
    odds = _run(lambda: season.playoff_odds("fake", playoff_teams=2, trials=50))
    by_owner = {r["owner"]: r for r in odds}
    assert by_owner["carol"]["odds"] == 100.0
    assert by_owner["alice"]["odds"] == 100.0
    assert by_owner["bob"]["odds"] == 0.0
    assert by_owner["dave"]["odds"] == 0.0


def test_playoff_odds_are_probabilities_that_cover_every_team():
    partial = {1: PLAYED[1], 2: PLAYED[2],
               3: [(1, 1, 0), (4, 1, 0), (2, 2, 0), (3, 2, 0)]}
    odds = _run(lambda: season.playoff_odds("fake", playoff_teams=2, trials=200), partial)
    assert len(odds) == 4
    assert all(0.0 <= r["odds"] <= 100.0 for r in odds)
    # exactly playoff_teams spots are filled every trial, so the odds sum to
    # 2 teams' worth of probability mass
    assert abs(sum(r["odds"] for r in odds) - 200.0) < 1e-6


def test_playoff_odds_seeded_run_is_reproducible():
    partial = {1: PLAYED[1], 2: PLAYED[2],
               3: [(1, 1, 0), (4, 1, 0), (2, 2, 0), (3, 2, 0)]}
    a = _run(lambda: season.playoff_odds("fake", playoff_teams=2, trials=200), partial)
    b = _run(lambda: season.playoff_odds("fake", playoff_teams=2, trials=200), partial)
    assert [r["odds"] for r in a] == [r["odds"] for r in b]


# -------------------------------------------------------------- recent_moves
def _tx(kind, adds, bid=0, status="complete"):
    return {"type": kind, "status": status, "adds": adds, "settings": {"waiver_bid": bid}}


def _tx_fn(by_week):
    def fn(league_id, week):
        return by_week.get(week, [])
    return fn


def _run_moves(by_week, **kw):
    ctxs = [
        patch("kreeper.sleeper.get_rosters", return_value=ROSTERS),
        patch("kreeper.sleeper.get_league", return_value=_league()),
        patch("kreeper.sleeper.get_transactions", side_effect=_tx_fn(by_week)),
    ]
    for c in ctxs:
        c.start()
    try:
        return season.recent_moves("fake", **kw)
    finally:
        for c in ctxs:
            c.stop()


def test_recent_moves_is_newest_first():
    moves = _run_moves({1: [_tx("waiver", {"10": 1}, 5)],
                        3: [_tx("free_agent", {"20": 2})]})
    assert [m["week"] for m in moves] == [3, 1]
    assert moves[0]["kind"] == "added"
    assert moves[1]["kind"] == "claimed"
    assert moves[1]["bid"] == 5


def test_recent_moves_skips_pure_drops_and_failed_claims():
    """A drop brings nobody in, and a failed claim never happened — either one
    renders as a blank row."""
    moves = _run_moves({2: [_tx("waiver", {}, 9),
                            _tx("waiver", {"10": 1}, 9, status="failed")]})
    assert moves == []


def test_recent_moves_maps_roster_to_owner():
    moves = _run_moves({1: [_tx("trade", {"77": 3})]})
    assert moves[0]["owner"] == "carol"
    assert moves[0]["kind"] == "traded"
    assert moves[0]["player_id"] == "77"


def test_recent_moves_honours_limit():
    wk = {1: [_tx("waiver", {str(i): 1}, 1) for i in range(10)]}
    assert len(_run_moves(wk, limit=3)) == 3


# ------------------------------------------------------------- week_is_final
def _final(week, state, games=None, season="2026"):
    with patch("kreeper.sleeper.get_nfl_state", return_value=state), \
         patch("kreeper.sleeper.get_league", return_value={"season": season}), \
         patch("kreeper.gameday.load_week", return_value=games or {}):
        return season_mod.week_is_final("fake", week)


from kreeper import season as season_mod  # noqa: E402


def test_week_before_sleepers_current_week_is_final():
    assert _final(3, {"season": "2026", "season_type": "regular", "week": 4}) is True


def test_current_week_with_a_game_left_is_not_final():
    """Monday of week 4: Sleeper has scores for it, but MNF can still flip a
    result, so it must not reach the standings yet."""
    games = {"NO": {"state": "pre"}, "KC": {"state": "post"}}
    assert _final(4, {"season": "2026", "season_type": "regular", "week": 4}, games) is False


def test_current_week_is_final_once_every_game_is_over():
    games = {"NO": {"state": "post"}, "KC": {"state": "post"}}
    assert _final(4, {"season": "2026", "season_type": "regular", "week": 4}, games) is True


def test_current_week_not_final_when_espn_is_unreachable():
    assert _final(4, {"season": "2026", "season_type": "regular", "week": 4}, {}) is False


def test_past_season_is_always_final():
    assert _final(12, {"season": "2026", "season_type": "regular", "week": 2}, season="2025") is True


def test_no_sleeper_clock_falls_back_to_trusting_scores():
    assert _final(9, {}) is True


def test_unfinished_week_stays_out_of_standings():
    """Weeks 1-2 final, week 3 still has a game to play: records stop at 2."""
    ctxs = [
        patch("kreeper.sleeper.get_rosters", return_value=ROSTERS),
        patch("kreeper.sleeper.get_league", return_value={**_league(), "season": "2026"}),
        patch("kreeper.sleeper.get_matchups", side_effect=_matchups_fn(PLAYED)),
        patch("kreeper.sleeper.get_nfl_state",
              return_value={"season": "2026", "season_type": "regular", "week": 3}),
        patch("kreeper.gameday.load_week", return_value={"NO": {"state": "in"}}),
    ]
    for c in ctxs:
        c.start()
    try:
        table = season.standings("fake")
    finally:
        for c in ctxs:
            c.stop()
    assert all(r["weeks_played"] == 2 for r in table)


# ---- the clock: real NFL week vs the regular-season clamp ----
def _clock(state, fn):
    with patch("kreeper.sleeper.get_nfl_state", return_value=state), \
         patch("kreeper.sleeper.get_league", return_value=_league(playoff_week_start=14)):
        return fn()


def test_current_week_caps_at_the_regular_season_and_nfl_week_does_not():
    st = {"season_type": "regular", "week": 16}
    assert _clock(st, lambda: season.current_week("fake")) == 13
    assert _clock(st, season.nfl_week) == 16
    st = {"season_type": "regular", "week": 9}
    assert _clock(st, lambda: season.current_week("fake")) == _clock(st, season.nfl_week) == 9


def test_no_week_before_kickoff_or_in_the_offseason():
    for kind in ("pre", "off"):
        assert _clock({"season_type": kind, "week": 2}, season.nfl_week) == 0
        assert _clock({"season_type": kind, "week": 2}, lambda: season.current_week("fake")) == 0


def test_nfl_postseason_is_after_every_fantasy_week_not_week_one_again():
    st = {"season_type": "post", "week": 1, "season": "2026"}
    assert _clock(st, season.nfl_week) == 19
    assert _clock(st, lambda: season.current_week("fake")) == 13
    assert _clock(st, lambda: season.week_is_final("fake", 13)) is True
