"""Run every enabled ADP provider, reconcile players, and build a consensus.

Output: data/adp_<season>.csv with one row per player — each source's ADP, a
consensus (mean of the individual platform sources), and a consensus overall
rank used by the keeper engine to derive a draft round.
"""
from __future__ import annotations

import datetime as dt
import json
import statistics
from typing import Callable, Dict, List

import pandas as pd

from .. import config, sleeper
from ..names import normalize_name
from .base import AdpRow
from . import espn, fantasypros, footballguys, draftsharks

# Providers keyed by their config toggle name.
PROVIDERS: Dict[str, Callable[[int, str], List[AdpRow]]] = {
    "espn": espn.fetch,
    "fantasypros": fantasypros.fetch,
    "footballguys": footballguys.fetch,
    "sleeper": draftsharks.fetch,   # Sleeper ADP via DraftSharks (PPR/Sleeper/12)
}

# Aggregator columns: displayed, but excluded from the consensus mean so we don't
# double-count platforms that already feed their per-source sub-columns.
AGGREGATE_SOURCES = {"FantasyPros", "FootballGuys"}


def _mean(adps) -> float:
    return round(sum(adps) / len(adps), 2)


def is_junk(adps: List[float]) -> bool:
    """A full list in which fewer than a quarter of the numbers differ says
    nothing about anyone. Out of season ESPN gives everyone 170; on a normal
    day at least two thirds of its numbers are different."""
    return len(adps) >= 20 and len(set(adps)) < len(adps) / 4


def _drop_junk(rows: List[AdpRow]) -> (List[AdpRow], List[str]):
    """The rows without junk sites, and the names of those sites."""
    by_site: Dict[str, List[float]] = {}
    for r in rows:
        by_site.setdefault(r.source, []).append(r.adp)
    junk = sorted(s for s, v in by_site.items() if is_junk(v))
    return [r for r in rows if r.source not in junk], junk


def collect_rows(season: int, scoring: str) -> (List[AdpRow], Dict[str, str]):
    rows: List[AdpRow] = []
    status: Dict[str, str] = {}
    enabled = config.adp_sources()
    active = {k: fn for k, fn in PROVIDERS.items() if enabled.get(k, False)}
    for key in PROVIDERS:
        if key not in active:
            status[key] = "disabled"

    # Sources are independent network calls — fetch them concurrently. A flaky
    # site only fails its own future; the others still land.
    from concurrent.futures import ThreadPoolExecutor

    def _one(key: str):
        try:
            got = active[key](season, scoring)
            return key, got, f"ok ({len(got)} rows)"
        except Exception as e:  # noqa: BLE001
            return key, [], f"FAILED: {type(e).__name__}: {e}"

    if active:
        with ThreadPoolExecutor(max_workers=len(active)) as ex:
            for key, got, st in ex.map(_one, active):
                rows.extend(got)
                status[key] = st
    return rows, status


_SKILL = ("QB", "RB", "WR", "TE")


def _sleeper_positions() -> Dict[str, str]:
    """{normalized name: position} from Sleeper's player map, for players whose
    ADP source doesn't give one (FootballGuys never does). Same-name players:
    a skill position on a current team wins. {} if Sleeper is unreachable."""
    try:
        players = sleeper.get_players() or {}
    except Exception:  # noqa: BLE001 — a blank position beats no ADP
        return {}
    best: Dict[str, tuple] = {}
    for p in players.values():
        pos = p.get("position")
        nm = normalize_name(p.get("full_name") or f"{p.get('first_name') or ''} {p.get('last_name') or ''}")
        if not pos or not nm:
            continue
        score = (pos in _SKILL, bool(p.get("active")), bool(p.get("team")))
        if nm not in best or score > best[nm][0]:
            best[nm] = (score, "DST" if pos == "DEF" else pos)
    return {nm: pos for nm, (_score, pos) in best.items()}


def _fill_positions(df: pd.DataFrame) -> pd.DataFrame:
    """Give every row a position: its own, else Sleeper's, else ""; never NaN,
    which prints as "nan"."""
    if df.empty or "position" not in df.columns:
        return df
    df["position"] = df["position"].fillna("").astype(str)
    blank = df["position"] == ""
    if blank.any():
        known = _sleeper_positions()
        df.loc[blank, "position"] = [known.get(normalize_name(str(n)), "") for n in df.loc[blank, "name"]]
    return df


