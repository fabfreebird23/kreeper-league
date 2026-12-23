"""The site's look: one stylesheet (CSS, injected once per run) plus the small
HTML builders that more than one page uses. Values live in :root at the top of
CSS; a page that needs a colour, size, radius or duration takes it from there.
"""
from __future__ import annotations

import math

SLEEPER_IMG = "https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg"
SLEEPER_DEFAULT = "https://sleepercdn.com/images/v2/icons/player_default.webp"
ESPN_IMG = "https://a.espncdn.com/i/headshots/nfl/players/full/{eid}.png"

# sleeper_pid -> espn player/headshot id, populated by app at startup
# (set_espn_ids). Lets newly-added rookies — who have no Sleeper photo — fall
# back to ESPN's headshot before the generic silhouette.
_ESPN_BY_PID: dict = {}

def set_espn_ids(mapping: dict) -> None:
    _ESPN_BY_PID.clear()
    _ESPN_BY_PID.update({str(k): str(v) for k, v in mapping.items() if v})

# Fixed semantic palette — status colors that mean the same thing on every
# page (kept/good, rookie, warn, bad) and never shift with the per-page accent.
ACCENT = "#8fb4ea"
PURPLE = "#8fb4ea"   # the royal, light enough to read as text on the panels
TEAL = "#7fd8b4"
AMBER = "#f0b357"
RED = "#ff8fa3"

_NUM_HEADS = ", ".join(f"table.lb:has(tbody tr:first-child td:nth-child({n}):is(.num, .val)) th:nth-child({n})"
                       for n in range(2, 13))

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Oswald:wght@500;600&family=Anton&display=swap');

:root{
  /* Type. Oswald is the scoreboard voice: page and section titles, team names,
     scores inside rows. Inter is everything else. Anton only sets poster-size
     scores (56px and up). Sizes: 12 13 14 16 20 28 40, posters 64 88 104.
     Weights: 400 500 600. Labels are sentence case at 12px. */
  --font-display:'Oswald', system-ui, sans-serif;
  --font-body:'Inter', system-ui, sans-serif;
  --font-poster:'Anton', 'Oswald', sans-serif;
  --display-wt:600;

  /* Black and royal. Royal = the masthead and whatever is selected. Gold =
     your team, plus the one number a page is about. Mint / amber / coral =
     good / watch / bad. Bars are plain grey, gold when they're yours. */
  --bg:#0c0c0e; --panel:#17171a; --panel2:#1e1e22; --hover:#2a2a30;
  --royal:#1f4e9c; --royal-hi:#2a5bb0; --on-royal:#dbe6fb; --blue:#8fb4ea;
  --gold:#d4b15e; --trim:#c9a44c; --accent:var(--gold); --accent-ink:#14110a;
  --teal:#7fd8b4; --amber:#f0b357; --red:#ff8fa3;
  --ink:#f3f3f4; --muted:#9d9da6; --dim:#85858b; --line:rgba(255,255,255,.08);
  --bar:#64646f; --bar-dim:#3a3a42; --gold-soft:rgba(212,177,94,.1);

  /* Space is a 4px grid. Corners: 6 chips, 8 controls and rows, 12 cards. */
  --row:44px;

  /* Motion: one curve, three lengths. */
  --ease:cubic-bezier(.22,1,.36,1); --fast:160ms; --mid:200ms; --slow:400ms;
}

.stApp{ background:var(--bg); }
html, body, .stApp{ font-family:var(--font-body); color:var(--ink); font-variant-numeric:tabular-nums; }
/* Streamlit's own text and controls, including menus it draws outside .stApp.
   .streamlit/config.toml asks for the same face; this covers older versions. */
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"],
[data-testid="stAlert"], [data-testid="stExpander"] summary, [data-testid="stTooltipContent"],
[data-baseweb="select"], [data-baseweb="popover"], [data-baseweb="tag"], [data-baseweb="radio"],
[data-baseweb="checkbox"], .stApp button, .stApp input, .stApp textarea{ font-family:var(--font-body); }
/* every column of figures on the site lines up without a monospace face */
table.lb td, table.lb th, .num, .stat b, .mu-pts, .po-amt, .tl-n,
.burn-svg text{ font-variant-numeric:tabular-nums;
  font-feature-settings:"tnum" 1; }
/* Text colour is inherited, not forced: a rule here that painted every
   markdown <p> and <span> --ink !important is what put white text on gold
   buttons and white text on the KEPT badges. */
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stExpander"] summary{ color:var(--ink); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p{ color:var(--muted); opacity:1; }
[data-testid="stMarkdownContainer"] a{ color:var(--accent) !important; }

/* Streamlit's own toolbar sat in an empty 56px strip over the masthead. The
   site has its own nav, so the toolbar goes and the masthead is the top edge. */
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stAppDeployButton"], #MainMenu, footer{ display:none !important; }
/* A block of our own HTML has no trailing <p> margin for Streamlit's -1rem to
   cancel, so without this the next element climbs 16px into it. */
[data-testid="stMarkdownContainer"]:not(:has(> :is(p, ul, ol):last-child)){ margin-bottom:0; }
/* a block that only carries a stylesheet takes no space */
[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style:only-child){ display:none; }
/* No sidebar. The masthead carries the identity and the bottom bar carries
   the nav, so a third chrome surface on the left was just eating width —
   its contents moved onto the pages they belong to (ADP freshness to the ADP
   page, the refresh control to Home). Collapse the control too, or Streamlit
   leaves a hamburger that opens an empty drawer. */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"]{ display:none !important; }

/* expanders — themed card, not the bare default row (used for any plain
   st.expander elsewhere in the app, e.g. the sidebar's Source status) */
[data-testid="stExpander"]{ border:1px solid var(--line); 
  border-radius:12px; background:var(--panel); overflow:hidden; }
[data-testid="stExpander"] summary{ padding:12px 16px !important; min-height:44px; font-family:var(--font-body) !important;
  font-size:14px !important; font-weight:600 !important; transition:background var(--fast); }
[data-testid="stExpander"] details{ border:0; background:none; }
[data-testid="stExpander"] summary:hover{ background:rgba(255,255,255,.03); }
[data-testid="stExpander"] summary [data-testid="stIconMaterial"]{ color:var(--muted); }
[data-testid="stExpander"] [data-testid="stExpanderDetails"]{ padding:0 16px 16px; }

/* one row per team that opens to its contract cards */
details.team-details{ border:1px solid var(--line); 
  border-radius:8px; background:var(--panel); margin-bottom:12px; overflow:hidden; }
details.team-details summary{ display:flex; align-items:center; justify-content:space-between; list-style:none; cursor:pointer; padding:12px 16px; min-height:44px;
  font-family:var(--font-body); font-weight:600; font-size:14px; color:var(--ink);
  transition:background var(--fast); }
details.team-details summary::-webkit-details-marker{ display:none; }
details.team-details summary .ico{ color:var(--muted); transition:transform var(--mid) var(--ease); }
details.team-details[open] summary .ico{ transform:rotate(180deg); }
details.team-details summary:hover{ background:rgba(255,255,255,.03); }
details.team-details .team-details-body{ padding:4px 16px 16px; }
details.team-details .empty-note{ color:var(--muted); font-size:13px; padding:0 0 4px; margin:0; }

/* headings: the only uppercase on the site */
h1, h2, .sechead h2{ font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; text-transform:uppercase;
  letter-spacing:.01em; color:var(--ink) !important; line-height:1.2 !important; }
h1{ font-size:28px !important; }
h2{ margin:0 0 8px !important; font-size:20px !important; }
h3, h5{ font-family:var(--font-body) !important; font-weight:600 !important; color:var(--ink) !important; font-size:16px !important;
  margin:0 !important; padding:0 !important; }

/* the badge and wordmark: flat, still */
.tc-wrap{ display:inline-flex; align-items:center; gap:8px; }
.tc-emblem{ flex:0 0 auto; }
.neon-logo{ font-family:var(--font-display); font-weight:var(--display-wt); line-height:1; display:inline-block; white-space:nowrap;
  color:var(--ink); transform:skewX(-7deg); }

