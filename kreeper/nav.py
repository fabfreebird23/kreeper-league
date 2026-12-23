"""The bottom bar: which pages exist, which tab each one belongs to, and the
bar's HTML. The behaviour (sliding highlight, sheets, search, shrinking on
scroll, in-place page changes) is static/nav.js; the look is in theme.py.

Pure module, no Streamlit. app.py renders it (render_bottom_bar,
render_now_playing) and does the routing.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from html import escape
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional
from zoneinfo import ZoneInfo

# The slim bar over the tabs with the picked team's game. False takes it off
# the site, and the Live tab then opens a list, so Matchup keeps its tap.
NOW_PLAYING = True


class Page(NamedTuple):
    key: str      # "<p>/<g>/<t>", or "home"
    label: str
    icon: str
    words: str    # what else someone might type to find it

    @property
    def href(self) -> str:
        if self.key == "home":
            return "?p=home"
        p, g, t = self.key.split("/")
        return f"?p={p}&g={g}&t={t}"


def pages(season: int) -> List[Page]:
    """Every page, in the order the router's groups list them (a group's first
    page is what its bare URL opens)."""
    return [
        Page("home", "Home", "home", "front start"),
        Page("inseason/week/live", "Live", "score", "scores games scoreboard sunday"),
        Page("inseason/week/matchup", "Matchup", "versus", "lineup start sit bench injury risk opponent"),
        Page("inseason/week/keepers", f"{season + 1} Keepers", "calendar", "next year keeper cost ladder"),
        Page("inseason/trades/recent", "Trades", "swap", "deals history targets"),
        Page("inseason/trades/block", "Trade Block", "tag", "sell offer listing"),
        Page("inseason/trades/analyzer", "Trade Analyzer", "scales", "fair value compare"),
        Page("inseason/league/standings", "Standings", "podium", "power rankings odds record scoreboard title"),
        Page("inseason/league/managers", "Managers", "people", "teams owners cards"),
        Page("inseason/league/playoffs", "Playoffs", "bracket", "bracket seeds consolation final"),
        Page("inseason/league/faab", "FAAB pot", "coin", "money budget waivers owed payouts"),
        Page("inseason/league/lottery", "Draft lottery", "ball", "draft order odds first pick"),
        Page("inseason/league/rules", "Rules & Votes", "scroll", "bylaws motions vote"),
        Page("inseason/history/record", "Record Book", "book", "history champions superlatives hit rate"),
        Page("preseason/keepers/setkeepers", "Set My Keepers", "lock", "submit keep contracts roster"),
        Page("preseason/keepers/landscape", "Keeper Landscape", "grid", "everyone needs league keepers"),
        Page("preseason/draft/board", "Draft Board", "table", "picks rounds capital traded"),
        Page("preseason/draft/projected", "Projected Draft", "trend", "mock"),
        Page("preseason/players/adp", "ADP & Rookies", "list", "rankings players risers fallers consensus"),
    ]


def leaves(season: int, section: str) -> Dict[str, list]:
    """{group: [(leaf, label)]} for one section of the router."""
    out: Dict[str, list] = {}
    for pg in pages(season):
        if pg.key.startswith(section + "/"):
            _p, g, t = pg.key.split("/")
            out.setdefault(g, []).append((t, pg.label))
    return out


class Tab(NamedTuple):
    key: str
    label: str
    groups: list          # [(group label, [page keys])]
    href: Optional[str]   # goes straight there; None = opens its list


_WEEK = ["inseason/week/live", "inseason/week/matchup"]
_NEXT, _SET, _LAND = "inseason/week/keepers", "preseason/keepers/setkeepers", "preseason/keepers/landscape"
_TRADES = ["inseason/trades/block", "inseason/trades/recent", "inseason/trades/analyzer"]
_DRAFT = ["preseason/draft/board", "preseason/draft/projected", "preseason/players/adp"]
_THIS_SEASON = [f"inseason/league/{t}" for t in ("standings", "playoffs", "faab", "lottery")]
_ALWAYS = ["inseason/league/managers", "inseason/league/rules", "inseason/history/record"]


def tabs(phase: str, now_playing: bool = NOW_PLAYING) -> List[Tab]:
    """The four tabs. Three never change; the second is Live while games are
    being played and Draft for the rest of the year, when there is nothing
    live to look at. The pages it isn't showing move into League or Team, so
    every page has exactly one tab in every phase."""
    home = Tab("home", "Home", [("", ["home"])], "?p=home")
    if phase == "in_season":
        return [home,
                Tab("live", "Live", [("This week", _WEEK)], "?p=inseason&g=week&t=live" if now_playing else None),
                Tab("league", "League", [("This season", _THIS_SEASON), ("The league", _ALWAYS)], None),
                Tab("team", "Team", [("Keepers", [_NEXT, _SET, _LAND]), ("Trades", _TRADES), ("Draft", _DRAFT)], None)]
    return [home,
            Tab("draft", "Draft", [("Draft", _DRAFT)], None),
            Tab("league", "League", [("The league", _ALWAYS), ("The season", _THIS_SEASON + _WEEK)], None),
            Tab("team", "Team", [("Keepers", [_SET, _LAND, _NEXT]), ("Trades", _TRADES)], None)]


# ------------------------------------------------------------------- drawing
# Our own icons, on a 24px grid. Tabs have a second, filled drawing for the
# selected state ("cut" is what shows through it).
_LINE = {
    "home": "M4 10.6L12 4l8 6.6V19a1.5 1.5 0 01-1.5 1.5h-3.7v-5.7H9.2v5.7H5.5A1.5 1.5 0 014 19z",
    "live": "M4.6 19.4c-1.7-5.2-.3-9.6 2.7-12.4 3-2.7 7.3-3.9 12.1-2.4 1.5 4.8.3 9.1-2.4 12.1-2.8 3-7.2 4.4-12.4 2.7zM9 15l6-6M10.3 11.3l2.4 2.4M12.3 9.3l2.4 2.4",
    "draft": "M8.5 5H7a2 2 0 00-2 2v11.5a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-1.5M8.5 3.5h7v3.4h-7zM8.8 11.4h6.4M8.8 15.4h4.2",
    "league": "M7 4h10v5.4a5 5 0 01-10 0zM7 6H3.8v1A3.6 3.6 0 007.4 10.7M17 6h3.2v1a3.6 3.6 0 01-3.6 3.7M12 14.4v3.6M8.3 20.3h7.4",
    "team": "M8.7 3.8L3 6.5l1.7 4.7 2.7-.8v9.8h9.2v-9.8l2.7.8L21 6.5l-5.7-2.7a3.4 3.4 0 01-6.6 0z",
    "search": "M10.7 4.2a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM15.5 15.5l4.8 4.8",
    "score": "M4.5 5.5h15a1.5 1.5 0 011.5 1.5v10a1.5 1.5 0 01-1.5 1.5h-15A1.5 1.5 0 013 17V7a1.5 1.5 0 011.5-1.5zM12 5.5v13M7 10l1-.7v5.2M15.3 9.5h2.5v2.5h-2.5v2.5h2.5",
    "versus": "M9 6.5L3.5 12 9 17.5M15 6.5l5.5 5.5-5.5 5.5M12 4.5v15",
    "calendar": "M5.5 5.5h13A1.5 1.5 0 0120 7v11.5a1.5 1.5 0 01-1.5 1.5h-13A1.5 1.5 0 014 18.5V7a1.5 1.5 0 011.5-1.5zM4 10h16M8.5 3.5v4M15.5 3.5v4",
    "swap": "M4 8.5h15M15.5 5L19 8.5 15.5 12M20 15.5H5M8.5 12L5 15.5 8.5 19",
    "tag": "M4 5.5A1.5 1.5 0 015.5 4h6L20 12.5 12.5 20 4 11.5zM8.3 8.3v.01",
    "scales": "M12 4v16M8 20h8M5 7h14M5 7l-2.7 6.2a2.9 2.9 0 005.4 0zM19 7l-2.7 6.2a2.9 2.9 0 005.4 0z",
    "podium": "M9 20V6h6v14M9 11H4v9h16v-6h-5",
    "people": "M9 4.5a3.2 3.2 0 100 6.4 3.2 3.2 0 000-6.4zM3 19.5c0-3.3 2.6-5.3 6-5.3s6 2 6 5.3M15.5 4.8a3.2 3.2 0 010 5.8M17.5 14.6c2.1.7 3.5 2.4 3.5 4.9",
    "bracket": "M4 5h5v5.5H4M4 13.5h5V19H4M9 7.8h4.5v8.4H9M13.5 12H20",
    "coin": "M12 3.5a8.5 8.5 0 100 17 8.5 8.5 0 000-17zM14.7 9.3c-.5-.9-1.5-1.4-2.7-1.4-1.5 0-2.7.7-2.7 2s1.2 1.8 2.7 2.1 2.7.8 2.7 2.1-1.2 2-2.7 2c-1.2 0-2.2-.5-2.7-1.4M12 6.4v11.2",
    "ball": "M12 3.5a8.5 8.5 0 100 17 8.5 8.5 0 000-17zM10.5 9.7l2-1.2v7M10.5 15.5h4",
    "scroll": "M7 3.5h7.5L19 8v11a1.5 1.5 0 01-1.5 1.5h-10.5A1.5 1.5 0 015.5 19V5A1.5 1.5 0 017 3.5zM14.5 3.5V8H19M8.8 12.5h6.4M8.8 16h4.4",
    "book": "M12 6.5C10 4.9 7.3 4.5 3.5 4.5v13.5c3.8 0 6.5.4 8.5 2 2-1.6 4.7-2 8.5-2V4.5c-3.8 0-6.5.4-8.5 2zM12 6.5V20",
    "lock": "M6.5 10.5h11A1.5 1.5 0 0119 12v7a1.5 1.5 0 01-1.5 1.5h-11A1.5 1.5 0 015 19v-7a1.5 1.5 0 011.5-1.5zM8 10.5V7.7a4 4 0 018 0v2.8M12 14.5v2",
    "grid": "M4.5 4.5h6v6h-6zM13.5 4.5h6v6h-6zM4.5 13.5h6v6h-6zM13.5 13.5h6v6h-6z",
    "table": "M5.5 4.5h13A1.5 1.5 0 0120 6v12a1.5 1.5 0 01-1.5 1.5h-13A1.5 1.5 0 014 18V6a1.5 1.5 0 011.5-1.5zM4 9.5h16M4 14.5h16M9.5 4.5v15",
    "trend": "M4 17l5.5-5.5 3.5 3.5L20 8M15 7.5h5v5",
    "list": "M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01",
}
_FILL = {   # (solid, cut)
    "home": ("M12 3.2l8.7 7.2V19a2.1 2.1 0 01-2.1 2.1h-4.3v-5.9H9.7v5.9H5.4A2.1 2.1 0 013.3 19v-8.6z", ""),
    "live": ("M4.1 19.9C2.1 14.2 3.5 9.5 6.8 6.4 10.1 3.4 14.9 2.2 19.9 4.1c1.7 5 .5 9.8-2.5 13.1-3.1 3.3-7.8 4.7-13.3 2.7z", _LINE["live"].split("z", 1)[1]),
    "draft": ("M9 5V3h6v2h2a2.5 2.5 0 012.5 2.5V18.5A2.5 2.5 0 0117 21H7a2.5 2.5 0 01-2.5-2.5V7.5A2.5 2.5 0 017 5z", "M8.8 7h6.4M8.8 11.7h6.4M8.8 15.7h4.2"),
    "league": ("M6.4 3.3h11.2v2H21v1.7a4.3 4.3 0 01-3.9 4.3 5.6 5.6 0 01-4.2 3.7v2.7h3.3V21H7.8v-3.3h3.3V15a5.6 5.6 0 01-4.2-3.7A4.3 4.3 0 013 7V5.3h3.4z", "M6.4 6.9v2.4M17.6 6.9v2.4"),
    "team": ("M8.5 3.1L2.2 6.2l2.2 6 2.3-.7v9.4h10.6v-9.4l2.3.7 2.2-6-6.3-3.1a3.5 3.5 0 01-7 0z", ""),
}


def icon(name: str, cls: str = "") -> str:
    return (f'<svg class="kb-i{" " + cls if cls else ""}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'<path d="{_LINE[name]}"/></svg>')


def _solid(name: str) -> str:
    solid, cut = _FILL[name]
    return (f'<svg class="kb-i on" viewBox="0 0 24 24" aria-hidden="true"><path d="{solid}" fill="currentColor"/>'
            + (f'<path class="cut" d="{cut}" fill="none" stroke-width="1.7" stroke-linecap="round"/>' if cut else "")
            + "</svg>")


def _row(pg: Page) -> str:
    return (f'<a class="kb-row" href="{escape(pg.href)}" target="_self" data-key="{pg.key}" '
            f'data-find="{escape((pg.label + " " + pg.words).lower())}">{icon(pg.icon)}<span>{escape(pg.label)}</span></a>')


def _group(label: str, rows: str, cls: str = "") -> str:
    head = f'<div class="kb-gl">{escape(label)}</div>' if label else ""
    return f'<div class="kb-g{" " + cls if cls else ""}">{head}<div class="kb-rows">{rows}</div></div>'


def _sheet(sid: str, label: str, body: str, top: str = "") -> str:
    return (f'<div class="kb-sheet" id="kb-sheet-{sid}" role="group" aria-label="{escape(label)}">{top}'
            f'<div class="kb-scroll">{body}</div></div>')


def me_sheet_html(teams: Iterable[tuple], me: Optional[str]) -> str:
    """The masthead's team menu. `teams` is [(owner, name, team name)]; nav.js
    points each link at the page you're on."""
    rows = "".join(
        f'<a class="kb-row{" here" if o == me else ""}" href="?p=home&amp;me={o}" target="_self" data-me="{o}">'
        f'<span>{escape(name)}</span><small>{escape(team)}</small></a>' for o, name, team in teams)
    return _sheet("me", "Your team", _group("Whose phone is this?", rows))