def build(season: int | None = None, scoring: str | None = None) -> pd.DataFrame:
    season = season or config.current_season()
    scoring = scoring or config.league().get("scoring", "ppr")
    rows, status = collect_rows(season, scoring)
    rows, junk = _drop_junk(rows)
    for site in junk:
        status[site] = "IGNORED: nearly every player has the same ADP"

    # Group rows by player name only (positions are reported inconsistently
    # across sources, which would otherwise split one player into two rows).
    players: Dict[str, Dict] = {}
    for r in rows:
        nkey = normalize_name(r.name)
        rec = players.setdefault(
            nkey,
            {
                "key": nkey,
                "name_key": nkey,
                "name": r.name,
                "position": r.position,
                "sources": {},
            },
        )
        # keep the longest/cleanest display name and first known position
        if len(r.name) > len(rec["name"]):
            rec["name"] = r.name
        if not rec["position"] and r.position:
            rec["position"] = r.position
        rec["sources"].setdefault(r.source, []).append(r.adp)

    records = []
    all_sources = set()
    for rec in players.values():
        src_avg = {s: round(sum(v) / len(v), 2) for s, v in rec["sources"].items()}
        all_sources.update(src_avg)
        primary = [v for s, v in src_avg.items() if s not in AGGREGATE_SOURCES]
        pool = primary if primary else list(src_avg.values())
        consensus = _mean(pool) if pool else None
        row = {
            "key": rec["key"],
            "name_key": rec["name_key"],
            "name": rec["name"],
            "position": rec["position"],
            "consensus_adp": consensus,
            "n_sources": len([s for s in src_avg if s not in AGGREGATE_SOURCES]) or len(src_avg),
        }
        row.update(src_avg)
        records.append(row)

    df = _fill_positions(pd.DataFrame(records))
    if not df.empty:
        # ties go by name key, so the same numbers always give the same ranks
        df = df.sort_values(["consensus_adp", "name_key"], na_position="last").reset_index(drop=True)
        df["consensus_rank"] = range(1, len(df) + 1)
        df.loc[df["consensus_adp"].isna(), "consensus_rank"] = pd.NA

    config.DATA_DIR.mkdir(exist_ok=True)
    out = config.DATA_DIR / f"adp_{season}.csv"
    df.to_csv(out, index=False)
    meta = {
        "season": season,
        "scoring": scoring,
        "updated_utc": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "sources": sorted(all_sources),
        "status": status,
        "players": len(df),
    }
    (config.DATA_DIR / f"adp_{season}_meta.json").write_text(json.dumps(meta, indent=2))
    return df


def load(season: int | None = None) -> pd.DataFrame:
    season = season or config.current_season()
    path = config.DATA_DIR / f"adp_{season}.csv"
    if not path.exists():
        return pd.DataFrame()
    return _fill_positions(pd.read_csv(path))


def load_meta(season: int | None = None) -> dict:
    season = season or config.current_season()
    path = config.DATA_DIR / f"adp_{season}_meta.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


# the longest window the site offers is 30 days; a snapshot is about 20 KB
KEEP_SNAPSHOTS = 45
# older than this, the newest snapshot is no longer "now"
STALE_AFTER_DAYS = 3


def _history_path(season: int):
    return config.DATA_DIR / f"adp_history_{season}.json"


def _read_days(path) -> dict:
    """Saved lists: {"players": {key: [name, position]},
                     "days": {date: {"sites": [...], "adp": {key: [one per site]}}}}.
    `sites` are the draft sites that fed that day's ranking, and each player has
    their ADPs in that order (null: not listed there).

    Before Dec 2026 a file was {date: {key: [rank, name, position]}}. Those days
    load with `sites` None: only the rank is known."""
    if not path.exists():
        return {"players": {}, "days": {}}
    raw = json.loads(path.read_text())
    if "days" in raw:
        return raw
    out: dict = {"players": {}, "days": {}}
    for day in sorted(raw):
        out["days"][day] = {"sites": None, "adp": {k: [v[0]] for k, v in raw[day].items()}}
        out["players"].update({k: [v[1], "" if v[2] == "nan" else v[2]] for k, v in raw[day].items()})
    return out


