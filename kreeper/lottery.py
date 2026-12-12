"""Draft-order lottery for The Kreeper League.

House rule (config.yaml has the weights and the finish order): one combined
weighted draw across all `num_teams` teams sets next season's DRAFT ORDER
directly (lottery rank 1 drafts 1st overall, rank N drafts last; it sets a
position, not a "choose your slot" order).

The odds run off each team's FINAL PLAYOFF FINISH: 1st-4th from the title
bracket, 5th-8th from the consolation bracket. Which finish takes which
lottery rank depends on the season (config `lottery.finish_order`):

  * through 2025: 5,6,7,8,1,2,3,4 (consolation teams first, the best
    finisher of each group getting that group's better odds);
  * 2026 on (the "Chase sucks" motion): 8 to 1. 8th overall, the loser of
    the 7th-place game, gets the most balls; the champion the fewest. So
    every consolation loss improves your odds, while the 5th-place game
    winner takes what's left of the FAAB pot (see faab.py).

The odds lock only once both brackets' placement games are final per
Sleeper (it fills each game's `w` when the game is over). Winners are still
decided from real per-round scores, never from Sleeper's own w/l fields,
which were wrong for a multi-week round in this league's 2025 data.

The regular-season standings don't touch the lottery. (The regular-season
last-place team picks and pays for the draft-night meal, a separate rule.)

Pure logic module, no Streamlit here.
"""
from __future__ import annotations

import math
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


def _placements_final(bracket: List[Dict[str, Any]]) -> bool:
    """True once Sleeper has marked every placement game (`p`) of a bracket
    as played (`w` set). Only the presence of `w` is read here, never its
    value: who won comes from real scores."""
    games = [g for g in (bracket or []) if g.get("p")]
    return bool(games) and all(g.get("w") is not None for g in games)


def overall_placements(league_id: Optional[str] = None) -> Dict[int, str]:
    """{overall finish 1..N: owner_id} once both brackets are final, {}
    before then. Title-bracket placements are finishes 1..k, consolation
    placements k+1..N."""
    league_id = league_id or config.league()["sleeper_league_id"]
    wb = sleeper.get_winners_bracket(league_id)
    lb = sleeper.get_losers_bracket(league_id)
    if not (_placements_final(wb) and _placements_final(lb)):
        return {}
    wp = _resolve_bracket_placements(wb, league_id)
    lp = _resolve_bracket_placements(lb, league_id)
    if not wp or not lp:
        return {}
    r2o = _roster_to_owner(league_id)
    out = {p: r2o.get(rid) for p, rid in wp.items()}
    out.update({len(wp) + p: r2o.get(rid) for p, rid in lp.items()})
    return out


def season_is_complete(league_id: Optional[str] = None) -> bool:
    """True once BOTH the championship and consolation brackets have every
    placement game final (the lottery locks then)."""
    return bool(overall_placements(league_id))


playoffs_final = season_is_complete


def weight_by_finish(season: Optional[int] = None,
                     weights: Optional[List[float]] = None) -> Dict[int, float]:
    """{overall finish: ball weight} for a season's rule."""
    weights = list(weights if weights is not None else config.lottery_weights())
    order = config.lottery_finish_order(season)
    if len(order) != len(weights):
        raise ValueError(f"lottery.weights has {len(weights)} entries but finish_order has {len(order)}")
    return {f: weights[i] for i, f in enumerate(order)}


def rank_by_finish(season: Optional[int] = None) -> Dict[int, int]:
    """{overall finish: lottery rank (1 = most balls)}."""
    return {f: i + 1 for i, f in enumerate(config.lottery_finish_order(season))}


def tiers_from_finishes(finishes: Dict[int, str], season: Optional[int] = None) -> Dict[str, Dict[str, Any]]:
    """{owner: {"weight", "rank", "finish", "tier"}} from {finish: owner}."""
    wbf = weight_by_finish(season)
    if len(finishes) != len(wbf):
        raise ValueError(f"lottery.weights has {len(wbf)} entries but the brackets cover {len(finishes)} teams")
    rbf = rank_by_finish(season)
    half = len(wbf) // 2
    return {o: {"weight": wbf[f], "rank": rbf[f], "finish": f,
                "tier": "championship" if f <= half else "consolation"}
            for f, o in finishes.items()}


def final_tiers(league_id: Optional[str] = None, season: Optional[int] = None
                ) -> Optional[Dict[str, Dict[str, Any]]]:
    """The locked lottery odds once the playoffs are final, None before then
    (callers treat that as "not final yet": project instead)."""
    fin = overall_placements(league_id)
    if not fin:
        return None
    return tiers_from_finishes(fin, season)


