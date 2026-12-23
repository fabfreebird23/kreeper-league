import random

from kreeper import playoffs


def _teams(means):
    return {o: {"mean": m, "sd": 1.0, "wins": 0, "losses": 0, "ties": 0, "pf": 0.0} for o, m in means.items()}


def test_bracket_favours_the_strongest_seed():
    t = _teams({"a": 200, "b": 100, "c": 90, "d": 80})
    rng = random.Random(1)
    assert all(playoffs._bracket(rng, t, ["a", "b", "c", "d"], [2, 2]) == "a" for _ in range(50))


def test_simulate_title_odds_sum_to_100():
    t = _teams({"a": 150, "b": 140, "c": 130, "d": 120, "e": 110, "f": 100})
    sched = {1: [("a", "b"), ("c", "d"), ("e", "f")]}
    out = playoffs.simulate(t, sched, 4, n_sims=2000, round_weeks=[2, 2])
    total = sum(v["title_pct"] for v in out["teams"].values())
    assert 99 <= total <= 101
    assert out["teams"]["a"]["title_pct"] > out["teams"]["d"]["title_pct"]
    # without round_weeks the output is unchanged (stakes.py relies on that)
    assert "title_pct" not in playoffs.simulate(t, sched, 4, n_sims=200)["teams"]["a"]


def _grid():
    from pathlib import Path
    return (Path(__file__).resolve().parent.parent / "kreeper/static/grid_playoffs.html").read_text()


def test_phone_views_fit_whole_name_plates_not_their_centres():
    src = _grid()
    for seeds in ("[1, 2, 3, 4]", "[5, 6, 7, 8]", "[g.pa_seed, g.pb_seed]"):
        assert f"plateFit({seeds})" in src


def test_round_two_views_put_both_managers_in_the_frame():
    src = _grid()
    assert "vsFit(key, 'phone')" in src and "vsFit(key, 'desk')" in src
    assert "vs:D.mineKey" in src and "vs = key;" in src