def _write_days(path, data: dict) -> None:
    kept = {k for d in data["days"].values() for k in d["adp"]}
    data["players"] = {k: v for k, v in sorted(data["players"].items()) if k in kept}
    data["days"] = dict(sorted(data["days"].items()))
    path.write_text(json.dumps(data, separators=(",", ":")))


_NOT_SITES = {"key", "name_key", "name", "position", "consensus_adp", "consensus_rank", "n_sources"} | AGGREGATE_SOURCES


def _day_record(df: pd.DataFrame, only: List[str] | None = None) -> (dict, dict):
    """One ranking as (its saved day, its players), under today's name keys."""
    sites = sorted(c for c in df.columns if c not in _NOT_SITES and df[c].notna().any() and (only is None or c in only))
    seen: dict = {}
    players: dict = {}
    for r in df.to_dict("records"):
        vals = [r[s] for s in sites]
        if all(pd.isna(v) for v in vals):
            continue
        k = normalize_name(str(r["name"]))
        seen.setdefault(k, []).append(vals)
        pos = r.get("position")
        players[k] = [str(r["name"]), "" if pd.isna(pos) or pos == "nan" else str(pos)]

    def avg(vals):
        vals = [v for v in vals if not pd.isna(v)]
        if not vals:
            return None
        v = round(sum(vals) / len(vals), 2)
        return int(v) if v == int(v) else v
    return {"sites": sites, "adp": {k: [avg(col) for col in zip(*rows)] for k, rows in seen.items()}}, players


def snapshot(season: int | None = None, day: str | None = None, keep_days: int = KEEP_SNAPSHOTS) -> int:
    """Append today's list to the ADP history: which sites fed it and what each
    said (one entry per day, the newest `keep_days` entries kept).
    Returns the number of days now stored."""
    season = season or config.current_season()
    df = load(season)
    if df.empty:
        return 0
    path = _history_path(season)
    hist = _read_days(path)
    rec, players = _day_record(df)
    hist["days"][day or dt.date.today().isoformat()] = rec
    hist["players"].update(players)
    for old in sorted(hist["days"])[:-keep_days]:
        del hist["days"][old]
    _write_days(path, hist)
    return len(hist["days"])


# fewer sites than this in common is too thin to call a consensus
MIN_SHARED_SITES = 3


def _shared(a: dict, b: dict) -> List[str]:
    """The sites that fed both days; [] when either day's are unknown."""
    return [s for s in a["sites"] or [] if s in (b["sites"] or [])]


def _compare(old: dict, new: dict, players: dict, middle=_mean, min_sites: int = 1) -> list:
    """Every player's rank on two days, both worked out from the same numbers:
    the sites that fed both days and, for each player, those that list him on
    both. So a site (or one site's list) coming or going moves nobody. Ties go
    by name key, as in build()."""
    shared = _shared(old, new)
    ia, ib = [old["sites"].index(s) for s in shared], [new["sites"].index(s) for s in shared]
    was, now = {}, {}
    for k, vals in new["adp"].items():
        if k not in old["adp"]:
            continue
        both = [(old["adp"][k][i], vals[j]) for i, j in zip(ia, ib)
                if old["adp"][k][i] is not None and vals[j] is not None]
        if len(both) >= min_sites:
            was[k], now[k] = (middle(side) for side in zip(*both))

    def ranks(adp):
        return {k: i for i, k in enumerate(sorted(adp, key=lambda k: (adp[k], k)), 1)}
    r_was, r_now = ranks(was), ranks(now)
    return [{"name": players[k][0], "pos": players[k][1], "now": r_now[k], "was": r_was[k],
             "delta": r_was[k] - r_now[k]} for k in r_now]