def bar_html(phase: str, season: int, teams: Iterable[tuple], me: Optional[str] = None,
             now_playing: bool = NOW_PLAYING) -> str:
    """Everything in the bar but the current page, which nav.js marks from the
    URL. So this string only changes with the phase or the team, and the bar
    itself is never rebuilt on a page change."""
    teams = list(teams)
    by_key = {p.key: p for p in pages(season)}
    ts = tabs(phase, now_playing)
    sheets, buttons = [], []
    for t in ts:
        inner = (f'<span class="kb-ic">{icon(t.key)}{_solid(t.key)}</span><span class="kb-l">{t.label}</span>')
        if t.href:
            buttons.append(f'<a class="kb-tab" href="{escape(t.href)}" target="_self" data-tab="{t.key}">{inner}</a>')
            continue
        buttons.append(f'<button type="button" class="kb-tab" data-tab="{t.key}" aria-expanded="false" '
                       f'aria-controls="kb-sheet-{t.key}" data-toggle="kb-sheet-{t.key}">{inner}</button>')
        sheets.append(_sheet(t.key, t.label, "".join(
            _group(lab, "".join(_row(by_key[k]) for k in keys)) for lab, keys in t.groups)))
    # search lists every page the way the tabs group them, then the managers
    found = "".join(_group(lab or "Home", "".join(_row(by_key[k]) for k in keys), "two")
                    for t in ts for lab, keys in t.groups if t.key != "home")
    managers = _group("Managers", "".join(
        f'<a class="kb-row" href="?p=inseason&amp;g=league&amp;t=managers" target="_self" data-mgr="{o}" '
        f'data-find="{escape((name + " " + team).lower())}">{icon("people")}<span>{escape(name)}'
        f'<small>{escape(team)}</small></span></a>' for o, name, team in teams), "mgrs")
    box = (f'<label class="kb-find">{icon("search")}<input type="search" placeholder="Pages and managers" '
           'aria-label="Search pages and managers" autocomplete="off" autocapitalize="off" autocorrect="off" '
           'spellcheck="false" enterkeyhint="go"></label>')
    sheets.append(_sheet("search", "Search", found + managers + '<p class="kb-none" role="status" hidden></p>', box))
    sheets.append(me_sheet_html(teams, me))
    return (
        '<div class="kb-fade"></div><div class="kb-scrim"></div>' + sheets.pop() +
        '<nav class="kb-bar" aria-label="Site">' + "".join(sheets) +
        '<a class="kb-now" href="?p=inseason&amp;g=week&amp;t=matchup" target="_self" hidden></a>'
        f'<div class="kb-tabs" style="--n:{len(ts)}"><i class="kb-ind"></i>{"".join(buttons)}</div>'
        '<button type="button" class="kb-round kb-mini" aria-label="Show the tabs"></button>'
        '<button type="button" class="kb-round kb-search" aria-label="Search" aria-expanded="false" '
        f'aria-controls="kb-sheet-search" data-toggle="kb-sheet-search">{icon("search")}</button></nav>')