def project_from_finishes(place: Dict[str, Dict[int, float]], season: Optional[int] = None,
                          weights: Optional[List[float]] = None) -> Dict[str, Dict[str, Any]]:
    """Each team's projected lottery picture from its chance (in %) of each
    overall finish (playoff_home.bracket_state's `place`):
    {owner: {"pick1": % chance of the #1 pick (sum of P(finish) x weight
    share), "exp_weight": expected balls, "by_rank": {lottery rank: %},
    "likely_rank", "likely_finish", "likely_weight", "locked": bool (one
    finish is certain)}}."""
    wbf = weight_by_finish(season, weights)
    rbf = {f: i + 1 for i, f in enumerate(config.lottery_finish_order(season))}
    total = sum(wbf.values()) or 1.0
    out: Dict[str, Dict[str, Any]] = {}
    for o, dist in place.items():
        dist = {int(f): float(p) for f, p in dist.items()}
        mass = sum(dist.values()) or 1.0
        p = {f: dist.get(f, 0.0) / mass for f in wbf}
        exp_w = sum(p[f] * wbf[f] for f in wbf)
        likely = max(wbf, key=lambda f: (p[f], -f))
        out[o] = {"pick1": 100.0 * exp_w / total, "exp_weight": exp_w,
                  "by_rank": {rbf[f]: 100.0 * p[f] for f in wbf},
                  "likely_rank": rbf[likely], "likely_finish": likely, "likely_weight": wbf[likely],
                  "likely_p": 100.0 * p[likely], "locked": p[likely] >= 0.9995}
    return out


def pick1_share(weight: float, weights: Optional[List[float]] = None) -> float:
    """A weight's share of all the balls, in % (= its #1-pick odds)."""
    total = sum(weights if weights is not None else config.lottery_weights()) or 1.0
    return 100.0 * weight / total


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


def _expected_weight_given_group(members: List[Tuple[str, float]],
                                 payoff: List[float]) -> Dict[str, float]:
    """members: [(owner, positive_strength)] for one bracket; payoff[i] is
    the balls for finishing i-th IN that bracket (i=0 = its champion).
    The strongest member is the likeliest bracket champion."""
    if not members:
        return {}
    power = {o: max(1e-6, s) for o, s in members}
    probs = position_probabilities(power)
    return {o: sum(probs[o][i] * payoff[i] for i in range(len(payoff))) for o, _ in members}


def _heuristic_projection(ranked: List[Tuple[str, float]], steepness: float,
                          season: Optional[int], playoff_teams: Optional[int],
                          weights: Optional[List[float]]) -> List[Dict[str, Any]]:
    """Before the brackets exist: `ranked` is [(owner, strength)], weakest
    first. A logistic guess at who lands in which bracket, then each
    bracket played out as a mini-tournament, mapped to balls by the
    season's finish order. A planning heuristic, not a simulation."""
    wbf = weight_by_finish(season, weights)
    n = len(wbf)
    playoff_teams = playoff_teams or n // 2
    n_consol = n - playoff_teams
    title_pay = [wbf[f] for f in range(1, playoff_teams + 1)]
    cons_pay = [wbf[f] for f in range(playoff_teams + 1, n + 1)]
    cons_exp = _expected_weight_given_group(ranked[:n_consol], cons_pay)
    title_exp = _expected_weight_given_group(ranked[n_consol:], title_pay)
    cons_avg = sum(cons_pay) / max(1, len(cons_pay))
    title_avg = sum(title_pay) / max(1, len(title_pay))
    boundary = n_consol - 0.5
    rows = []
    for idx, (owner, _s) in enumerate(ranked):
        p_title = 1.0 / (1.0 + math.exp(-steepness * (idx - boundary)))
        p_cons = 1.0 - p_title
        w = p_cons * cons_exp.get(owner, cons_avg) + p_title * title_exp.get(owner, title_avg)
        rows.append({"owner": owner, "p_consolation": round(p_cons, 3), "p_playoff": round(p_title, 3),
                     "proj_weight": round(w, 2)})
    return rows


def live_projection(league_id: Optional[str] = None, playoff_teams: Optional[int] = None,
                    season: Optional[int] = None) -> Optional[List[Dict[str, Any]]]:
    """Mid-season, before the brackets are set: a heuristic projection of
    each team's balls from this season's record and points for. None before
    any games are played. Once the playoffs start, the playoff Home's
    bracket simulation (project_from_finishes) replaces this."""
    league_id = league_id or config.league()["sleeper_league_id"]
    rows = _standings(league_id)
    if not rows or sum(w + l for _, w, l, _ in rows) == 0:
        return None

    def win_pct(w: int, l: int) -> float:
        return w / (w + l) if (w + l) else 0.0
    ranked_rows = sorted(rows, key=lambda t: (win_pct(t[1], t[2]), t[3]))   # worst first
    strength = [(o, 1.0 + win_pct(w, l) * 10 + pf / 1000) for o, w, l, pf in ranked_rows]
    gp = max(w + l for _, w, l, _ in rows)
    proj = _heuristic_projection(strength, 0.35 + 0.12 * gp, season, playoff_teams, None)
    rec = {o: (w, l, pf) for o, w, l, pf in rows}
    for r in proj:
        r["wins"], r["losses"], r["points_for"] = rec[r["owner"]]
    proj.sort(key=lambda r: -r["proj_weight"])
    return proj


def preseason_projection(power: Dict[str, float], playoff_teams: Optional[int] = None,
                         weights: Optional[List[float]] = None,
                         season: Optional[int] = None) -> List[Dict[str, Any]]:
    """Before any games: the same heuristic from a pre-season strength
    signal (`power`: owner -> strength, higher = stronger, e.g. the Title
    Odds power score), at a fixed modest confidence. [] if `power` is
    empty."""
    if not power:
        return []
    ranked = sorted(power.items(), key=lambda kv: kv[1])   # weakest first
    proj = _heuristic_projection(ranked, 0.5, season, playoff_teams, weights)
    for i, r in enumerate(proj):
        r["power_rank"] = len(proj) - i
    proj.sort(key=lambda r: -r["proj_weight"])
    return proj
