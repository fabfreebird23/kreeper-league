"""Draft-order lottery for The Kreeper League.

House rule (config.yaml has the weights): one combined weighted draw across
all `num_teams` teams sets next season's DRAFT ORDER directly (lottery rank
1 drafts 1st overall, rank N drafts last; it sets a position, not a "choose
your slot" order).

The odds run off the REGULAR-SEASON standings, worst to first: the team
with the worst record gets the most balls (weights[0]), the regular-season
champion the fewest. Ties on record go to points for, lower points = worse
standing, the same way Sleeper ranks the table. The playoffs and the
consolation bracket don't touch the lottery at all: the consolation bracket
plays only for the FAAB pot (see faab.py).

(Earlier versions mapped BRACKET placement onto the odds. The bracket
helpers below stay because faab.pot_split still needs real bracket
placements, computed from per-round scores rather than Sleeper's own w/l
fields, which were wrong for a multi-week round in this league's 2025 data.)

Pure logic module, no Streamlit here.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from . import config, sleeper


def _roster_to_owner(league_id: str) -> Dict[int, str]:
    return {int(r["roster_id"]): str(r.get("owner_id")) for r in sleeper.get_rosters(league_id)}


def _weeks_per_round(league_id: str) -> int:
    """Sleeper's `playoff_round_type`: 0 = one scored week per round; any other
    value = a combined two-week round (this league uses type 2)."""
    settings = sleeper.get_league(league_id).get("settings", {}) or {}
    return 1 if int(settings.get("playoff_round_type", 0) or 0) == 0 else 2


def _round_scores(league_id: str, round_num: int, playoff_week_start: int, wpr: int) -> Dict[int, float]:
    """roster_id -> total real points across the week(s) that make up this
    playoff round."""
    start = playoff_week_start + (round_num - 1) * wpr
    totals: Dict[int, float] = {}
    for wk in range(start, start + wpr):
        for m in sleeper.get_matchups(league_id, wk):
            rid = m.get("roster_id")
            if rid is None:
                continue
            totals[rid] = totals.get(rid, 0.0) + float(m.get("points") or 0)
    return totals


def _resolve_bracket_placements(bracket: List[Dict[str, Any]], league_id: str) -> Dict[int, int]:
    """{placement: roster_id} for a bracket (winners_ or losers_bracket),
    determined from REAL per-round scores — never from the bracket API's own
    `w`/`l` fields, which have been observed stale/wrong for this league's
    multi-week playoff rounds (see the module docstring). `t1`/`t2` (who's
    scheduled to play whom) are trusted — that's been reliable in every case
    checked — only the WINNER of each game is independently recomputed.

    Each team's true win/lose result in every prior round is tracked so a
    round's games can be grouped by "both participants won their previous
    round" (-> the true higher-placement decider) vs "both lost" (-> the
    true lower-placement decider), rather than trusting which `p` tag
    Sleeper's own (possibly-buggy) bracket-building attached to each game.

    Returns {} if any game needed to fully resolve is unscheduled or its
    round's scores aren't in yet — read as "not complete."
    """
    if not bracket:
        return {}
    settings = sleeper.get_league(league_id).get("settings", {}) or {}
    playoff_start = int(settings.get("playoff_week_start") or 1)
    wpr = _weeks_per_round(league_id)

    by_round: Dict[int, List[Dict[str, Any]]] = {}
    for g in bracket:
        by_round.setdefault(int(g.get("r") or 0), []).append(g)

    result: Dict[int, str] = {}       # (round, roster_id) key below, flattened as f"{r}:{rid}"
    winner_of: Dict[int, int] = {}    # matchup id -> winning roster_id (real, score-based)
    loser_of: Dict[int, int] = {}

    def key(r, rid):
        return f"{r}:{rid}"

    for r in sorted(by_round):
        scores = _round_scores(league_id, r, playoff_start, wpr)
        for g in by_round[r]:
            t1, t2 = g.get("t1"), g.get("t2")
            if t1 is None or t2 is None:
                return {}  # this round isn't scheduled yet
            s1, s2 = scores.get(t1), scores.get(t2)
            if s1 is None or s2 is None or s1 == s2:
                return {}  # scores not in yet, or an unresolved tie
            w, l = (t1, t2) if s1 > s2 else (t2, t1)
            winner_of[g["m"]], loser_of[g["m"]] = w, l
            result[key(r, w)] = "win"
            result[key(r, l)] = "lose"

    # Final round's `p`-tagged games decide placements. Group by each game's
    # participants' shared result in the PRIOR round (both won -> the true
    # top-half decider; both lost -> the true bottom-half decider) instead of
    # trusting Sleeper's own p-tag-to-game assignment, since that assignment
    # is itself built from the same (possibly-wrong) round-by-round advancement.
    last_round = max(by_round)
    placements: Dict[int, int] = {}
    for g in by_round[last_round]:
        p = g.get("p")
        if not p:
            continue
        t1, t2 = g["t1"], g["t2"]
        w, l = winner_of[g["m"]], loser_of[g["m"]]
        if last_round > 1:
            prior = {result.get(key(last_round - 1, t1)), result.get(key(last_round - 1, t2))}
        else:
            prior = set()  # single-round bracket -> nothing to disambiguate against
        if prior == {"win"}:
            placements[1], placements[2] = w, l
        elif prior == {"lose"}:
            placements[3], placements[4] = w, l
        else:
            # Can't disambiguate (bracket deeper than 2 rounds, or a bye) —
            # fall back to trusting this game's own p tag.
            placements[p], placements[p + 1] = w, l
    return placements


def _standings(league_id: str) -> List[Tuple[str, int, int, float]]:
    """[(owner_id, wins, losses, points_for)]."""
    out = []
    for r in sleeper.get_rosters(league_id):
        o = str(r.get("owner_id"))
        s = r.get("settings", {}) or {}
        w, l = int(s.get("wins", 0) or 0), int(s.get("losses", 0) or 0)
        pf = float(s.get("fpts", 0) or 0) + float(s.get("fpts_decimal", 0) or 0) / 100
        out.append((o, w, l, round(pf, 2)))
    return out


def _last_regular_week(league_id: str) -> int:
    st = (sleeper.get_league(league_id) or {}).get("settings") or {}
    return max(1, int(st.get("playoff_week_start") or 15) - 1)


def regular_season_complete(league_id: Optional[str] = None) -> bool:
    """True once every team has played its full regular-season schedule,
    which is when the lottery odds lock."""
    league_id = league_id or config.league()["sleeper_league_id"]
    games = _last_regular_week(league_id)
    rows = _standings(league_id)
    return bool(rows) and all(w + l >= games for _o, w, l, _pf in rows)


def _worst_first(rows: List[Tuple[str, int, int, float]]) -> List[Tuple[str, int, int, float]]:
    """Regular-season standings, worst team first: win %, then points for."""
    def win_pct(w: int, l: int) -> float:
        return w / (w + l) if (w + l) else 0.0
    return sorted(rows, key=lambda r: (win_pct(r[1], r[2]), r[3]))


def standings_tiers(league_id: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """{owner_id: {"weight", "rank", "standing", "wins", "losses",
    "points_for"}} from the CURRENT standings: lottery rank 1 (the most
    balls) is the worst record, `standing` is the normal table position
    (1 = best). Final once regular_season_complete()."""
    league_id = league_id or config.league()["sleeper_league_id"]
    weights = config.lottery_weights()
    rows = _worst_first(_standings(league_id))
    if len(weights) != len(rows):
        raise ValueError(f"lottery.weights has {len(weights)} entries but the league has {len(rows)} teams")
    n = len(rows)
    return {o: {"weight": weights[i], "rank": i + 1, "standing": n - i, "wins": w, "losses": l,
                "points_for": pf} for i, (o, w, l, pf) in enumerate(rows)}


def season_is_complete(league_id: Optional[str] = None) -> bool:
    """True once BOTH the championship and consolation brackets have every
    placement game decided (per real scores, not the bracket API's own
    w/l fields)."""
    league_id = league_id or config.league()["sleeper_league_id"]
    wb = sleeper.get_winners_bracket(league_id)
    lb = sleeper.get_losers_bracket(league_id)
    return bool(_resolve_bracket_placements(wb, league_id)) and \
        bool(_resolve_bracket_placements(lb, league_id))


def final_tiers(league_id: Optional[str] = None) -> Optional[Dict[str, Dict[str, Any]]]:
    """The locked lottery odds: standings_tiers() once the regular season is
    over, None before then (callers treat that as "not final yet")."""
    league_id = league_id or config.league()["sleeper_league_id"]
    if not regular_season_complete(league_id):
        return None
    return standings_tiers(league_id)


def position_probabilities(weights: Dict[str, float]) -> Dict[str, List[float]]:
    """Exact (not simulated) probability each owner lands in each 0-indexed
    draft position, via DP over "teams remaining" bitmask states — fast and
    exact for n up to the low dozens."""
    owners = list(weights)
    n = len(owners)
    full = (1 << n) - 1
    result = {o: [0.0] * n for o in owners}
    states_by_count: Dict[int, List[int]] = {}
    for mask in range(full + 1):
        states_by_count.setdefault(bin(mask).count("1"), []).append(mask)
    prob = {full: 1.0}
    for count in range(n, 0, -1):
        for mask in states_by_count.get(count, []):
            p_here = prob.get(mask, 0.0)
            if p_here <= 0:
                continue
            total_w = sum(weights[owners[i]] for i in range(n) if mask & (1 << i))
            if total_w <= 0:
                continue
            position = n - count
            for i in range(n):
                bit = 1 << i
                if not (mask & bit):
                    continue
                p_pick = p_here * weights[owners[i]] / total_w
                result[owners[i]][position] += p_pick
                prob[mask & ~bit] = prob.get(mask & ~bit, 0.0) + p_pick
    return result


def draw_order(weights: Dict[str, float], rng: Optional[random.Random] = None) -> List[str]:
    """One real weighted draw without replacement. Index 0 = drafts first."""
    rng = rng or random.Random()
    remaining = dict(weights)
    order: List[str] = []
    while remaining:
        total = sum(remaining.values())
        if total <= 0:
            order.extend(sorted(remaining))  # all-zero fallback: stable, arbitrary
            break
        pick = rng.uniform(0, total)
        upto = 0.0
        for owner, w in remaining.items():
            upto += w
            if upto >= pick:
                order.append(owner)
                del remaining[owner]
                break
    return order


def live_projection(
    league_id: Optional[str] = None, playoff_teams: Optional[int] = None
) -> Optional[List[Dict[str, Any]]]:
    """Mid-season: the odds if the regular season ended today, i.e. each
    team's weight at its CURRENT standing. None before any games are played.
    `playoff_teams` is accepted for compatibility and no longer used: the
    brackets don't affect the lottery."""
    league_id = league_id or config.league()["sleeper_league_id"]
    rows = _standings(league_id)
    if not rows or sum(w + l for _, w, l, _ in rows) == 0:
        return None
    tiers = standings_tiers(league_id)
    out = [{"owner": o, "wins": v["wins"], "losses": v["losses"], "points_for": v["points_for"],
            "standing": v["standing"], "proj_weight": v["weight"]} for o, v in tiers.items()]
    out.sort(key=lambda r: -r["proj_weight"])
    return out


def preseason_projection(
    power: Dict[str, float], playoff_teams: Optional[int] = None, weights: Optional[List[float]] = None,
) -> List[Dict[str, Any]]:
    """Before any games: project the odds from a pre-season strength signal
    (`power`: owner_id -> strength, higher = stronger, e.g. the Title Odds
    power score). The weakest team projects to the worst record and so the
    most balls. `playoff_teams` is accepted for compatibility, unused."""
    weights = list(weights or config.lottery_weights())
    ranked = sorted(power, key=lambda o: power[o])          # weakest first
    out = [{"owner": o, "power_rank": len(ranked) - i, "proj_weight": weights[i] if i < len(weights) else 0}
           for i, o in enumerate(ranked)]
    out.sort(key=lambda r: -r["proj_weight"])
    return out
