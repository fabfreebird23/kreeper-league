"""Back and Forward, checked in a real browser: one press, one page, with the
address and the screen in step. Not part of the pytest run (it needs Chrome
and `pip install playwright`).

    streamlit run app.py --server.port 8792 --server.baseUrlPath "~/+"
    python tests/browser/history_check.py wrapped     # inside a copy of Cloud's page
    python tests/browser/history_check.py bare        # the app on its own
    python tests/browser/history_check.py live        # the real site, looking only

`--tour` opens every page instead. `--phone` uses 375x812. `--webkit` uses Playwright's WebKit. `--nav FILE` runs
that nav.js in place of the one being served, in this browser only.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

ME, OTHER = "964703051971887104", "980547002628927488"
LOCAL, LIVE = "http://localhost:8792", "https://kreeper-league.streamlit.app"
WRAPPER = (Path(__file__).parent / "cloud_wrapper.html").read_text()
TITLES = {"home": None, "standings": "Standings & Scoreboard", "block": "Trade Block", "live": "Live", "faab": "FAAB Pot",
          "matchup": "Matchup", "board": "2026 Draft Board", "managers": "The Managers"}
PAGES = {"standings": ("league", "inseason/league/standings"), "block": ("team", "inseason/trades/block"),
         "live": ("live", None), "faab": ("league", "inseason/league/faab"), "home": ("home", None),
         "board": ("team", "preseason/draft/board"), "managers": ("league", "inseason/league/managers")}
LIT = {**{k: v[0] for k, v in PAGES.items()}, "matchup": "live"}


class Site:
    def __init__(self, pg, mode):
        self.pg, self.mode, self.bad, self.n = pg, mode, [], 0

    def app(self):
        if self.mode == "bare":
            return self.pg.main_frame
        for _ in range(1200):
            f = next((f for f in self.pg.frames if "/~/" in f.url and not f.is_detached()), None)
            if f:
                return f
            self.pg.wait_for_timeout(100)
        raise SystemExit("the app never opened")

    def ready(self):
        self.app().wait_for_selector(".kb-tab[aria-current]", state="attached", timeout=120000)
        self.settle()

    def open(self, q):
        base = {"bare": LOCAL + "/~/+/", "wrapped": LOCAL + "/", "live": LIVE + "/"}[self.mode]
        self.pg.goto(base + q)
        self.ready()

    def settle(self, quiet=700):
        """Wait until nothing has run or moved for `quiet` ms."""
        still, last = 0, None
        for _ in range(900):
            now = self.app().evaluate("[document.querySelector('[data-testid=stApp]').getAttribute('data-test-script-state'),"
                                      "document.documentElement.classList.contains('kb-going'), location.search]")
            still = still + 100 if now == last and now[0] == "notRunning" and not now[1] else 0
            last = now
            if still >= quiet:
                return
            self.pg.wait_for_timeout(100)

    def tap(self, name, settle=True):
        tab, key = PAGES[name]
        self.app().click(f"[data-tab={tab}]")
        if key:
            self.app().click(f'#kb-sheet-{tab} [data-key="{key}"]')
        if settle:
            self.settle()

    def press(self, way):
        self.pg.evaluate(f"history.{way}()")
        self.pg.wait_for_timeout(250)
        self.settle()

    def see(self, page, what, me=ME):
        f = self.app()
        top, inner = (parse_qs(urlsplit(u).query) for u in (self.pg.url, f.evaluate("location.href")))
        h2, lit, sheets = f.evaluate(
            "[(document.querySelector('.block-container h2')||{}).textContent, [...document.querySelectorAll('.kb-tab[aria-current]')]"
            ".map(e=>e.dataset.tab).join(), document.querySelectorAll('.kb-sheet.on').length]")
        got = {k: v[0] for k, v in top.items()}
        addr = got.get("p", "home") == "home" if page == "home" else got.get("t") == page
        title = TITLES[page]
        ok = (addr and top == inner and lit == LIT[page] and got.get("me") == me and not sheets
              and (h2 == title if title else h2 not in TITLES.values()))
        self.n += 1
        if not ok:
            self.bad.append(what)
        print(("ok   " if ok else "FAIL ") + f"{what}: want {page}; address {got.get('t') or got.get('p')}, "
              f"app {(inner.get('t') or inner.get('p') or ['-'])[0]}, screen {h2!r}, lit {lit}" + (", sheet open" if sheets else ""))

    def length(self):
        return self.pg.evaluate("history.length")


def walk(s, path, label):
    """Out along `path` by the bar, back to the start and forward again, one press at a time."""
    s.open(f"?p=home&me={ME}")
    n0 = s.length()
    for p in path:
        s.tap(p)
        s.see(p, f"{label} tap")
    grew = s.length() - n0
    s.n += 1
    print(("ok   " if grew == len(path) else "FAIL ") + f"{label}: {len(path)} pages made {grew} history entries")
    if grew != len(path):
        s.bad.append(f"{label} entries")
    trail = ["home", *path]
    for p in reversed(trail[:-1]):
        s.press("back")
        s.see(p, f"{label} back")
    for p in trail[1:]:
        s.press("forward")
        s.see(p, f"{label} forward")


def run(s, quick=False):
    walk(s, ["standings", "block", "live"], "path 1")
    if quick:
        return
    walk(s, ["board", "faab", "home", "managers"], "path 2")

    # a new page after Back drops what was ahead, and Back still works
    s.open(f"?p=home&me={ME}"); s.tap("standings"); s.tap("block"); s.press("back"); s.see("standings", "branch back")
    s.tap("faab"); s.see("faab", "branch tap"); s.press("forward"); s.see("faab", "branch nothing ahead")
    s.press("back"); s.see("standings", "branch back again"); s.press("back"); s.see("home", "branch back home")

    # quick switching, then quick presses: only the last one has to be drawn
    s.open(f"?p=home&me={ME}")
    s.tap("standings", False); s.tap("block", False); s.tap("live", False); s.settle(1500); s.see("live", "quick taps")
    s.press("back"); s.see("block", "quick taps, back"); s.press("back"); s.see("standings", "quick taps, back")
    for _ in range(2):
        s.pg.evaluate("history.forward()"); s.pg.wait_for_timeout(60)
    s.settle(1500); s.see("live", "quick forward x2")
    for _ in range(3):
        s.pg.evaluate("history.back()"); s.pg.wait_for_timeout(60)
    s.settle(1500); s.see("home", "quick back x3")

    # refresh part-way: what's behind and ahead is still there
    s.open(f"?p=home&me={ME}"); s.tap("standings"); s.tap("block"); s.tap("live"); s.press("back"); s.see("block", "refresh before")
    s.pg.reload(); s.ready(); s.see("block", "refresh"); s.press("back"); s.see("standings", "refresh back")
    s.press("forward"); s.see("block", "refresh forward"); s.press("forward"); s.see("live", "refresh forward")
    s.pg.reload(); s.pg.wait_for_timeout(300); s.pg.evaluate("history.back()"); s.ready(); s.settle(2000)
    s.see("block", "back while it reloads")

    # an open sheet goes away with the page it was over
    s.open(f"?p=home&me={ME}"); s.tap("standings"); s.tap("faab"); s.app().click("[data-tab=team]"); s.pg.wait_for_timeout(400)
    s.press("back"); s.see("standings", "sheet open, back"); s.app().click(".kb-search"); s.pg.wait_for_timeout(400)
    s.press("forward"); s.see("faab", "search open, forward")

    # switching team is a step of its own
    s.open(f"?p=home&me={ME}"); s.tap("standings"); s.app().click(".mechip"); s.pg.wait_for_timeout(400)
    s.app().click(f'#kb-sheet-me [data-me="{OTHER}"]'); s.settle(); s.see("standings", "switch team", OTHER)
    s.tap("block"); s.see("block", "new team, tap", OTHER); s.press("back"); s.see("standings", "new team, back", OTHER)
    s.press("back"); s.see("standings", "back to the old team"); s.press("back"); s.see("home", "old team, back")
    s.press("forward"); s.press("forward"); s.see("standings", "forward to the new team", OTHER)

    # direct links, an old one, and a bare address with the team remembered
    s.open(f"?p=inseason&g=league&t=faab&me={ME}"); s.see("faab", "direct link"); s.tap("live"); s.see("live", "direct link, tap")
    s.press("back"); s.see("faab", "direct link, back")
    n = s.length()
    s.open(f"?p=inseason&g=week&t=lineup&me={ME}"); s.see("matchup", "old link"); s.tap("block"); s.see("block", "old link, tap")
    s.press("back"); s.see("matchup", "old link, back"); s.press("forward"); s.see("block", "old link, forward")
    s.open(""); s.settle(2000); s.see("home", "bare address"); s.tap("standings"); s.press("back"); s.see("home", "bare address, back")


def tour(s):
    """Every page through the bar: right tab lit, something drawn, no reload, Back returns."""
    s.open(f"?p=home&me={ME}")
    s.app().evaluate("window.__stayed = 1")
    rows = s.app().evaluate("['live','league','team'].flatMap(t => [...document.querySelectorAll(`#kb-sheet-${t} [data-key]`)]"
                            ".map(r => [t, r.dataset.key]))")
    look = ("[(document.querySelector('.block-container h2')||{}).textContent || '', document.querySelectorAll('[data-testid=stException]').length,"
            "[...document.querySelectorAll('.kb-tab[aria-current]')].map(e=>e.dataset.tab).join(), window.__stayed === 1, location.search]")
    for tab, key in rows:
        s.app().click(f"[data-tab={tab}]")
        s.app().click(f'#kb-sheet-{tab} [data-key="{key}"]')
        s.settle()
        h2, broken, lit, stayed, q = s.app().evaluate(look)
        got = parse_qs(q[1:])
        ok = h2 and not broken and lit == tab and stayed and "/".join(got[k][0] for k in "pgt") == key and parse_qs(urlsplit(s.pg.url).query) == got
        s.press("back")
        ok = ok and "p=home" in s.pg.url and s.app().evaluate("location.search").startswith("?p=home")
        s.n += 1
        if not ok:
            s.bad.append(key)
        print(("ok   " if ok else "FAIL ") + f"tour {key}: {h2!r}, lit {lit}, errors {broken}, stayed {stayed}")


def main():
    mode, args = sys.argv[1], sys.argv[2:]
    nav = Path(args[args.index("--nav") + 1]).read_text() if "--nav" in args else None
    phone = "--phone" in args
    with sync_playwright() as p:
        b = p.webkit.launch() if "--webkit" in args else p.chromium.launch(channel="chrome")
        c = b.new_context(viewport={"width": 375, "height": 812} if phone else {"width": 1440, "height": 900},
                          is_mobile=phone, has_touch=phone)
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        if mode == "wrapped":
            pg.route(re.compile(re.escape(LOCAL) + r"/(\?.*)?$"), lambda r: r.fulfill(body=WRAPPER, content_type="text/html"))
        if nav:
            pg.add_init_script("(() => { const real = window.eval; window.eval = s => real(typeof s === 'string' && "
                               f"s.startsWith('// The bottom bar') ? {json.dumps(nav)} : s); }})()")
        s = Site(pg, mode)
        tour(s) if "--tour" in args else run(s, "--quick" in args)
        print("page errors:", errs)
        print(f"{s.n - len(s.bad)}/{s.n} passed", s.bad or "")
        sys.exit(bool(s.bad))


if __name__ == "__main__":
    main()
