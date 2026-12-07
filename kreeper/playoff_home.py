"""Home during the playoffs: both brackets, played out.

Reads Sleeper's real winners and losers brackets (falling back to seeds from
the standings while the last regular-season week is still being played) and
simulates the rest of both, leg by leg. Every playoff round here is two
weeks, and a matchup is decided by the two weeks' total, so each team's
score in each playoff week is:

  * a week that's over: its actual points;
  * the week being played: points so far plus the projection of whoever is
    still to play (gameday.side_outlook);
  * a week still to come: the team's projected lineup that week
    (playoffs.team_strength, which projects every week on its own).

The result is everything the playoff Home shows: each team's chance of
every finish 1-8 (losers bracket placements map to 5th-8th), the current
round's matchups with their legs, and who's in which bracket.

Self-contained except for this package's sleeper / gameday / playoffs.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from . import gameday, playoffs, sleeper


def _round_weeks(s: dict) -> List[List[int]]:
    """[[weeks of round 1], [weeks of round 2], ...]."""
    out, wk = [], s["start"]
    for n in s["round_weeks"] or [1]:
        out.append(list(range(wk, wk + n)))
        wk += n
    return out


def _seeded_bracket(standings: List[str], n_po: int) -> Tuple[List[dict], List[dict]]:
    """Sleeper-shaped brackets from the standings (owner ids, best first),
    used until Sleeper fills its own: 1v4 / 2v3 up top, 5v8 / 6v7 below."""
    def two_round(a, b, c, d):
        return [{"m": 1, "r": 1, "t1": a, "t2": b}, {"m": 2, "r": 1, "t1": c, "t2": d},
                {"m": 3, "r": 2, "p": 1, "t1_from": {"w": 1}, "t2_from": {"w": 2}},
                {"m": 4, "r": 2, "p": 3, "t1_from": {"l": 1}, "t2_from": {"l": 2}}]
    w = standings[:n_po]
    l = standings[n_po:]
    wb = two_round(w[0], w[3], w[1], w[2]) if len(w) >= 4 else []
    lb = two_round(l[0], l[3], l[1], l[2]) if len(l) >= 4 else []
    return wb, lb


def _week_scores(league_id: str, season: int, weeks: List[int], cur: int,
                 r2o: Dict[int, str]) -> Dict[int, Dict[str, tuple]]:
    """{week: {owner: (kind, value, sd, shown)}} for weeks that are over or
    being played. kind "final": value is the score. kind "live": value is the
    projected final, `shown` the points so far."""
    out: Dict[int, Dict[str, tuple]] = {}
    players = sleeper.get_players() or {}
    pos_of = {str(k): (v.get("position") or "") for k, v in players.items()}
    team_of = {str(k): (v.get("team") or "") for k, v in players.items()}
    for wk in weeks:
        if wk > cur:
            continue
        rows = sleeper.get_matchups(league_id, wk, ttl=120) or []
        games = gameday.load_week(season, wk) if wk == cur else {}
        done = wk < cur or gameday.week_complete(games)
        proj = {} if done else (gameday.week_projections(season, wk) or {})
        wk_out = {}
        for r in rows:
            o = r2o.get(r.get("roster_id"))
            if not o:
                continue
            pts = float(r.get("points") or 0)
            if done:
                wk_out[o] = ("final", pts, 0.0, pts)
            else:
                so = gameday.side_outlook(r.get("starters") or [], r.get("players_points") or {},
                                          proj, pos_of, team_of, games)
                wk_out[o] = ("live", so["final"], max(so["sd"], .1), so["points"])
        out[wk] = wk_out
    return out


def bracket_state(league_id: str, season: int, cur: int, standings: List[str],
                  n_sims: int = 20000, seed: int = 7) -> Optional[dict]:
    """None before the last regular-season week. Otherwise
    {"rounds": [[weeks], ...], "round": index of the round being played (or
     next), "matches": [current-round matchups], "place": {owner: {1..8: %}},
     "winners": [owners], "losers": [owners], "projected_seeds": bool}."""
    s = playoffs._settings(league_id)
    if cur < s["last_regular"]:
        return None
    rounds = _round_weeks(s)
    all_weeks = [w for r in rounds for w in r]
    r2o = {int(r["roster_id"]): str(r.get("owner_id")) for r in sleeper.get_rosters(league_id) or []}

    def real(br):
        br = br or []
        r1 = [m for m in br if m.get("r") == 1]
        if not r1 or not all(m.get("t1") and m.get("t2") for m in r1):
            return None
        out = []
        for m in br:
            m = dict(m)
            for k in ("t1", "t2"):
                if m.get(k):
                    m[k] = r2o.get(int(m[k]))
            out.append(m)
        return out

    wb, lb = real(sleeper.get_winners_bracket(league_id)), real(sleeper.get_losers_bracket(league_id))
    regular_done = cur > s["last_regular"]
    if not (wb and lb) or not regular_done:
        # seeds can still move until the last regular-season week is final
        wb, lb = _seeded_bracket(standings, s["playoff_teams"])
    if not wb:
        return None

    known = _week_scores(league_id, season, all_weeks, cur, r2o)
    future = [w for w in all_weeks if w > cur]
    if cur < all_weeks[0]:
        future = all_weeks
    strength = (playoffs.team_strength(league_id, season, future[0], s["slots"], last=future[-1])
                if future else {})

    def dist(o, wk):
        k = known.get(wk, {}).get(o)
        if k:
            return (k[1], 0.0) if k[0] == "final" else (k[1], k[2])
        t = strength.get(o) or {}
        return t.get("weekly", {}).get(wk) or (t.get("mean", 100.0), t.get("sd", 22.0))

    teams = {o for br in (wb, lb) for m in br for o in (m.get("t1"), m.get("t2")) if o}
    rng = random.Random(seed)
    place = {o: [0] * 9 for o in teams}
    r1_wins: Dict[tuple, int] = {}
    for _ in range(n_sims):
        pts = {o: {wk: (lambda d: rng.gauss(d[0], d[1]) if d[1] else d[0])(dist(o, wk)) for wk in all_weeks}
               for o in teams}
        for offset, br in ((0, wb), (4, lb)):
            res: Dict[int, Tuple[str, str]] = {}
            for m in sorted(br, key=lambda m: (m.get("r", 0), m.get("m", 0))):
                def side(k):
                    if m.get(k):
                        return m[k]
                    f = m.get(k + "_from") or {}
                    if "w" in f and f["w"] in res:
                        return res[f["w"]][0]
                    if "l" in f and f["l"] in res:
                        return res[f["l"]][1]
                    return None
                a, b = side("t1"), side("t2")
                if not (a and b):
                    continue
                wks = rounds[min(m.get("r", 1), len(rounds)) - 1]
                sa, sb = sum(pts[a][w] for w in wks), sum(pts[b][w] for w in wks)
                win, lose = (a, b) if sa >= sb else (b, a)
                res[m["m"]] = (win, lose)
                if m.get("r") == 1:
                    r1_wins[(offset, m["m"], win)] = r1_wins.get((offset, m["m"], win), 0) + 1
                if m.get("p"):
                    place[win][offset + m["p"]] += 1
                    place[lose][offset + m["p"] + 1] += 1

    # the round being played (or next up): the first whose last week isn't over
    rnd = next((i for i, wks in enumerate(rounds) if wks[-1] >= cur), len(rounds) - 1)
    matches = []
    for offset, br, kind in ((0, wb, "W"), (4, lb, "L")):
        for m in sorted(br, key=lambda m: m.get("m", 0)):
            if m.get("r") != rnd + 1:
                continue
            a, b = m.get("t1"), m.get("t2")
            if not (a and b):          # round 2 before round 1 is decided
                continue
            wks = rounds[rnd]
            legs = []
            for w in wks:
                ka, kb = known.get(w, {}).get(a), known.get(w, {}).get(b)
                legs.append({"week": w,
                             "a": (ka[0], ka[3]) if ka else ("proj", dist(a, w)[0]),
                             "b": (kb[0], kb[3]) if kb else ("proj", dist(b, w)[0])})
            tot_a = sum(dist(a, w)[0] for w in wks)
            tot_b = sum(dist(b, w)[0] for w in wks)
            if rnd == 0:
                pa = 100 * r1_wins.get((offset, m["m"], a), 0) / n_sims
            else:
                pa = 100 * place[a][offset + m["p"]] / n_sims if m.get("p") else 50.0
            matches.append({"kind": kind, "p": m.get("p"), "a": a, "b": b, "legs": legs,
                            "proj_a": tot_a, "proj_b": tot_b, "p_a": pa})
    return {"rounds": rounds, "round": rnd, "matches": matches,
            "place": {o: {p: 100 * place[o][p] / n_sims for p in range(1, 9)} for o in teams},
            "winners": sorted({o for m in wb for o in (m.get("t1"), m.get("t2")) if o}),
            "losers": sorted({o for m in lb for o in (m.get("t1"), m.get("t2")) if o}),
            "projected_seeds": not regular_done}
