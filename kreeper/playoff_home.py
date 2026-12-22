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

from . import gameday, playoffs, season as season_mod, sleeper


def nfl_week() -> int:
    """Sleeper's NFL week, NOT clamped to the regular season the way
    season.current_week() is (that one stays on the last regular-season week
    all through the playoffs). 0 in the pre- and off-season."""
    return season_mod.nfl_week()


def playoff_window(league_id: str) -> Tuple[int, int]:
    """(last regular-season week, last playoff week)."""
    s = playoffs._settings(league_id)
    rounds = _round_weeks(s)
    return s["last_regular"], rounds[-1][-1]


def in_playoffs(league_id: str) -> bool:
    """True from the first playoff week on (it stays True after the final,
    until Sleeper's clock goes to the off-season)."""
    return nfl_week() > playoff_window(league_id)[0]


def week_line(league_id: str) -> str:
    """Where the season is, for the masthead: "Week 4 of 13", "Playoffs · Week
    16 of 17", "Playoffs · final" once the last week is over, "" before
    kickoff."""
    wk = nfl_week()
    lo, hi = playoff_window(league_id)
    if not wk:
        return ""
    if wk <= lo:
        return f"Week {wk} of {lo}"
    return f"Playoffs · Week {wk} of {hi}" if wk <= hi else "Playoffs · final"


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


# round-1 games by bracket and order; round-2 games by Sleeper's placement p
_P_KEYS = {("W", 1): "final", ("W", 3): "third", ("L", 1): "fifth", ("L", 3): "seventh"}


def build_games(wb: List[dict], lb: List[dict], rounds: List[List[int]],
                known: Dict[int, Dict[str, tuple]], dist, seed_of: Dict[str, int],
                wins_by: Dict[tuple, int], n_sims: int, cur: int) -> Dict[str, dict]:
    """Every bracket game, played or not: {key: game}. Keys: sf1 / sf2 and
    c1 / c2 (round 1, by best seed), then final / third / fifth / seventh.
    A game: {"key", "kind" W|L, "r", "p", "weeks", "a", "b" (None until
    known; `a` is the better seed), "cands_a", "cands_b" (who can still fill
    each side, best seed first), "state" future|live|final, "legs"
    [{"week", "a": (kind, pts), "b": ...}] with kind final|live|proj, "tot_a",
    "tot_b" (points so far), "proj_a", "proj_b" (projected totals), "p_a"
    (win % for a), "winner", "loser"}. A game is final when every one of its
    weeks is final for both teams; the winner is the higher total (a tie goes
    to Sleeper's own result, then the better seed)."""
    sd = lambda o: seed_of.get(o, 99)  # noqa: E731
    out: Dict[str, dict] = {}
    for offset, br, kind in ((0, wb or [], "W"), (4, lb or [], "L")):
        res: Dict[int, dict] = {}
        r1 = sorted((m for m in br if m.get("r") == 1),
                    key=lambda m: min(sd(m.get("t1")), sd(m.get("t2"))))
        r1_key = {m["m"]: f'{"sf" if kind == "W" else "c"}{i + 1}' for i, m in enumerate(r1)}
        for m in sorted(br, key=lambda m: (m.get("r", 0), m.get("m", 0))):
            wks = rounds[min(m.get("r", 1), len(rounds)) - 1]

            def side(k):
                """(owner or None, candidates)."""
                if m.get(k):
                    return m[k], [m[k]]
                f = m.get(k + "_from") or {}
                src = res.get(f.get("w") or f.get("l"))
                if not src:
                    return None, []
                if src["state"] == "final":
                    o = src["winner"] if "w" in f else src["loser"]
                    return o, [o]
                return None, sorted([o for o in (src["a"], src["b"]) if o] or src["cands_a"] + src["cands_b"], key=sd)
            (a, ca), (b, cb) = side("t1"), side("t2")
            if a and b and sd(b) < sd(a):
                a, b, ca, cb = b, a, cb, ca
            elif not (a and b) and ca and cb and min(map(sd, cb)) < min(map(sd, ca)):
                a, b, ca, cb = b, a, cb, ca
            key = r1_key.get(m["m"]) if m.get("r") == 1 else _P_KEYS.get((kind, m.get("p")), f'{kind}{m["m"]}')
            g = {"key": key, "kind": kind, "r": m.get("r"), "p": m.get("p"), "m": m["m"], "weeks": wks,
                 "a": a, "b": b, "cands_a": ca, "cands_b": cb, "state": "future", "legs": [],
                 "tot_a": 0.0, "tot_b": 0.0, "proj_a": None, "proj_b": None, "p_a": None,
                 "winner": None, "loser": None}
            if a and b:
                legs = []
                for w in wks:
                    ka, kb = known.get(w, {}).get(a), known.get(w, {}).get(b)
                    legs.append({"week": w,
                                 "a": (ka[0], ka[3]) if ka else ("proj", dist(a, w)[0]),
                                 "b": (kb[0], kb[3]) if kb else ("proj", dist(b, w)[0])})
                final = all(l["a"][0] == "final" and l["b"][0] == "final" for l in legs)
                started = any(l["a"][0] != "proj" or l["b"][0] != "proj" for l in legs)
                g["legs"] = legs
                g["tot_a"] = sum(l["a"][1] for l in legs if l["a"][0] != "proj")
                g["tot_b"] = sum(l["b"][1] for l in legs if l["b"][0] != "proj")
                g["proj_a"] = sum(dist(a, w)[0] for w in wks)
                g["proj_b"] = sum(dist(b, w)[0] for w in wks)
                g["state"] = "final" if final else "live" if started else "future"
                if final:
                    if g["tot_a"] != g["tot_b"]:
                        win = a if g["tot_a"] > g["tot_b"] else b
                    else:
                        win = m.get("w") if m.get("w") in (a, b) else a
                    g["winner"], g["loser"] = win, (b if win == a else a)
                    g["p_a"] = 100.0 if win == a else 0.0
                else:
                    g["p_a"] = 100 * wins_by.get((offset, m["m"], a), 0) / max(1, n_sims)
            res[m["m"]] = g
            if key:
                out[key] = g
    return out