def config(phase: str, season: int, teams: Iterable[tuple], key: str, me: Optional[str],
           now_playing: bool = NOW_PLAYING, was: Optional[str] = None) -> dict:
    """What nav.js needs each run. `was` is the key an old link asked for, when
    it isn't `key`: nav.js puts today's address in its place."""
    teams = list(teams)
    return {"html": bar_html(phase, season, teams, me, now_playing),
            "tabs": {k: t.key for t in tabs(phase, now_playing) for _l, keys in t.groups for k in keys},
            "key": key, "was": was, "me": me, "owners": [o for o, _n, _t in teams]}


def script(cfg: dict) -> str:
    """The <script> body that installs nav.js in the page (once per version)
    and hands it this run's state."""
    js = (Path(__file__).parent / "static" / "nav.js").read_text()
    ver = hashlib.sha1(js.encode()).hexdigest()[:10]
    return (f"const P=window.parent;if(!P.__kb||P.__kb.version!=={json.dumps(ver)}){{"
            f"P.eval({_js(js)});P.__kb.version={json.dumps(ver)};}}P.__kb.bar({_js(cfg)});")


def now_script(now: Optional[dict]) -> str:
    """The <script> body that shows (or, for None, clears) the game bar. The
    two frames can load in either order, so it leaves a copy for nav.js."""
    html = now_html(now) if now else ""
    return f"const P=window.parent;P.__kbNow={_js(html)};if(P.__kb)P.__kb.now(P.__kbNow);"


