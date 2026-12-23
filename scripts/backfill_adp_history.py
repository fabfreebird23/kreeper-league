#!/usr/bin/env python
"""Fill in which draft sites fed each saved ADP day, from the daily lists in git.

    python scripts/backfill_adp_history.py

For days saved before the history recorded its sites. A day gets a site list
only if it is proven: either an old list from that day (or a day either side)
has exactly the ranking that was saved, or that day's list, ranked on only the
sites today's list has, gives the saved order (how Nov 9 to Dec 22, 2026 were
rebuilt). Other days stay unknown. The preseason file is rebuilt from the same
lists. Safe to run again.
"""
import datetime as dt
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kreeper import config  # noqa: E402
from kreeper.adp import consensus  # noqa: E402
from kreeper.names import normalize_name  # noqa: E402


def _git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def lists(season: int) -> list:
    """[(UTC day fetched, commit)], oldest first."""
    meta = f"data/adp_{season}_meta.json"
    return [(json.loads(_git("show", f"{h}:{meta}"))["updated_utc"][:10], h)
            for h in _git("log", "--reverse", "--format=%h", "--", meta).split()]


def read(season: int, commit: str) -> pd.DataFrame:
    """That commit's list, without sites that returned junk."""
    df = pd.read_csv(io.StringIO(_git("show", f"{commit}:data/adp_{season}.csv")))
    for c in set(df.columns) - consensus._NOT_SITES:
        v = df[c].dropna()
        if consensus.is_junk(v.tolist()):
            df = df.drop(columns=c)
    return df


def _same_ranks(df: pd.DataFrame, saved: dict) -> bool:
    """Is this list's own ranking the one that was saved?"""
    ranks = set(zip(df["name"].map(normalize_name), df["consensus_rank"]))
    return all((normalize_name(k), v[0]) in ranks for k, v in saved.items())


def _same_order(rec: dict, saved: dict) -> bool:
    """Do these sites' averages put the players in the order that was saved?"""
    avg = {k: sum(v for v in vals if v is not None) / sum(v is not None for v in vals) for k, vals in rec["adp"].items()}
    seq = [avg[k] for k in sorted((k for k in saved if k in avg), key=lambda k: saved[k][0])]
    return len(seq) > 100 and all(a <= b + 0.011 for a, b in zip(seq, seq[1:]))


def main() -> int:
    season = config.current_season()
    path = consensus._history_path(season)
    hist = consensus._read_days(path)
    git_lists = lists(season)
    today = consensus._day_record(read(season, git_lists[-1][1]))[0]["sites"]
    for day, saved in sorted(hist["days"].items()):
        if saved["sites"] is not None:
            continue
        found = None
        for d, commit in reversed(git_lists):
            if found or abs((dt.date.fromisoformat(d) - dt.date.fromisoformat(day)).days) > 1:
                continue
            df = read(season, commit)
            if _same_ranks(df, saved["adp"]):
                found = consensus._day_record(df)[0]
            elif d == day:
                rec = consensus._day_record(df, today)[0]
                found = rec if _same_order(rec, saved["adp"]) else None
        if found:
            hist["days"][day] = found
        print(day, found["sites"] if found else "unknown")
    consensus._write_days(path, hist)

    # the summer's first and last lists, as the daily job would have kept them
    kickoff = consensus._kickoff(season)
    consensus._preseason_path(season).unlink(missing_ok=True)
    for day, commit in git_lists:
        if kickoff and f"{season}-06-01" <= day < kickoff:
            consensus.update_preseason(season, day, kickoff, read(season, commit))
    print("preseason", sorted(consensus._read_days(consensus._preseason_path(season))["days"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