def week_games(state: Optional[dict], week: int) -> List[dict]:
    """The bracket games with a leg in `week` whose two teams are known, title
    bracket first. Sleeper only fills in a playoff week's matchup_ids once the
    round starts, so the brackets are what says who plays whom."""
    order = ("final", "third", "sf1", "sf2", "fifth", "seventh", "c1", "c2")
    games = [g for g in ((state or {}).get("games") or {}).values()
             if week in g["weeks"] and g["a"] and g["b"]]
    return sorted(games, key=lambda g: order.index(g["key"]) if g["key"] in order else len(order))


def title_odds(state: Optional[dict]) -> Dict[str, dict]:
    """{owner: {"pct": chance of the title, "alive": can still win it}} for
    every team in either bracket, from bracket_state(). The same numbers as the
    playoff Home; a team in the consolation bracket, or beaten in the title
    bracket, is 0 and not alive."""
    if not state or not state.get("place"):
        return {}
    final = (state.get("games") or {}).get("final") or {}
    if final.get("state") == "final":
        alive = {final["winner"]}
    else:
        alive = set((final.get("cands_a") or []) + (final.get("cands_b") or []))
    return {o: {"pct": p.get(1, 0.0) if o in alive else 0.0, "alive": o in alive}
            for o, p in state["place"].items()}


def place_if(cond: Dict[tuple, List[int]], offset: int, mid: int, owners) -> Dict[str, dict]:
    """{owner: {"win": {finish: %}, "lose": {finish: %}}} for one game, from
    bracket_state's conditional counts. An outcome no simulation produced
    (a decided game's other result) is left out."""
    out: Dict[str, dict] = {}
    for o in owners:
        if not o:
            continue
        row = {}
        for won, lab in ((True, "win"), (False, "lose")):
            c = cond.get((offset, mid, o, won))
            if c and c[0]:
                row[lab] = {f: 100.0 * c[f] / c[0] for f in range(1, 9) if c[f]}
        if row:
            out[o] = row
    return out