def _js(v) -> str:
    return json.dumps(v).replace("</", "<\\/")


# ---------------------------------------------------------------- your game
# Pages that already work out this week's games leave the result here, so the
# bar can show yours on every page without asking Sleeper for anything.

_FRESH = 180          # a live score older than this says when it's from
_KEEP = 30 * 60       # older than this and the numbers come off


def week_games(week: int, pairs: Iterable[tuple], *, started: bool, live: bool, done: bool) -> Dict[str, dict]:
    """{owner: game} for a regular week. `pairs` is [(owner, outlook, owner,
    outlook)], an outlook being gameday.side_outlook's {points, final}."""
    state = "final" if done else "live" if live else "part" if started else "pre"
    k = "final" if state == "pre" else "points"
    out = {}
    for a, oa, b, ob in pairs:
        for me, x, op, y in ((a, oa, b, ob), (b, ob, a, oa)):
            out[me] = {"week": week, "opp": op, "what": f"Week {week}", "state": state, "me": x[k], "them": y[k]}
    return out


def bracket_games(week: int, games: Iterable[dict], labels: Dict[str, str], *, live: bool) -> Dict[str, dict]:
    """The same from playoff_home's bracket games, on their two-week totals."""
    out = {}
    for g in games:
        if not (g.get("a") and g.get("b") and g.get("legs") is not None):
            continue
        tot = g.get("tot_a", 0) + g.get("tot_b", 0)
        state = "final" if g["state"] == "final" else "pre" if not tot else "live" if live else "part"
        # short enough for the shrunk bar on a 375px phone
        what = labels.get(g["key"], "Playoffs").replace("-place game", " place").replace(" round 1", "")
        pre = "proj_" if state == "pre" else "tot_"
        for me, op, m, o in ((g["a"], g["b"], "a", "b"), (g["b"], g["a"], "b", "a")):
            out[me] = {"week": week, "opp": op, "what": what, "state": state,
                       "me": g[pre + m], "them": g[pre + o]}
    return out


