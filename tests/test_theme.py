"""Guards on the site's look: the rules that are easy to break one line at a
time (another typeface, 9px text, pale grey on black)."""
import re
from pathlib import Path

from kreeper import theme

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text()
SHEETS = theme.CSS + APP + (ROOT / "kreeper" / "playoffs_view.py").read_text()


def _token(name):
    return re.search(rf"--{name}:(#[0-9a-f]{{6}})", theme.CSS).group(1)


def _contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def test_text_tokens_read_on_every_surface():
    for text in ("ink", "muted", "dim", "gold", "teal", "amber", "red", "blue"):
        for surface in ("bg", "panel", "panel2"):
            assert _contrast(_token(text), _token(surface)) >= 4.5, (text, surface)
    assert _contrast(_token("accent-ink"), _token("gold")) >= 4.5
    assert _contrast(_token("on-royal"), _token("royal")) >= 4.5


def test_three_typefaces():
    faces = set(re.findall(r"family=([A-Za-z+]+)", theme.CSS))
    assert faces == {"Inter", "Oswald", "Anton"}
    assert not re.search(r"Playfair|Roboto Mono", SHEETS)


def test_no_text_under_12px():
    small = [s for s in re.findall(r"font-size:([\d.]+)px", SHEETS) if float(s) < 12 and s != "7"]
    assert small == []   # 7px is the FAAB chart's viewBox unit, ~12px on screen


def test_markdown_text_colour_is_inherited():
    """A blanket `span{color:… !important}` is what whited out the gold buttons."""
    assert not re.search(r'stMarkdownContainer"\] (p|span|li)\s*[,{][^}]*!important', theme.CSS)


def test_every_css_variable_used_is_defined():
    defined = set(re.findall(r"(--[\w-]+)\s*:", SHEETS))
    assert set(re.findall(r"var\((--[\w-]+)", SHEETS)) <= defined


def test_stat_html_leaves_out_what_it_is_not_given():
    assert theme.stat_html("$5", "Pot") == '<div class="stat"><span>Pot</span><b>$5</b></div>'
    full = theme.stat_html("+190", "Favorite", "Chase", "win")
    assert "<small>win</small>" in full and "<i>Chase</i>" in full


def test_icons_are_line_drawings_not_typed_characters():
    out = theme.icon("chevron") if "chevron" in theme._ICONS else theme.icon(next(iter(theme._ICONS)))
    assert out.startswith("<svg") and 'aria-hidden="true"' in out


def test_nav_groups_are_real_buttons():
    src = (Path(theme.__file__).parent.parent / "app.py").read_text() + Path(theme.__file__).read_text()
    assert "aria-expanded" in src and "Escape" in src
    assert "<div class=\"navlink" not in src and "<div class='navlink" not in src


def test_heroes_use_the_sites_typefaces():
    for f in (ROOT / "kreeper" / "static").glob("*.html"):
        src = f.read_text()
        fams = set(re.findall(r"family=([A-Za-z+]+)", src))
        assert fams <= {"Anton", "Inter", "Oswald"}, f.name


def test_playoff_home_has_no_glow_outside_the_scene():
    css = APP[APP.index("_PO_CSS = "):APP.index("def _po_week")]
    assert "gradient" not in css and "border-left:3px" not in css and "opacity" not in css.replace("never in opacity", "")
    assert not re.search(r"#[0-9a-f]{3,6}\b", css), "colours come from the tokens"


def _curve():
    return {"weeks": [1, 2, 3], "budget": 100,
            "teams": [{"owner": str(i), "total": v, "points": [0, v, v]} for i, v in enumerate([74, 69, 0, 0, 0, 1])]}


def test_pot_chart_labels_never_overlap_or_leave_the_chart():
    svg = theme.burndown_svg(_curve(), {str(i): f"T{i}" for i in range(6)}, highlight="1")
    for chart in svg.split("<svg")[1:]:
        height = float(re.search(r'viewBox="0 0 \d+ (\d+)"', chart).group(1))
        ys = sorted(float(y) for y in re.findall(r'class="n[^"]*" x="\d+" y="([\d.]+)"', chart))
        assert len(ys) == 6
        assert all(b - a >= 15.9 for a, b in zip(ys, ys[1:])), ys
        assert ys[0] > 0 and ys[-1] < height


def test_pot_chart_colours_only_the_highlighted_team():
    svg = theme.burndown_svg(_curve(), {}, highlight="1")
    assert svg.count('class="l on"') == 2 and svg.count('class="n on"') == 2   # wide + phone
    assert 'class="l on"' not in theme.burndown_svg(_curve(), {})


def test_no_developer_text_on_the_page():
    assert "python scripts/" not in "\n".join(l for l in APP.splitlines() if "st." in l)


def test_no_list_scrolls_inside_its_own_box():
    assert not re.search(r"max-height:\d+px;overflow", APP)


def test_title_odds_fit_a_phone():
    """Team, odds and win % stay as columns; the rest folds under the name."""
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "app.py").read_text()
    fn = src[src.index("def render_odds("):src.index("def render_draft_board(")]
    assert fn.count('num wide') == 3 and fn.count('<th class="wide">') == 3
    assert '<i class="ph">{r["Record"]}' in fn