def bracket_state(league_id: str, season: int, cur: int, standings: List[str],
                  n_sims: int = 20000, seed: int = 7) -> Optional[dict]:
    """None before the last regular-season week. Otherwise
    {"rounds": [[weeks], ...], "round": index of the round being played (or
     next), "matches": [current-round matchups], "place": {owner: {1..8: %}},
     "games": build_games' games, each with "place_if" (see place_if),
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
            for k in ("t1", "t2", "w", "l"):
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
    seed_rank = {o: i + 1 for i, o in enumerate(standings)}
    place = {o: [0] * 9 for o in teams}
    wins_by: Dict[tuple, int] = {}
    # place counts conditional on each game's result: (offset, m, owner, won) -> [n, finish counts 1..8]
    cond: Dict[tuple, List[int]] = {}
    for _ in range(n_sims):
        pts = {o: {wk: (lambda d: rng.gauss(d[0], d[1]) if d[1] else d[0])(dist(o, wk)) for wk in all_weeks}
               for o in teams}
        sim_place: Dict[str, int] = {}
        played: List[Tuple[int, int, str, str]] = []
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
                if sa != sb:
                    win = a if sa > sb else b
                else:   # a tie: Sleeper's own result, then the better seed (as build_games)
                    win = m.get("w") if m.get("w") in (a, b) else min((a, b), key=lambda o: seed_rank.get(o, 99))
                lose = b if win == a else a
                res[m["m"]] = (win, lose)
                wins_by[(offset, m["m"], win)] = wins_by.get((offset, m["m"], win), 0) + 1
                played.append((offset, m["m"], win, lose))
                if m.get("p"):
                    place[win][offset + m["p"]] += 1
                    place[lose][offset + m["p"] + 1] += 1
                    sim_place[win], sim_place[lose] = offset + m["p"], offset + m["p"] + 1
        for offset, mid, win, lose in played:
            for o, won in ((win, True), (lose, False)):
                f = sim_place.get(o)
                if f:
                    c = cond.setdefault((offset, mid, o, won), [0] * 10)
                    c[0] += 1
                    c[f] += 1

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
                pa = 100 * wins_by.get((offset, m["m"], a), 0) / n_sims
            else:
                pa = 100 * place[a][offset + m["p"]] / n_sims if m.get("p") else 50.0
            matches.append({"kind": kind, "p": m.get("p"), "a": a, "b": b, "legs": legs,
                            "proj_a": tot_a, "proj_b": tot_b, "p_a": pa})
    seed_of = {o: i + 1 for i, o in enumerate(standings)}
    games = build_games(wb, lb, rounds, known, dist, seed_of, wins_by, n_sims, cur)
    for g in games.values():
        g["place_if"] = place_if(cond, 0 if g["kind"] == "W" else 4, g["m"], (g["a"], g["b"]))
    honors = {"champion": None, "runner_up": None, "third": None, "fifth": None}
    for g in games.values():
        if g["state"] != "final":
            continue
        if g["key"] == "final":
            honors["champion"], honors["runner_up"] = g["winner"], g["loser"]
        elif g["key"] == "third":
            honors["third"] = g["winner"]
        elif g["key"] == "fifth":
            honors["fifth"] = g["winner"]
    placed = [g for g in games.values() if g.get("p")]
    status = ("projected" if not regular_done
              else "complete" if placed and all(g["state"] == "final" for g in placed) else "live")
    return {"rounds": rounds, "round": rnd, "matches": matches, "games": games, "honors": honors,
            "status": status, "seed_of": seed_of,
            "place": {o: {p: 100 * place[o][p] / n_sims for p in range(1, 9)} for o in teams},
            "winners": sorted({o for m in wb for o in (m.get("t1"), m.get("t2")) if o}),
            "losers": sorted({o for m in lb for o in (m.get("t1"), m.get("t2")) if o}),
            "projected_seeds": not regular_done}