def adp_movement(season: int | None = None, window_days: int = 7, today: str | None = None) -> dict:
    """Risers/fallers between the newest snapshot and the oldest one that is at
    most `window_days` before it and shares enough sites. delta>0 = moved up.

    Both ends are real snapshots inside the window, and the newest must be
    recent (a day or two can be missed), so a caller may say "last N days";
    `span` is the days they really cover. Both are ranked on `sites`, the ones
    they share; `dropped` are those only one of them had. Otherwise `moves` is
    empty, and `latest`/`stale`/`mismatch` say why."""
    season = season or config.current_season()
    none = {"latest": None, "prior": None, "span": 0, "stale": False, "mismatch": False,
            "sites": [], "dropped": [], "moves": []}
    hist = _read_days(_history_path(season))
    days = sorted(hist["days"])
    if not days:
        return none
    latest = days[-1]
    date = dt.date.fromisoformat
    age = (date(today) if today else dt.date.today()) - date(latest)
    if age.days > STALE_AFTER_DAYS:
        return {**none, "latest": latest, "stale": True}
    window = [d for d in days[:-1] if (date(latest) - date(d)).days <= window_days]
    new = hist["days"][latest]
    prior = next((d for d in window if len(_shared(hist["days"][d], new)) >= MIN_SHARED_SITES), None)
    if prior is None:
        return {**none, "latest": latest, "mismatch": bool(window)}
    old = hist["days"][prior]
    return {**none, "latest": latest, "prior": prior, "span": (date(latest) - date(prior)).days,
            "sites": _shared(old, new), "dropped": sorted(set(old["sites"]) ^ set(new["sites"])),
            "moves": _compare(old, new, hist["players"])}


def _preseason_path(season: int):
    return config.DATA_DIR / f"adp_preseason_{season}.json"


def _kickoff(season: int) -> str | None:
    """The date of the season's first game, from Sleeper; None if it can't say."""
    try:
        state = sleeper.get_nfl_state() or {}
    except Exception:  # noqa: BLE001 — a day missed beats failing the daily job
        return None
    return state.get("season_start_date") if str(state.get("season")) == str(season) else None


def update_preseason(season: int | None = None, day: str | None = None, kickoff: str | None = None,
                     df: pd.DataFrame | None = None) -> bool:
    """Keep the first and the newest list of the summer, which the daily
    history is long past by the time anyone looks back. The first is from June
    1 on (the rookies have teams by then), the newest stops the day before the
    season starts. A day with too few sites, or too few of the first list's,
    is passed over. Returns whether anything was saved."""
    season = season or config.current_season()
    day = day or dt.date.today().isoformat()
    if not f"{season}-06-01" <= day <= f"{season}-09-30":
        return False
    kickoff = kickoff or _kickoff(season)
    if not kickoff or day >= kickoff:
        return False
    rec, players = _day_record(load(season) if df is None else df)
    path = _preseason_path(season)
    saved = _read_days(path)
    first = min(saved["days"], default=None)
    if len(rec["sites"]) < MIN_SHARED_SITES or (
            first and len(_shared(saved["days"][first], rec)) < MIN_SHARED_SITES):
        return False
    saved["days"] = {**({first: saved["days"][first]} if first else {}), day: rec}
    saved["players"].update(players)
    _write_days(path, saved)
    return True


def preseason_movement(season: int | None = None) -> dict:
    """Risers/fallers between the first and last list of the preseason, or {}
    before there are two. Same shape as adp_movement's.

    Ranked by the middle pick across the shared sites rather than the average:
    over a whole summer a site can change which drafts it counts (in 2026 NFFC
    moved every quarterback up 14 on one day, and MFL had one player go from
    332nd to 129th while the rest left him near 100), and an average passes
    that on as the player's own move."""
    season = season or config.current_season()
    saved = _read_days(_preseason_path(season))
    if len(saved["days"]) < 2:
        return {}
    first, last = min(saved["days"]), max(saved["days"])
    a, b = saved["days"][first], saved["days"][last]
    return {"latest": last, "prior": first, "sites": _shared(a, b), "dropped": sorted(set(a["sites"]) ^ set(b["sites"])),
            "moves": _compare(a, b, saved["players"], statistics.median, MIN_SHARED_SITES)}


def adp_lookup(season: int | None = None) -> Dict[str, float]:
    """normalized-name(+pos and name-only) -> consensus_adp rank for quick joins."""
    df = load(season)
    lk: Dict[str, float] = {}
    if df.empty:
        return lk
    for _, r in df.iterrows():
        rank = r.get("consensus_rank")
        if pd.isna(rank):
            continue
        lk[str(r["key"])] = float(rank)
        lk.setdefault(str(r["name_key"]), float(rank))
    return lk