def now_view(game: Optional[dict], week: int, now: Optional[float] = None) -> Optional[dict]:
    """A remembered game as the bar should say it, or None when it's from
    another week. `at` is when it was worked out."""
    if not game or game["week"] != week:
        return None
    age = (time.time() if now is None else now) - game["at"]
    state = game["state"]
    if state != "final" and age > _KEEP:
        return {**game, "score": None, "tag": "", "on": False}
    if state == "pre":
        score = (f'{game["me"]:.0f}', f'{game["them"]:.0f}')
    else:
        score = (f'{game["me"]:.1f}', f'{game["them"]:.1f}')
    tag = {"pre": "Projected", "live": "Live", "part": "So far", "final": "Final"}[state]
    if state == "live" and age > _FRESH:
        tag = f'At {dt.datetime.fromtimestamp(game["at"], ZoneInfo("America/New_York")):%-I:%M %p}'
    return {**game, "score": score, "tag": tag, "on": tag == "Live"}


def now_html(v: dict) -> str:
    """`v` is now_view plus `faces` (two <i> circles) and `name` (theirs)."""
    s = v["score"]
    said = f'Your game: {v["what"]} against {v["name"]}' + (f', {s[0]} to {s[1]}, {v["tag"]}' if s else "")
    right = (f'<span class="kb-ns"><b><em>{s[0]}</em>&ndash;{s[1]}</b><small{" class=on" if v["on"] else ""}>{v["tag"]}</small></span>'
             if s else '<span class="kb-ns"><small>Open</small></span>')
    return (f'<i class="kb-nbg"></i><span class="kb-nl"><span class="kb-nf">{v["faces"]}</span>'
            f'<span class="kb-nt"><b><span>vs </span>{escape(v["name"])}</b><small>{escape(v["what"])}</small></span></span>{right}'
            f'<span class="kb-sr">{escape(said)}</span>')