/* section tabs (st.tabs) -> match the display-font header treatment */
[data-testid="stTabs"] button[data-baseweb="tab"]{
  font-family:var(--font-display) !important; font-weight:var(--display-wt) !important;
  font-size:14px; color:var(--muted);
}
[data-testid="stTabs"] button[data-baseweb="tab"] p{
  font-family:var(--font-display) !important; font-weight:var(--display-wt) !important;
  font-size:14px;
}
[data-testid="stTabs"] button[aria-selected="true"]{ color:var(--ink) !important; }
[data-testid="stTabs"] button[aria-selected="true"] p{ color:var(--ink) !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{ background:var(--royal) !important; }

/* sidebar nav radio -> flat pills */
[data-testid="stSidebar"] [role="radiogroup"] label{ border:1px solid var(--line); border-radius:6px;
  padding:8px 12px; margin-bottom:8px; background:var(--panel); transition:.15s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover{ border-color:var(--accent); }
[data-testid="stSidebar"] [role="radiogroup"] label p{ font-weight:600; font-size:13px;}

/* Buttons. A button with help= is wrapped in a tooltip div, so these match
   any descendant, and the label is a markdown <p> that inherits. */
:is(.stButton, .stFormSubmitButton, .stDownloadButton) button{ font-family:var(--font-body); font-weight:600; font-size:14px;
  min-height:40px; border-radius:8px; border:1px solid var(--line); background:var(--panel2); color:var(--ink);
  transition:background var(--fast); }
:is(.stButton, .stFormSubmitButton, .stDownloadButton) button:hover{ background:var(--hover); border-color:rgba(255,255,255,.2); color:var(--ink); }
:is(.stButton, .stFormSubmitButton) button[kind^="primary"]{ background:var(--gold); border-color:var(--gold); color:var(--accent-ink); }
:is(.stButton, .stFormSubmitButton) button[kind^="primary"]:hover{ background:#e2c374; border-color:#e2c374; color:var(--accent-ink); }
:is(.stButton, .stFormSubmitButton) button:disabled{ opacity:.5; }
.stApp button [data-testid="stMarkdownContainer"], .stApp button p{ color:inherit; font-size:inherit; }
/* one focus ring, for the keyboard, on everything that can take focus */
:is(a, button, summary, [tabindex="0"], [role="button"]):focus-visible{ outline:2px solid var(--ink) !important; outline-offset:2px; box-shadow:none !important; }
/* a select's own input is narrower than its box, so the box carries the ring */
[role="combobox"]:focus-visible{ outline:none !important; }
:is([data-testid="stSelectbox"], [data-testid="stMultiSelect"]) :is([role="group"], [data-baseweb="select"]):has(:focus-visible){ outline:2px solid var(--ink) !important; outline-offset:2px; }

/* ---- tables: quiet header, 44px rows, hairlines between rows and nowhere else ---- */
.neonwrap{ overflow-x:auto; }
table.lb{ width:100%; border-collapse:collapse; font-family:var(--font-body); font-size:14px; margin:0; }
[data-testid="stMarkdownContainer"] :is(table.lb, table.dt, table.po-t) :is(tr, th, td){ border:0; }
[data-testid="stMarkdownContainer"] :is(table.lb, table.dt, table.po-t) :is(th, td){ border-bottom:1px solid var(--line); }
table.lb th{ color:var(--muted); font-size:12px; font-weight:500; text-align:left; white-space:nowrap; padding:8px 12px;
  position:sticky; top:0; background:var(--bg); z-index:1; }
table.lb td{ height:var(--row); padding:4px 12px; vertical-align:middle; }
table.lb :is(th, td):first-child{ padding-left:4px; }
table.lb tr:hover td{ background:rgba(255,255,255,.03); }
table.lb tr.kept td{ background:var(--gold-soft); }
/* two or three short columns: keep the number near the name it belongs to */
table.lb.narrow{ max-width:720px; }
table.lb td.rk{ font-family:var(--font-display); font-weight:600; font-size:16px; color:var(--muted); width:40px; }
table.lb td.pl{ font-weight:600; }
table.lb td.pl img{ filter:grayscale(1); }
.lb .pos{ color:var(--muted); font-size:12px; font-weight:600; white-space:nowrap; }
.lb .val{ font-weight:600; color:var(--teal); text-align:right; }
.lb .num{ text-align:right; white-space:nowrap; }
.lb .pl.win{ color:var(--teal); }
.kept-badge, .rk-badge{ display:inline-block; margin-left:8px; padding:1px 8px; border-radius:6px; font-size:12px; font-weight:600; white-space:nowrap; }
.kept-badge{ color:var(--accent-ink); background:var(--gold); }
.rk-badge{ color:var(--on-royal); background:var(--royal); }
.lb .fa-tag{ color:var(--blue); font-weight:600; font-size:12px; }
table.lb tr.fa td{ background:rgba(143,180,234,.06); }
/* a header sits over its column: right-aligned wherever the figures are */
__NUMHEADS__{ text-align:right; }
.hs{ filter:grayscale(1); width:30px; height:30px; border-radius:50%; object-fit:cover; vertical-align:middle;
  background:var(--panel2); border:1px solid var(--line); margin-right:8px; }
.posdot{ display:inline-block; width:6px;height:6px;border-radius:50%;margin-right:4px;vertical-align:middle;}
.p-QB{background:var(--amber);} .p-RB{background:var(--teal);} .p-WR{background:var(--blue);} .p-TE{background:var(--accent);}

/* team line-cards: colored strip header + spacious keeper rows */
.kcards{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; }
.kcard{ border:1px solid var(--line); border-radius:8px; background:var(--panel); overflow:hidden; }
.kcard{ padding:12px 16px; }
.kcard h4{ font-family:var(--font-body); font-weight:400; font-size:12px; line-height:1.4; margin:0; padding:0; color:var(--muted); }

/* stat tiles row */
.tiles{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:16px; }
.tile{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px 16px; }
.tile .num{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:20px; color:var(--ink); line-height:1; }
.tile .num.accent{ color:var(--accent); }
.tile .lbl{ font-size:12px; color:var(--muted); margin-top:4px; }
.tile .sub{ font-size:12px; color:var(--ink); opacity:.75; margin-top:1px; }

/* headline figures in a row (theme.stat_html) */
.stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:16px 24px; background:var(--panel);
  border:1px solid var(--line); border-radius:12px; padding:16px; margin:0 0 16px; }
.stat{ min-width:0; }
.stat span, .stat i{ display:block; font-size:12px; line-height:1.4; font-style:normal; color:var(--muted); }
.stat b{ display:block; font-family:var(--font-display); font-weight:600; font-size:28px; line-height:1.3; color:var(--ink); white-space:nowrap; }
.stat b small{ margin-left:4px; font-family:var(--font-body); font-weight:400; font-size:12px; color:var(--muted); }

/* FAAB burn-down chart */
.burn-wrap{ background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:16px 16px 12px; margin-bottom:16px; }
.burn-svg{ width:100%; height:auto; display:block; } .burn-svg.phone{ display:none; }
.burn-svg text{ font-size:12px; fill:var(--muted); } .burn-svg text.on{ fill:var(--gold); font-weight:600; }
.burn-svg .g{ stroke:var(--line); } .burn-svg .l{ fill:none; stroke:var(--dim); stroke-width:1.5; stroke-linejoin:round; }
.burn-svg .l.on{ stroke:var(--gold); stroke-width:3; }
@media (max-width:760px){ .burn-svg.wide{ display:none; } .burn-svg.phone{ display:block; } .burn-wrap{ padding:12px 0 !important; } }

/* weekly scoreboard cards */
.matchups{ display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; }
.matchup{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.mu-row{ display:flex; align-items:center; justify-content:space-between; gap:12px;
  padding:4px 0; font-size:13px; color:var(--muted); }
.mu-row.win{ color:var(--ink); font-weight:600; }
.mu-row.win .mu-pts{ color:var(--teal); }
.mu-team{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.mu-pts{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:14px; flex:0 0 auto; }
.mu-note{ margin-top:8px; padding-top:8px; border-top:1px solid var(--line);
  font-size:12px; color:var(--muted); text-align:right; }

/* power ranking movement arrows */
.pr-up, .pr-down{ display:inline-flex; align-items:center; gap:4px; }
.pr-up{ color:var(--teal); font-weight:600; }
.pr-down{ color:var(--red); font-weight:600; }
.pr-flat{ color:var(--muted); }

/* votes & minutes */
.motion{ background:var(--panel); border:1px solid var(--line); 
  border-radius:8px; padding:16px 16px; margin-bottom:12px; }
.motion .mo-head{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:16px; color:var(--ink); line-height:1.25; }
.motion .mo-detail{ font-size:13px; color:var(--ink); opacity:.85; margin-top:8px; line-height:1.5; }
.motion .mo-by{ font-size:12px;
  color:var(--muted); margin-top:8px; }
.tally{ margin-top:8px; }
.tally-row{ display:grid; grid-template-columns:110px 1fr 32px; align-items:center; gap:12px;
  margin-bottom:8px; }
.tl-opt{ font-size:12px; color:var(--ink); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.tl-n{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:13px; color:var(--muted); text-align:right; }
.tl-wait{ font-size:12px; color:var(--muted); margin-top:8px; }
.min-item{ font-size:13px; color:var(--ink); opacity:.9; line-height:1.55; padding:8px 0;
  border-top:1px solid var(--line); }

/* rules / bylaws page */
.rule-block{ background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:8px 16px 16px; margin-bottom:16px; }
.rule-block h4{ font-family:var(--font-display); font-weight:var(--display-wt);
  font-size:14px; color:var(--ink); margin:16px 0 12px; }
.rule-row{ display:grid; grid-template-columns:minmax(120px, 190px) 1fr; gap:16px;
  padding:12px 0; border-top:1px solid var(--line); }
.rule-row .rule-k{ font-size:12px; font-weight:600; color:var(--accent); line-height:1.35; }
.rule-row .rule-v{ font-size:13px; color:var(--ink); opacity:.9; line-height:1.5; }
@media (max-width: 640px){
  .rule-row{ grid-template-columns:1fr; gap:4px; }
}

/* year-end payout rows — who gets paid what, out of each pot */
.payouts{ display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:12px;
  margin-bottom:16px; }
.payout-row{ display:flex; align-items:center; gap:16px; background:var(--panel);
  border:1px solid var(--line); border-radius:12px; padding:16px 16px; }
.payout-row .po-amt{ color:var(--ink);  font-family:var(--font-display); font-weight:var(--display-wt); font-size:28px; line-height:1; white-space:nowrap; }
.payout-row .po-lbl{ font-size:12px; color:var(--muted); }
.payout-row .po-who{ font-size:14px; font-weight:600; color:var(--ink); margin-top:2px; line-height:1.2; }
.payout-row .po-sub{ font-size:12px; color:var(--muted); margin-top:2px; line-height:1.3; }
.burnbar-track{ width:100%; height:8px; border-radius:6px; background:var(--bg); overflow:hidden; }
.burnbar-fill{ height:100%; border-radius:6px; }

/* recent trades */

/* contract cards — per-player keeper economics browse grid */
.kr-section{ margin-bottom:28px; }
.kr-section-head{ display:flex; align-items:baseline; justify-content:space-between; gap:16px; margin-bottom:16px; }
.kr-section-head h3{ font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; font-size:20px !important;
  font-weight:400 !important; margin:0 !important; background:none !important;
  color:var(--ink) !important; padding:0 !important; display:inline !important; }
.kr-section-head .tag{ font-family:var(--font-body); font-weight:600; font-size:12px; color:var(--blue); }
.contract-grid{ display:grid; grid-template-columns:repeat(2,1fr); gap:12px; }
.ccard{ border:1px solid var(--line); border-radius:8px; padding:16px 16px 16px; position:relative;
  background:var(--panel); overflow:hidden; transition:border-color var(--fast); }
.ccard:hover{ border-color:rgba(255,255,255,.22); }
.ccard.wall{ border-color:rgba(255,143,163,.5); }
.ccard.ineligible h4, .ccard.ineligible .cost b{ color:var(--muted); }
.ccard-top{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; }
.ccard h4{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:16px; color:var(--ink); margin:0; line-height:1.15; }
.ccard .pos{ font-size:12px; color:var(--muted); margin-top:1px; }
.ccard .cost{ text-align:right; }
.ccard .cost b{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:16px; color:var(--ink); display:block; line-height:1; font-weight:400; }
.ccard .cost small{ font-size:12px; color:var(--muted); }
.pips{ display:flex; gap:4px; margin:8px 0 8px; }
.pip{ width:15px; height:6px; border-radius:6px; background:rgba(255,255,255,.12); }
.pip.on{ background:var(--accent); }
.badges{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
.badge{ font-family:var(--font-body); font-weight:600; font-size:12px;
  padding:4px 8px; border-radius:6px; border:1px solid var(--line); color:var(--muted); background:var(--panel2); }
.badge.rookie{ background:rgba(143,180,234,.12); border-color:var(--line); color:var(--blue); }
.badge.surplus-pos{ background:rgba(127,216,180,.14); border-color:var(--line); color:var(--teal); }
.badge.surplus-neg{ background:rgba(255,143,163,.12); border-color:var(--line); color:var(--red); }
.ccard .note{ font-size:12px; color:var(--muted); margin-top:1px; }

/* draft board — flat, hairline cell dividers; only cells that mean
   something (traded/kept/conflict) carry a background */
table.dboard{ width:100%; border-collapse:collapse; table-layout:fixed; font-family:var(--font-body); font-size:12px; }
table.dboard th{ color:var(--muted); text-align:center; font-size:12px; padding:4px;
  border-bottom:1px solid var(--line); }
.dbcell{ border:1px solid var(--line); padding:4px 4px; vertical-align:top; height:48px; }
/* higher specificity so our padding beats Streamlit's default table td padding */
table.dboard td.dbcell{ padding:4px 4px; }
.dbpick{ color:var(--muted); font-size:12px; white-space:nowrap; }
.db-base{ background:none; color:var(--muted); }
.db-traded{ background:rgba(42,91,176,.22); color:var(--on-royal); }
.db-keep{ background:rgba(212,177,94,.16); color:var(--ink); }
.db-conflict{ background:rgba(255,143,163,.16); color:var(--red); }
.db-rd{ background:none; color:var(--blue); font-family:var(--font-display); font-weight:var(--display-wt); text-align:center; white-space:nowrap; }

/* masthead — a full-bleed royal band. Streamlit caps its content column and
   pads it, so the band is pushed back out to the viewport edges with negative
   margins sized off that padding; 100vw would overflow by the scrollbar's
   width and produce a horizontal scroll. */
.masthead{ display:flex; align-items:center; justify-content:space-between; gap:24px; background:var(--royal);
  border-bottom:4px solid var(--trim); margin:0 calc(-1 * var(--block-pad)) 8px; padding:12px var(--block-pad); }
.mh-home{ text-decoration:none !important; line-height:1; border-radius:8px; }
.mh-home .neon-logo{ font-size:28px; }
.mh-meta{ font-size:13px; color:var(--on-royal); white-space:nowrap; }

/* the phase chip, top right, in every phase but the season itself */
.topbar-chip{ background:rgba(0,0,0,.24); border-radius:8px; padding:8px 12px; font-size:12px; color:var(--on-royal); white-space:nowrap; }
.topbar-chip b{ font-weight:600; color:var(--ink); margin-right:8px; }

/* two-line table cell: the thing in bold, who owns it underneath */
table.lb td.two{ padding-top:8px; padding-bottom:8px; }
table.lb td.two b{ display:block; font-weight:600; font-size:13px; color:var(--ink); }
table.lb td.two span{ display:block; font-size:12px; color:var(--muted); margin-top:1px; }
table.lb td.two.w b{ color:var(--teal); }
table.lb td.two b .pos{ display:inline !important; color:var(--muted); font-size:12px;
  font-weight:400; margin-left:4px; }

/* power bar inside a table row */
/* a plain table cell: display:flex on a <td> drops it out of the row's
   table layout, which floated the bar above its row on phones */
table.lb td.pw{ vertical-align:middle; min-width:56px; }

/* movement / status chip */
.chip{ display:inline-block; font-size:12px;
  border:1px solid var(--line); border-radius:6px; padding:4px 8px; color:var(--muted);
  white-space:nowrap; }
.chip.good{ color:var(--teal); border-color:rgba(127,216,180,.4); }
.chip.bad{ color:var(--red); border-color:rgba(255,143,163,.4); }

/* section header: the title, then a short note beside it. 40px of air above
   (24 here + Streamlit's 16 gap), 12 below. The first one on a page sits right
   under the masthead, at the same height as a page that opens with a hero. */
.sechead{ display:flex; align-items:baseline; flex-wrap:wrap; gap:4px 12px; margin:24px 0 -4px; }
.sechead h2{ font-size:20px !important; margin:0 !important; padding:0 !important; }
.sechead .cap{ font-size:13px; color:var(--muted); }
.sechead .cap::first-letter{ text-transform:uppercase; }
.sechead a[href^="#"], h2 [data-testid="stHeaderActionElements"]{ display:none; }
[data-testid="stElementContainer"]:has(.masthead) + [data-testid="stElementContainer"] .sechead{ margin-top:0; }
[data-testid="stElementContainer"]:has(.masthead) + [data-testid="stElementContainer"] .sechead h2{ font-size:28px !important; }

/* Own the content column's horizontal padding rather than inheriting whatever
   Streamlit's default is, because the full-bleed masthead cancels exactly this
   value with a negative margin — if the two ever disagree the band either
   insets or overflows into a horizontal scroll. */
[data-testid="stAppViewContainer"] .block-container{
  --block-pad:3rem;
  padding-left:var(--block-pad) !important; padding-right:var(--block-pad) !important;
  padding-top:0 !important;
  padding-bottom:calc(108px + var(--kb-pad) + env(safe-area-inset-bottom)) !important; }

/* ---- the bottom bar: the site's only nav. A floating capsule of tabs, a
   round search button beside it, and the picked team's game in a slim bar on
   top. The page scrolls underneath; the column above keeps room at its foot.
   Built by nav.py, driven by static/nav.js. This is the one place on the site
   that uses blur. It lives outside .stApp, so it sets its own type. */
:root{ --kb-pad:0px; --kb-keys:0px; --kb-edge:rgba(255,255,255,.14); --kb-mat:rgba(24,24,28,.76);
  --kb-mat-sheet:rgba(24,24,28,.86); --kb-soft:rgba(255,255,255,.1); --kb-blur:blur(24px) saturate(1.6); --kb-move:280ms;
  --kb-foot:max(12px, calc(env(safe-area-inset-bottom) - 4px)); }
:root.kb-has-now{ --kb-pad:60px; }
#kreeper-bar{ font-family:var(--font-body); color:var(--ink); -webkit-tap-highlight-color:transparent; }
#kreeper-bar :is(button, input){ font-family:inherit; color:inherit; margin:0; }
#kreeper-bar a{ color:inherit; text-decoration:none; }
#kreeper-bar [hidden]{ display:none !important; }
#kreeper-bar.enter .kb-bar{ animation:kb-in var(--kb-move) var(--ease); }
@keyframes kb-in{ from{ transform:translateY(24px); } }
.kb-fade{ position:fixed; left:0; right:0; bottom:0; height:calc(120px + var(--kb-foot)); z-index:990; pointer-events:none;
  background:linear-gradient(to top, rgba(12,12,14,.9), rgba(12,12,14,.6) 45%, rgba(12,12,14,0)); }
.kb-scrim{ position:fixed; inset:0; z-index:995; background:rgba(0,0,0,.5); opacity:0; pointer-events:none; transition:opacity var(--kb-move) var(--ease); }
#kreeper-bar.open .kb-scrim{ opacity:1; pointer-events:auto; }
.kb-bar{ position:fixed; left:0; right:0; bottom:var(--kb-foot); z-index:1000; margin:0 auto; width:min(440px, calc(100% - 24px)); height:60px; pointer-events:none; }

:is(.kb-tabs, .kb-round, .kb-nbg, .kb-sheet){ background:var(--kb-mat); border:1px solid var(--kb-edge); box-sizing:border-box;
  -webkit-backdrop-filter:var(--kb-blur); backdrop-filter:var(--kb-blur); box-shadow:0 8px 24px rgba(0,0,0,.4); }

/* the tabs, and the highlight that slides between them */
.kb-tabs{ --i:0; --n:4; position:absolute; left:0; right:68px; bottom:0; height:60px; padding:3px; border-radius:30px; display:flex; pointer-events:auto;
  transform-origin:0 100%; transition:opacity var(--mid) var(--ease), transform var(--kb-move) var(--ease), visibility 0s; }
.kb-ind{ position:absolute; left:3px; top:3px; bottom:3px; width:calc((100% - 6px) / var(--n)); border-radius:27px; background:var(--kb-soft);
  transform:translateX(calc(var(--i) * 100%)); transition:transform var(--kb-move) var(--ease), opacity var(--mid); }
.kb-ind.off{ opacity:0; }
.kb-tab{ position:relative; flex:1 1 0; min-width:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px;
  padding:0; border:0; border-radius:27px; background:none; cursor:pointer; }
.kb-ic{ position:relative; width:24px; height:24px; transition:transform var(--mid) var(--ease); }
.kb-i{ width:24px; height:24px; flex:none; display:block; }
.kb-i.on{ position:absolute; inset:0; opacity:0; } .kb-i .cut{ stroke:#26262c; }
.kb-ic .kb-i{ transition:opacity var(--mid) var(--ease); }
.kb-l{ font-size:12px; font-weight:500; line-height:16px; white-space:nowrap; }
.kb-tab[aria-current]{ color:var(--blue) !important; } .kb-tab[aria-current] .kb-l{ font-weight:600; }
.kb-tab[aria-current] .kb-i.on, .kb-mini .kb-i.on{ opacity:1; } .kb-tab[aria-current] .kb-i:not(.on), .kb-mini .kb-i:not(.on){ opacity:0; }
.kb-tab[aria-expanded="true"]:not([aria-current]){ background:rgba(255,255,255,.06); }
.kb-bar :is(.kb-tab, .kb-round):active .kb-ic, .kb-search:active > .kb-i{ transform:scale(.9); }

/* the round buttons: search on the right; on the left, what the tabs shrink to */
.kb-round{ position:absolute; bottom:0; width:60px; height:60px; border-radius:50%; padding:0; display:flex; align-items:center; justify-content:center;
  cursor:pointer; pointer-events:auto; transition:opacity var(--mid) var(--ease), transform var(--kb-move) var(--ease), visibility 0s; }
.kb-search{ right:0; transform-origin:100% 100%; }
.kb-search[aria-expanded="true"]{ color:var(--blue) !important; }
.kb-round.kb-mini{ left:0; width:52px; height:52px; color:var(--blue) !important; opacity:0; visibility:hidden; transform:scale(1.15); transform-origin:0 100%; transition-delay:0s, 0s, var(--kb-move); }
.kb-bar.mini .kb-mini{ opacity:1; visibility:visible; transform:none; transition-delay:0s; }
.kb-bar.mini .kb-tabs{ opacity:0; visibility:hidden; transform:scale(.7); transition-delay:0s, 0s, var(--kb-move); }
.kb-bar.mini .kb-search{ transform:scale(.8667); }

/* your game */
.kb-now{ position:absolute; left:0; right:0; bottom:68px; height:52px; padding:0 16px 0 8px; display:flex; align-items:center; justify-content:space-between; gap:8px;
  border-radius:26px; pointer-events:auto; }
/* faded piece by piece: opacity on the whole bar would switch its blur off */
.kb-now > *{ transition:opacity var(--mid) var(--ease); }
.kb-bar.mini .kb-now{ left:60px; right:60px; bottom:0; }
#kreeper-bar.open .kb-now{ pointer-events:none; } #kreeper-bar.open .kb-now > *{ opacity:0; }
.kb-nbg{ position:absolute; inset:0; border-radius:26px; transform-origin:0 50%; }
.kb-nl{ position:relative; display:flex; align-items:center; gap:8px; min-width:0; }
.kb-nf{ display:flex; flex:none; } .kb-nf i.mf.mf{ width:36px; height:36px; border-color:var(--gold); }
.kb-nf i.mf + i.mf{ margin-left:-12px; border-color:var(--royal-hi); }
.kb-nt{ min-width:0; } .kb-nt :is(b, small), .kb-ns :is(b, small){ display:block; white-space:nowrap; }
.kb-nt :is(b, small){ overflow:hidden; text-overflow:ellipsis; }
.kb-nt b{ font-size:14px; font-weight:600; line-height:18px; } .kb-now small{ font-size:12px; line-height:16px; color:#b6b6be; }
.kb-ns{ position:relative; flex:none; text-align:right; font-variant-numeric:tabular-nums; }
.kb-ns b{ font-size:14px; font-weight:600; line-height:18px; } .kb-ns em{ font-style:normal; color:var(--gold); } .kb-ns small.on{ color:var(--teal); }
.kb-sr{ position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
.kb-bar.mini .kb-now{ padding:0 14px 0 8px; } .kb-bar.mini .kb-nf i.mf.mf{ width:32px; height:32px; } .kb-bar.mini .kb-nf i.mf + i.mf{ margin-left:-16px; }
.kb-bar.mini .kb-nt span{ display:none; } .kb-bar.mini .kb-ns b{ font-size:13px; } .kb-bar.mini :is(.kb-now, .kb-nl){ gap:6px; }

/* the sheets: a section's pages, or search, risen from the bar. Closed means
   visibility:hidden, so their links are out of the tab order. */
.kb-sheet{ position:absolute; left:0; right:0; bottom:calc(68px + max(0px, var(--kb-keys) - 68px)); display:flex; flex-direction:column; overflow:hidden; border-radius:28px;
  background:var(--kb-mat-sheet); box-shadow:0 16px 40px rgba(0,0,0,.5); pointer-events:auto;
  max-height:calc(100vh - 80px - var(--kb-foot)); max-height:calc(100dvh - 80px - var(--kb-foot) - var(--kb-keys));
  opacity:0; visibility:hidden; transform:translateY(32px) scale(.96); transform-origin:50% 100%;
  transition:opacity var(--mid) var(--ease), transform var(--kb-move) var(--ease), visibility 0s var(--kb-move); }
.kb-sheet.on{ opacity:1; visibility:visible; transform:none; transition-delay:0s; }
.kb-scroll{ overflow-y:auto; overscroll-behavior:contain; padding:12px; min-height:0; scrollbar-width:none; }
.kb-scroll::-webkit-scrollbar{ display:none; }
.kb-scroll.more{ -webkit-mask-image:linear-gradient(to top, transparent, #000 56px); mask-image:linear-gradient(to top, transparent, #000 56px); }
.kb-g + .kb-g{ margin-top:12px; } .kb-g.two + .kb-g.two{ margin-top:8px; }
.kb-gl{ font-size:12px; font-weight:500; line-height:16px; color:#b6b6be; padding:0 12px 4px; }
.kb-rows{ border-radius:16px; overflow:hidden; background:rgba(255,255,255,.06); }
.kb-row{ position:relative; display:flex; align-items:center; gap:12px; min-height:46px; padding:0 12px; font-size:15px; font-weight:500; transition:background var(--fast); }
.kb-row .kb-i{ width:22px; height:22px; color:var(--blue); }
.kb-row + .kb-row::before{ content:""; position:absolute; left:46px; right:0; top:0; height:1px; background:var(--line); }
.kb-row:hover, .kb-row:active{ background:rgba(255,255,255,.06); }
.kb-row:is([aria-current], .here){ background:var(--royal); } .kb-row:is([aria-current], .here) :is(.kb-i, small){ color:var(--on-royal); }
.kb-row small{ font-size:12px; font-weight:500; color:#b6b6be; } .kb-row span small{ display:block; }
#kreeper-bar .kb-row:focus-visible{ outline-offset:-2px !important; border-radius:16px; }
/* the team menu hangs from its chip in the masthead */
#kb-sheet-me{ position:fixed; z-index:1000; left:auto; right:16px; top:68px; bottom:auto; width:min(340px, calc(100% - 24px)); max-height:calc(100dvh - 84px);
  transform:translateY(-16px) scale(.96); transform-origin:100% 0; }
#kb-sheet-me.on{ transform:none; }
#kb-sheet-me .kb-row{ justify-content:space-between; min-height:44px; } #kb-sheet-me .kb-row + .kb-row::before{ left:12px; }
#kb-sheet-me small{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } #kb-sheet-me .kb-row span{ flex:none; }
/* search */
.kb-find{ flex:none; display:flex; align-items:center; gap:8px; height:44px; margin:12px 12px 0; padding:0 12px; border-radius:22px; background:var(--kb-soft); cursor:text; }
.kb-find:focus-within{ outline:2px solid var(--ink); outline-offset:-2px; }
.kb-find .kb-i{ width:20px; height:20px; color:#b6b6be; }
.kb-find input{ flex:1; min-width:0; height:100%; border:0; padding:0; background:none; outline:none !important; font-size:16px; -webkit-appearance:none; appearance:none; }
#kreeper-bar input::-webkit-search-cancel-button{ -webkit-appearance:none; appearance:none; width:20px; height:20px; border-radius:50%; background:rgba(255,255,255,.16)
  url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' stroke='white' stroke-width='1.7' stroke-linecap='round'%3E%3Cpath d='M7 7l6 6M13 7l-6 6'/%3E%3C/svg%3E"); cursor:pointer; }
.kb-find input::placeholder{ color:#b6b6be; opacity:1; }
.kb-g.two .kb-rows{ display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); }
.kb-g.two .kb-row{ gap:8px; min-height:44px; padding:0 4px 0 10px; font-size:14px; white-space:nowrap; } .kb-g.two .kb-row::before{ display:none; }
.kb-g.mgrs .kb-row{ min-height:52px; }
.kb-none{ margin:0; padding:12px; font-size:14px; color:#b6b6be; }
span.mechip{ cursor:pointer; user-select:none; }
.ico{ width:16px; height:16px; flex:none; display:block; }

/* the frames that carry the bar's script take no space */
[data-testid="stElementContainer"]:has(> iframe[srcdoc*="P.__kb"]), [data-testid="stElementContainer"]:has(> * > iframe[srcdoc*="P.__kb"]){ position:absolute; height:0; overflow:hidden; }
/* changing page in place: what's left of the old page steps back until the new one replaces it */
:root.kb-going [data-testid="stElementContainer"][data-stale="true"]:not(:has(.masthead)){ opacity:.25 !important; pointer-events:none; transition:none !important; }

@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){ :root{ --kb-mat:var(--panel2); --kb-mat-sheet:var(--panel2); } }
@media (prefers-reduced-transparency:reduce){ :root{ --kb-mat:var(--panel2); --kb-mat-sheet:var(--panel2); --kb-blur:none; } }
@media (prefers-reduced-motion:reduce){ #kreeper-bar, #kreeper-bar *{ transition:none !important; animation:none !important; } }
@media (max-width:640px){ #kb-sheet-me{ right:12px; } }
@media (min-width:641px){ .kb-fade{ height:88px; } }

/* ---------------- mobile ---------------- */
@media (max-width: 640px){

  /* Same selector as the desktop rule, so this one actually wins. As plain
     .block-container it lost on specificity and phones kept the 48px desktop
     gutters — a 375px screen showed 279px of content. 12px edges is the
     right amount for dense tables on a phone. */
  [data-testid="stAppViewContainer"] .block-container{ --block-pad:12px;
    padding-left:var(--block-pad) !important; padding-right:var(--block-pad) !important;
}
  /* keep the band one line high — wrapping the chip underneath ate a third
     of a phone screen before any content showed */
  .masthead{ padding-top:8px; padding-bottom:8px; margin-bottom:0; gap:8px; }
  /* inline-flex so the anchor's box is as wide as the emblem+wordmark it
     actually contains — as a block it reported a narrower width and the
     season line was laid out on top of the wordmark */
  .mh-home{ min-width:0; display:inline-flex; flex:0 0 auto; }
  .mh-home .neon-logo{ font-size:20px; }
  .mh-home .tc-emblem{ width:40px !important; height:40px !important; }
  /* flow the tall scroll panels with the page (no nested scrollbox) */
  .neonwrap{ max-height:none !important; }

  /* compact custom tables */
  table.lb{ font-size:13px; }
  table.lb th{ padding:4px 4px; }
  table.lb td{ padding:4px 4px; }
  table.lb td.pl{ white-space:nowrap; }
  .hs{ width:22px; height:22px; margin-right:4px; }
  table.lb td.rk{ width:24px; }
  /* value board: drop Keep Yr (5) + ADP (7) so the essentials fit without scroll */
  .lb-value th:nth-child(5), .lb-value td:nth-child(5),
  .lb-value th:nth-child(7), .lb-value td:nth-child(7){ display:none; }
  /* rookies: drop the redundant Consensus ADP column (6) */
  .lb-rook th:nth-child(6), .lb-rook td:nth-child(6){ display:none; }
  /* title odds: drop Top Keepers (8) so the line fits without tall rows */
  .lb-odds th:nth-child(8), .lb-odds td:nth-child(8){ display:none; }

  /* team line-cards: single column */
  .kcards{ grid-template-columns:repeat(2,minmax(0,1fr)); }

  /* contract cards: single column */
  .contract-grid{ grid-template-columns:1fr; }

  /* lottery bar rows: stack label above bar */

  /* draft board: tiny + horizontal scroll */
  table.dboard{ font-size:12px; }
  table.dboard th{ padding:4px 2px; font-size:12px; }
  .dbcell{ height:auto; }
  table.dboard td.dbcell{ padding:2px 4px; }   /* win over Streamlit's td padding */
  .db-rd{ font-size:12px; }                      /* keep two-digit rounds legible */
}
/* ================= This Week: Draft Room layout, Kreeper skin =================
   Hero matchup card, action cards, panel tables, the slate, matchup cards and
   slot-by-slot rows. Ported from the approved remock. */
.mechip{ display:inline-flex; align-items:center; gap:8px; min-height:36px; background:rgba(0,0,0,.24); border-radius:8px; padding:4px 12px 4px 8px;
  font-size:13px; font-weight:600; color:var(--ink); white-space:nowrap; transition:background var(--fast); }
.mechip:hover{ background:rgba(0,0,0,.4); }
/* the site-wide link rule ([data-testid=stMarkdownContainer] a, !important)
   would paint the chip, its initials and the picker cards accent-purple */
[data-testid="stMarkdownContainer"] a.tp{ color:var(--ink) !important; }
.mh-right{ display:flex; align-items:center; gap:16px; }

/* manager photos: natural-colour circles (initials until a photo exists);
   the matchup covers use the gold/royal duotones instead (.xb-mg) */
i.mf.mf{ width:34px; height:34px; border-radius:50%; overflow:hidden; flex:none; display:inline-flex; align-items:center;
  justify-content:center; background:var(--panel2); border:2px solid var(--royal); font-style:normal; opacity:1;
  font-family:var(--font-display); font-weight:600; font-size:12px; color:var(--muted); line-height:1; }
i.mf.mf img{ width:100%; height:100%; object-fit:cover; display:block; }
i.mf.mchip{ padding:0;  width:24px; height:24px; border:none; font-size:12px; color:#111; background:var(--ink); }
i.mf.mm-mf{ width:52px; height:52px; }
i.mf.lead{ border-color:var(--gold); box-shadow:0 0 0 2px rgba(212,177,94,.28); }
i.mf.last{ border-color:rgba(255,143,163,.55); }
.kx .mm.me .mm-s.a i.mf{ border-color:var(--gold); }
td.two .tw{ display:flex; align-items:center; gap:12px; min-width:0; } td.two .tw > div{ min-width:0; }
.kx .sr-t{ display:flex; align-items:center; gap:12px; } .kx .sr-t > div{ min-width:0; }
.kx .sr-t i.mf{ width:38px; height:38px; } .kx .sr.me .sr-t i.mf{ border-color:var(--gold); }
.kx .sr-tag{ display:inline-block; vertical-align:2px; margin-left:8px; font-family:var(--font-body); font-style:normal; font-size:12px;
  font-weight:600; padding:2px 8px; border-radius:6px; background:var(--gold); color:var(--accent-ink); }
.kx .sr-tag.meal{ background:rgba(255,143,163,.14); color:var(--red); box-shadow:inset 0 0 0 1px rgba(255,143,163,.4); }
.eyebrow{ font-size:13px; font-weight:600; color:var(--ink); margin:0 0 8px; }
:is(.eyebrow, .kx .xb-k, .kx .gw-k, .kx .tl, .kx .bh-grid span, .stat span, table.lb td.two b, .kx .xb-m em, .kx .sr-tag)::first-letter{ text-transform:uppercase; }
.eyebrow.pad{ margin:24px 0 8px; }

.hero{ position:relative; border:1px solid var(--line); border-radius:12px; overflow:hidden; padding:16px 16px 0;
  background:var(--panel); }

.who{ display:flex; align-items:center; gap:12px; min-width:0; }
.who.r{ text-align:right; }
.who b{ display:block; font-family:var(--font-display); font-size:20px; font-weight:600; line-height:1.1; }
.who em{ font-style:normal; font-size:12px; font-weight:600; color:var(--muted); }

.big.dim{ color:var(--muted); }

.lockline{ font-size:12px; font-weight:600; color:var(--muted); margin:16px 0 16px; }
.lockline b{ color:var(--gold); }

.todo{ --c:var(--amber); display:flex; gap:16px; align-items:center; background:var(--panel);
  border:1px solid var(--line); border-radius:8px; padding:12px 16px; margin-bottom:8px; }
.todo.bad{ --c:var(--red); } .todo.good{ --c:var(--teal); }
.todo .ic{ width:24px; height:24px; color:var(--c);
  display:flex; align-items:center; justify-content:center; flex:0 0 auto; }
.todo b{ display:block; font-size:14px; font-weight:600; }
.todo span{ font-size:12px; color:var(--muted); }
.todo span b{ display:inline; color:var(--ink); }
.todo .tv{ margin-left:auto; text-align:right; }
.todo .tv b{ font-family:var(--font-display); font-size:20px; color:var(--c); }
.todo .tv i{ font-style:normal; font-size:12px; font-weight:600; color:var(--muted); }
.todo-foot{ font-size:12px; color:var(--muted); background:var(--panel); border:1px solid var(--line);
  border-radius:8px; padding:12px 16px; }
.todo-foot b{ color:var(--ink); }

table.dt{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line);
  border-radius:8px; overflow:hidden; font-size:13px; }
table.dt td{ height:var(--row); padding:4px 12px; vertical-align:middle; }
table.dt tr:last-child td{ border-bottom:0 !important; }
table.lb i.ph{ display:none; }
table.dt td.two i.ph{ display:none; font-style:normal; }
table.dt td.two b{ display:block; font-weight:600; font-size:13px; }
table.dt td.two span{ display:block; font-size:12px; color:var(--muted); margin-top:2px; }
table.dt td.two.w b{ color:var(--teal); }
table.dt td.two b .pos{ display:inline !important; font-size:12px; color:var(--muted); font-weight:500; margin-left:4px; }
table.dt td.rk{ font-family:var(--font-display); font-weight:600; color:var(--muted); font-size:16px; width:30px; text-align:center; }
table.dt td.num{ text-align:right; white-space:nowrap; font-weight:500; }
table.dt td.mut{ color:var(--muted); }
table.dt tr.swap td{ background:rgba(240,179,87,.08); }
.slot{ display:inline-block; min-width:42px; text-align:center; font-size:12px; font-weight:600;
  border:1px solid; border-radius:6px; padding:4px 8px; }

.bar{ height:6px; border-radius:6px; background:rgba(255,255,255,.07); overflow:hidden; }
.bar i{ display:block; height:100%; background:var(--bar); border-radius:6px; }

.strip{ display:grid; grid-template-columns:repeat(auto-fill,minmax(118px,1fr)); gap:8px; margin-bottom:8px; }
.gm{ display:grid; grid-template-columns:1fr auto; gap:1px 8px; background:var(--panel); border:1px solid var(--line);
  border-radius:8px; padding:8px 12px; font-size:12px; }
.gm b{ text-align:right; } .gm em{ grid-column:1/-1; font-style:normal; font-size:12px; font-weight:600; color:var(--muted); margin-top:4px; }
.gm.in{ border-color:rgba(127,216,180,.6); } .gm.in em{ color:var(--teal); }
.gm.pre em{ color:var(--muted); }
.gm.post{ color:var(--muted); padding:8px 8px; font-size:12px; }

.forow{ display:grid; grid-template-columns:1fr 64px 1fr; align-items:center; border-top:1px solid var(--line);
  margin:0 -16px; padding:0 16px; }
.fo{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:8px 0; }
.fo.r{ flex-direction:row-reverse; text-align:right; }
.fn b{ display:block; font-size:13px; font-weight:600; }
.fn em{ font-style:normal; font-size:12px; color:var(--muted); }
.fp{ font-family:var(--font-display); font-size:20px; font-weight:600; }
.fo.live .fn em{ color:var(--gold); } .fo.inplay .fn em{ color:var(--teal); }
.fp .proj{ color:var(--muted); font-size:14px; }
.fp .proj::before{ content:"proj "; font-family:var(--font-body); font-size:12px; }
.fm{ display:flex; flex-direction:column; align-items:center; gap:4px; }
.fm i{ font-style:normal; font-size:12px; color:var(--muted); }
.fm i.pos{ color:var(--teal); } .fm i.neg{ color:var(--red); }
.gs{ display:none; }

.picker h3{ font-family:var(--font-display) !important; font-weight:600 !important; font-size:28px !important; margin:2px 0 8px !important; padding:0 !important; }
.picker p{ margin:0 0 16px; font-size:13px; line-height:1.55; color:var(--muted); }
.tpgrid{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }
a.tp{ display:block; border:1px solid var(--line); border-radius:8px; padding:12px 12px; background:var(--panel2);
  text-decoration:none !important; color:var(--ink) !important; }
a.tp b{ display:block; font-size:13px; } a.tp em{ font-style:normal; font-size:12px; color:var(--muted); }
a.tp:hover, a.tp.on{ border-color:var(--gold); }
.wk-cols{ display:grid; grid-template-columns:1fr 1.15fr; gap:20px; align-items:start; }

/* Slot chips carry their colour in --c, set inline per position. */
[data-testid="stMarkdownContainer"] .hero .big.dim{ color:var(--muted) !important; }
.kt span, .kc-top .pos, .ka{ color:var(--muted); }
[data-testid="stMarkdownContainer"] .kgrid span.chip.amber.amber{ color:var(--amber) !important; border-color:rgba(240,179,87,.4); }
[data-testid="stMarkdownContainer"] span.chip.good.good{ color:var(--teal) !important; }
[data-testid="stMarkdownContainer"] span.chip.bad.bad{ color:var(--red) !important; }
/* .slot.slot: out-ranks the inherit reset above, which carries a table.dt */
[data-testid="stMarkdownContainer"] span.slot.slot{ color:var(--c, var(--muted)) !important; border-color:color-mix(in srgb, var(--c, #8a8a95) 35%, transparent);
  background:color-mix(in srgb, var(--c, #8a8a95) 8%, transparent); }

/* keeper outlook: the five-slot tray, then one card per player with his ladder */

.ktray{ display:grid; grid-template-columns:repeat(5,1fr); gap:8px; }
.kt{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 12px; text-align:center; }
.kt i{ display:block; font-style:normal; font-size:12px; font-weight:600; color:var(--muted); margin-bottom:8px; }
.kt .kh-img{ width:52px; height:52px; border-radius:50%; object-fit:cover; background:var(--panel2); display:block; margin:0 auto 8px; }
.kt b{ display:block; font-size:13px; font-weight:600; line-height:1.2; }
.kt span{ display:block; font-size:12px; margin-top:4px; }
.kt em{ font-style:normal; font-weight:600; } .kt em.good{ color:var(--teal); } .kt em.bad{ color:var(--red); }
.kt.empty{ border-style:dashed; opacity:.6; } .kt.empty b{ font-family:var(--font-display); font-size:20px; margin:16px 0 4px; }
.kgrid{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }
.kcard2{ display:flex; align-items:center; gap:12px; background:var(--panel); border:1px solid var(--line);
  border-radius:12px; padding:12px 16px; }
.kcard2 .kh-img{ width:44px; height:44px; border-radius:50%; object-fit:cover; background:var(--panel2); flex:0 0 auto; }
.kc-main{ flex:1; min-width:0; }
.kc-top{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.kc-top b{ font-size:14px; font-weight:600; } .kc-top .pos{ font-size:12px; }
.kc-top .chip{ margin-left:auto; }
.kladder{ display:flex; align-items:center; gap:8px; margin:8px 0 8px; flex-wrap:wrap; }
.ks{ display:inline-flex; flex-direction:column; align-items:center; background:var(--panel2); border:1px solid var(--line);
  border-radius:8px; padding:4px 8px; min-width:54px; }
.ks i{ font-style:normal; font-size:12px; font-weight:600; color:var(--muted); }
.ks b{ font-family:var(--font-display); font-size:14px; font-weight:600; }
.ks.now{ border-color:rgba(42,91,176,.55); background:rgba(42,91,176,.12); }
.ka{ font-size:12px; } .kb{ font-size:12px; color:var(--red) !important; font-weight:600; }
.kc-how{ font-size:12px; color:var(--muted); }
.kv{ text-align:right; flex:0 0 auto; }
.kv b{ display:block; font-family:var(--font-display); font-size:20px; font-weight:600; line-height:1; }
.kv i{ font-style:normal; font-size:12px; font-weight:600; color:var(--muted); }
.kv.good b{ color:var(--teal); } .kv.bad b{ color:var(--red); }

@media (max-width: 760px){
  .wk-cols{ grid-template-columns:1fr; }
   .mh-right .mh-meta{ display:none; }
  .who{ flex:1 1 0; gap:8px; } .who.r{ justify-content:flex-end; }
  .who b{ font-size:14px; } .who em{ font-size:12px; }

  .gl{ display:none; } .gs{ display:inline; } .fp{ font-size:16px; } .fn b{ font-size:12px; line-height:1.25; }
  .forow{ grid-template-columns:1fr 46px 1fr; } .fo{ gap:4px; } .slot{ min-width:36px; padding:2px 4px; font-size:12px; }
  .tpgrid{ grid-template-columns:1fr; }
  table.lb .pf{ display:none; }
  table.lb td.two b{ font-size:12px; line-height:1.25; } .chip{ padding:2px 4px; }
  .ktray{ grid-template-columns:repeat(3,1fr); } .kgrid{ grid-template-columns:1fr; }
  .kt .kh-img{ width:40px; height:40px; } .kt b{ font-size:12px; }

}

/* injury-risk badge in lineup rows: grey when it's the usual in-game risk,
   amber worth watching, coral high, solid coral out. Doubled classes beat
   the markdown-span colour reset. */
table.dt td.risk{ width:1%; white-space:nowrap; text-align:right; padding-left:4px; padding-right:4px; }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp{ display:inline-block; font-size:12px; font-weight:600;
  padding:2px 8px; border-radius:6px; border:1px solid var(--line); color:var(--muted) !important; }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.watch{ color:var(--amber) !important;
  border-color:color-mix(in srgb, var(--amber) 45%, transparent); }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.high{ color:var(--red) !important;
  border-color:color-mix(in srgb, var(--red) 50%, transparent); }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.out{ color:var(--accent-ink) !important; background:var(--red); border-color:var(--red); }

/* ==== The editorial look (from the Draft Room), in royal / gold / black ====
   Royal does the Draft Room's red job (the page wants you to act), black with
   a gold edge its status job; gold where it had cream. */
.kx{ --kr:var(--royal); --kr2:var(--royal-hi); --kg:var(--gold); --kink:var(--panel); --kl:var(--line); }
/* heroes */
.kx.bh{ position:relative; display:grid; grid-template-columns:1fr; align-items:center; border-radius:12px; overflow:hidden; margin:0;
  background:var(--panel); border:1px solid var(--line); }
.kx.bh.has-grid{ grid-template-columns:minmax(0,5fr) minmax(0,8fr); }
.kx .bh-l{ display:grid; grid-template-columns:auto minmax(0,1fr); column-gap:20px; padding:16px 20px; }
.kx .bh-n{ grid-row:1 / 3; align-self:center; font-family:var(--font-poster); font-weight:400; font-size:64px; line-height:1.1; color:var(--gold); white-space:nowrap; }
[data-testid="stMarkdownContainer"] .kx .bh-k{ grid-column:2; grid-row:1; align-self:end; font-size:12px; color:var(--muted) !important; }
.kx .bh-l em{ grid-column:2; grid-row:2; font-style:normal; font-weight:500; font-size:16px; line-height:1.3; color:var(--ink); max-width:60ch; }
.kx .bh-l em b{ font-weight:600; }
.kx .bh-grid{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); align-self:stretch; align-items:center; }
.kx .bh-grid div{ align-self:stretch; display:flex; flex-direction:column; justify-content:center; padding:12px 16px; border-left:1px solid var(--line); min-width:0; }
[data-testid="stMarkdownContainer"] .kx .bh-grid span{ font-size:12px; color:var(--muted) !important; }
.kx .bh-grid b{ font-family:var(--font-display); font-weight:600; font-size:20px; line-height:1.4; color:var(--ink); }
.kx .bh-grid i{ font-style:normal; font-size:12px; color:var(--muted); }
.kx .bh-duo{ position:absolute; right:20px; bottom:0; height:100%; width:auto; object-fit:cover !important; object-position:center top !important; filter:grayscale(1); }
.kx.bh:has(.bh-duo) .bh-l{ padding-right:180px; }
/* scoreboard */
.kx.xb{ display:grid; grid-template-columns:1fr 280px 1fr; border-radius:12px 12px 0 0; overflow:hidden; min-height:176px; }
.kx .xb-s{ display:flex; align-items:flex-end; gap:16px; padding:16px 20px; overflow:hidden; min-width:0; }
.kx .xb-s.me{ background:var(--royal); justify-content:flex-end; } .kx .xb-s.op{ background:var(--panel); box-shadow:inset 0 0 0 1px var(--line); }
.kx .xb-ph{ height:190px; width:auto; max-width:none; aspect-ratio:350 / 254; object-fit:cover !important; object-position:center bottom !important;
  filter:grayscale(1) contrast(1.2); margin-bottom:-24px; flex:none; }
.kx .xb-s.me .xb-ph{ mix-blend-mode:multiply; }
/* manager duotones on the cover, fight-poster style: each photo is a square
   the full height of its band at the outer edge (sized by height, so a wide
   screen never zooms into a slice of the face), the two face each other (theirs is
   mirrored) and fade out before the score; VS sits on the seam */
.kx .xb-s.fight{ position:relative; }
.kx .xb-s .xb-ph.xb-mg{ position:absolute; top:0; bottom:0; height:100%; width:auto; max-width:62%; aspect-ratio:1 / 1; margin:0;
  object-fit:cover !important; object-position:center 20% !important; filter:none; mix-blend-mode:normal; opacity:1; z-index:0;
  -webkit-mask-image:linear-gradient(to right,#000 72%,transparent 100%); mask-image:linear-gradient(to right,#000 72%,transparent 100%); }
.kx .xb-s.me .xb-ph.xb-mg{ left:0; }
/* .op.xb-mg beats the player photo's radial vignette (.kx .xb-s.op .xb-ph, same weight, later) */
.kx .xb-s.op .xb-ph.xb-mg{ right:0; left:auto; transform:scaleX(-1); opacity:.92;
  -webkit-mask-image:linear-gradient(to right,#000 72%,transparent 100%); mask-image:linear-gradient(to right,#000 72%,transparent 100%); }
.kx .xb-s.fight .xb-t{ position:relative; z-index:1; }
.kx .xb-vs{ display:inline-block; font-family:var(--font-display); font-weight:600; font-size:20px; line-height:1;
  color:var(--accent-ink); background:var(--gold); padding:4px 12px; border-radius:6px; transform:skewX(-8deg); margin-bottom:8px;
  }
@media (max-width:760px){
  /* the halves touch on a phone: VS moves onto their seam, photos dim under the score */
  .kx.xb{ position:relative; }
  .kx .xb-vs{ display:none; }  /* the seam says it, and VS sat on the two names */
  .kx .xb-s .xb-ph.xb-mg{ max-width:78%; opacity:.55; }
  .kx .xb-s.op .xb-ph.xb-mg{ opacity:.5; }
}
.kx .xb-s.op .xb-ph{ opacity:.6; -webkit-mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%);
  mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%); }
.kx .xb-t{ min-width:0; } .kx .xb-t b{ white-space:nowrap; } .kx .xb-t i{ display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .xb-t span{ display:block; font-size:12px; font-weight:600; color:var(--on-royal) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .xb-s.op .xb-t span{ color:var(--muted) !important; }
.kx .xb-t b{ display:block; font-family:var(--font-poster); font-weight:400; font-size:88px; line-height:.98; color:var(--ink); }
.kx .xb-s.op .xb-t b{ color:var(--muted); }
.kx .xb-t i{ font-style:normal; font-size:12px; color:var(--on-royal); } .kx .xb-s.op .xb-t i{ color:var(--muted); }
.kx .xb-m{ background:var(--bg); box-shadow:inset 0 1px 0 var(--line), inset 0 -1px 0 var(--line); display:flex; flex-direction:column;
  align-items:center; justify-content:center; padding:12px; }
[data-testid="stMarkdownContainer"] .kx .xb-k{ font-size:12px; line-height:1.4; text-align:center; text-wrap:balance; color:var(--muted) !important; display:block; }
.kx .xb-m b{ font-family:var(--font-poster); font-weight:400; font-size:88px; line-height:1; color:var(--gold); }
.kx .xb-m sup{ font-size:28px; }
.kx .xb-m em{ font-style:normal; font-size:16px; color:var(--muted); }
.kx .xb-bar{ width:80%; height:6px; background:var(--line); border-radius:6px; margin-top:12px; overflow:hidden; }
.kx .xb-bar i{ display:block; height:100%; background:var(--gold); }
.kx.xb-tiles{ display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--line); border:1px solid var(--line); border-top:0;
  border-radius:0 0 12px 12px; overflow:hidden; margin-bottom:12px; }
.kx.xb-tiles div{ background:var(--panel); padding:12px 16px; min-width:0; }
[data-testid="stMarkdownContainer"] .kx.xb-tiles span{ display:block; font-size:12px; color:var(--dim) !important; }
.kx.xb-tiles b{ display:block; font-family:var(--font-display); font-weight:600; font-size:28px; color:var(--ink); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx.xb-tiles b.amber{ color:var(--gold); }
.kx.xb-tiles i{ font-style:normal; font-size:12px; color:var(--muted); }
/* Game of the Week (app._render_gotw): both managers in gold, facing off, the
   stakes as the cover number; then the tale of the tape and who it moves.
   Spans need the stMarkdownContainer prefix + !important to beat the ink reset. */
.kx.gw{ display:grid; grid-template-columns:1fr 280px 1fr; min-height:200px; border-radius:12px 12px 0 0; overflow:hidden;
  background:var(--panel);
  box-shadow:inset 0 0 0 1px var(--line); }
.kx .gw-s{ position:relative; overflow:hidden; display:flex; align-items:center; padding:0 24px; min-width:0; }
.kx .gw-s.l{ justify-content:flex-end; text-align:right; }
.kx .gw-ph{ position:absolute; top:0; bottom:0; height:100%; width:auto; max-width:62%; aspect-ratio:1 / 1; object-fit:cover !important;
  object-position:center 20% !important; z-index:0; -webkit-mask-image:linear-gradient(to right,#000 72%,transparent);
  mask-image:linear-gradient(to right,#000 72%,transparent); }
.kx .gw-s.l .gw-ph{ left:0; } .kx .gw-s.r .gw-ph{ right:0; transform:scaleX(-1); }
.kx .gw-t{ position:relative; z-index:1; min-width:0; }
[data-testid="stMarkdownContainer"] .kx .gw-t span{ display:block; font-size:12px; font-weight:600; color:var(--gold) !important;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .gw-t b{ display:block; font-family:var(--font-poster); font-weight:400; font-size:64px; line-height:1; color:var(--ink); }
.kx .gw-t i{ display:block; font-style:normal; font-size:12px; color:var(--muted); }
.kx .gw-t em{ font-style:normal; font-weight:600; } .kx .gw-t em.up{ color:var(--teal); } .kx .gw-t em.dn{ color:var(--red); }
.kx .gw-m{ display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:12px; }
[data-testid="stMarkdownContainer"] .kx .gw-k{ font-size:12px; color:var(--muted) !important; ; display:block; }
[data-testid="stMarkdownContainer"] .kx .gw-vs{ font-family:var(--font-display); font-weight:600; font-size:16px; line-height:1; color:var(--accent-ink) !important;
  background:var(--gold); padding:4px 12px; border-radius:6px; transform:skewX(-8deg); margin:8px 0 2px; }
.kx .gw-m b{ font-family:var(--font-poster); font-weight:400; font-size:88px; line-height:1; color:var(--gold); }
.kx .gw-m em{ font-style:normal; font-size:14px; color:var(--muted); }
[data-testid="stMarkdownContainer"] .kx .gw-sub{ font-size:12px; color:var(--muted) !important; margin-top:4px; }
.kx.gw-tiles .amber{ color:var(--gold); }
.gw-cols{ margin-top:16px; }
/* tale of the tape */
.kx.gw-tape, .kx.gw-ride{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.kx .gw-th{ display:grid; grid-template-columns:auto 1fr 1fr auto; gap:12px; align-items:center; margin-bottom:8px; }
.kx .gw-th b{ display:block; font-family:var(--font-display); font-weight:600; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .gw-th span{ font-size:12px; color:var(--muted) !important; } .kx .gw-th .r{ text-align:right; } .kx .gw-th > div{ min-width:0; }
.kx .gw-tp{ display:grid; grid-template-columns:minmax(0,1fr) 52px 120px 52px minmax(0,1fr); gap:8px; align-items:center; padding:8px 0; border-top:1px solid var(--line); }
.kx .gw-n{ font-size:13px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .gw-n.r{ text-align:right; }
[data-testid="stMarkdownContainer"] .kx .gw-n span{ margin-left:4px; font-size:12px; font-weight:500; color:var(--muted) !important; }
.kx .gw-p{ font-family:var(--font-display); font-weight:600; font-size:20px; text-align:center; color:var(--muted); }
.kx .gw-p.w{ color:var(--ink); }
.kx .gw-key{ margin-top:8px; font-size:12px; color:var(--muted); } .kx .gw-key i{ color:var(--ink); }
.kx .gw-e{ display:grid; grid-template-columns:1fr 36px 1fr; align-items:center; }
[data-testid="stMarkdownContainer"] .kx .gw-e span{ text-align:center; font-size:12px; color:var(--gold) !important; }
.kx .gw-h{ height:6px; background:rgba(255,255,255,.06); border-radius:6px; overflow:hidden; display:flex; } .kx .gw-h.l{ justify-content:flex-end; }
.kx .gw-h i{ display:block; height:100%; background:var(--bar); }
.kx .gw-note{ margin-top:12px; background:rgba(212,177,94,.08); border:1px solid var(--line); border-radius:8px; padding:8px 12px;
  font-size:12px; line-height:1.5; color:var(--ink); } .kx .gw-note b{ color:var(--gold); }
i.mf.gw-f{ width:40px; height:40px; border-color:var(--gold); }
/* what's riding on it */
.kx .gw-leg{ display:flex; gap:16px; flex-wrap:wrap; margin-bottom:8px; }
[data-testid="stMarkdownContainer"] .kx .gw-leg span{ font-size:12px; color:var(--muted) !important; } [data-testid="stMarkdownContainer"] .kx .gw-leg span.dim{ opacity:.7; }
.kx .gw-leg .gw-dot{ position:static; display:inline-block; transform:none; margin-right:8px; vertical-align:-2px; }
.kx .gw-rd{ display:grid; grid-template-columns:34px 70px 1fr 84px; gap:12px; align-items:center; padding:8px 0; border-top:1px solid var(--line); }
.kx .gw-rd b{ font-family:var(--font-display); font-weight:600; font-size:14px; }
.kx .gw-tr{ position:relative; height:10px; border-radius:6px; background:rgba(255,255,255,.06); }
.kx .gw-tr::after{ content:""; position:absolute; left:50%; top:-4px; bottom:-4px; width:1px; background:rgba(255,255,255,.16); }
.kx .gw-band{ position:absolute; top:0; bottom:0; background:rgba(212,177,94,.25); border-radius:6px; }
.kx .gw-dot{ position:absolute; top:50%; width:14px; height:14px; border-radius:50%; transform:translate(-50%,-50%); border:2px solid var(--bg); }
.kx .gw-dot.a{ background:var(--blue); } .kx .gw-dot.b{ background:var(--gold); }
[data-testid="stMarkdownContainer"] .kx .gw-nums{ font-size:12px; text-align:right; } .kx .gw-nums em{ font-style:normal; font-weight:600; }
.kx .gw-nums em.a{ color:var(--blue); } .kx .gw-nums em.b{ color:var(--gold); }
/* Home: link through to Matchup; one-line risk note with the long version in a tooltip */
[data-testid="stMarkdownContainer"] a.to-matchup{ display:inline-block; margin-top:12px; font-size:13px; font-weight:600;
  color:var(--gold) !important; text-decoration:none; }
[data-testid="stMarkdownContainer"] a.to-matchup:hover{ text-decoration:underline; }
.risk-line{ margin-top:4px; font-size:12px; color:var(--muted); }
[data-testid="stMarkdownContainer"] .risk-tip{ color:var(--muted) !important; cursor:help; border-bottom:1px dotted var(--dim); }
.risk-tip b{ color:var(--gold); font-weight:600; }
/* pre-season pages once the draft is done */
.ls-note{ background:rgba(212,177,94,.08); border:1px solid var(--line); border-radius:8px; padding:8px 12px;
  font-size:13px; line-height:1.5; margin:0 0 12px; color:var(--ink); }
.ls-note b{ color:var(--gold); }
/* your rooting card (Home) */
.kx.rc{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; margin:16px 0 4px; }
.kx .rc-h{ display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; margin-bottom:12px; }
[data-testid="stMarkdownContainer"] .kx .rc-h span{ font-size:12px; font-weight:600; color:var(--gold) !important; }
.kx .rc-h b{ font-family:var(--font-display); font-weight:600; font-size:28px; line-height:1; color:var(--gold); }
.kx .rc-h em{ font-style:normal; font-size:12px; color:var(--muted); }
.kx .rc-row{ display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:8px; }
.kx .rc-c{ display:flex; align-items:center; gap:12px; background:rgba(255,255,255,.03); border:1px solid var(--line); border-radius:8px; padding:8px 12px; min-width:0; }
.kx .rc-c > div{ min-width:0; } .kx .rc-c b{ display:block; font-family:var(--font-display); font-weight:600; font-size:14px; }
.kx .rc-c b i{ font-style:normal; color:var(--gold); }
[data-testid="stMarkdownContainer"] .kx .rc-c span{ display:block; font-size:12px; color:var(--muted) !important; }
.kx .rc-c em{ font-style:normal; font-size:12px; font-weight:600; } .kx .rc-c em.up{ color:var(--teal); } .kx .rc-c em.dn{ color:var(--red); }
/* week in review (Home) */
.kx.wr{ grid-template-columns:repeat(var(--wr-cols,4),1fr); border-radius:12px; border-top:1px solid var(--line); overflow:hidden; }
.kx.wr b{ font-size:20px; }
.kx.wr-bench{ margin-top:12px; background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.kx .wr-b{ display:grid; grid-template-columns:34px 80px 1fr 52px; gap:12px; align-items:center; padding:4px 0; }
.kx .wr-b b{ font-family:var(--font-display); font-weight:600; font-size:14px; }
.kx .wr-bar{ height:7px; background:rgba(255,255,255,.06); border-radius:6px; overflow:hidden; }
.kx .wr-bar i{ display:block; height:100%; background:var(--bar); }
.kx .wr-b em{ font-style:normal; font-weight:600; font-family:var(--font-display); font-size:16px; text-align:right; color:var(--ink); }
/* the Grid hero (app._render_grid_hero), found by the marker in its srcdoc: shorter on a phone */
@media (max-width:760px){ iframe[srcdoc*="kreeper-grid-hero"]{ height:300px !important; }
  /* Streamlit sizes the container itself (no stylesheet rule to beat), so cap it */
  [data-testid="stElementContainer"]:has(> iframe[srcdoc*="kreeper-grid-hero"]){ max-height:300px; overflow:hidden; } }
/* the playoff Bracket Grid (kreeper/static/grid_playoffs.html) needs more room on a phone: its camera takes sit in a row under the 3D view */
@media (max-width:760px){ iframe[srcdoc*="kreeper-grid-hero"][srcdoc*="kreeper-po-grid"]{ height:600px !important; }
  [data-testid="stElementContainer"]:has(> iframe[srcdoc*="kreeper-po-grid"]){ max-height:600px; } }
@media (max-width:760px){ .kx.wr{ grid-template-columns:repeat(2,1fr); } .kx .rc-row{ grid-template-columns:repeat(2,minmax(0,1fr)); } .kx .wr-b{ grid-template-columns:30px 70px 1fr 46px; } }
/* ---- motion ---- */
/* the matchup covers slide in once per page load (app._intro adds .in) */
.kx.gw.in .gw-s.l, .kx.xb.in .xb-s.me{ animation:kx-inL var(--slow) var(--ease) both; }
.kx.gw.in .gw-s.r, .kx.xb.in .xb-s.op{ animation:kx-inR var(--slow) var(--ease) both; }
@keyframes kx-inL{ from{ transform:translateX(-24px); opacity:0; } }
@keyframes kx-inR{ from{ transform:translateX(24px); opacity:0; } }
/* split-flap scores on Live (app._flap); spans need the container prefix to beat .mm-s span */
[data-testid="stMarkdownContainer"] .kx .fl{ display:inline-flex !important; gap:.05em; vertical-align:top; font-size:inherit !important;
  color:inherit !important; text-transform:none !important; overflow:visible !important; }
[data-testid="stMarkdownContainer"] .kx .fl span{ display:block !important; font-size:inherit !important; color:inherit !important;
  text-transform:none !important; white-space:nowrap; }
[data-testid="stMarkdownContainer"] .kx .fl span.fd{ position:relative; display:inline-block !important; width:.54em; height:1.08em; line-height:1.08em; text-align:center;
  overflow:visible !important; perspective:3em; }
[data-testid="stMarkdownContainer"] .kx .fl span.fd.pt{ width:.26em; }
.kx .fd.s{ background:#1a1a1f linear-gradient(transparent calc(50% - .5px),#000 calc(50% - .5px),#000 calc(50% + .5px),transparent calc(50% + .5px)); border-radius:.08em; }
.kx .fd.pt.s{ background:none; }
[data-testid="stMarkdownContainer"] .kx .fd > span{ position:absolute !important; left:0; right:0; height:50%; overflow:hidden !important; background:#1a1a1f; }
[data-testid="stMarkdownContainer"] .kx .fd > span > span{ position:absolute; left:0; right:0; height:1.08em; }
[data-testid="stMarkdownContainer"] .kx .fd .t, [data-testid="stMarkdownContainer"] .kx .fd .ft{ top:0; border-radius:.08em .08em 0 0; } [data-testid="stMarkdownContainer"] .kx .fd .t > span, [data-testid="stMarkdownContainer"] .kx .fd .ft > span{ top:0; }
[data-testid="stMarkdownContainer"] .kx .fd .b, [data-testid="stMarkdownContainer"] .kx .fd .fb{ bottom:0; border-radius:0 0 .08em .08em; } [data-testid="stMarkdownContainer"] .kx .fd .b > span, [data-testid="stMarkdownContainer"] .kx .fd .fb > span{ bottom:0; }
[data-testid="stMarkdownContainer"] .kx .fd .t{ border-bottom:1px solid #000; }
[data-testid="stMarkdownContainer"] .kx .fd .ft{ z-index:2; transform-origin:bottom; backface-visibility:hidden; animation:kx-ft .3s ease-in forwards; }
[data-testid="stMarkdownContainer"] .kx .fd .fb{ z-index:2; transform-origin:top; transform:rotateX(90deg); animation:kx-fb .3s .3s ease-out forwards; }
@keyframes kx-ft{ to{ transform:rotateX(-90deg); } } @keyframes kx-fb{ to{ transform:rotateX(0); } }
/* royal tiles only on YOUR half (.a) of your card; the opponent's half is black */
.kx .mm.me .mm-s.a .fd.s, [data-testid="stMarkdownContainer"] .kx .mm.me .mm-s.a .fd > span{ background-color:#183f80; }
.kx .fl-d{ display:inline-block; vertical-align:top; margin-left:8px; font-family:var(--font-body); font-style:normal; font-size:12px; font-weight:600;
  color:var(--teal); animation:kx-gain 2.4s ease-out both; }
@keyframes kx-gain{ 0%{ opacity:0; transform:translateY(6px); } 15%,70%{ opacity:1; transform:none; } 100%{ opacity:0; } }
/* manager cards: a tap, Enter or Space flips one (app._MOTION_JS) */
.kx.mcards{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:16px; }
.kx .mcard{ perspective:900px; height:392px; cursor:pointer; outline:none; }
.kx .mcard:focus-visible .mc-f, .kx .mcard:focus-visible .mc-b{ box-shadow:0 0 0 2px var(--gold); }
.kx .mc-in{ position:relative; width:100%; height:100%; transform-style:preserve-3d; transition:transform var(--slow) var(--ease); }
.kx .mcard.on .mc-in{ transform:rotateY(180deg); }
.kx .mc-f, .kx .mc-b{ position:absolute; inset:0; border-radius:12px; overflow:hidden; backface-visibility:hidden; -webkit-backface-visibility:hidden;
  border:1px solid var(--line); background:var(--panel); }
.kx .mcard.me .mc-f, .kx .mcard.me .mc-b{ border-color:var(--gold); box-shadow:0 0 0 1px var(--gold); }
.kx .mc-f img{ display:block; width:100%; height:calc(100% - 72px); object-fit:cover !important; }
.kx .mc-ini{ display:flex; align-items:center; justify-content:center; height:72%; font-family:var(--font-display); font-style:normal; font-weight:600;
  font-size:64px; color:rgba(255,255,255,.75); background:var(--royal); }
.kx .mc-rk{ position:absolute; top:8px; left:8px; font-family:var(--font-display); font-style:normal; font-weight:600; font-size:13px;
  color:var(--ink); background:var(--bg); padding:2px 8px; border-radius:6px; }
.kx .mc-ft{ padding:12px; }
.kx .mc-ft b{ display:block; font-family:var(--font-display); font-weight:600; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .mc-ft small{ font-size:12px; color:var(--muted); }
.kx .mc-b{ transform:rotateY(180deg); padding:12px 16px; display:flex; flex-direction:column; gap:4px; background:var(--panel2); }
.kx .mcard{ border-radius:12px; }
.kx .mc-h{ flex:none; font-family:var(--font-display); font-weight:600; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .mc-row{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; border-bottom:1px solid rgba(255,255,255,.12); padding-bottom:4px; }
.kx .mc-row small{ font-size:12px; color:var(--on-royal); } .kx .mc-row b{ font-family:var(--font-display); font-weight:600; font-size:16px; color:var(--gold); text-align:right; }
.kx .mc-note{ margin-top:auto; font-size:12px; color:var(--on-royal); }
@media (max-width:760px){ .kx.mcards{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; } .kx .mcard{ height:250px; }
  .kx .mc-row b{ font-size:14px; } .kx .mc-row small{ font-size:12px; } }
@media (prefers-reduced-motion: reduce){
  .kx.gw.in *, .kx.xb.in *, .kx .fd .ft, .kx .fd .fb, .kx .fl-d{ animation:none !important; }
  [data-testid="stMarkdownContainer"] .kx .fd .ft{ display:none !important; } [data-testid="stMarkdownContainer"] .kx .fd .fb{ transform:none !important; }
  .kx .mc-in{ transition:none; }
}
/* Around the League as a stakes ladder */
.kx.gw-ladder{ display:flex; flex-direction:column; gap:8px; }
.kx .gw-lr{ display:grid; grid-template-columns:minmax(0,1fr) 220px minmax(0,1fr) 150px; gap:16px; align-items:center;
  background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.kx .gw-lr.hot{ border-color:var(--gold); }
.kx .gw-lt{ display:flex; align-items:center; gap:12px; min-width:0; } .kx .gw-lt.r{ justify-content:flex-end; text-align:right; }
.kx .gw-lt > div{ min-width:0; } .kx .gw-lt b{ display:block; font-size:13px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .gw-lt b.w{ color:var(--teal); }
[data-testid="stMarkdownContainer"] .kx .gw-lt span{ display:block; font-size:12px; color:var(--muted) !important; }
.kx .gw-mid{ text-align:center; min-width:0; }
.kx .gw-sc{ display:flex; justify-content:center; align-items:baseline; gap:8px; }
.kx .gw-sc b{ font-family:var(--font-display); font-weight:600; font-size:20px; } .kx .gw-sc i{ font-style:normal; color:var(--muted); }
[data-testid="stMarkdownContainer"] .kx .gw-mid > span{ display:block; font-size:12px; color:var(--muted) !important; margin-top:2px; }
.kx .gw-meter{ height:6px; border-radius:6px; background:rgba(255,255,255,.08); overflow:hidden; margin-top:8px; }
.kx .gw-meter i{ display:block; height:100%; background:var(--bar); }
.kx .gw-tag{ display:inline-block; margin-top:4px; font-style:normal; font-size:12px; font-weight:600;
  background:var(--gold); color:var(--accent-ink); padding:2px 8px; border-radius:6px; }
[data-testid="stMarkdownContainer"] .kx .gw-root{ font-size:12px; color:var(--muted) !important; text-align:right; } .kx .gw-root b{ color:var(--gold); }
[data-testid="stMarkdownContainer"] .kx .gw-root.you{ color:var(--teal) !important; }
@media (max-width:760px){
  .kx.gw{ grid-template-columns:1fr 1fr; min-height:0; }
  .kx .gw-m{ grid-column:1 / -1; grid-row:2; padding:8px 0 16px; } .kx .gw-m b{ font-size:64px; }
  /* a phone half is ~170px: the old poster look (face from the outer edge),
     but the face only fills the top of the half and fades out, and the name
     and odds sit below it, so no text lands on a face */
  .kx .gw-s{ min-height:196px; align-items:flex-end; padding:0 8px 8px; }
  .kx .gw-s .gw-ph{ top:0; bottom:auto; height:118px; max-width:none; opacity:.9;
    -webkit-mask-image:linear-gradient(to top,transparent 0,#000 35%); mask-image:linear-gradient(to top,transparent 0,#000 35%); }
  .kx .gw-t b{ font-size:40px; } .kx .gw-t i{ font-size:12px; line-height:1.35; }
  [data-testid="stMarkdownContainer"] .kx .gw-t span{ font-size:12px; white-space:normal; }
  .kx .gw-tp{ grid-template-columns:minmax(0,1fr) 44px 44px minmax(0,1fr); row-gap:4px; } .kx .gw-e{ grid-column:1 / -1; order:5; }
  .kx .gw-n{ white-space:normal; } [data-testid="stMarkdownContainer"] .kx .gw-n span{ display:block; margin:0; }
  .kx .gw-rd{ grid-template-columns:34px 1fr 80px; } .kx .gw-tr{ grid-column:1 / -1; order:5; }
  .kx .gw-lr{ grid-template-columns:minmax(0,1fr) minmax(0,1fr); row-gap:8px; } .kx .gw-mid{ grid-column:1 / -1; grid-row:2; }
  [data-testid="stMarkdownContainer"] .kx .gw-root{ grid-column:1 / -1; text-align:center; }
}
/* the lineup as one list */
.kx.xl-wrap{ display:block; }
.kx .xl{ display:grid; grid-template-columns:42px 34px minmax(0,1fr) minmax(50px,140px) 64px 48px; gap:12px; align-items:center;
  padding:8px 8px; border-bottom:1px solid var(--line); }
.kx .xl.swap{ background:var(--royal); border-radius:8px; border:0; margin:4px 0; }
[data-testid="stMarkdownContainer"] .kx .xl-s{ font-size:12px; color:var(--dim) !important; }
.kx .xl-f{ width:34px; height:34px; border-radius:50%; object-fit:cover !important; object-position:top !important; background:var(--panel2); filter:grayscale(1); }
.kx .xl-n{ min-width:0; } .kx .xl-n b{ display:block; font-family:var(--font-display); font-weight:500; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .xl-n i{ display:block; font-style:normal; font-size:12px; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .xl.swap .xl-n i{ color:var(--on-royal); }
.kx .xl-b{ height:8px; background:var(--panel2); border-radius:6px; overflow:hidden; }
.kx .xl-b i{ display:block; height:100%; background:var(--bar); }
.kx .mm.me .mm-m b{ color:var(--gold); }
.kx .mm.me .mm-bar i, .kx .lt.me .lt-b i{ background:var(--gold); }
.kx .xl.swap .xl-b{ background:rgba(0,0,0,.3); } .kx .xl.swap .xl-b i{ background:var(--gold); }
.kx .xl-r{ text-align:center; }
.kx .xl-p{ font-family:var(--font-display); font-weight:600; font-size:20px; text-align:right; color:var(--ink); }
/* standings as a ranked list */
.kx .sr{ display:grid; grid-template-columns:36px minmax(0,1.3fr) minmax(0,1.6fr) 56px; gap:12px; align-items:center; padding:8px 12px;
  border-bottom:1px solid var(--line); }
.kx .sr.me{ background:var(--gold-soft); border-radius:8px; }
.kx .sr-n{ font-weight:600; font-family:var(--font-display); font-size:28px; color:var(--dim); } .kx .sr.me .sr-n{ color:var(--gold); }
.kx .sr-t{ min-width:0; } .kx .sr-t b{ display:block; font-family:var(--font-display); font-weight:500; font-size:14px; }
[data-testid="stMarkdownContainer"] .kx .sr-t span{ font-size:12px; color:var(--dim) !important; }
.kx .sr-b{ position:relative; height:8px; margin-right:48px; background:var(--panel2); border-radius:6px; }
.kx .sr-b i{ position:absolute; left:0; top:0; bottom:0; background:var(--bar); border-radius:6px; } .kx .sr.me .sr-b i{ background:var(--gold); }
.kx .sr-b em{ position:absolute; left:calc(100% + 12px); top:50%; transform:translateY(-50%); font-style:normal; font-size:13px; color:var(--ink); }
[data-testid="stMarkdownContainer"] .kx .sr-k{ font-size:12px; text-align:center; padding:4px 0; border-radius:6px;
  border:1px solid var(--line); color:var(--dim) !important; }
[data-testid="stMarkdownContainer"] .kx .sr-k.w{ color:var(--ink) !important; }
.kx .sr-cut{ border-top:2px solid var(--gold); margin:4px 0; padding-top:4px; }
[data-testid="stMarkdownContainer"] .kx .sr-cut span{ font-size:12px; color:var(--muted) !important; }
/* the to-do list: quiet, the first that needs you on royal */
.todo{ --c:var(--muted); } .todo.bad{ --c:var(--gold); } .todo.good{ --c:var(--muted); }
.todo .tv b{ font-family:var(--font-display) !important; font-weight:600; font-size:28px; color:var(--ink) !important; }
.todo.hot{ background:var(--royal) !important; border-color:var(--royal) !important; --c:var(--ink); }
.todo.hot, .todo.hot div > span, .todo.hot .tv i{ color:var(--on-royal) !important; }
/* the keeper tray: black-and-white portraits, gold rounds */
.ktray .kt{ background:var(--panel); border:0; border-radius:6px; padding:0 0 12px; overflow:hidden; box-shadow:inset 0 -3px 0 var(--royal-hi); }
.ktray .kt i{ padding-top:8px; }
/* the thumbs are 350x254: keep that shape (capped) so a wide tile shows the face, not a crop of the forehead */
.ktray .kt .kh-img{ width:100%; height:auto; aspect-ratio:350 / 254; max-height:190px; border-radius:0; object-fit:cover; object-position:center top; filter:grayscale(1); margin:0 0 8px; }
.ktray .kt b{ font-size:14px; }
.ktray .kt.empty{ box-shadow:none; }
@media (max-width:1100px){
  /* the hub's content column is narrow: the photo sits BEHIND the score */
  .kx.xb{ grid-template-columns:1fr 220px 1fr; }
  .kx .xb-s{ position:relative; min-height:176px; }
  .kx .xb-ph{ position:absolute; bottom:0; height:150px; margin:0; z-index:0; }
  .kx .xb-s.me .xb-ph{ left:-10px; } .kx .xb-s.op .xb-ph{ right:-10px; opacity:.45; }
  .kx .xb-t{ position:relative; z-index:1; } .kx .xb-s.me .xb-t{ text-align:right; }
  .kx .xb-t b{ font-size:64px; } .kx .xb-m b{ font-size:64px; }
}
@media (max-width:760px){
  .kx.bh.has-grid{ grid-template-columns:1fr; } .kx .bh-l{ column-gap:16px; padding:12px 16px; }
  .kx .bh-n{ font-size:40px; } .kx .bh-l em{ font-size:14px; }
  .kx .bh-grid{ grid-template-columns:repeat(2,minmax(0,1fr)); } .kx .bh-grid div{ padding:8px 16px; border-top:1px solid var(--line); }
  .kx .bh-grid div:nth-child(odd){ border-left:0; }
  .kx .bh-duo{ right:0; height:72px; } .kx.bh:has(.bh-duo) .bh-l{ padding-right:104px; }
  .kx.xb{ grid-template-columns:1fr 1fr; min-height:0; }
  .kx .xb-m{ grid-column:1 / -1; grid-row:2; flex-direction:row; flex-wrap:wrap; gap:4px 8px; padding:8px 12px; }
  .kx .xb-m b{ font-size:40px; } .kx .xb-bar{ width:100%; }
  .kx .xb-s{ position:relative; padding:8px 12px; min-height:118px; }
  .kx .xb-ph{ position:absolute; bottom:0; height:104px; margin:0; z-index:0; } .kx .xb-s.me .xb-ph{ left:-14px; } .kx .xb-s.op .xb-ph{ right:-14px; opacity:.4; }
  .kx .xb-t{ position:relative; z-index:1; } .kx .xb-s.me .xb-t{ text-align:right; } .kx .xb-t b{ font-size:40px; white-space:nowrap; }
  .kx.xb-tiles{ grid-template-columns:repeat(2,1fr); } .kx.xb-tiles b{ font-size:20px; }
  .kx .xl{ grid-template-columns:34px 30px minmax(0,1fr) 56px 40px; gap:4px; } .kx .xl-b{ display:none; }
  .kx .sr{ grid-template-columns:24px minmax(0,1fr) 48px; gap:8px; } .kx .sr-b{ display:none; }
  .kx .sr-tag{ display:table; margin:2px 0; }
}

/* ==== the rest of the in-season pages (Live, Trades, Playoffs, FAAB, Lottery, Record Book) */
.kx .mm{ display:grid; grid-template-columns:1fr 150px 1fr; border-radius:12px; overflow:hidden; margin-bottom:8px; min-height:84px; box-shadow:inset 0 0 0 1px var(--line); }
.kx .mm-s{ display:flex; align-items:center; gap:12px; padding:8px 16px; background:var(--panel); min-width:0; }
.kx .mm-s.b{ justify-content:flex-end; text-align:right; } .kx .mm.me .mm-s.a{ background:var(--royal); }
.kx .mm-s > div{ min-width:0; }
.kx .mm-f{ width:52px; height:52px; border-radius:50%; object-fit:cover !important; object-position:top !important; filter:grayscale(1); background:var(--panel2); flex:none; }
[data-testid="stMarkdownContainer"] .kx .mm-s > div > span{ display:block; font-size:12px; font-weight:600; color:var(--muted) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .mm.me .mm-s.a > div > span{ color:var(--on-royal) !important; }
.kx .mm-s b{ display:block; font-family:var(--font-display); font-weight:600; font-size:40px; line-height:1; color:var(--ink); }
.kx .mm-s i{ font-style:normal; font-size:12px; color:var(--muted); } .kx .mm.me .mm-s.a i{ color:var(--on-royal); }
.kx .mm-m{ background:var(--bg); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:4px; }
.kx .mm-m b{ font-family:var(--font-display); font-weight:600; font-size:28px; color:var(--ink); line-height:1; } .kx .mm-m sup{ font-size:13px; }
.kx .mm-bar{ width:70%; height:4px; background:var(--line); border-radius:8px; overflow:hidden; } .kx .mm-bar i{ display:block; height:100%; background:var(--bar); }
.kx .khs{ display:grid; grid-template-columns:40px 200px 48px 200px 48px 200px; justify-content:center; gap:8px; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); }
.kx .hn{ font-size:13px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .hn:not(.r){ text-align:right; } :is(.kx .hn, .kx .mm-s span) s{ display:none; text-decoration:none; } :is(.kx .hn, .kx .mm-s span) u{ text-decoration:none; }
.kx .hp{ font-family:var(--font-display); font-weight:600; font-size:20px; text-align:center; color:var(--dim); } .kx .hp.win{ color:var(--ink); }
.kx .hp.pj{ color:var(--muted); } .kx .hp.zero{ color:var(--gold); }
.kx .he{ display:grid; grid-template-columns:1fr 46px 1fr; align-items:center; gap:4px; }
[data-testid="stMarkdownContainer"] .kx .he span{ font-size:12px; text-align:center; color:var(--muted) !important; }
.kx .hh{ height:8px; background:var(--panel2); border-radius:6px; display:flex; overflow:hidden; } .kx .hh.l{ justify-content:flex-end; }
.kx .hh.l i{ background:var(--gold); display:block; } .kx .hh.r i{ background:var(--bar); display:block; }
.kx.tcs{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; margin-top:16px; }
@media (max-width:900px){ .kx.tcs{ grid-template-columns:minmax(0,1fr); } }
.kx .tc{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.kx .tc-h{ display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; } .kx .tc-h b{ font-family:var(--font-display); font-weight:500; font-size:16px; }
[data-testid="stMarkdownContainer"] .kx .tc-h span{ font-size:12px; color:var(--dim) !important; }
.kx .tc-h em{ margin-left:auto; font-style:normal; font-size:12px; color:var(--dim); }
.kx .tc-c{ display:grid; grid-template-columns:minmax(0,1fr) 20px minmax(0,1fr); gap:12px; align-items:start; margin-top:12px; }
.kx .tc-x{ text-align:center; font-size:16px; color:var(--muted); padding-top:28px; }
[data-testid="stMarkdownContainer"] .kx .tl{ display:block; font-size:12px; color:var(--dim) !important; margin-bottom:8px; }
[data-testid="stMarkdownContainer"] .kx .ktp{ vertical-align:middle; min-height:36px; box-sizing:border-box; display:inline-flex; align-items:center; gap:8px; background:var(--panel); border:1px solid var(--line); border-radius:6px;
  padding:4px 12px 4px 4px; margin:0 8px 8px 0; font-size:12px; font-weight:600; color:var(--ink) !important; }
.kx .ktp-f{ width:28px; height:28px; border-radius:50%; object-fit:cover !important; object-position:top !important; filter:grayscale(1); background:var(--panel2); }
[data-testid="stMarkdownContainer"] .kx .ktp.pk{ padding:4px 12px; color:var(--ink) !important; background:var(--panel2); font-size:12px; }
.kx .mk{ display:grid; grid-template-columns:34px minmax(0,1.3fr) 1fr 50px; gap:12px; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); }
.kx .mk-n b{ display:block; font-family:var(--font-display); font-weight:500; font-size:14px; }
[data-testid="stMarkdownContainer"] .kx .mk-n span{ font-size:12px; color:var(--dim) !important; }
.kx .mk-b{ height:8px; background:var(--panel2); border-radius:6px; overflow:hidden; } .kx .mk-b i{ display:block; height:100%; background:var(--bar); }
.kx .mk-b i.neg{ display:none; }
.kx .mk em{ font-style:normal; font-weight:600; font-family:var(--font-display); font-size:20px; color:var(--ink); text-align:right; } .kx .mk em.neg{ color:var(--dim); }
.kx .sp{ display:grid; grid-template-columns:minmax(0,150px) 1fr 50px 200px; gap:12px; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); }
.kx .sp b{ font-family:var(--font-display); font-weight:500; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .sp.me b{ color:var(--gold); }
.kx .sp-b{ height:8px; background:var(--panel2); border-radius:6px; display:flex; overflow:hidden; }
.kx .sp-b i.live{ background:var(--bar); } .kx .sp.me .sp-b i.live{ background:var(--gold); } .kx .sp-b i.dead{ background:var(--bar-dim); }
.kx .sp em{ font-style:normal; font-weight:600; font-family:var(--font-display); font-size:20px; text-align:right; color:var(--ink); }
[data-testid="stMarkdownContainer"] .kx .sp span{ font-size:12px; color:var(--dim) !important; }
.kx .lt{ display:grid; grid-template-columns:36px minmax(0,1fr) 1.6fr 64px; gap:12px; align-items:center; padding:8px 12px; border-bottom:1px solid var(--line); }
.kx .lt.me{ background:var(--gold-soft); border-radius:8px; }
[data-testid="stMarkdownContainer"] .kx .lt-n{ font-weight:600; font-family:var(--font-display); font-size:20px; color:var(--dim) !important; }
.kx .lt-t b{ display:block; font-family:var(--font-display); font-weight:500; font-size:14px; }
[data-testid="stMarkdownContainer"] .kx .lt-t span{ font-size:12px; color:var(--dim) !important; }
.kx .lt-b{ height:8px; background:var(--panel2); border-radius:6px; overflow:hidden; } .kx .lt-b i{ display:block; height:100%; background:var(--bar); }
.kx .lt em{ font-style:normal; font-weight:600; font-family:var(--font-display); font-size:20px; color:var(--ink); text-align:right; }
.kx.chs{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:0 0 16px; }
.kx .ch{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
.kx .lt.me em{ color:var(--gold); }
.kx .ch em{ display:block; font-style:normal; font-weight:600; font-family:var(--font-display); font-size:28px; color:var(--ink); line-height:1; }
.kx .ch b{ display:block; font-size:20px; margin-top:4px; }
[data-testid="stMarkdownContainer"] .kx .ch span{ font-size:12px; color:var(--muted) !important; }
/* Playoffs (kreeper/playoffs_view.py): seeds gold-to-royal, Anton numbers, the big game on royal */
.po-sd.in i{ background:var(--bar) !important; opacity:1 !important; }
.po-sd b{ font-family:var(--font-display) !important; font-weight:600 !important; font-size:14px !important; }
.po-sd.in b{ color:var(--ink) !important; }
.po-wk b{ font-family:var(--font-display) !important; font-weight:600 !important; font-size:20px !important; color:var(--ink) !important; }
.po-wk b.po-d{ color:var(--dim) !important; }
.po-wk i.po-g,.po-wk i.po-a{ background:var(--gold) !important; opacity:.85 !important; } .po-wk i.po-d{ background:var(--bar) !important; }
.po-wk.big{ background:var(--royal) !important; border-color:var(--royal) !important; box-shadow:none !important; }
.po-big{ background:var(--royal) !important; border:0 !important; color:var(--on-royal); }
.po-big .po-k{ color:var(--on-royal) !important; } .po-big div{ color:var(--on-royal) !important; }
.po-big div b{ color:var(--ink) !important; font-size:14px; }
.kx.bh ~ .po-box, .po-box{ max-width:none !important; } .po-strip2, .po-big{ max-width:none !important; }
@media (max-width:760px){
  .kx .mm{ grid-template-columns:1fr 70px 1fr; } .kx .mm-f{ display:none; } .kx .mm-s b{ font-size:20px; } .kx .mm-m b{ font-size:20px; }
  :is(.kx .hn, .kx .mm-s span) s{ display:inline; } :is(.kx .hn, .kx .mm-s span) u{ display:none; } .kx .hh{ display:none; } .kx .he{ grid-template-columns:1fr; }
  .kx .tc-c{ grid-template-columns:1fr; } .kx .tc-x{ display:none; }
  .kx .sp{ grid-template-columns:minmax(0,1fr) auto; gap:4px 12px; } .kx .sp em{ grid-row:1; grid-column:2; } .kx .sp-b{ grid-row:2; grid-column:1 / -1; } .kx .sp span{ grid-row:3; grid-column:1 / -1; }
  .kx.chs{ grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; } .kx .ch{ padding:12px; } .kx .ch em{ font-size:20px; } .kx .ch b{ font-size:14px; line-height:1.3; }
  table.lb th{ white-space:normal; vertical-align:bottom; }
  .kx .lt{ grid-template-columns:28px minmax(0,1fr) 70px 50px; }
}

/* pre-season: contract faces, the landscape as a ranked list */
.ccard .ccard-top{ display:flex; align-items:center; gap:12px; }
.ccard .ccard-top .cost{ margin-left:auto; }
.ccard .cface{ width:52px; height:52px; border-radius:8px; object-fit:cover !important; object-position:top !important; filter:grayscale(1);
  background:var(--panel2); flex:none; }
.kx.lsg{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr)); gap:0 32px; }
.kx .ls-r{ display:grid; grid-template-columns:40px 34px minmax(0,1fr) auto; gap:12px; align-items:center; padding:8px 8px; border-bottom:1px solid var(--line); }
.kx .ls-r.gone b{ color:var(--muted); }
[data-testid="stMarkdownContainer"] .kx .ls-n{ font-weight:600; font-family:var(--font-display); font-size:20px; color:var(--muted) !important; }
.kx .ls-r b{ font-family:var(--font-display); font-weight:500; font-size:14px; }
[data-testid="stMarkdownContainer"] .kx .ls-s{ font-size:12px; color:var(--muted) !important; }

/* ==== the remaining tools, in the editorial look ========================= */
/* draft board: keepers gold, traded picks royal */
.dboard th{ font-size:12px !important; color:var(--muted) !important; }
.dboard td.db-rd{ font-weight:600; font-family:var(--font-display) !important; font-size:16px !important; color:var(--muted) !important; }
/* rules as cards */
.rule-block h4{ font-size:20px !important; text-transform:none !important; }
.rule-k{ font-size:12px !important; color:var(--muted) !important; }
.motion .mo-head{ font-family:var(--font-display) !important; font-weight:500 !important; font-size:16px !important; }
/* a plain note is a plain panel; amber and red stay for warnings and errors */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]){ background:var(--panel) !important; border:1px solid var(--line); border-radius:8px; color:var(--ink) !important; }
/* recent moves: two columns of short rows, so a name and its bid stay together */
.mvs{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr)); gap:0 48px; }
.mvs.top{ align-items:start; }
.mv{ display:flex; justify-content:space-between; align-items:center; gap:16px; min-height:52px; padding:4px 0; border-bottom:1px solid var(--line);
  font-size:14px; line-height:1.4; color:var(--ink); }
.mv b{ font-weight:600; } .mv b .pos{ display:inline; margin-left:4px; font-size:12px; font-weight:400; color:var(--muted); } .mv span:not(.pos){ display:block; font-size:12px; color:var(--muted); } .mv .r{ text-align:right; white-space:nowrap; }
/* a flagged player's risk label is a phrase, not a number: let its column grow
   and keep it off the score */
.kx .xl{ grid-template-columns:42px 34px minmax(0,1fr) minmax(40px,140px) minmax(64px,max-content) 48px; }
.kx .xl-r{ white-space:nowrap; }
[data-testid="stMarkdownContainer"] .kx .xl.swap .xl-s{ color:var(--on-royal) !important; }
[data-testid="stMarkdownContainer"] .kx .xl.swap .xl-r span.rkp.rkp{ background:var(--bg); border-color:transparent; }
.wk-cols > *{ min-width:0; }
.rk-badge.out{ background:none; color:var(--muted); box-shadow:inset 0 0 0 1px var(--line); }
/* small text that wraps keeps a tight line, and short unit words stay whole */
.todo span, .todo .tv i, .kx .lt-t span, .kx .mk-n span, .kx .mm-s i, .kc-how, .kx .bh-grid i{ line-height:1.4 !important; display:inline-block; }
.todo .tv{ white-space:nowrap; flex:none; }
.kx .lt em, .kx .mk em, .kx .sp em{ white-space:nowrap; }
.kcard2 .kh-img{ filter:grayscale(1); }
.kx .mc-ft small{ display:block; line-height:1.4; }
@media (max-width:760px){
  /* the board scrolls sideways instead of breaking names mid-word */
  table.dboard{ min-width:800px; } table.dboard td.dbcell span{ white-space:nowrap; }
  table.dboard :is(th, td):first-child{ position:sticky; left:0; background:var(--bg); z-index:1; }
  .strip{ grid-template-columns:repeat(4,minmax(0,1fr)); gap:4px; } .gm{ padding:8px !important; }
  .kx .xb-m{ display:grid; grid-template-columns:auto minmax(0,1fr); justify-items:start; gap:0 12px; padding:12px 16px; }
  .kx .xb-m b{ grid-row:1 / 3; } .kx .xb-m .xb-k{ align-self:end; text-align:left; } .kx .xb-m em{ align-self:start; font-size:14px; } .kx .xb-bar{ grid-column:1 / -1; }
  .kcard2{ position:relative; } .kc-top{ padding-right:56px; gap:0 8px; } .kc-top .chip{ position:absolute; top:12px; right:16px; } .kcard2 .kv{ padding-top:24px; }
  /* Live: no room beside the score, so the face goes and the names stay */
  .kx .mm-s i.mf.mm-mf{ display:none; }
  .kx .mm-s{ padding:12px; }
  .kx .mcard{ height:280px; } .kx .mc-f img{ height:calc(100% - 84px); }
  .kx .xl{ grid-template-columns:34px 30px minmax(0,1fr) minmax(48px,max-content) 40px; }
  table.dt td{ padding:4px 6px; } table.dt td.wide{ display:none; } table.dt td.two i.ph{ display:inline; } table.dt td.two b{ white-space:nowrap; }
  .kx .khs{ grid-template-columns:32px minmax(0,1fr) 36px 34px 36px minmax(0,1fr); gap:4px; } .kx .xl-n i{ white-space:normal !important; } .kx .hn{ font-size:12px; } .kx .hp{ font-size:16px; white-space:nowrap; }
  /* the two faces sit further back so the names and scores read over them */
  .kx .xb-s.me .xb-ph.xb-mg, .kx .xb-s.op .xb-ph.xb-mg{ opacity:.28; }
  .kx .xb-s.fight{ min-height:128px; }
  table.lb :is(th, td).wide{ display:none; } table.lb i.ph{ display:block; font-style:normal; font-weight:400; font-size:12px; color:var(--muted); }
  table.lb-mock td{ height:48px; }
  table.lb td.pl :is(.kept-badge, .rk-badge){ margin-left:4px; }
  .kx.xb-tiles b{ white-space:normal; line-height:1.2; }
  .kx .lt{ grid-template-columns:28px minmax(0,1fr) 56px 60px; }
}
</style>
""".replace("__NUMHEADS__", _NUM_HEADS)

def headshot(pid: str) -> str:
    return SLEEPER_IMG.format(pid=pid)

def img_tag(pid: str, cls: str = "hs") -> str:
    """Headshot <img>. Source is picked server-side because Streamlit's HTML
    sanitizer strips `onerror`, so an in-browser fallback chain can't run.

    ESPN's headshots cover both veterans and incoming rookies (where Sleeper's
    CDN often has no photo), so we use ESPN whenever we have an id for the
    player and fall back to the Sleeper thumb otherwise.
    """
    eid = _ESPN_BY_PID.get(str(pid))
    src = ESPN_IMG.format(eid=eid) if eid else headshot(pid)
    return f'<img class="{cls}" src="{src}" loading="lazy">'

# Three hard-hat pigs (Brandon's photo) inside the red construction badge.
def _pig_svg(cx: float, cy: float, s: float, hat: str) -> str:
    r = 15 * s
    skin, edge, snout, dark = "#f7b8c6", "#c97b8c", "#f29bb0", "#7a3a4a"
    hy = cy - r * 0.72                       # hat seam height
    lx, rx, ly = cx - r * 0.9, cx + r * 0.9, hy + r * 0.12
    return (
        # ears (behind head)
        f'<path d="M{cx-r*0.72:.1f} {cy-r*0.55:.1f} l{-5*s:.1f} {-11*s:.1f} '
        f'l{11*s:.1f} {3*s:.1f} z" fill="{skin}" stroke="{edge}" stroke-width="{1.1*s:.2f}"/>'
        f'<path d="M{cx+r*0.72:.1f} {cy-r*0.55:.1f} l{5*s:.1f} {-11*s:.1f} '
        f'l{-11*s:.1f} {3*s:.1f} z" fill="{skin}" stroke="{edge}" stroke-width="{1.1*s:.2f}"/>'
        # head
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{r:.1f}" ry="{r*0.92:.1f}" '
        f'fill="{skin}" stroke="{edge}" stroke-width="{1.2*s:.2f}"/>'
        # snout + nostrils
        f'<ellipse cx="{cx:.1f}" cy="{cy+r*0.34:.1f}" rx="{r*0.52:.1f}" ry="{r*0.38:.1f}" '
        f'fill="{snout}" stroke="{edge}" stroke-width="{1*s:.2f}"/>'
        f'<ellipse cx="{cx-r*0.17:.1f}" cy="{cy+r*0.34:.1f}" rx="{r*0.08:.1f}" ry="{r*0.11:.1f}" fill="{dark}"/>'
        f'<ellipse cx="{cx+r*0.17:.1f}" cy="{cy+r*0.34:.1f}" rx="{r*0.08:.1f}" ry="{r*0.11:.1f}" fill="{dark}"/>'
        # eyes
        f'<circle cx="{cx-r*0.38:.1f}" cy="{cy-r*0.12:.1f}" r="{r*0.1:.2f}" fill="#3a2226"/>'
        f'<circle cx="{cx+r*0.38:.1f}" cy="{cy-r*0.12:.1f}" r="{r*0.1:.2f}" fill="#3a2226"/>'
        # hard hat: dome, brim, ridge
        f'<path d="M{lx:.1f} {ly:.1f} C {lx:.1f} {hy-r*0.78:.1f} {rx:.1f} {hy-r*0.78:.1f} '
        f'{rx:.1f} {ly:.1f} Z" fill="{hat}" stroke="#0d1830" stroke-width="{1.1*s:.2f}"/>'
        f'<ellipse cx="{cx:.1f}" cy="{ly:.1f}" rx="{r*1.12:.1f}" ry="{r*0.22:.1f}" '
        f'fill="{hat}" stroke="#0d1830" stroke-width="{1.1*s:.2f}"/>'
        f'<path d="M{cx:.1f} {hy-r*0.62:.1f} L{cx:.1f} {ly:.1f}" stroke="#0d1830" '
        f'stroke-width="{0.8*s:.2f}" opacity="0.45"/>'
    )

_HAT_Y, _HAT_B = "#f4c20d", "#2f80d8"

_TC_EMBLEM = (
    '<svg class="tc-emblem" viewBox="0 0 120 120" style="width:{w}px;height:{w}px;" '
    'aria-hidden="true">'
    '<defs><clipPath id="tcInner"><circle cx="60" cy="60" r="46"/></clipPath></defs>'
    '<circle cx="60" cy="60" r="56" fill="#c1121f"/>'
    '<g clip-path="url(#tcInner)">'
    '<rect x="12" y="12" width="96" height="96" fill="#0c0c0e"/>'
    '<rect x="12" y="76" width="96" height="32" fill="#2f80d8"/>'   # the water they swim in
    + _pig_svg(38, 70, 0.86, _HAT_Y)      # left pig — yellow hat
    + _pig_svg(82, 70, 0.86, _HAT_B)      # right pig — blue hat
    + _pig_svg(60, 76, 1.02, _HAT_Y)      # middle pig — yellow hat (front)
    + '</g></svg>'
)

def logo_html(size: int = 52) -> str:
    em = int(round(size * 1.5))
    emblem = _TC_EMBLEM.format(w=em)
    return (f'<div class="tc-wrap">{emblem}'
            f'<div class="neon-logo" style="font-size:{size}px;">KREEPER</div></div>')

_ICONS = {
    "up": "M8 13V3M4 7l4-4 4 4",
    "down": "M8 3v10M4 9l4 4 4-4",
    "add": "M8 3v10M3 8h10",
    "check": "M3 8.5l3.5 3.5L13 5",
    "alert": "M8 2.5L14.5 13.5H1.5zM8 6.5v3.5M8 11.8v.2",
    "blocked": "M8 2a6 6 0 100 12A6 6 0 008 2zM3.8 3.8l8.4 8.4",
    "star": "M8 2l1.8 3.9 4.2.5-3.1 2.9.8 4.2L8 11.4l-3.7 2.1.8-4.2L2 6.4l4.2-.5z",
    "next": "M3 8h10M9 4l4 4-4 4",
    "coin": "M8 2a6 6 0 100 12A6 6 0 008 2zM8 5v6M6 8h4",
    "swap": "M3 5.5h10M10.5 3L13 5.5 10.5 8M13 10.5H3M5.5 8L3 10.5 5.5 13",
    "chevron": "M4 6l4 4 4-4",
    "info": "M8 2a6 6 0 100 12A6 6 0 008 2zM8 7.5V11M8 5v.2",
}


def icon(name: str) -> str:
    """One 16px line icon, in the colour of the text around it."""
    return (f'<svg class="ico" viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" '
            f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'<path d="{_ICONS[name]}"/></svg>')


def section_head(title_html: str, caption: str = "", page: bool = False) -> str:
    """A title and a short note beside it. `caption` is terse metadata ("final
    scores", "top 4 make the bracket"), not prose; a sentence goes in a caption
    under the header. `page=True` for the title a page opens with."""
    cap = f'<span class="cap">{caption}</span>' if caption else ""
    cls = "sechead page" if page else "sechead"
    return f'<div class="{cls}"><h2>{title_html}</h2>{cap}</div>'


def stat_html(value: str, label: str, sub: str = "", unit: str = "") -> str:
    """One headline figure: what it is, the number, one line of context."""
    u = f"<small>{unit}</small>" if unit else ""
    return (f'<div class="stat"><span>{label}</span><b>{value}{u}</b>'
            + (f'<i>{sub}</i>' if sub else "") + '</div>')

def _burn_chart(data: dict, names: dict, hot: str | None, width: int, height: int, cls: str) -> str:
    weeks, budget, teams = data["weeks"], data["budget"], data["teams"]
    pad_l, pad_r, pad_t, pad_b = 40, 104, 14, 26
    plot_w, plot_h = width - pad_l - pad_r, height - pad_t - pad_b
    n = max(1, len(weeks) - 1)
    ceiling = max(budget, max((t["total"] for t in teams), default=0)) or 1

    def x(i):
        return pad_l + plot_w * i / n

    def y(v):
        return pad_t + plot_h - plot_h * min(v, ceiling) / ceiling

    parts = [f'<svg class="burn-svg {cls}" viewBox="0 0 {width} {height}" role="img" '
             f'aria-label="Cumulative FAAB spend by week">']
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        gy = y(ceiling * frac)
        parts.append(f'<line class="g" x1="{pad_l}" y1="{gy:.1f}" x2="{width - pad_r}" y2="{gy:.1f}"/>'
                     f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" text-anchor="end">${int(ceiling * frac)}</text>')
    step = max(1, -(-len(weeks) // (plot_w // 44)))
    for i, wk in enumerate(weeks):
        if i % step == 0:
            parts.append(f'<text x="{x(i):.1f}" y="{height - 6}" text-anchor="middle">{"wk " if i == 0 else ""}{wk}</text>')
    # names sit at the end of their own line, nudged apart where totals tie
    ends = sorted(((y(t["points"][-1] if t["points"] else 0), t) for t in teams), key=lambda e: e[0])
    at, prev = {}, -99.0
    for ey, t in ends:
        prev = at[t["owner"]] = max(ey, prev + 16)
    low = pad_t + plot_h + 4
    for _ey, t in reversed(ends):
        at[t["owner"]] = min(at[t["owner"]], low)
        low = at[t["owner"]] - 16
    for t in sorted(teams, key=lambda t: t["owner"] == hot):
        on = " on" if t["owner"] == hot else ""
        pts = " ".join(f"{x(i):.1f},{y(p):.1f}" for i, p in enumerate(t["points"]))
        parts.append(f'<polyline class="l{on}" points="{pts}"/>'
                     f'<text class="n{on}" x="{width - pad_r + 10}" y="{at[t["owner"]] + 4:.1f}">'
                     f'{names.get(t["owner"], "?")} ${t["total"]}</text>')
    return "".join(parts) + "</svg>"

def burndown_svg(data: dict, names: dict, highlight: str | None = None) -> str:
    """Cumulative FAAB spend as a hand-built line chart: one line per team, its
    name and total written at the end of it. `highlight` (an owner_id) is gold
    and thicker; everyone else is the same quiet grey, told apart by the label
    rather than by eight colours. Drawn twice, wide and phone-shaped, so the
    text is 12px on both.

    `data` is kreeper.faab.burndown()'s shape; `names` maps owner_id -> name.
    """
    if not data["weeks"] or not data["teams"]:
        return ""
    return ('<div class="burn-wrap">' + _burn_chart(data, names, highlight, 1300, 340, "wide")
            + _burn_chart(data, names, highlight, 340, 300, "phone") + '</div>')

def inject(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
