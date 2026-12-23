"""Run every enabled ADP provider, reconcile players, and build a consensus.

Output: data/adp_<season>.csv with one row per player — each source's ADP, a
consensus (mean of the individual platform sources), and a consensus overall
rank used by the keeper engine to derive a draft round.
"""
from __future__ import annotations

import datetime as dt
import json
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
        consensus = round(sum(pool) / len(pool), 2) if pool else None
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
        df = df.sort_values("consensus_adp", na_position="last").reset_index(drop=True)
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


# the longest window the site offers is 30 days; a snapshot is about 25 KB
KEEP_SNAPSHOTS = 45
# older than this, the newest snapshot is no longer "now"
STALE_AFTER_DAYS = 3


def _history_path(season: int):
    return config.DATA_DIR / f"adp_history_{season}.json"


def snapshot(season: int | None = None, day: str | None = None, keep_days: int = KEEP_SNAPSHOTS) -> int:
    """Append today's consensus ranks to the ADP history (one entry per day,
    the newest `keep_days` entries kept).
    Returns the number of days now stored."""
    season = season or config.current_season()
    df = load(season)
    if df.empty:
        return 0
    if day is None:
        day = dt.date.today().isoformat()
    rows = {}
    for _, r in df.iterrows():
        rank = r.get("consensus_rank")
        if pd.isna(rank):
            continue
        rows[normalize_name(str(r["name"]))] = [int(rank), str(r["name"]), str(r.get("position", ""))]
    path = _history_path(season)
    hist = {}
    if path.exists():
        try:
            hist = json.loads(path.read_text())
        except Exception:  # noqa: BLE001
            hist = {}
    hist[day] = rows
    for old in sorted(hist)[:-keep_days]:
        hist.pop(old, None)
    path.write_text(json.dumps(hist))
    return len(hist)


def adp_movement(season: int | None = None, window_days: int = 7, today: str | None = None) -> dict:
    """Risers/fallers between the newest snapshot and the oldest one that is at
    most `window_days` before it. delta>0 = moved up.

    Both ends are real snapshots inside the window, and the newest must be
    recent (a day or two can be missed), so a caller may say "last N days";
    `span` is the days they really cover. Otherwise `moves` is empty, and
    `latest`/`stale` say why."""
    season = season or config.current_season()
    none = {"latest": None, "prior": None, "span": 0, "stale": False, "moves": []}
    path = _history_path(season)
    if not path.exists():
        return none
    hist = json.loads(path.read_text())
    days = sorted(hist)
    if not days:
        return none
    latest = days[-1]
    date = dt.date.fromisoformat
    age = (date(today) if today else dt.date.today()) - date(latest)
    if age.days > STALE_AFTER_DAYS:
        return {**none, "latest": latest, "stale": True}
    prior = next(d for d in days if (date(latest) - date(d)).days <= window_days)
    if prior == latest:
        return {**none, "latest": latest}

    def canon(day: dict) -> dict:
        """One entry per player under today's name keys (an old snapshot can
        hold him twice, under two spellings: the better rank is the real one)."""
        out: dict = {}
        for rank, name, pos in day.values():
            k = normalize_name(name)
            if k not in out or rank < out[k][0]:
                out[k] = [rank, name, "" if pos == "nan" else pos]
        return out

    cur, old = canon(hist[latest]), canon(hist[prior])
    moves = []
    for nm, val in cur.items():
        if nm in old:
            now_r, was_r = val[0], old[nm][0]
            moves.append({"name": val[1], "pos": val[2], "now": now_r, "was": was_r,
                          "delta": was_r - now_r})
    return {"latest": latest, "prior": prior, "span": (date(latest) - date(prior)).days, "stale": False, "moves": moves}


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
