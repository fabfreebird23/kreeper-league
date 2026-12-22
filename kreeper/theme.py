"""Gradient-glass theme: near-black cards on a soft pink/blue glow, with a
page-scoped accent gradient (each of the six sections gets its own hue so
the app doesn't read as one card style copy-pasted six times), animated
liquid-wave surfaces, plus shared CSS for the custom HTML surfaces
(leaderboard, team cards, draft board) and Sleeper headshots.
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
ACCENT = "#6aa6f0"
ROYAL = "#2a5bb0"
GOLD = "#d4b15e"
PURPLE = "#8fb4ea"   # royal lightened until it reads as text on the panels
TEAL = "#7fd8b4"
CYAN = "#6aa6f0"
AMBER = "#f0b357"
RED = "#ff8fa3"

# One fixed accent gradient (g1 -> g2 -> g3) used everywhere — same nav,
# same headings, same accent color regardless of which section you're on,
# so the theme doesn't shift underneath you as you click around. g2 also
# doubles as the flat "--accent" for solid fills (buttons, active nav, bar
# fills); it's bright/light enough to stay readable under the fixed dark ink.
GRADIENT = ("#d4b15e", "#2a5bb0", "#6aa6f0")

# Cycled across repeated card lists (team boxes, superlatives, draft-order
# picks) so a stack of identical cards doesn't read as one giant color block.
CARD_PALETTE = ["#d4b15e", "#6aa6f0", "#7fd8b4", "#f0b357", "#2a5bb0", "#6aa6f0"]


def card_color(i: int) -> str:
    return CARD_PALETTE[i % len(CARD_PALETTE)]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Oswald:wght@500;600;700&family=Anton&family=Playfair+Display:ital,wght@0,700;1,700&family=Roboto+Mono:wght@500&display=swap');

:root{
  /* Type system: Oswald for display (the condensed scoreboard voice the
     Draft Room uses), Inter for everything else — including every number.
     There is no monospace face: figures line up via tabular-nums on body,
     which keeps scores aligned in columns without looking typed. --mono is
     kept as a name for "utility text" (labels, sub-lines) and points at Inter.
     Oswald has real weights, so display text sets --display-wt explicitly. */
  --font-display:'Oswald', system-ui, sans-serif;
  --font-body:'Inter', system-ui, sans-serif;
  --mono:'Inter', system-ui, sans-serif;
  --display-ls:.2px;
  --display-wt:600;

  /* Black & Royal: Kreeper's blue-and-gold kit on a true-black page, with
     the Draft Room's colours for meaning. Royal = brand surfaces (masthead,
     active tab, your card's top edge); gold = highlights (stripe, bars, the
     emphasised word, key numbers); mint / amber / coral = good / warn / bad;
     each position keeps one colour everywhere. No gradients, no glow. */
  --bg:#0c0c0e; --panel:#17171a; --panel2:#1e1e22;
  --royal:#1f4e9c; --royal-hi:#2a5bb0; --gold:#d4b15e; --trim:#c9a44c;
  --g1:var(--gold); --g2:var(--royal-hi); --g3:var(--royal); --accent:var(--gold); --accent-ink:#14110a;
  --purple:#6aa6f0; --teal:#7fd8b4; --cyan:#6aa6f0;
  --amber:#f0b357; --red:#ff8fa3; --ink:#f3f3f4; --muted:#9d9da6; --dim:#85858b; --on-royal:#dbe6fb;
  --line:rgba(255,255,255,.09);
  --grad:linear-gradient(var(--royal), var(--royal));    /* brand surfaces */
  --hl:linear-gradient(var(--gold), var(--gold));         /* highlights */
}

/* near-black field with a soft pink/blue glow + faint topo-line grid,
   like a dashboard product shot */
.stApp{ background:var(--bg); }
html, body, .stApp{ font-family:var(--font-body); color:var(--ink); font-variant-numeric:tabular-nums; }
/* Streamlit's own text and controls, including menus it draws outside .stApp.
   .streamlit/config.toml asks for the same face; this covers older versions. */
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"],
[data-testid="stAlert"], [data-testid="stExpander"] summary, [data-testid="stTooltipContent"],
[data-baseweb="select"], [data-baseweb="popover"], [data-baseweb="tag"], [data-baseweb="radio"],
[data-baseweb="checkbox"], .stApp button, .stApp input, .stApp textarea{ font-family:var(--font-body); }
/* every column of figures on the site lines up without a monospace face */
table.lb td, table.lb th, .num, .liq-ring .liq-val b, .mu-pts, .po-amt, .tl-n,
.burn-key b, .faab-pot b{ font-variant-numeric:tabular-nums;
  font-feature-settings:"tnum" 1; }
/* Text colour is inherited, not forced: a rule here that painted every
   markdown <p> and <span> --ink !important is what put white text on gold
   buttons and white text on the KEPT badges. */
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stExpander"] summary{ color:var(--ink); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p{ color:var(--muted); opacity:1; }
[data-testid="stMarkdownContainer"] a{ color:var(--accent) !important; }

[data-testid="stHeader"]{ background:transparent; }
/* No sidebar. The masthead carries the identity and the bottom bar carries
   the nav, so a third chrome surface on the left was just eating width —
   its contents moved onto the pages they belong to (ADP freshness to the ADP
   page, the refresh control to Home). Collapse the control too, or Streamlit
   leaves a hamburger that opens an empty drawer. */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"]{ display:none !important; }

/* expanders — themed card, not the bare default row (used for any plain
   st.expander elsewhere in the app, e.g. the sidebar's Source status) */
[data-testid="stExpander"]{ border:1px solid var(--line); border-left:4px solid var(--accent);
  border-radius:10px; background:var(--panel); margin-bottom:10px; overflow:hidden; }
[data-testid="stExpander"] summary{ padding:14px 18px !important; font-family:var(--font-body) !important;
  font-size:14.5px !important; font-weight:600 !important; transition:background .12s; }
[data-testid="stExpander"] details{ border:0; background:none; }
[data-testid="stExpander"] summary:hover{ background:rgba(255,255,255,.03); }
[data-testid="stExpander"] summary [data-testid="stIconMaterial"]{ color:var(--muted); }
[data-testid="stExpander"] [data-testid="stExpanderDetails"]{ padding:0 18px 18px; }

/* team contract-card dropdowns — plain HTML <details>/<summary> instead of
   st.expander, so each one can carry its own two-tone color: "Contracts"
   stays white, the team name picks up that team's card-palette color.
   (Streamlit wraps every widget in identical generic divs, so nth-of-type
   can't target "the Nth expander" via CSS — raw HTML sidesteps that.) */
details.team-details{ border:1px solid var(--line); border-left:4px solid var(--accent);
  border-radius:10px; background:var(--panel); margin-bottom:10px; overflow:hidden; }
details.team-details summary{ list-style:none; cursor:pointer; padding:14px 18px;
  font-family:var(--font-body); font-weight:600; font-size:14.5px; color:var(--ink);
  transition:background .12s; }
details.team-details summary::-webkit-details-marker{ display:none; }
details.team-details summary:hover{ background:rgba(255,255,255,.03); }
details.team-details .team-details-body{ padding:4px 18px 18px; }
details.team-details .empty-note{ color:var(--muted); font-size:13px; padding:0 0 4px; margin:0; }

/* headings — h2 carries the page's gradient as text color, not a filled bar */
h1{ font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; letter-spacing:var(--display-ls);
  text-transform:uppercase; font-size:1.7rem !important; color:var(--ink) !important; }
h2{ font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; letter-spacing:var(--display-ls);
  margin:0 0 8px !important; font-size:1.34rem !important; color:var(--ink) !important; }
h3{ font-family:var(--font-body) !important; font-weight:600 !important; letter-spacing:.2px;
  color:var(--ink) !important; font-size:1.05rem !important; margin:0 0 10px !important; }
/* two-tone heading accent — wrap the one word that matters in <span class="g"> */
.g{ background:var(--hl) !important; -webkit-background-clip:text !important;
  background-clip:text !important; -webkit-text-fill-color:transparent !important; }

/* shared liquid-wave asset — the fill-level offset + drift animation apply
   anywhere a `.bob > .wv.front/.back` shows up (logo emblem, liquid rings) */
.bob{ transform:translateY(var(--sy,0px)); }
.wv.front{ animation:liq-front 7s linear infinite; }
.wv.back{ animation:liq-back 11s linear infinite; }
@keyframes liq-front{ from{transform:translateX(0)} to{transform:translateX(-200px)} }
@keyframes liq-back{ from{transform:translateX(0)} to{transform:translateX(200px)} }
@media (prefers-reduced-motion: reduce){
  .wv.front, .wv.back{ animation:none !important; }
}

/* ThunderCats wordmark — liquid-chrome steel letters + red-disc pig emblem */
.tc-wrap{ display:inline-flex; align-items:center; gap:8px; }
.tc-emblem{ flex:0 0 auto; filter:drop-shadow(0 4px 16px rgba(106,166,240,.35)); }
.neon-logo{ font-family:var(--font-display); font-weight:var(--display-wt); line-height:1; display:inline-block;
  letter-spacing:0px; white-space:nowrap; transform:skewX(-7deg); }
.neon-logo .kl{ display:inline-block;
  background:linear-gradient(180deg,#f2f8ff 0%,#aecdf0 24%,#4a6ea4 47%,#14264a 51%,
            #3f6098 55%,#7ea4d4 76%,#e6f2ff 100%);
  -webkit-background-clip:text; background-clip:text;
  -webkit-text-fill-color:transparent; color:transparent;
  text-shadow:0 1px 0 #243b66, 1px 2px 0 #16264a, 3px 4px 6px rgba(8,14,30,.55); }
.neon-tag{ font-family:var(--font-body); letter-spacing:5px; font-weight:700; font-size:11px;
  color:var(--purple); text-transform:uppercase; }

/* section tabs (st.tabs) -> match the display-font header treatment */
[data-testid="stTabs"] button[data-baseweb="tab"]{
  font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; letter-spacing:var(--display-ls); text-transform:uppercase;
  font-size:14px; color:var(--muted);
}
[data-testid="stTabs"] button[data-baseweb="tab"] p{
  font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; letter-spacing:var(--display-ls); text-transform:uppercase;
  font-size:14px;
}
[data-testid="stTabs"] button[aria-selected="true"]{ color:var(--ink) !important; }
[data-testid="stTabs"] button[aria-selected="true"] p{ color:var(--ink) !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{ background:var(--grad) !important; }

/* sidebar nav radio -> flat pills */
[data-testid="stSidebar"] [role="radiogroup"] label{ border:1px solid var(--line); border-radius:6px;
  padding:6px 10px; margin-bottom:6px; background:var(--panel); transition:.15s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover{ border-color:var(--accent); }
[data-testid="stSidebar"] [role="radiogroup"] label p{ font-weight:600; text-transform:uppercase; letter-spacing:.5px; font-size:13px;}

/* Buttons. A button with help= is wrapped in a tooltip div, so these match
   any descendant, and the label is a markdown <p> that inherits. */
:is(.stButton, .stFormSubmitButton, .stDownloadButton) button{ font-family:var(--font-body); font-weight:600; font-size:14px;
  min-height:40px; border-radius:8px; border:1px solid var(--line); background:var(--panel2); color:var(--ink);
  transition:background .16s; }
:is(.stButton, .stFormSubmitButton, .stDownloadButton) button:hover{ background:#2a2a30; border-color:rgba(255,255,255,.2); color:var(--ink); }
:is(.stButton, .stFormSubmitButton) button[kind^="primary"]{ background:var(--gold); border-color:var(--gold); color:var(--accent-ink); }
:is(.stButton, .stFormSubmitButton) button[kind^="primary"]:hover{ background:#e2c374; border-color:#e2c374; color:var(--accent-ink); }
:is(.stButton, .stFormSubmitButton) button:disabled{ opacity:.5; }
.stApp button [data-testid="stMarkdownContainer"], .stApp button p{ color:inherit; font-size:inherit; }
/* one focus ring, for the keyboard, on everything that can take focus */
:is(a, button, summary, [tabindex="0"], [role="button"]):focus-visible{ outline:2px solid var(--ink) !important; outline-offset:2px; box-shadow:none !important; }

/* ---- shared custom tables — flat, no boxed wrapper, hairline row dividers only ---- */
.neonwrap{ overflow-x:auto; }
table.lb{ width:100%; border-collapse:collapse; font-family:var(--font-body); font-size:14px; }
table.lb th{ color:var(--muted); text-transform:uppercase; letter-spacing:1px;
  font-size:11px; text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); position:sticky; top:0; background:var(--bg); }
table.lb td{ padding:6px 10px; border-bottom:1px solid var(--line); }
table.lb tr:hover td{ background:rgba(255,255,255,.025); }
table.lb tr.kept td{ background:linear-gradient(90deg, rgba(127,216,180,.16), rgba(127,216,180,.03)); }
table.lb tr.kept td:first-child{ box-shadow:inset 3px 0 0 var(--teal); }
.lb .rk{ font-family:var(--font-display); font-weight:var(--display-wt); color:var(--accent); width:34px; text-align:center; }
.lb .pl{ font-weight:600; }
.lb .pos{ color:var(--muted); font-size:11px; font-weight:600; }
.lb .val{ font-family:var(--font-display); font-weight:var(--display-wt); color:var(--teal); text-align:right; }
.lb .num{ text-align:right; color:var(--ink); white-space:nowrap; }
.lb .pl.win{ color:var(--teal); font-weight:700; }
.lb .kept-badge{ color:var(--accent-ink); background:var(--teal); font-weight:700; font-size:10px;
  padding:1px 6px; border-radius:3px; text-transform:uppercase; letter-spacing:.5px; }
.lb .rk-badge{ color:#fff; background:var(--royal); font-weight:700; font-size:10px;
  padding:1px 6px; border-radius:3px; text-transform:uppercase; letter-spacing:.5px; margin-left:4px; }
.lb .fa-tag{ color:var(--cyan); font-weight:600; font-size:12px; font-style:italic; }
table.lb tr.fa td{ background:rgba(106,166,240,.06); }
.hs{ width:30px; height:30px; border-radius:50%; object-fit:cover; vertical-align:middle;
  background:var(--panel2); border:1px solid var(--line); margin-right:8px; }
.posdot{ display:inline-block; width:6px;height:6px;border-radius:50%;margin-right:5px;vertical-align:middle;}
.p-QB{background:var(--amber);} .p-RB{background:var(--teal);} .p-WR{background:var(--cyan);} .p-TE{background:var(--accent);}

/* team line-cards: colored strip header + spacious keeper rows */
.kcards{ display:grid; grid-template-columns:repeat(2,1fr); gap:16px; }
.kcard{ border:1px solid var(--line); border-radius:10px; background:var(--panel); overflow:hidden; }
.kcard h4{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:14px; margin:0; letter-spacing:.6px;
  text-transform:uppercase; color:var(--accent-ink); background:var(--accent); padding:9px 14px; }
.kcard .kp{ display:flex; align-items:center; gap:10px; font-size:13.5px; padding:8px 14px;
  border-bottom:1px solid var(--line); transition:background .12s; }
.kcard .kp:last-child{ border-bottom:none; }
.kcard .kp:hover{ background:var(--panel2); }
.kcard .kp img{ width:28px;height:28px;border-radius:50%;object-fit:cover;background:var(--panel2);
  border:1px solid var(--line); flex:0 0 auto; }
.kcard .kp span:not(.rd):not(.rk-tag){ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.kcard .kp .rd{ margin-left:auto; flex:0 0 auto; font-family:var(--font-body); font-weight:600; font-size:11.5px;
  font-weight:700; color:var(--teal); background:var(--panel2); border:1px solid var(--line);
  border-radius:5px; padding:2px 7px; }
.kcard .empty{ color:var(--muted); font-style:italic; font-size:12px; padding:12px 14px; }
.kcard .rk-tag{ color:var(--amber); font-size:9px; font-weight:700; margin-left:4px; }

/* stat tiles row */
.tiles{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:16px; }
.tile{ background:var(--panel2); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }
.tile .num{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:24px; color:var(--ink); line-height:1; }
.tile .num.accent{ color:var(--accent); }
.tile .lbl{ font-size:10px; text-transform:uppercase; letter-spacing:.8px; color:var(--muted); margin-top:5px; }
.tile .sub{ font-size:11px; color:var(--ink); opacity:.75; margin-top:1px; }

/* FAAB debt ring — animated liquid-wave fill, same wave asset as the logo */
.faab-grid{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; }
.faab-card{ border:1px solid var(--line); border-radius:10px; background:var(--panel);
  padding:12px; text-align:center; }
.faab-card h4{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:14px; margin:0 0 8px; color:var(--purple); }
.faab-card .rem{ font-size:11px; color:var(--muted); margin-top:2px; }

/* liquid-fill circle gauge — reusable for FAAB rings + home quick-glance tiles */
.liq-ring{ position:relative; display:inline-flex; align-items:center; justify-content:center; margin-bottom:8px; }
.liq-ring svg{ display:block; }
.liq-ring .liq-val{ position:absolute; inset:0; display:flex; flex-direction:column;
  align-items:center; justify-content:center; text-align:center; line-height:1.15; pointer-events:none; }
.liq-ring .liq-val b{ font-family:var(--font-display); font-weight:var(--display-wt); }
.liq-ring .liq-val small{ font-size:8.5px; color:var(--muted); text-transform:uppercase; letter-spacing:.4px; }

.glance-panel{ border-radius:16px; padding:1px; margin:10px 0 26px;
  background:linear-gradient(135deg, rgba(212,177,94,.4), rgba(42,91,176,.28), rgba(106,166,240,.4)); }
.glance-panel-in{ background:var(--panel); border-radius:15px; padding:20px 24px; }
.liquid-stats{ display:flex; gap:36px; flex-wrap:wrap; }
.liquid-stat{ display:flex; align-items:center; gap:14px; }
.liquid-stat .txt .lbl{ font-size:10.5px; text-transform:uppercase; letter-spacing:1px; color:var(--muted); }
.liquid-stat .txt .sub{ font-size:13px; color:var(--ink); margin-top:3px; max-width:180px; }

.faab-pot{ text-align:center; padding:18px 12px; border-radius:12px; border:1px solid transparent;
  background:linear-gradient(var(--panel2),var(--panel2)) padding-box, var(--hl) border-box;
  margin-bottom:16px; }
.faab-pot b{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:38px; background:var(--hl); -webkit-background-clip:text;
  background-clip:text; -webkit-text-fill-color:transparent; display:block; line-height:1; }
.faab-pot span{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:1px; }

/* FAAB burn-down chart */
.burn-wrap{ background:var(--panel2); border:1px solid var(--line); border-radius:12px;
  padding:14px 16px 10px; margin-bottom:16px; }
.burn-svg{ width:100%; height:auto; display:block; }
.burn-legend{ display:flex; flex-wrap:wrap; gap:12px; margin-top:10px; padding-top:10px;
  border-top:1px solid var(--line); }
.burn-key{ display:flex; align-items:center; gap:6px; font-size:11px; color:var(--muted);
  white-space:nowrap; }
.burn-key.on{ color:var(--ink); font-weight:600; }
.burn-key b{ font-family:var(--font-display); font-weight:var(--display-wt); color:var(--ink); }
.burn-dot{ width:9px; height:9px; border-radius:2px; flex:0 0 auto; }

/* standings — the playoff cut line sits UNDER the last qualifying row */
tr.playoff-cut td{ border-bottom:2px solid var(--accent) !important; }

/* weekly scoreboard cards */
.matchups{ display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; }
.matchup{ background:var(--panel2); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }
.mu-row{ display:flex; align-items:center; justify-content:space-between; gap:10px;
  padding:5px 0; font-size:13.5px; color:var(--muted); }
.mu-row.win{ color:var(--ink); font-weight:700; }
.mu-row.win .mu-pts{ color:var(--teal); }
.mu-team{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.mu-pts{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:15px; flex:0 0 auto; }
.mu-note{ margin-top:6px; padding-top:6px; border-top:1px solid var(--line);
  font-size:9.5px; text-transform:uppercase; letter-spacing:1px; color:var(--muted); text-align:right; }

/* power ranking movement arrows */
.pr-up{ color:var(--teal); font-weight:700; }
.pr-down{ color:var(--red); font-weight:700; }
.pr-flat{ color:var(--muted); }

/* votes & minutes */
.motion{ background:var(--panel2); border:1px solid var(--line); border-left:4px solid var(--accent);
  border-radius:10px; padding:14px 16px; margin-bottom:10px; }
.motion .mo-head{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:16px; text-transform:uppercase;
  letter-spacing:.4px; color:var(--ink); line-height:1.25; }
.motion .mo-detail{ font-size:13px; color:var(--ink); opacity:.85; margin-top:6px; line-height:1.5; }
.motion .mo-by{ font-size:10.5px; text-transform:uppercase; letter-spacing:.8px;
  color:var(--muted); margin-top:8px; }
.tally{ margin-top:6px; }
.tally-row{ display:grid; grid-template-columns:110px 1fr 32px; align-items:center; gap:10px;
  margin-bottom:6px; }
.tl-opt{ font-size:12px; color:var(--ink); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.tl-n{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:13px; color:var(--muted); text-align:right; }
.tl-wait{ font-size:11px; color:var(--muted); margin-top:8px; font-style:italic; }
.min-item{ font-size:13px; color:var(--ink); opacity:.9; line-height:1.55; padding:8px 0;
  border-top:1px solid var(--line); }

/* rules / bylaws page */
.rule-block{ background:var(--panel2); border:1px solid var(--line); border-radius:12px;
  padding:6px 18px 14px; margin-bottom:16px; }
.rule-block h4{ font-family:var(--font-display); font-weight:var(--display-wt); text-transform:uppercase; letter-spacing:.8px;
  font-size:15px; color:var(--ink); margin:14px 0 10px; }
.rule-row{ display:grid; grid-template-columns:minmax(120px, 190px) 1fr; gap:16px;
  padding:10px 0; border-top:1px solid var(--line); }
.rule-row .rule-k{ font-size:12.5px; font-weight:700; text-transform:uppercase;
  letter-spacing:.4px; color:var(--accent); line-height:1.35; }
.rule-row .rule-v{ font-size:13.5px; color:var(--ink); opacity:.9; line-height:1.5; }
@media (max-width: 640px){
  .rule-row{ grid-template-columns:1fr; gap:3px; }
}

/* year-end payout rows — who gets paid what, out of each pot */
.payouts{ display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:12px;
  margin-bottom:18px; }
.payout-row{ display:flex; align-items:center; gap:14px; background:var(--panel2);
  border:1px solid var(--line); border-radius:12px; padding:14px 16px; }
.payout-row .po-amt{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:26px; line-height:1; white-space:nowrap; }
.payout-row .po-lbl{ font-size:9.5px; text-transform:uppercase; letter-spacing:1.2px; color:var(--muted); }
.payout-row .po-who{ font-size:14px; font-weight:600; color:var(--ink); margin-top:2px; line-height:1.2; }
.payout-row .po-sub{ font-size:11px; color:var(--muted); margin-top:2px; line-height:1.3; }
.burnbar-track{ width:100%; height:8px; border-radius:5px; background:var(--bg); overflow:hidden; }
.burnbar-fill{ height:100%; border-radius:5px; }

/* generic gradient-bordered panel */
.gpanel{ border-radius:16px; padding:1px; margin-bottom:16px;
  background:linear-gradient(135deg, rgba(212,177,94,.4), rgba(42,91,176,.28), rgba(106,166,240,.4)); }
.gpanel-in{ background:var(--panel); border-radius:15px; padding:20px 22px; }

/* recent trades */
.gtrades{ display:flex; flex-direction:column; gap:16px; }
.gtrade-teams{ font-size:15px; font-weight:600; color:var(--ink); margin-bottom:12px; }
.gtrade-teams .vs{ color:var(--muted); font-weight:400; font-size:12px; margin:0 4px; }
.gtrade-assets{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:18px; }
.gtrade-assets div b{ display:block; font-size:10px; color:var(--muted); text-transform:uppercase;
  letter-spacing:.6px; margin-bottom:8px; font-weight:600; }
.gasset-chip{ display:inline-block; font-size:11.5px; background:rgba(212,177,94,.12);
  border:1px solid rgba(212,177,94,.32); color:#ffb3d4; padding:4px 10px; border-radius:999px;
  margin:0 6px 6px 0; }
.gtrade-date{ font-size:11px; color:var(--muted); margin-top:14px; }

/* contract cards — per-player keeper economics browse grid */
.kr-section{ margin-bottom:28px; }
.kr-section-head{ display:flex; align-items:baseline; justify-content:space-between; gap:14px; margin-bottom:14px; }
.kr-section-head h3{ font-family:var(--font-display) !important; font-weight:var(--display-wt) !important; font-size:19px !important;
  font-weight:400 !important; letter-spacing:.3px; margin:0 !important; background:none !important;
  color:var(--ink) !important; padding:0 !important; display:inline !important; }
.kr-section-head .tag{ font-family:var(--font-body); font-weight:600; font-size:10.5px; letter-spacing:.6px;
  text-transform:uppercase; color:var(--purple); }
.contract-grid{ display:grid; grid-template-columns:repeat(2,1fr); gap:12px; }
.ccard{ border:1px solid var(--line); border-radius:10px; padding:14px 16px 15px; position:relative;
  background:var(--panel2); overflow:hidden; transition:border-color .15s; }
.ccard:hover{ border-color:rgba(255,255,255,.22); }
/* left accent = position, so a grid of cards reads by color at a glance */
.ccard::before{ content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:var(--muted); }
.ccard.pos-QB::before{ background:var(--amber); }
.ccard.pos-RB::before{ background:var(--teal); }
.ccard.pos-WR::before{ background:var(--cyan); }
.ccard.pos-TE::before{ background:var(--accent); }
/* tier still reads via a corner ring + dimming, independent of position color */
.ccard.wall{ box-shadow:inset 0 0 0 1px rgba(255,143,163,.5); }
.ccard.ineligible h4, .ccard.ineligible .cost b{ color:var(--muted); }
.ccard-top{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }
.ccard h4{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:18px; color:var(--ink); margin:0;
  letter-spacing:.2px; line-height:1.15; }
.ccard .pos{ font-size:11px; color:var(--muted); margin-top:1px; }
.ccard .cost{ text-align:right; }
.ccard .cost b{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:18px; color:var(--accent); display:block; line-height:1; font-weight:400; }
.ccard .cost small{ font-size:9px; color:var(--muted); text-transform:uppercase; letter-spacing:.5px; }
.pips{ display:flex; gap:4px; margin:8px 0 7px; }
.pip{ width:15px; height:6px; border-radius:3px; background:rgba(255,255,255,.12); }
.pip.on{ background:var(--accent); }
.badges{ display:flex; gap:6px; flex-wrap:wrap; margin-bottom:6px; }
.badge{ font-family:var(--font-body); font-weight:600; font-size:9.5px; letter-spacing:.3px; text-transform:uppercase;
  padding:3px 7px; border-radius:999px; border:1px solid var(--line); color:var(--muted); background:var(--panel2); }
.badge.rookie{ background:rgba(143,123,255,.15); border-color:rgba(143,123,255,.35); color:var(--purple); }
.badge.surplus-pos{ background:rgba(127,216,180,.14); border-color:rgba(127,216,180,.35); color:var(--teal); }
.badge.surplus-neg{ background:rgba(255,107,125,.14); border-color:rgba(255,107,125,.35); color:var(--red); }
.ccard .note{ font-size:11.5px; color:var(--muted); margin-top:1px; }

/* lottery weighted-odds bar rows */
.lottery-rows{ display:flex; flex-direction:column; gap:10px; }
.lottery-row{ display:flex; align-items:center; gap:14px; }
.lottery-row-label{ flex:0 0 200px; min-width:0; }
.lottery-row-label b{ display:block; font-size:13.5px; color:var(--ink); }
.lottery-row-sub{ display:block; font-size:10.5px; color:var(--muted); text-transform:uppercase; letter-spacing:.3px; }
.lottery-row-bar{ flex:1; display:flex; align-items:center; gap:10px; min-width:0; }
.lottery-bar-track{ flex:1; height:22px; border-radius:6px; background:var(--panel2);
  border:1px solid var(--line); overflow:hidden; position:relative; }
.lottery-bar-fill{ height:100%; border-radius:5px; background:var(--hl);
  display:flex; align-items:center; justify-content:flex-end; padding-right:8px;
  font-family:var(--font-body); font-weight:600; font-size:11.5px; font-weight:700; color:var(--accent-ink); white-space:nowrap; }
.lottery-bar-fill.dim{ background:var(--muted); }
.lottery-row-val{ flex:0 0 34px; text-align:right; font-family:var(--font-display); font-weight:var(--display-wt);
  font-size:14px; color:var(--ink); }

/* draft board — flat, hairline cell dividers; only cells that mean
   something (traded/kept/conflict) carry a background */
table.dboard{ width:100%; border-collapse:collapse; table-layout:fixed; font-family:var(--font-body); font-size:12px; }
table.dboard th{ color:var(--muted); text-align:center; font-size:11px; padding:5px;
  border-bottom:1px solid var(--line); text-transform:uppercase; letter-spacing:.5px; }
.dbcell{ border:1px solid var(--line); padding:3px 4px; vertical-align:top; height:48px; }
/* higher specificity so our padding beats Streamlit's default table td padding */
table.dboard td.dbcell{ padding:3px 4px; }
.dbpick{ color:var(--muted); font-size:9px; white-space:nowrap; }
.db-base{ background:none; color:var(--muted); }
.db-traded{ background:rgba(106,166,240,.16); color:#bcd7ff; }
.db-keep{ background:rgba(127,216,180,.16); color:#a4f0bf; box-shadow:inset 0 0 0 1px rgba(127,216,180,.45); }
.db-conflict{ background:rgba(255,143,163,.16); color:#ffb3ba; box-shadow:inset 0 0 0 1px rgba(255,143,163,.45); }
.db-rd{ background:none; color:var(--purple); font-family:var(--font-display); font-weight:var(--display-wt); text-align:center; white-space:nowrap; }

.lb .pos{ white-space:nowrap; }

/* masthead — a full-bleed gradient band, not an inset bar. Streamlit caps its
   content column and pads it, so the band is pushed back out to the viewport
   edges with negative margins sized off that padding; 100vw would overflow by
   the scrollbar's width and produce a horizontal scroll. */
.masthead{ display:flex; align-items:center; justify-content:space-between; gap:24px;
  flex-wrap:wrap; background:var(--grad); border-bottom:4px solid var(--trim);
  margin:0 calc(-1 * var(--block-pad)) 26px;
  padding:14px var(--block-pad); }
.mh-home{ text-decoration:none !important; line-height:1; }
.mh-home .neon-logo{ font-size:26px; margin:0; }
/* on the gradient the wordmark is solid white — the logo's own gradient fill
   would be invisible against it */
.masthead .neon-logo .kl{ background:none !important; -webkit-text-fill-color:#fff !important;
  color:#fff !important; text-shadow:0 2px 12px rgba(0,0,0,.28); }
/* season line — the in-season stand-in for the phase chip */
.mh-meta{ font-family:var(--font-body); font-size:11px; letter-spacing:2.4px;
  text-transform:uppercase; color:rgba(255,255,255,.88); white-space:nowrap; }
.masthead .topbar-chip{ background:rgba(0,0,0,.24); border-color:rgba(255,255,255,.26); }
.masthead .topbar-chip .txt .lbl{ color:#fff; }
.masthead .topbar-chip .txt .sub{ color:rgba(255,255,255,.8); }

/* compact liquid-wave phase indicator, top-right, persistent on every page */
.topbar-chip{ background:var(--panel2); border:1px solid var(--line); border-radius:999px;
  padding:6px 16px 6px 6px; }
.topbar-chip .liquid-stat{ gap:10px; }
.topbar-chip .liq-ring{ margin-bottom:0; }
.topbar-chip .txt .lbl{ font-size:11.5px; font-weight:600; letter-spacing:.4px; color:var(--ink); }
.topbar-chip .txt .sub{ font-size:9.5px; color:var(--muted); margin-top:1px; max-width:none; }
@media (max-width: 640px){
  .topbar-chip .txt .sub{ display:none; }
}

/* ---- Home: the mock's own surfaces ---- */

/* money bowls — four big liquid rings across, each with a label and a line
   of explanation under it */
.money-bowls{ display:grid; grid-template-columns:repeat(4,1fr); gap:18px; margin-bottom:18px; }
.money-bowls .bowl{ text-align:center; }
.money-bowls .bowl .liq-ring{ margin:0 auto 10px; }
.money-bowls .bowl .liq-val b{ font-size:23px !important; }
.money-bowls .bl{ font-size:10.5px; letter-spacing:1.8px; text-transform:uppercase; color:var(--ink); }
.money-bowls .bn{ font-size:11px; color:var(--muted); margin-top:4px; line-height:1.4; }
@media (max-width: 760px){
  .money-bowls{ grid-template-columns:repeat(2,1fr); gap:14px; }
}

/* two-line table cell: the thing in bold, who owns it underneath */
table.lb td.two{ padding-top:9px; padding-bottom:9px; }
table.lb td.two b{ display:block; font-weight:700; font-size:13.5px; color:var(--ink); }
table.lb td.two span{ display:block; font-size:11px; color:var(--muted); margin-top:1px; }
table.lb td.two.w b{ color:var(--teal); }
table.lb td.two b .pos{ display:inline !important; color:var(--muted); font-size:10.5px;
  font-weight:400; margin-left:5px; }

/* power bar inside a table row */
/* a plain table cell: display:flex on a <td> drops it out of the row's
   table layout, which floated the bar above its row on phones */
table.lb td.pw{ vertical-align:middle; min-width:56px; }
table.lb th{ white-space:nowrap; }
.pbar{ flex:1; height:5px; background:rgba(255,255,255,.08); border-radius:3px;
  overflow:hidden; min-width:60px; }
.pbar i{ display:block; height:100%; background:var(--hl); }

/* movement / status chip */
.chip{ display:inline-block; font-size:9.5px; letter-spacing:1.1px; text-transform:uppercase;
  border:1px solid var(--line); border-radius:999px; padding:3px 9px; color:var(--muted);
  white-space:nowrap; }
.chip.good{ color:var(--teal); border-color:rgba(127,216,180,.4); }
.chip.bad{ color:var(--red); border-color:rgba(255,143,163,.4); }

/* the explanatory paragraph that follows a dense table */
.sec-note{ font-size:12px; color:var(--muted); line-height:1.6; margin:10px 0 0; max-width:780px; }
.sec-note b{ color:var(--ink); font-weight:600; }

/* section header — title, a hairline rule running to the right edge, and a
   right-aligned micro-caption. Replaces bare <h2> + st.caption stacked, which
   left every section starting with two left-aligned lines and no horizontal
   structure. */
.sechead{ display:flex; align-items:center; gap:16px; margin:34px 0 14px; }
.sechead.page{ margin-top:4px; }
.sechead h2{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:1.55rem; letter-spacing:.4px;
  text-transform:uppercase;
  margin:0 !important; white-space:nowrap; color:var(--ink); }
.sechead .rule{ flex:1; height:1px; background:var(--line); }
.sechead .cap{ font-size:10px; letter-spacing:1.8px; text-transform:uppercase;
  color:var(--muted); white-space:nowrap; }
@media (max-width: 640px){
  .sechead{ gap:10px; margin:24px 0 12px; }
  .sechead .cap{ display:none; }
}

/* fixed bottom bar — floating pill segmented control, the site's only nav.
   Leave room for it at the foot of the page so content never sits under it. */
/* Own the content column's horizontal padding rather than inheriting whatever
   Streamlit's default is, because the full-bleed masthead cancels exactly this
   value with a negative margin — if the two ever disagree the band either
   insets or overflows into a horizontal scroll. */
[data-testid="stAppViewContainer"] .block-container{
  --block-pad:3rem;
  padding-left:var(--block-pad) !important; padding-right:var(--block-pad) !important;
  /* tightened from Streamlit's ~6rem default now that a full-bleed masthead is
     the first thing on the page — but NOT to zero: the floating toolbar sits
     top-right and would land on top of the phase chip. */
  padding-top:2.6rem !important;
  padding-bottom:112px !important; }
.bottom-bar-wrap{ position:fixed; left:0; right:0; bottom:max(18px, env(safe-area-inset-bottom)); display:flex;
  justify-content:center; z-index:1000; pointer-events:none; }
.bottom-bar{ pointer-events:auto; display:flex; gap:2px; background:rgba(18,18,22,.94);
  backdrop-filter:blur(16px); border:1px solid var(--line); border-radius:999px;
  padding:8px; box-shadow:0 12px 36px rgba(0,0,0,.5); }
.navlink, [data-testid="stMarkdownContainer"] a.navlink{
  font-family:var(--font-body); font-weight:600; letter-spacing:.5px; font-size:14px;
  text-transform:uppercase; color:var(--ink) !important; text-decoration:none !important;
  background:none; border:none !important; border-image:none !important; border-radius:999px !important;
  white-space:nowrap; opacity:.6; padding:13px 24px !important; transition:opacity .2s, background .25s ease; }
.navlink:hover{ opacity:.85; }
.navlink.active{ opacity:1; background:var(--grad) !important; color:#fff !important; }

/* bottom-bar popover — Pre-Season / League drill down into their sub-pages
   from a sheet anchored above the bar, instead of jumping straight to the
   page and landing at the top of a long nested-tabs stack. */
.bb-scrim{ position:fixed; inset:0; background:rgba(0,0,0,0); pointer-events:none;
  transition:background .25s; z-index:998; }
.bb-scrim.on{ background:rgba(0,0,0,.45); pointer-events:auto; }
.bb-pop{ position:fixed; left:50%; bottom:90px; transform:translate(-50%,10px) scale(.96);
  width:min(340px, calc(100% - 32px)); max-height:min(70vh, 480px); overflow-y:auto;
  background:var(--panel2); border:1px solid var(--line);
  border-radius:16px; padding:8px; box-shadow:0 16px 44px rgba(0,0,0,.55); opacity:0;
  pointer-events:none; transition:opacity .2s ease, transform .2s ease; z-index:999; }
.bb-pop.on{ opacity:1; pointer-events:auto; transform:translate(-50%,0) scale(1); }
.bb-pop-head{ display:flex; align-items:center; gap:8px; padding:8px 10px 10px; }
.bb-pop-title{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:12px; text-transform:uppercase;
  letter-spacing:.5px; color:var(--muted); }
/* group label above each cluster of leaves — not interactive, just an
   in-place divider so every leaf across every group is one tap, no
   drill-down/back step to pick a group first. */
.bb-pop-group-label{ font-family:var(--font-display); font-weight:var(--display-wt); font-size:10.5px; text-transform:uppercase;
  letter-spacing:.6px; color:var(--purple); padding:14px 12px 4px; }
.bb-pop-group-label:first-of-type{ padding-top:4px; }
.bb-pop-item{ display:flex; align-items:center; justify-content:space-between; padding:12px 12px;
  border-radius:10px; font-size:13.5px; font-weight:600; color:var(--ink) !important;
  text-decoration:none !important; cursor:pointer; transition:background .15s; }
.bb-pop-item:hover{ background:rgba(255,255,255,.05); }
/* the masthead team dropdown: same sheet, hung from the top-right chip */
.bb-pop.bb-pop-me{ top:64px; bottom:auto; left:auto; right:16px; transform:translateY(-8px) scale(.98);
  width:min(300px, calc(100% - 32px)); }
.bb-pop.bb-pop-me.on{ transform:none; }
.bb-pop-item .sub{ font-size:11px; font-weight:500; color:var(--muted); margin-left:12px; white-space:nowrap; }
span.mechip{ cursor:pointer; user-select:none; }
.bb-pop-item.leaf-active{ background:linear-gradient(90deg, rgba(212,177,94,.16), rgba(42,91,176,.12)); }
.bb-pop-item.leaf-active .lbl{ background:var(--hl); -webkit-background-clip:text;
  background-clip:text; -webkit-text-fill-color:transparent; }

/* ---------------- mobile ---------------- */
@media (max-width: 640px){
  /* hide Streamlit's own in-app chrome (toolbar/hamburger) on mobile —
     the bottom bar is the site's only nav there and this stuff just eats
     space over it. */
  [data-testid="stToolbar"], [data-testid="stDecoration"],
  [data-testid="stStatusWidget"], [data-testid="stAppDeployButton"],
  #MainMenu, footer{ display:none !important; }
  .neon-logo{ font-size:40px !important; }
  .neon-tag{ font-size:8px; letter-spacing:3px; }
  [data-testid="stAppViewContainer"] .block-container{ padding-bottom:108px !important; }
  .bottom-bar-wrap{ bottom:max(10px, env(safe-area-inset-bottom)); }
  .bottom-bar{ gap:0; padding:6px; }
  .khome .neon-logo{ font-size:24px !important; }
  .navlink{ font-size:14px; padding:14px 16px !important; letter-spacing:.3px; }
  h1{ font-size:1.5rem !important; }
  h2{ font-size:1.25rem !important; }
  h3{ font-size:1.15rem !important; }
  /* Same selector as the desktop rule, so this one actually wins. As plain
     .block-container it lost on specificity and phones kept the 48px desktop
     gutters — a 375px screen showed 279px of content. 12px edges is the
     right amount for dense tables on a phone. */
  [data-testid="stAppViewContainer"] .block-container{ --block-pad:12px;
    padding-left:var(--block-pad) !important; padding-right:var(--block-pad) !important;
    padding-top:2.5rem !important; }
  /* keep the band one line high — wrapping the chip underneath ate a third
     of a phone screen before any content showed */
  .masthead{ padding-top:10px; padding-bottom:10px; margin-bottom:16px;
    flex-wrap:nowrap; gap:10px; }
  /* inline-flex so the anchor's box is as wide as the emblem+wordmark it
     actually contains — as a block it reported a narrower width and the
     season line was laid out on top of the wordmark */
  .mh-home{ min-width:0; display:inline-flex; flex:0 0 auto; }
  .mh-home .neon-logo{ font-size:17px !important; }
  .mh-meta{ font-size:9px; letter-spacing:1.2px; flex:0 0 auto; }
  .masthead .topbar-chip{ padding:4px 10px 4px 4px; flex:0 0 auto; }
  .masthead .topbar-chip .txt .lbl{ font-size:10px; }
  .masthead .topbar-chip .liq-ring{ width:22px !important; height:22px !important; }
  .masthead .topbar-chip .liq-ring svg{ width:22px; height:22px; }
  /* flow the tall scroll panels with the page (no nested scrollbox) */
  .neonwrap{ max-height:none !important; }

  /* compact custom tables */
  table.lb{ font-size:11px; }
  table.lb th{ padding:5px 5px; font-size:8px; }
  table.lb td{ padding:4px 5px; }
  .hs{ width:22px; height:22px; margin-right:5px; }
  .lb .rk{ width:20px; }
  .lb .kept-badge, .lb .rk-badge{ font-size:8px; padding:1px 4px; margin-left:3px; }
  /* value board: drop Keep Yr (5) + ADP (7) so the essentials fit without scroll */
  .lb-value th:nth-child(5), .lb-value td:nth-child(5),
  .lb-value th:nth-child(7), .lb-value td:nth-child(7){ display:none; }
  /* rookies: drop the redundant Consensus ADP column (6) */
  .lb-rook th:nth-child(6), .lb-rook td:nth-child(6){ display:none; }
  /* title odds: drop Top Keepers (8) so the line fits without tall rows */
  .lb-odds th:nth-child(8), .lb-odds td:nth-child(8){ display:none; }

  /* team line-cards: single column */
  .kcards{ grid-template-columns:1fr; gap:10px; }
  .kcard h4{ font-size:13px; }
  .kcard .kp{ font-size:12px; padding:7px 12px; }

  /* contract cards: single column */
  .contract-grid{ grid-template-columns:1fr; }

  /* lottery bar rows: stack label above bar */
  .lottery-row{ flex-wrap:wrap; }
  .lottery-row-label{ flex:1 1 100%; }
  .lottery-row-bar{ flex:1 1 100%; }

  /* draft board: tiny + horizontal scroll */
  table.dboard{ font-size:9px; }
  table.dboard th{ padding:3px 2px; font-size:8px; }
  .dbcell{ height:auto; }
  table.dboard td.dbcell{ padding:2px 3px; }   /* win over Streamlit's td padding */
  .db-rd{ font-size:10px; }                      /* keep two-digit rounds legible */
}
/* ================= This Week: Draft Room layout, Kreeper skin =================
   Hero matchup card, action cards, panel tables, the slate, matchup cards and
   slot-by-slot rows. Ported from the approved remock. */
.mechip{ display:inline-flex; align-items:center; gap:8px; background:rgba(0,0,0,.26);
  border:1px solid rgba(255,255,255,.28); border-radius:999px; padding:4px 12px 4px 4px;
  font-size:12px; font-weight:600; color:#fff !important; text-decoration:none !important; white-space:nowrap; }
.mechip i{ font-style:normal; opacity:.7; }
/* the site-wide link rule ([data-testid=stMarkdownContainer] a, !important)
   would paint the chip, its initials and the picker cards accent-purple */
[data-testid="stMarkdownContainer"] a.mechip{ color:#fff !important; }
[data-testid="stMarkdownContainer"] a.tp{ color:var(--ink) !important; }
[data-testid="stMarkdownContainer"] span.av.av{ color:#111 !important; }   /* .av.av: beats the span reset below */
.mh-right{ display:flex; align-items:center; gap:14px; }
.av{ width:46px; height:46px; border-radius:10px; background:#fff; color:#111; display:inline-flex;
  align-items:center; justify-content:center; font-family:var(--font-display); font-size:17px;
  font-weight:700; flex:0 0 auto; }
.av.sm{ width:24px; height:24px; border-radius:50%; font-size:10px; }
.av.dim{ background:#d8d8de; }
/* manager photos: natural-colour circles (initials until a photo exists);
   the matchup covers use the gold/royal duotones instead (.xb-mg) */
i.mf.mf{ width:34px; height:34px; border-radius:50%; overflow:hidden; flex:none; display:inline-flex; align-items:center;
  justify-content:center; background:var(--panel2); border:2px solid var(--kr, #1f4e9c); font-style:normal; opacity:1;
  font-family:var(--font-display); font-weight:700; font-size:12px; color:var(--muted); line-height:1; }
i.mf.mf img{ width:100%; height:100%; object-fit:cover; display:block; }
i.mf.mchip{ padding:0;  width:24px; height:24px; border:none; font-size:9px; color:#111; background:#fff; }
i.mf.mm-mf{ width:52px; height:52px; }
i.mf.lead{ border-color:var(--kg, #d4b15e); box-shadow:0 0 0 2px rgba(212,177,94,.28); }
i.mf.last{ border-color:rgba(255,143,163,.55); }
.kx .mm.me .mm-s.a i.mf{ border-color:var(--kg, #d4b15e); }
td.two .tw{ display:flex; align-items:center; gap:10px; min-width:0; } td.two .tw > div{ min-width:0; }
.kx .sr-t{ display:flex; align-items:center; gap:10px; } .kx .sr-t > div{ min-width:0; }
.kx .sr-t i.mf{ width:38px; height:38px; } .kx .sr.me .sr-t i.mf{ border-color:var(--kg, #d4b15e); }
.kx .sr-tag{ display:inline-block; vertical-align:2px; margin-left:8px; font-family:Inter,sans-serif; font-style:normal; font-size:9px;
  font-weight:700; letter-spacing:.12em; text-transform:uppercase; padding:2px 7px; border-radius:999px; background:var(--kg, #d4b15e); color:#14110a; }
.kx .sr-tag.meal{ background:rgba(255,143,163,.14); color:#ff8fa3; box-shadow:inset 0 0 0 1px rgba(255,143,163,.4); }
.eyebrow{ font-size:10px; font-weight:600; letter-spacing:1.6px; text-transform:uppercase;
  color:var(--muted); margin:0 0 8px; }
.eyebrow.pad{ margin:16px 0 8px; }

.hero{ position:relative; border:1px solid var(--line); border-radius:14px; overflow:hidden; padding:18px 18px 0;
  background:var(--panel); border-top:3px solid var(--royal); }
.hrow{ display:flex; align-items:center; justify-content:space-between; gap:12px; }
.who{ display:flex; align-items:center; gap:12px; min-width:0; }
.who.r{ text-align:right; }
.who b{ display:block; font-family:var(--font-display); font-size:21px; font-weight:600; line-height:1.1; }
.who em{ font-style:normal; font-size:10px; font-weight:600; letter-spacing:1.2px; text-transform:uppercase; color:var(--muted); }
.wkpill{ font-size:10.5px; font-weight:600; letter-spacing:1.4px; color:#fff; border:1px solid rgba(255,255,255,.22);
  background:rgba(42,91,176,.22); border-radius:999px; padding:4px 12px; white-space:nowrap; }
.hnum{ display:flex; align-items:baseline; justify-content:space-between; margin:10px 0 8px; }
.hnum .big{ font-family:var(--font-display); font-size:58px; font-weight:600; line-height:1; }
.big.dim{ color:#9a9aa6; }
.hk{ font-size:10px; font-weight:600; letter-spacing:1.8px; color:var(--muted); text-transform:uppercase; }
.wpbar{ height:10px; border-radius:6px; background:rgba(255,255,255,.08); overflow:hidden; }
.wpbar.sm{ height:6px; margin:10px 0 6px; }
.wpbar i{ display:block; height:100%; background:var(--hl); border-radius:6px; }
.hrow.lab{ margin:8px 0 14px; font-size:11px; color:var(--muted); }
.hrow.lab b{ color:var(--teal); font-size:15px; }
.hcells{ display:grid; grid-template-columns:repeat(4,1fr); margin:0 -18px; border-top:1px solid var(--line); }
.hc{ padding:12px 18px 14px; border-left:1px solid var(--line); }
.hc:first-child{ border-left:none; }
.hc i{ display:block; font-style:normal; font-size:9.5px; font-weight:600; letter-spacing:1.5px; color:var(--muted); text-transform:uppercase; }
.hc b{ display:block; font-family:var(--font-display); font-size:24px; font-weight:600; margin:3px 0 1px; }
.hc b.good{ color:var(--teal); } .hc b.amber{ color:var(--amber); } .hc b.bad{ color:var(--red); }
.hc span{ font-size:11.5px; color:var(--muted); }
.lockline{ font-size:10.5px; font-weight:600; letter-spacing:1.4px; color:var(--muted); margin:14px 0 16px; text-transform:uppercase; }
.lockline b{ color:var(--g1); }

.todo{ --c:var(--amber); display:flex; gap:14px; align-items:center; background:var(--panel);
  border:1px solid var(--line); border-radius:10px; padding:13px 14px; margin-bottom:8px; box-shadow:inset 3px 0 0 var(--c); }
.todo.bad{ --c:var(--red); } .todo.good{ --c:var(--teal); }
.todo .ic{ width:30px; height:30px; border-radius:8px; border:1px solid var(--c); color:var(--c);
  display:flex; align-items:center; justify-content:center; flex:0 0 auto; }
.todo b{ display:block; font-size:14px; font-weight:600; }
.todo span{ font-size:12px; color:var(--muted); }
.todo span b{ display:inline; color:var(--ink); }
.todo .tv{ margin-left:auto; text-align:right; }
.todo .tv b{ font-family:var(--font-display); font-size:22px; color:var(--c); }
.todo .tv i{ font-style:normal; font-size:9px; font-weight:600; letter-spacing:1.4px; color:var(--muted); }
.todo-foot{ font-size:12px; color:var(--muted); background:var(--panel); border:1px solid var(--line);
  border-radius:10px; padding:11px 14px; }
.todo-foot b{ color:var(--ink); }

table.dt{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line);
  border-radius:10px; overflow:hidden; font-size:13.5px; }
table.dt td{ padding:8px 12px; border-top:1px solid var(--line); vertical-align:middle; }
table.dt tr:first-child td{ border-top:none; }
table.dt td.two b{ display:block; font-weight:600; font-size:13.5px; }
table.dt td.two span{ display:block; font-size:10.5px; color:var(--muted); margin-top:2px; }
table.dt td.two.w b{ color:var(--teal); }
table.dt td.two b .pos{ display:inline !important; font-size:10px; color:var(--muted); font-weight:500; margin-left:4px; }
table.dt td.rk{ font-family:var(--font-display); font-weight:600; color:var(--muted); font-size:16px; width:30px; text-align:center; }
table.dt td.num{ text-align:right; white-space:nowrap; font-weight:500; }
table.dt td.mut{ color:var(--muted); }
table.dt tr.swap td{ background:rgba(240,179,87,.08); }
.slot{ display:inline-block; min-width:42px; text-align:center; font-size:10px; font-weight:700;
  border:1px solid; border-radius:6px; padding:3px 6px; }
td.barc{ width:30%; }
.bar{ height:6px; border-radius:4px; background:rgba(255,255,255,.07); overflow:hidden; }
.bar i{ display:block; height:100%; background:var(--hl); border-radius:4px; }

.strip{ display:grid; grid-template-columns:repeat(auto-fill,minmax(118px,1fr)); gap:6px; margin-bottom:6px; }
.gm{ display:grid; grid-template-columns:1fr auto; gap:1px 8px; background:var(--panel); border:1px solid var(--line);
  border-radius:8px; padding:8px 10px; font-size:12px; }
.gm b{ text-align:right; } .gm em{ grid-column:1/-1; font-style:normal; font-size:9.5px; font-weight:600;
  letter-spacing:1.2px; color:var(--muted); margin-top:3px; }
.gm.in{ border-color:rgba(127,216,180,.6); } .gm.in em{ color:var(--teal); }
.gm.pre{ border-color:rgba(212,177,94,.55); } .gm.pre em{ color:var(--g1); }
.gm.post{ color:var(--muted); padding:6px 9px; font-size:11px; }

.lcard{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }
.lcard.mine{ border-color:rgba(42,91,176,.5); box-shadow:0 0 0 1px rgba(42,91,176,.2) inset; margin-bottom:12px; padding-bottom:4px; }
.lhead{ display:grid; grid-template-columns:1fr auto 1fr; align-items:center; gap:10px; }
.lhead .two b{ font-family:var(--font-display); font-size:17px; font-weight:600; display:block; }
.lhead .two span{ font-size:10.5px; color:var(--muted); display:block; }
.lhead .two:last-child{ text-align:right; }
.lhead .two.w b{ color:var(--teal); }
.ls{ font-family:var(--font-display); font-size:30px; font-weight:600; display:flex; gap:8px; align-items:baseline; }
.ls span{ color:var(--muted); font-size:18px; } .ls .dim{ color:#9a9aa6; }
.lfoot{ display:flex; justify-content:space-between; font-size:10.5px; color:var(--muted); gap:8px; }
.lfoot b{ color:var(--ink); }
.lgrid{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; }
.lgrid .lhead{ grid-template-columns:1fr; gap:4px; }
.lgrid .lhead .two:last-child{ text-align:left; }
.lgrid .ls{ font-size:24px; } .lgrid .lfoot .mid{ display:none; }
.forow{ display:grid; grid-template-columns:1fr 64px 1fr; align-items:center; border-top:1px solid var(--line);
  margin:0 -14px; padding:0 14px; }
.fo{ display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 0; }
.fo.r{ flex-direction:row-reverse; text-align:right; }
.fn b{ display:block; font-size:13.5px; font-weight:600; }
.fn em{ font-style:normal; font-size:10px; color:var(--muted); }
.fp{ font-family:var(--font-display); font-size:20px; font-weight:600; }
.fo.live .fn em{ color:var(--g1); } .fo.inplay .fn em{ color:var(--teal); }
.fp .proj{ color:var(--muted); font-size:15px; }
.fp .proj::before{ content:"proj "; font-family:var(--font-body); font-size:9px; }
.fm{ display:flex; flex-direction:column; align-items:center; gap:3px; }
.fm i{ font-style:normal; font-size:10px; color:var(--muted); }
.fm i.pos{ color:var(--teal); } .fm i.neg{ color:var(--red); }
.gs{ display:none; }

.picker h3{ font-family:var(--font-display) !important; font-weight:600 !important; font-size:26px !important;
  text-transform:uppercase; margin:2px 0 6px !important; padding:0 !important; }
.picker p{ margin:0 0 14px; font-size:13px; line-height:1.55; color:var(--muted); }
.tpgrid{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }
a.tp{ display:block; border:1px solid var(--line); border-radius:10px; padding:10px 12px; background:var(--panel2);
  text-decoration:none !important; color:var(--ink) !important; }
a.tp b{ display:block; font-size:13.5px; } a.tp em{ font-style:normal; font-size:11px; color:var(--muted); }
a.tp:hover, a.tp.on{ background:linear-gradient(var(--panel2),var(--panel2)) padding-box, var(--hl) border-box;
  border:1px solid transparent; }
.wk-cols{ display:grid; grid-template-columns:1fr 1.15fr; gap:20px; align-items:start; }

/* Slot chips carry their colour in --c, set inline per position. */
[data-testid="stMarkdownContainer"] .hero .big.dim, [data-testid="stMarkdownContainer"] .ls .dim{ color:#9a9aa6 !important; }
.kt span, .kc-top .pos, .ka{ color:var(--muted); }
[data-testid="stMarkdownContainer"] .kgrid span.chip.amber.amber{ color:var(--amber) !important; border-color:rgba(240,179,87,.4); }
[data-testid="stMarkdownContainer"] span.chip.good.good{ color:var(--teal) !important; }
[data-testid="stMarkdownContainer"] span.chip.bad.bad{ color:var(--red) !important; }
/* .slot.slot: out-ranks the inherit reset above, which carries a table.dt */
[data-testid="stMarkdownContainer"] span.slot.slot{ color:var(--c, var(--muted)) !important; border-color:color-mix(in srgb, var(--c, #8a8a95) 35%, transparent);
  background:color-mix(in srgb, var(--c, #8a8a95) 8%, transparent); }

/* keeper outlook: the five-slot tray, then one card per player with his ladder */
.hero.kh{ padding:0; } .hero.kh .hcells{ margin:0; border-top:none; }
.ktray{ display:grid; grid-template-columns:repeat(5,1fr); gap:8px; }
.kt{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 10px; text-align:center; }
.kt i{ display:block; font-style:normal; font-size:9.5px; font-weight:600; letter-spacing:1.4px; text-transform:uppercase; color:var(--muted); margin-bottom:8px; }
.kt .kh-img{ width:52px; height:52px; border-radius:50%; object-fit:cover; background:var(--panel2); display:block; margin:0 auto 8px; }
.kt b{ display:block; font-size:13px; font-weight:600; line-height:1.2; }
.kt span{ display:block; font-size:11px; margin-top:3px; }
.kt em{ font-style:normal; font-weight:600; } .kt em.good{ color:var(--teal); } .kt em.bad{ color:var(--red); }
.kt.empty{ border-style:dashed; opacity:.6; } .kt.empty b{ font-family:var(--font-display); font-size:20px; margin:18px 0 4px; }
.kgrid{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.kcard2{ display:flex; align-items:center; gap:12px; background:var(--panel); border:1px solid var(--line);
  border-radius:12px; padding:12px 14px; }
.kcard2.keep{ box-shadow:inset 3px 0 0 var(--teal); } .kcard2.next{ box-shadow:inset 3px 0 0 var(--amber); }
.kcard2 .kh-img{ width:44px; height:44px; border-radius:50%; object-fit:cover; background:var(--panel2); flex:0 0 auto; }
.kc-main{ flex:1; min-width:0; }
.kc-top{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.kc-top b{ font-size:14px; font-weight:600; } .kc-top .pos{ font-size:11px; }
.kc-top .chip{ margin-left:auto; }
.kladder{ display:flex; align-items:center; gap:6px; margin:8px 0 6px; flex-wrap:wrap; }
.ks{ display:inline-flex; flex-direction:column; align-items:center; background:var(--panel2); border:1px solid var(--line);
  border-radius:8px; padding:3px 9px; min-width:54px; }
.ks i{ font-style:normal; font-size:9px; font-weight:600; letter-spacing:1px; color:var(--muted); }
.ks b{ font-family:var(--font-display); font-size:15px; font-weight:600; }
.ks.now{ border-color:rgba(42,91,176,.55); background:rgba(42,91,176,.12); }
.ka{ font-size:12px; } .kb{ font-size:12px; color:var(--red) !important; font-weight:600; }
.kc-how{ font-size:11px; color:var(--muted); }
.kv{ text-align:right; flex:0 0 auto; }
.kv b{ display:block; font-family:var(--font-display); font-size:24px; font-weight:600; line-height:1; }
.kv i{ font-style:normal; font-size:9px; font-weight:600; letter-spacing:1.2px; color:var(--muted); text-transform:uppercase; }
.kv.good b{ color:var(--teal); } .kv.bad b{ color:var(--red); }

@media (max-width: 760px){
  .wk-cols{ grid-template-columns:1fr; }
  .hero .wkpill, .mh-right .mh-meta{ display:none; }
  .who{ flex:1 1 0; gap:8px; } .who.r{ justify-content:flex-end; }
  .who b{ font-size:15px; } .who em{ font-size:8.5px; letter-spacing:.8px; }
  .av{ width:34px; height:34px; font-size:13px; border-radius:8px; }
  .hnum .big{ font-size:42px; }
  .hcells{ grid-template-columns:1fr 1fr; } .hc:nth-child(3){ border-left:none; }
  .hc:nth-child(n+3){ border-top:1px solid var(--line); } .hc b{ font-size:20px; }
  .lgrid{ grid-template-columns:1fr; }
  .lhead .two b{ font-size:14px; } .ls{ font-size:22px; }
  .gl{ display:none; } .gs{ display:inline; } .fp{ font-size:17px; } .fn b{ font-size:12px; line-height:1.25; }
  .forow{ grid-template-columns:1fr 46px 1fr; } .fo{ gap:6px; } .slot{ min-width:36px; padding:2px 4px; font-size:9px; }
  .tpgrid{ grid-template-columns:1fr; }
  table.lb .pf{ display:none; } .pbar{ min-width:36px; }
  table.lb td.two b{ font-size:12.5px; line-height:1.25; } .chip{ padding:2px 6px; letter-spacing:.4px; }
  .ktray{ grid-template-columns:repeat(3,1fr); } .kgrid{ grid-template-columns:1fr; }
  .kt .kh-img{ width:40px; height:40px; } .kt b{ font-size:12px; }
  td.barc{ width:22%; }
}

/* injury-risk badge in lineup rows: grey when it's the usual in-game risk,
   amber worth watching, coral high, solid coral out. Doubled classes beat
   the markdown-span colour reset. */
table.dt td.risk{ width:1%; white-space:nowrap; text-align:right; padding-left:4px; padding-right:4px; }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp{ display:inline-block; font-size:10.5px; font-weight:600;
  padding:2px 7px; border-radius:999px; border:1px solid var(--line); color:var(--muted) !important; }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.watch{ color:var(--amber) !important;
  border-color:color-mix(in srgb, var(--amber) 45%, transparent); }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.high{ color:var(--red) !important;
  border-color:color-mix(in srgb, var(--red) 50%, transparent); }
[data-testid="stMarkdownContainer"] :is(td.risk, .xl-r) span.rkp.rkp.out{ color:var(--accent-ink) !important; background:var(--red); border-color:var(--red); }


/* ==== The editorial look (from the Draft Room), in royal / gold / black ====
   Royal does the Draft Room's red job (the page wants you to act), black with
   a gold edge its status job; gold where it had cream. */
.kx{ --kr:#1f4e9c; --kr2:#2a5bb0; --kg:#d4b15e; --kink:#101013; --kl:#2a2a30; }
/* heroes */
.kx.bh{ position:relative; display:grid; grid-template-columns:1fr; align-items:end; border-radius:12px; overflow:hidden;
  min-height:200px; margin:0 0 14px; }
.kx.bh.has-grid{ grid-template-columns:1fr auto; }
.kx.bh.royal{ background:var(--kr); } .kx.bh.ink{ background:var(--kink); box-shadow:inset 0 0 0 1px var(--kl); }
.kx.bh.ink::after{ content:""; position:absolute; left:0; top:0; bottom:0; width:5px; background:var(--kg); z-index:3; }
.kx.bh.ink::before{ content:""; position:absolute; right:0; top:0; bottom:0; width:42%; z-index:0;
  background:radial-gradient(ellipse 60% 75% at 72% 100%,rgba(42,91,176,.6),transparent 70%); }
.kx.bh.ink.has-grid::before{ display:none; }
.kx .bh-l{ position:relative; z-index:2; padding:16px 22px 18px; }
[data-testid="stMarkdownContainer"] .kx .bh-k{ display:block; font-size:10.5px; letter-spacing:.18em; font-weight:700; color:var(--kg) !important; text-transform:uppercase; }
[data-testid="stMarkdownContainer"] .kx.royal .bh-k{ color:#f2deaa !important; }
.kx .bh-n{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:120px; line-height:.92; color:var(--ink); margin-top:20px; }
.kx.ink .bh-n{ color:var(--kg); }
.kx .bh-l em{ display:block; font-family:'Playfair Display',serif; font-style:italic; font-weight:700; font-size:22px; color:var(--ink);
  margin-top:6px; max-width:46ch; line-height:1.25; }
.kx .bh-l em b{ font-style:normal; text-decoration:underline; text-decoration-color:var(--kg); text-underline-offset:4px; }
.kx .bh-grid{ position:relative; z-index:2; display:grid; grid-template-columns:repeat(2,minmax(140px,1fr)); align-self:stretch;
  border-left:1px solid rgba(212,177,94,.25); }
.kx .bh-grid div{ padding:11px 15px; border-bottom:1px solid rgba(212,177,94,.18); border-right:1px solid rgba(212,177,94,.18); }
[data-testid="stMarkdownContainer"] .kx .bh-grid span{ display:block; font-size:10px; letter-spacing:.14em; color:var(--kg) !important; text-transform:uppercase; }
.kx .bh-grid b{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:34px; color:var(--ink); }
.kx .bh-grid i{ font-style:normal; font-size:11.5px; color:var(--muted); }
.kx .bh-duo{ position:absolute; right:3%; bottom:0; height:112%; max-height:260px; object-fit:cover !important; object-position:center bottom !important; z-index:1; }
.kx.royal .bh-duo{ filter:grayscale(1) contrast(1.15); mix-blend-mode:multiply; opacity:.95; }
.kx.ink .bh-duo{ filter:grayscale(1) contrast(1.2); opacity:.8;
  -webkit-mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%); mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%); }
/* scoreboard */
.kx.xb{ display:grid; grid-template-columns:1fr 280px 1fr; border-radius:12px 12px 0 0; overflow:hidden; min-height:176px; }
.kx .xb-s{ display:flex; align-items:flex-end; gap:14px; padding:14px 20px; overflow:hidden; min-width:0; }
.kx .xb-s.me{ background:var(--kr); justify-content:flex-end; } .kx .xb-s.op{ background:var(--kink); box-shadow:inset 0 0 0 1px var(--kl); }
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
.kx .xb-vs{ display:inline-block; font-family:'Oswald',sans-serif; font-weight:700; font-style:italic; font-size:20px; line-height:1;
  color:#14110a; background:var(--kg); padding:4px 10px; border-radius:4px; transform:skewX(-8deg); margin-bottom:8px;
  box-shadow:0 6px 18px rgba(0,0,0,.45); }
@media (max-width:760px){
  /* the halves touch on a phone: VS moves onto their seam, photos dim under the score */
  .kx.xb{ position:relative; }
  .kx .xb-vs{ position:absolute; left:50%; top:59px; translate:-50% -50%; transform:skewX(-8deg); z-index:3; font-size:15px; margin:0; }
  .kx .xb-s .xb-ph.xb-mg{ max-width:78%; opacity:.55; }
  .kx .xb-s.op .xb-ph.xb-mg{ opacity:.5; }
  .kx .xb-s.me.fight{ padding-right:24px; } .kx .xb-s.op.fight{ padding-left:24px; }  /* room for VS */
}
.kx .xb-s.op .xb-ph{ opacity:.6; -webkit-mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%);
  mask-image:radial-gradient(ellipse 56% 92% at 50% 100%,#000 62%,transparent 100%); }
.kx .xb-t{ min-width:0; } .kx .xb-t b{ white-space:nowrap; } .kx .xb-t i{ display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .xb-t span{ display:block; font-size:10.5px; letter-spacing:.16em; font-weight:700; color:#f2deaa !important;
  text-transform:uppercase; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .xb-s.op .xb-t span{ color:var(--kg) !important; }
.kx .xb-t b{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:76px; line-height:.98; color:var(--ink); }
.kx .xb-s.op .xb-t b{ color:#b9b9c2; }
.kx .xb-t i{ font-style:normal; font-size:12px; color:#cfe0ff; } .kx .xb-s.op .xb-t i{ color:var(--muted); }
.kx .xb-m{ background:#08080a; box-shadow:inset 0 1px 0 var(--kl), inset 0 -1px 0 var(--kl); display:flex; flex-direction:column;
  align-items:center; justify-content:center; padding:10px; }
[data-testid="stMarkdownContainer"] .kx .xb-k{ font-family:'Roboto Mono',monospace; font-size:10px; letter-spacing:.14em; color:var(--kg) !important; text-transform:uppercase; }
.kx .xb-m b{ font-family:'Anton',sans-serif; font-weight:400; font-size:84px; line-height:1; color:var(--kg); }
.kx .xb-m sup{ font-size:30px; }
.kx .xb-m em{ font-family:'Playfair Display',serif; font-style:italic; font-size:16px; color:var(--muted); }
.kx .xb-bar{ width:80%; height:6px; background:var(--kl); border-radius:99px; margin-top:10px; overflow:hidden; }
.kx .xb-bar i{ display:block; height:100%; background:linear-gradient(90deg,var(--kr2),var(--kg)); }
.kx.xb-tiles{ display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--kl); border:1px solid var(--kl); border-top:0;
  border-radius:0 0 12px 12px; overflow:hidden; margin-bottom:12px; }
.kx.xb-tiles div{ background:var(--kink); padding:10px 14px; min-width:0; }
[data-testid="stMarkdownContainer"] .kx.xb-tiles span{ display:block; font-size:10px; letter-spacing:.14em; color:var(--dim) !important; text-transform:uppercase; }
.kx.xb-tiles b{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:28px; color:var(--ink); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx.xb-tiles b.amber{ color:var(--kg); }
.kx.xb-tiles i{ font-style:normal; font-size:11.5px; color:var(--muted); }
/* Game of the Week (app._render_gotw): both managers in gold, facing off, the
   stakes as the cover number; then the tale of the tape and who it moves.
   Spans need the stMarkdownContainer prefix + !important to beat the ink reset. */
.kx.gw{ display:grid; grid-template-columns:1fr 280px 1fr; min-height:200px; border-radius:12px 12px 0 0; overflow:hidden;
  background:radial-gradient(70% 120% at 50% 100%,rgba(212,177,94,.16),transparent 70%),#0a0a0c;
  box-shadow:inset 0 0 0 1px var(--kl); border-bottom:3px solid var(--kg); }
.kx .gw-s{ position:relative; overflow:hidden; display:flex; align-items:center; padding:0 22px; min-width:0; }
.kx .gw-s.l{ justify-content:flex-end; text-align:right; }
.kx .gw-ph{ position:absolute; top:0; bottom:0; height:100%; width:auto; max-width:62%; aspect-ratio:1 / 1; object-fit:cover !important;
  object-position:center 20% !important; z-index:0; -webkit-mask-image:linear-gradient(to right,#000 72%,transparent);
  mask-image:linear-gradient(to right,#000 72%,transparent); }
.kx .gw-s.l .gw-ph{ left:0; } .kx .gw-s.r .gw-ph{ right:0; transform:scaleX(-1); }
.kx .gw-t{ position:relative; z-index:1; min-width:0; }
[data-testid="stMarkdownContainer"] .kx .gw-t span{ display:block; font-size:10.5px; letter-spacing:.16em; font-weight:700; text-transform:uppercase; color:var(--kg) !important;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .gw-t b{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:64px; line-height:1; text-transform:uppercase; color:var(--ink); }
.kx .gw-t i{ display:block; font-style:normal; font-size:12.5px; color:#cfcfd6; }
.kx .gw-t em{ font-style:normal; font-weight:700; } .kx .gw-t em.up{ color:var(--teal, #7fd8b4); } .kx .gw-t em.dn{ color:#ff8fa3; }
.kx .gw-m{ display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:12px; }
[data-testid="stMarkdownContainer"] .kx .gw-k{ font-family:'Roboto Mono',monospace; font-size:10px; letter-spacing:.14em; text-transform:uppercase; color:var(--kg) !important; }
[data-testid="stMarkdownContainer"] .kx .gw-vs{ font-family:'Oswald',sans-serif; font-weight:700; font-style:italic; font-size:18px; line-height:1; color:#14110a !important;
  background:var(--kg); padding:4px 10px; border-radius:4px; transform:skewX(-8deg); margin:8px 0 2px; }
.kx .gw-m b{ font-family:'Anton',sans-serif; font-weight:400; font-size:76px; line-height:1; color:var(--kg); }
.kx .gw-m em{ font-family:'Playfair Display',serif; font-style:italic; font-size:15px; color:#d8d8de; }
[data-testid="stMarkdownContainer"] .kx .gw-sub{ font-size:11px; color:var(--muted) !important; margin-top:4px; }
.kx.gw-tiles .amber{ color:var(--kg); }
.gw-cols{ margin-top:14px; }
/* tale of the tape */
.kx.gw-tape, .kx.gw-ride{ background:var(--kink); border:1px solid var(--kl); border-radius:12px; padding:12px 14px; }
.kx .gw-th{ display:grid; grid-template-columns:auto 1fr 1fr auto; gap:10px; align-items:center; margin-bottom:6px; }
.kx .gw-th b{ display:block; font-family:'Oswald',sans-serif; font-weight:600; font-size:15px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .gw-th span{ font-size:11px; color:var(--muted) !important; } .kx .gw-th .r{ text-align:right; } .kx .gw-th > div{ min-width:0; }
.kx .gw-tp{ display:grid; grid-template-columns:minmax(0,1fr) 52px 120px 52px minmax(0,1fr); gap:8px; align-items:center; padding:8px 0; border-top:1px solid var(--kl); }
.kx .gw-n{ font-size:13.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .gw-n.r{ text-align:right; }
[data-testid="stMarkdownContainer"] .kx .gw-n span{ margin-left:5px; font-size:10px; font-weight:500; color:var(--muted) !important; }
.kx .gw-p{ font-family:'Anton',sans-serif; font-weight:400; font-size:22px; text-align:center; color:#9d9da6; }
.kx .gw-p.w{ color:var(--ink); } .kx .gw-p.pj{ font-style:italic; }
.kx .gw-key{ margin-top:6px; font-size:10.5px; color:var(--muted); } .kx .gw-key i{ font-style:italic; color:var(--ink); }
.kx .gw-e{ display:grid; grid-template-columns:1fr 36px 1fr; align-items:center; }
[data-testid="stMarkdownContainer"] .kx .gw-e span{ text-align:center; font-family:'Roboto Mono',monospace; font-size:9.5px; letter-spacing:.1em; color:var(--kg) !important; }
.kx .gw-h{ height:6px; background:rgba(255,255,255,.06); border-radius:4px; overflow:hidden; display:flex; } .kx .gw-h.l{ justify-content:flex-end; }
.kx .gw-h i{ display:block; height:100%; background:var(--kg); }
.kx .gw-note{ margin-top:10px; background:rgba(212,177,94,.08); border:1px solid rgba(212,177,94,.3); border-radius:10px; padding:9px 12px;
  font-size:12.5px; line-height:1.5; color:#e8e2d0; } .kx .gw-note b{ color:var(--kg); }
i.mf.gw-f{ width:40px; height:40px; border-color:var(--kg, #d4b15e); }
/* what's riding on it */
.kx .gw-leg{ display:flex; gap:16px; flex-wrap:wrap; margin-bottom:6px; }
[data-testid="stMarkdownContainer"] .kx .gw-leg span{ font-size:11.5px; color:var(--muted) !important; } [data-testid="stMarkdownContainer"] .kx .gw-leg span.dim{ opacity:.7; }
.kx .gw-leg .gw-dot{ position:static; display:inline-block; transform:none; margin-right:6px; vertical-align:-2px; }
.kx .gw-rd{ display:grid; grid-template-columns:34px 70px 1fr 84px; gap:10px; align-items:center; padding:6px 0; border-top:1px solid var(--kl); }
.kx .gw-rd b{ font-family:'Oswald',sans-serif; font-weight:600; font-size:14.5px; }
.kx .gw-tr{ position:relative; height:10px; border-radius:6px; background:rgba(255,255,255,.06); }
.kx .gw-tr::after{ content:""; position:absolute; left:50%; top:-4px; bottom:-4px; width:1px; background:rgba(255,255,255,.16); }
.kx .gw-band{ position:absolute; top:0; bottom:0; background:rgba(212,177,94,.25); border-radius:6px; }
.kx .gw-dot{ position:absolute; top:50%; width:14px; height:14px; border-radius:50%; transform:translate(-50%,-50%); border:2px solid #0c0c0e; }
.kx .gw-dot.a{ background:#5b86c9; } .kx .gw-dot.b{ background:var(--kg); }
[data-testid="stMarkdownContainer"] .kx .gw-nums{ font-size:12px; text-align:right; } .kx .gw-nums em{ font-style:normal; font-weight:700; }
.kx .gw-nums em.a{ color:#8fb0e6; } .kx .gw-nums em.b{ color:var(--kg); }
/* Home: link through to Matchup; one-line risk note with the long version in a tooltip */
[data-testid="stMarkdownContainer"] a.to-matchup{ display:inline-block; margin-top:10px; font-size:13px; font-weight:600;
  color:var(--kg, #d4b15e) !important; text-decoration:none; }
[data-testid="stMarkdownContainer"] a.to-matchup:hover{ text-decoration:underline; }
.risk-line{ margin-top:4px; font-size:12px; color:var(--muted); }
[data-testid="stMarkdownContainer"] .risk-tip{ color:var(--muted) !important; cursor:help; border-bottom:1px dotted var(--dim); }
.risk-tip b{ color:var(--kg, #d4b15e); font-weight:600; }
/* pre-season pages once the draft is done */
.ls-note{ background:rgba(212,177,94,.08); border:1px solid rgba(212,177,94,.3); border-radius:10px; padding:9px 12px;
  font-size:13px; line-height:1.5; margin:0 0 12px; color:#e8e2d0; }
.ls-note b{ color:var(--kg, #d4b15e); }
/* your rooting card (Home) */
.kx.rc{ background:var(--kink); border:1px solid var(--kl); border-radius:12px; padding:12px 14px; margin:14px 0 4px; }
.kx .rc-h{ display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; margin-bottom:10px; }
[data-testid="stMarkdownContainer"] .kx .rc-h span{ font-size:10.5px; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:var(--kg) !important; }
.kx .rc-h b{ font-family:'Anton',sans-serif; font-weight:400; font-size:28px; line-height:1; color:var(--kg); }
.kx .rc-h em{ font-style:normal; font-size:12px; color:var(--muted); }
.kx .rc-row{ display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:8px; }
.kx .rc-c{ display:flex; align-items:center; gap:10px; background:rgba(255,255,255,.03); border:1px solid var(--kl); border-radius:10px; padding:8px 10px; min-width:0; }
.kx .rc-c > div{ min-width:0; } .kx .rc-c b{ display:block; font-family:'Oswald',sans-serif; font-weight:600; font-size:15px; }
.kx .rc-c b i{ font-style:normal; color:var(--kg); }
[data-testid="stMarkdownContainer"] .kx .rc-c span{ display:block; font-size:11px; color:var(--muted) !important; }
.kx .rc-c em{ font-style:normal; font-size:11px; font-weight:700; } .kx .rc-c em.up{ color:var(--teal, #7fd8b4); } .kx .rc-c em.dn{ color:#ff8fa3; }
/* week in review (Home) */
.kx.wr{ grid-template-columns:repeat(var(--wr-cols,4),1fr); border-radius:12px; border-top:1px solid var(--kl); overflow:hidden; }
.kx.wr b{ font-size:22px; }
.kx.wr-bench{ margin-top:12px; background:var(--kink); border:1px solid var(--kl); border-radius:12px; padding:12px 14px; }
.kx .wr-b{ display:grid; grid-template-columns:34px 80px 1fr 52px; gap:10px; align-items:center; padding:5px 0; }
.kx .wr-b b{ font-family:'Oswald',sans-serif; font-weight:600; font-size:14px; }
.kx .wr-bar{ height:7px; background:rgba(255,255,255,.06); border-radius:4px; overflow:hidden; }
.kx .wr-bar i{ display:block; height:100%; background:linear-gradient(90deg,var(--kr2),var(--kg)); }
.kx .wr-b em{ font-style:normal; font-family:'Anton',sans-serif; font-size:17px; text-align:right; color:var(--ink); }
/* the Grid hero (app._render_grid_hero), found by the marker in its srcdoc: shorter on a phone */
@media (max-width:760px){ iframe[srcdoc*="kreeper-grid-hero"]{ height:300px !important; }
  /* Streamlit sizes the container itself (no stylesheet rule to beat), so cap it */
  [data-testid="stElementContainer"]:has(> iframe[srcdoc*="kreeper-grid-hero"]){ max-height:300px; overflow:hidden; } }
/* the playoff Bracket Grid (kreeper/static/grid_playoffs.html) needs more room on a phone: its camera takes sit in a row under the 3D view */
@media (max-width:760px){ iframe[srcdoc*="kreeper-grid-hero"][srcdoc*="kreeper-po-grid"]{ height:600px !important; }
  [data-testid="stElementContainer"]:has(> iframe[srcdoc*="kreeper-po-grid"]){ max-height:600px; } }
@media (max-width:760px){ .kx.wr{ grid-template-columns:repeat(2,1fr); } .kx .rc-row{ grid-template-columns:repeat(2,minmax(0,1fr)); } .kx .wr-b{ grid-template-columns:30px 70px 1fr 46px; } }
/* ---- 3D motion ---- */
/* 1. fight-night entrance (app._intro adds .in once per page load) */
.kx.gw.in .gw-s.l, .kx.xb.in .xb-s.me{ animation:kx-inL .9s cubic-bezier(.2,.9,.2,1) both; }
.kx.gw.in .gw-s.r, .kx.xb.in .xb-s.op{ animation:kx-inR .9s cubic-bezier(.2,.9,.2,1) both; }
[data-testid="stMarkdownContainer"] .kx.gw.in .gw-vs, [data-testid="stMarkdownContainer"] .kx.xb.in .xb-vs{ animation:kx-vs 1s .5s cubic-bezier(.3,1.6,.4,1) backwards; }  /* backwards: hand the badge back to its own transform (centred on a phone) */
.kx.gw.in .gw-m b, .kx.gw.in .gw-m em, .kx.xb.in .xb-m b, .kx.xb.in .xb-m em{ animation:kx-up .6s .9s ease-out both; }
.kx.gw.in, .kx.xb.in{ animation:kx-shake .35s 1s ease-out; }
@keyframes kx-inL{ from{ transform:perspective(900px) translateX(-55%) translateZ(-260px) rotateY(32deg); opacity:0; } to{ transform:none; opacity:1; } }
@keyframes kx-inR{ from{ transform:perspective(900px) translateX(55%) translateZ(-260px) rotateY(-32deg); opacity:0; } to{ transform:none; opacity:1; } }
@keyframes kx-vs{ 0%{ transform:perspective(400px) scale(3) rotateY(540deg) skewX(-8deg); opacity:0; } 70%{ opacity:1; }
  100%{ transform:perspective(400px) scale(1) rotateY(0) skewX(-8deg); } }
@keyframes kx-up{ from{ transform:translateY(14px); opacity:0; } to{ transform:none; opacity:1; } }
@keyframes kx-shake{ 0%,100%{ translate:0; } 25%{ translate:-5px 0; } 50%{ translate:4px 0; } 75%{ translate:-2px 0; } }
/* 2. tilt + shine (pointer handler in app._MOTION_JS sets the transform and --sx) */
.kx.gw, .kx.xb{ position:relative; transition:transform .15s ease-out; }
.kx.gw::after, .kx.xb::after{ content:""; position:absolute; inset:0; z-index:4; pointer-events:none; mix-blend-mode:screen;
  background:linear-gradient(105deg,transparent 35%,rgba(255,236,180,.2) 48%,transparent 60%); background-size:250% 100%;
  background-position:var(--sx,130%) 0; transition:background-position .15s ease-out; }
/* 3. split-flap scores on Live (app._flap); spans need the container prefix to beat .mm-s span */
[data-testid="stMarkdownContainer"] .kx .fl{ display:inline-flex !important; gap:.05em; vertical-align:top; font-size:inherit !important; letter-spacing:0 !important;
  color:inherit !important; text-transform:none !important; overflow:visible !important; }
[data-testid="stMarkdownContainer"] .kx .fl span{ display:block !important; font-size:inherit !important; letter-spacing:0 !important; color:inherit !important;
  text-transform:none !important; white-space:nowrap; }
[data-testid="stMarkdownContainer"] .kx .fl span.fd{ position:relative; display:inline-block !important; width:.6em; height:1.08em; line-height:1.08em; text-align:center;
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
.kx .fl-d{ display:inline-block; vertical-align:top; margin-left:6px; font-family:Inter,sans-serif; font-style:normal; font-size:12px; font-weight:700;
  color:var(--teal, #7fd8b4); animation:kx-gain 2.4s ease-out both; }
@keyframes kx-gain{ 0%{ opacity:0; transform:translateY(6px); } 15%,70%{ opacity:1; transform:none; } 100%{ opacity:0; } }
/* 4. manager cards: hover tilts, tap flips (app._MOTION_JS) */
.kx.mcards{ display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); gap:16px; }
.kx .mcard{ perspective:900px; height:290px; cursor:pointer; outline:none; }
.kx .mcard:focus-visible .mc-f, .kx .mcard:focus-visible .mc-b{ box-shadow:0 0 0 2px var(--kg); }
.kx .mc-in{ position:relative; width:100%; height:100%; transform-style:preserve-3d; transition:transform .75s cubic-bezier(.3,1.3,.4,1); }
.kx .mcard.on .mc-in{ transform:rotateY(180deg); }
@media (hover:hover){ .kx .mcard:hover:not(.on) .mc-in{ transform:rotateY(-12deg) rotateX(6deg); } }
.kx .mc-f, .kx .mc-b{ position:absolute; inset:0; border-radius:14px; overflow:hidden; backface-visibility:hidden; -webkit-backface-visibility:hidden;
  border:1px solid rgba(212,177,94,.45); background:var(--kink); }
.kx .mcard.me .mc-f, .kx .mcard.me .mc-b{ border-color:var(--kg); box-shadow:0 0 0 1px var(--kg); }
.kx .mc-f img{ display:block; width:100%; height:72%; object-fit:cover !important; }
.kx .mc-ini{ display:flex; align-items:center; justify-content:center; height:72%; font-family:'Oswald',sans-serif; font-style:normal; font-weight:700;
  font-size:56px; color:rgba(255,255,255,.75); background:linear-gradient(160deg,#1f4e9c,#0c1a33); }
.kx .mc-rk{ position:absolute; top:8px; left:8px; font-family:'Oswald',sans-serif; font-style:normal; font-weight:700; font-size:13px;
  color:#14110a; background:var(--kg); padding:2px 8px; border-radius:6px; }
.kx .mc-ft{ padding:10px 12px; border-top:3px solid var(--kg); }
.kx .mc-ft b{ display:block; font-family:'Oswald',sans-serif; font-weight:600; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .mc-ft small{ font-size:11px; color:var(--muted); }
.kx .mc-b{ transform:rotateY(180deg); padding:14px; display:flex; flex-direction:column; gap:7px; background:linear-gradient(160deg,#1f4e9c,#0b1630); }
.kx .mc-h{ font-family:'Oswald',sans-serif; font-weight:600; font-size:17px; text-transform:uppercase; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .mc-row{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; border-bottom:1px solid rgba(255,255,255,.12); padding-bottom:5px; }
.kx .mc-row small{ font-size:12px; color:#dfe6f5; } .kx .mc-row b{ font-family:'Anton',sans-serif; font-weight:400; font-size:16px; color:var(--kg); text-align:right; }
.kx .mc-note{ margin-top:auto; font-size:11px; color:#cfe0ff; }
@media (max-width:760px){ .kx.mcards{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; } .kx .mcard{ height:250px; }
  .kx .mc-row b{ font-size:14px; } .kx .mc-row small{ font-size:11px; } }
@media (prefers-reduced-motion: reduce){
  .kx.gw.in *, .kx.xb.in *, .kx.gw.in, .kx.xb.in, .kx .fd .ft, .kx .fd .fb, .kx .fl-d{ animation:none !important; }
  [data-testid="stMarkdownContainer"] .kx .fd .ft{ display:none !important; } [data-testid="stMarkdownContainer"] .kx .fd .fb{ transform:none !important; }
  .kx .mc-in{ transition:none; }
}
/* Around the League as a stakes ladder */
.kx.gw-ladder{ display:flex; flex-direction:column; gap:8px; }
.kx .gw-lr{ display:grid; grid-template-columns:minmax(0,1fr) 220px minmax(0,1fr) 150px; gap:14px; align-items:center;
  background:var(--kink); border:1px solid var(--kl); border-radius:12px; padding:10px 14px; }
.kx .gw-lr.hot{ border-color:var(--kg); box-shadow:0 0 0 1px var(--kg) inset, 0 8px 30px rgba(212,177,94,.12);
  background:linear-gradient(90deg,rgba(212,177,94,.1),transparent 40%,transparent 60%,rgba(212,177,94,.1)),var(--kink); }
.kx .gw-lt{ display:flex; align-items:center; gap:10px; min-width:0; } .kx .gw-lt.r{ justify-content:flex-end; text-align:right; }
.kx .gw-lt > div{ min-width:0; } .kx .gw-lt b{ display:block; font-size:13.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .gw-lt b.w{ color:var(--teal, #7fd8b4); }
[data-testid="stMarkdownContainer"] .kx .gw-lt span{ display:block; font-size:11px; color:var(--muted) !important; }
.kx .gw-mid{ text-align:center; min-width:0; }
.kx .gw-sc{ display:flex; justify-content:center; align-items:baseline; gap:8px; }
.kx .gw-sc b{ font-family:'Anton',sans-serif; font-weight:400; font-size:22px; } .kx .gw-sc i{ font-style:normal; color:var(--muted); }
[data-testid="stMarkdownContainer"] .kx .gw-mid > span{ display:block; font-size:10.5px; color:var(--muted) !important; margin-top:2px; }
.kx .gw-meter{ height:6px; border-radius:5px; background:rgba(255,255,255,.08); overflow:hidden; margin-top:6px; }
.kx .gw-meter i{ display:block; height:100%; background:linear-gradient(90deg,var(--kr2),var(--kg)); }
.kx .gw-tag{ display:inline-block; margin-top:4px; font-style:normal; font-size:9px; font-weight:700; letter-spacing:.12em; text-transform:uppercase;
  background:var(--kg); color:#14110a; padding:2px 7px; border-radius:999px; }
[data-testid="stMarkdownContainer"] .kx .gw-root{ font-size:12px; color:var(--muted) !important; text-align:right; } .kx .gw-root b{ color:var(--kg); }
[data-testid="stMarkdownContainer"] .kx .gw-root.you{ color:var(--teal, #7fd8b4) !important; }
@media (max-width:760px){
  .kx.gw{ grid-template-columns:1fr 1fr; min-height:0; }
  .kx .gw-m{ grid-column:1 / -1; grid-row:2; padding:10px 0 14px; } .kx .gw-m b{ font-size:56px; }
  /* a phone half is ~170px: the old poster look (face from the outer edge),
     but the face only fills the top of the half and fades out, and the name
     and odds sit below it, so no text lands on a face */
  .kx .gw-s{ min-height:196px; align-items:flex-end; padding:0 10px 10px; }
  .kx .gw-s .gw-ph{ top:0; bottom:auto; height:118px; max-width:none; opacity:.9;
    -webkit-mask-image:linear-gradient(to top,transparent 0,#000 35%); mask-image:linear-gradient(to top,transparent 0,#000 35%); }
  .kx .gw-t b{ font-size:34px; } .kx .gw-t i{ font-size:11px; line-height:1.35; }
  [data-testid="stMarkdownContainer"] .kx .gw-t span{ font-size:9px; letter-spacing:.1em; white-space:normal; }
  .kx .gw-tp{ grid-template-columns:minmax(0,1fr) 44px 44px minmax(0,1fr); row-gap:6px; } .kx .gw-e{ grid-column:1 / -1; order:5; }
  .kx .gw-n{ white-space:normal; } [data-testid="stMarkdownContainer"] .kx .gw-n span{ display:block; margin:0; }
  .kx .gw-rd{ grid-template-columns:34px 1fr 80px; } .kx .gw-tr{ grid-column:1 / -1; order:5; }
  .kx .gw-lr{ grid-template-columns:minmax(0,1fr) minmax(0,1fr); row-gap:8px; } .kx .gw-mid{ grid-column:1 / -1; grid-row:2; }
  [data-testid="stMarkdownContainer"] .kx .gw-root{ grid-column:1 / -1; text-align:center; }
}
/* the lineup as one list */
.kx.xl-wrap{ display:block; }
.kx .xl{ display:grid; grid-template-columns:42px 34px minmax(0,1fr) minmax(50px,140px) 64px 48px; gap:10px; align-items:center;
  padding:7px 6px; border-bottom:1px solid #1d1d22; }
.kx .xl.swap{ background:var(--kr); border-radius:10px; border:0; margin:3px 0; }
[data-testid="stMarkdownContainer"] .kx .xl-s{ font-family:'Roboto Mono',monospace; font-size:10px; color:var(--dim) !important; }
.kx .xl-f{ width:34px; height:34px; border-radius:50%; object-fit:cover !important; object-position:top !important; background:var(--panel2); filter:grayscale(1); }
.kx .xl-n{ min-width:0; } .kx .xl-n b{ display:block; font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .xl-n i{ display:block; font-style:normal; font-size:11px; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.kx .xl.swap .xl-n i{ color:#cfe0ff; }
.kx .xl-b{ height:9px; background:var(--panel2); border-radius:99px; overflow:hidden; }
.kx .xl-b i{ display:block; height:100%; background:linear-gradient(90deg,var(--kr),var(--kr2) 60%,var(--kg)); }
.kx .xl.swap .xl-b{ background:rgba(0,0,0,.3); } .kx .xl.swap .xl-b i{ background:var(--kg); }
.kx .xl-r{ text-align:center; }
.kx .xl-p{ font-family:'Anton',sans-serif; font-weight:400; font-size:21px; text-align:right; color:var(--ink); }
/* standings as a ranked list */
.kx .sr{ display:grid; grid-template-columns:36px minmax(0,1.3fr) minmax(0,1.6fr) 56px; gap:10px; align-items:center; padding:8px 10px;
  border-bottom:1px solid #1d1d22; }
.kx .sr.me{ background:linear-gradient(90deg,rgba(42,91,176,.45),transparent 70%); border-radius:10px; }
.kx .sr-n{ font-family:'Anton',sans-serif; font-size:26px; color:var(--dim); } .kx .sr.me .sr-n{ color:var(--kg); }
.kx .sr-t{ min-width:0; } .kx .sr-t b{ display:block; font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; }
[data-testid="stMarkdownContainer"] .kx .sr-t span{ font-size:11px; color:var(--dim) !important; }
.kx .sr-b{ position:relative; height:16px; background:var(--panel2); border-radius:4px; }
.kx .sr-b i{ position:absolute; left:0; top:0; bottom:0; background:#3a3a44; border-radius:4px; } .kx .sr.me .sr-b i{ background:var(--kr2); }
.kx .sr-b em{ position:absolute; right:6px; top:1px; font-style:normal; font-family:'Roboto Mono',monospace; font-size:10.5px; color:var(--ink); }
[data-testid="stMarkdownContainer"] .kx .sr-k{ font-family:'Roboto Mono',monospace; font-size:11px; text-align:center; padding:3px 0; border-radius:6px;
  border:1px solid var(--kl); color:var(--dim) !important; }
[data-testid="stMarkdownContainer"] .kx .sr-k.w{ color:var(--kg) !important; border-color:rgba(212,177,94,.5); }
.kx .sr-cut{ border-top:2px solid var(--kg); margin:4px 0; padding-top:3px; }
[data-testid="stMarkdownContainer"] .kx .sr-cut span{ font-family:'Roboto Mono',monospace; font-size:9.5px; letter-spacing:.12em; color:var(--kg) !important; }
/* the to-do list: quiet, the first that needs you on royal */
.todo{ --c:var(--muted); } .todo.bad{ --c:var(--gold); } .todo.good{ --c:var(--muted); }
.todo .tv b{ font-family:'Anton',sans-serif !important; font-weight:400; font-size:28px; color:var(--ink) !important; }
.todo.hot{ background:#1f4e9c !important; border-color:#1f4e9c !important; --c:#f2deaa; }
.todo.hot, .todo.hot div > span, .todo.hot .tv i{ color:var(--on-royal) !important; }
/* the keeper tray: black-and-white portraits, gold rounds */
.ktray .kt{ background:#101013; border:0; border-radius:4px; padding:0 0 10px; overflow:hidden; box-shadow:inset 0 -3px 0 #2a5bb0; }
.ktray .kt i{ padding-top:8px; }
/* the thumbs are 350x254: keep that shape (capped) so a wide tile shows the face, not a crop of the forehead */
.ktray .kt .kh-img{ width:100%; height:auto; aspect-ratio:350 / 254; max-height:190px; border-radius:0; object-fit:cover; object-position:center top; filter:grayscale(1); margin:0 0 6px; }
.ktray .kt b{ font-family:'Playfair Display',serif; font-size:14.5px; }
.ktray .kt.empty{ box-shadow:none; }
@media (max-width:1100px){
  /* the hub's content column is narrow: the photo sits BEHIND the score */
  .kx.xb{ grid-template-columns:1fr 220px 1fr; }
  .kx .xb-s{ position:relative; min-height:176px; }
  .kx .xb-ph{ position:absolute; bottom:0; height:150px; margin:0; z-index:0; }
  .kx .xb-s.me .xb-ph{ left:-10px; } .kx .xb-s.op .xb-ph{ right:-10px; opacity:.45; }
  .kx .xb-t{ position:relative; z-index:1; } .kx .xb-s.me .xb-t{ text-align:right; }
  .kx .xb-t b{ font-size:60px; } .kx .xb-m b{ font-size:66px; }
}
@media (max-width:760px){
  .kx.bh.has-grid{ grid-template-columns:1fr; } .kx .bh-grid{ border-left:0; border-top:1px solid rgba(212,177,94,.25); }
  .kx .bh-n{ font-size:84px; } .kx .bh-l em{ font-size:18px; } .kx .bh-duo{ opacity:.5; }
  .kx.xb{ grid-template-columns:1fr 1fr; min-height:0; }
  .kx .xb-m{ grid-column:1 / -1; grid-row:2; flex-direction:row; flex-wrap:wrap; gap:4px 10px; padding:8px 12px; }
  .kx .xb-m b{ font-size:44px; } .kx .xb-bar{ width:100%; }
  .kx .xb-s{ position:relative; padding:10px 12px; min-height:118px; }
  .kx .xb-ph{ position:absolute; bottom:0; height:104px; margin:0; z-index:0; } .kx .xb-s.me .xb-ph{ left:-14px; } .kx .xb-s.op .xb-ph{ right:-14px; opacity:.4; }
  .kx .xb-t{ position:relative; z-index:1; } .kx .xb-s.me .xb-t{ text-align:right; } .kx .xb-t b{ font-size:44px; white-space:nowrap; }
  .kx.xb-tiles{ grid-template-columns:repeat(2,1fr); } .kx.xb-tiles b{ font-size:22px; }
  .kx .xl{ grid-template-columns:34px 30px minmax(0,1fr) 56px 40px; gap:6px; } .kx .xl-b{ display:none; }
  .kx .sr{ grid-template-columns:26px minmax(0,1fr) 90px 48px; gap:6px; }
}

/* ==== the rest of the in-season pages (Live, Trades, Playoffs, FAAB, Lottery, Record Book) */
.kx .mm{ display:grid; grid-template-columns:1fr 150px 1fr; border-radius:12px; overflow:hidden; margin-bottom:8px; min-height:84px; box-shadow:inset 0 0 0 1px #2a2a30; }
.kx .mm-s{ display:flex; align-items:center; gap:10px; padding:8px 14px; background:#101013; min-width:0; }
.kx .mm-s.b{ justify-content:flex-end; text-align:right; } .kx .mm.me .mm-s.a{ background:#1f4e9c; }
.kx .mm-s > div{ min-width:0; }
.kx .mm-f{ width:52px; height:52px; border-radius:50%; object-fit:cover !important; object-position:top !important; filter:grayscale(1); background:var(--panel2); flex:none; }
[data-testid="stMarkdownContainer"] .kx .mm-s span{ display:block; font-size:10px; letter-spacing:.12em; font-weight:700; color:var(--gold) !important;
  text-transform:uppercase; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
[data-testid="stMarkdownContainer"] .kx .mm.me .mm-s.a span{ color:#f2deaa !important; }
.kx .mm-s b{ display:block; font-family:'Anton',sans-serif; font-weight:400; font-size:34px; line-height:1; color:var(--ink); }
.kx .mm-s i{ font-style:normal; font-size:11px; color:var(--muted); } .kx .mm.me .mm-s.a i{ color:#cfe0ff; }
.kx .mm-m{ background:#08080a; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:4px; }
.kx .mm-m b{ font-family:'Anton',sans-serif; font-weight:400; font-size:32px; color:var(--gold); line-height:1; } .kx .mm-m sup{ font-size:13px; }
.kx .mm-bar{ width:70%; height:4px; background:#2a2a30; border-radius:9px; overflow:hidden; } .kx .mm-bar i{ display:block; height:100%; background:linear-gradient(90deg,#2a5bb0,#d4b15e); }
.kx .khs{ display:grid; grid-template-columns:40px minmax(0,1fr) 48px 150px 48px minmax(0,1fr); gap:8px; align-items:center; padding:6px 0; border-bottom:1px solid #1d1d22; }
.kx .hn{ font-size:13px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .hn.r{ text-align:right; }
.kx .hp{ font-family:'Anton',sans-serif; font-weight:400; font-size:20px; text-align:center; color:var(--dim); } .kx .hp.win{ color:var(--ink); }
.kx .hp.pj{ color:var(--muted); } .kx .hp.zero{ color:var(--gold); }
.kx .he{ display:grid; grid-template-columns:1fr 46px 1fr; align-items:center; gap:4px; }
[data-testid="stMarkdownContainer"] .kx .he span{ font-family:'Roboto Mono',monospace; font-size:11px; text-align:center; color:var(--muted) !important; }
.kx .hh{ height:8px; background:var(--panel2); border-radius:99px; display:flex; overflow:hidden; } .kx .hh.l{ justify-content:flex-end; }
.kx .hh.l i{ background:#2a5bb0; display:block; } .kx .hh.r i{ background:#4a4a55; display:block; }
.kx .tc{ background:var(--panel); border:1px solid #2a2a30; border-left:4px solid var(--gold); border-radius:12px; padding:12px 14px; margin-bottom:10px; }
.kx .tc-h{ display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; } .kx .tc-h b{ font-family:'Oswald',sans-serif; font-weight:500; font-size:16px; }
[data-testid="stMarkdownContainer"] .kx .tc-h span{ font-size:11px; color:var(--dim) !important; }
.kx .tc-h em{ margin-left:auto; font-style:normal; font-family:'Roboto Mono',monospace; font-size:10.5px; color:var(--dim); }
.kx .tc-c{ display:grid; grid-template-columns:1fr 40px 1fr; gap:10px; align-items:start; margin-top:10px; }
.kx .tc-x{ text-align:center; font-size:20px; color:var(--gold); padding-top:22px; }
[data-testid="stMarkdownContainer"] .kx .tl{ display:block; font-family:'Roboto Mono',monospace; font-size:9.5px; letter-spacing:.12em; color:var(--dim) !important; margin-bottom:6px; text-transform:uppercase; }
[data-testid="stMarkdownContainer"] .kx .ktp{ display:inline-flex; align-items:center; gap:7px; background:#101013; border:1px solid #2a2a30; border-radius:999px;
  padding:3px 10px 3px 3px; margin:0 6px 6px 0; font-size:12.5px; font-weight:600; color:var(--ink) !important; }
.kx .ktp-f{ width:28px; height:28px; border-radius:50%; object-fit:cover !important; object-position:top !important; filter:grayscale(1); background:var(--panel2); }
[data-testid="stMarkdownContainer"] .kx .ktp.pk{ padding:5px 12px; color:var(--gold) !important; border-color:rgba(212,177,94,.45); font-family:'Roboto Mono',monospace; font-size:11.5px; }
.kx .mk{ display:grid; grid-template-columns:34px minmax(0,1.3fr) 1fr 50px; gap:10px; align-items:center; padding:7px 0; border-bottom:1px solid #1d1d22; }
.kx .mk-n b{ display:block; font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; }
[data-testid="stMarkdownContainer"] .kx .mk-n span{ font-size:11px; color:var(--dim) !important; }
.kx .mk-b{ height:10px; background:var(--panel2); border-radius:99px; overflow:hidden; } .kx .mk-b i{ display:block; height:100%; background:linear-gradient(90deg,#1f4e9c,#d4b15e); }
.kx .mk-b i.neg{ background:#4a4a55; }
.kx .mk em{ font-style:normal; font-family:'Anton',sans-serif; font-size:22px; color:var(--gold); text-align:right; } .kx .mk em.neg{ color:var(--dim); }
.kx .sp{ display:grid; grid-template-columns:minmax(0,150px) 1fr 50px 130px; gap:10px; align-items:center; padding:7px 0; border-bottom:1px solid #1d1d22; }
.kx .sp b{ font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .kx .sp.me b{ color:var(--gold); }
.kx .sp-b{ height:14px; background:var(--panel2); border-radius:4px; display:flex; overflow:hidden; }
.kx .sp-b i.live{ background:var(--gold); } .kx .sp-b i.dead{ background:#5a4a2a; }
.kx .sp em{ font-style:normal; font-family:'Anton',sans-serif; font-size:20px; text-align:right; color:var(--ink); }
[data-testid="stMarkdownContainer"] .kx .sp span{ font-family:'Roboto Mono',monospace; font-size:10.5px; color:var(--dim) !important; }
.kx .lt{ display:grid; grid-template-columns:36px minmax(0,1fr) 1.6fr 64px; gap:10px; align-items:center; padding:7px 10px; border-bottom:1px solid #1d1d22; }
.kx .lt.me{ background:linear-gradient(90deg,rgba(42,91,176,.45),transparent 70%); border-radius:10px; }
[data-testid="stMarkdownContainer"] .kx .lt-n{ font-family:'Anton',sans-serif; font-size:22px; color:var(--dim) !important; }
.kx .lt-t b{ display:block; font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; }
[data-testid="stMarkdownContainer"] .kx .lt-t span{ font-size:11px; color:var(--dim) !important; }
.kx .lt-b{ height:14px; background:var(--panel2); border-radius:4px; overflow:hidden; } .kx .lt-b i{ display:block; height:100%; background:linear-gradient(90deg,#1f4e9c,#d4b15e); }
.kx .lt em{ font-style:normal; font-family:'Anton',sans-serif; font-size:20px; color:var(--gold); text-align:right; }
.kx.chs{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; margin:0 0 16px; }
.kx .ch{ background:#101013; border:1px solid #2a2a30; border-radius:12px; padding:12px 14px; }
.kx .ch em{ display:block; font-style:normal; font-family:'Anton',sans-serif; font-size:40px; color:var(--gold); line-height:1; }
.kx .ch b{ display:block; font-family:'Playfair Display',serif; font-style:italic; font-size:19px; margin-top:4px; }
[data-testid="stMarkdownContainer"] .kx .ch span{ font-size:11.5px; color:var(--muted) !important; }
/* Playoffs (kreeper/playoffs_view.py): seeds gold-to-royal, Anton numbers, the big game on royal */
.po-sd.in i{ background:linear-gradient(180deg,#d4b15e,#2a5bb0) !important; opacity:1 !important; }
.po-sd b{ font-family:'Anton',sans-serif !important; font-weight:400 !important; font-size:15px !important; }
.po-sd.in b{ color:var(--ink) !important; }
.po-wk b{ font-family:'Anton',sans-serif !important; font-weight:400 !important; font-size:20px !important; color:var(--ink) !important; }
.po-wk b.po-d{ color:var(--dim) !important; }
.po-wk i.po-g,.po-wk i.po-a{ background:#d4b15e !important; opacity:.85 !important; } .po-wk i.po-d{ background:#4a4a55 !important; }
.po-wk.big{ background:#1f4e9c !important; border-color:#1f4e9c !important; box-shadow:none !important; }
.po-big{ background:#1f4e9c !important; border:0 !important; color:#cfe0ff; }
.po-big .po-k{ color:#f2deaa !important; } .po-big div{ color:#cfe0ff !important; }
.po-big div b{ color:var(--ink) !important; font-family:'Playfair Display',serif; font-style:italic; font-size:15px; }
.kx.bh ~ .po-box, .po-box{ max-width:none !important; } .po-strip2, .po-big{ max-width:none !important; }
@media (max-width:760px){
  .kx .mm{ grid-template-columns:1fr 70px 1fr; } .kx .mm-f{ display:none; } .kx .mm-s b{ font-size:24px; } .kx .mm-m b{ font-size:22px; }
  .kx .khs{ grid-template-columns:30px minmax(0,1fr) 36px 50px 36px minmax(0,1fr); gap:4px; } .kx .hh{ display:none; } .kx .he{ grid-template-columns:1fr; }
  .kx .tc-c{ grid-template-columns:1fr; } .kx .tc-x{ padding:0; }
  .kx .sp{ grid-template-columns:80px 1fr 40px; } .kx .sp span{ display:none; }
  .kx .lt{ grid-template-columns:28px minmax(0,1fr) 70px 50px; }
}

/* pre-season: contract faces, the landscape as a ranked list */
.ccard .ccard-top{ display:flex; align-items:center; gap:12px; }
.ccard .ccard-top .cost{ margin-left:auto; }
.ccard .cface{ width:52px; height:52px; border-radius:10px; object-fit:cover !important; object-position:top !important; filter:grayscale(1);
  background:var(--panel2); flex:none; }
.kx .ls-r{ display:grid; grid-template-columns:40px 34px minmax(0,1fr) auto; gap:10px; align-items:center; padding:7px 8px; border-bottom:1px solid var(--line); }
.kx .ls-r.lsav{ background:linear-gradient(90deg,rgba(212,177,94,.12),transparent 70%); border-radius:8px; }
[data-testid="stMarkdownContainer"] .kx .ls-n{ font-family:'Anton',sans-serif; font-size:20px; color:var(--muted) !important; }
.kx .ls-r b{ font-family:'Oswald',sans-serif; font-weight:500; font-size:15px; }
[data-testid="stMarkdownContainer"] .kx .ls-s{ font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted) !important; }
[data-testid="stMarkdownContainer"] .kx .ls-r.lsav .ls-s{ color:#d4b15e !important; font-weight:700; }

/* ==== the remaining tools, in the editorial look ========================= */
/* draft board: keepers gold, traded picks royal */
.dboard .db-keep{ background:rgba(212,177,94,.16) !important; color:#f2deaa !important; box-shadow:inset 0 0 0 1px rgba(212,177,94,.45) !important; }
.dboard .db-traded{ background:rgba(42,91,176,.22) !important; color:#cfe0ff !important; }
.dboard th{ font-family:'Roboto Mono',monospace !important; font-size:10px !important; letter-spacing:.12em !important; color:var(--gold) !important; }
.dboard td.db-rd{ font-family:'Anton',sans-serif !important; font-size:18px !important; color:var(--muted) !important; }
/* every remaining table: mono gold headers, Anton rank, Oswald names, B&W faces */
table.lb thead th{ font-family:'Roboto Mono',monospace !important; font-size:10px !important; letter-spacing:.12em !important; color:var(--gold) !important; }
table.lb td.rk{ font-family:'Anton',sans-serif !important; font-weight:400 !important; font-size:18px !important; color:var(--muted) !important; }
table.lb td.pl{ font-family:'Oswald',sans-serif !important; font-weight:500 !important; font-size:15px !important; }
table.lb td.pl img{ filter:grayscale(1); }
table.lb tr.kept td{ background:rgba(212,177,94,.10); }
table.lb td.num{ font-variant-numeric:tabular-nums; }
/* rules as cards: gold kicker, Playfair title */
.rule-block{ background:var(--panel) !important; border:1px solid var(--line) !important; border-left:4px solid var(--gold) !important; border-radius:12px !important; }
.rule-block h4{ font-family:'Playfair Display',serif !important; font-style:italic; font-size:22px !important; text-transform:none !important; letter-spacing:0 !important; }
.rule-k{ font-family:'Roboto Mono',monospace !important; font-size:10.5px !important; letter-spacing:.1em; text-transform:uppercase; color:var(--gold) !important; }
.motion{ border-left:4px solid var(--royal-hi) !important; border-radius:12px !important; }
.motion .mo-head{ font-family:'Oswald',sans-serif !important; font-weight:500 !important; font-size:17px !important; }
</style>
"""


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


def _wave_d(amp: float, phase: float, second: float = 0.45) -> str:
    """One seamless wave surface as an SVG path, in local coords where y=0 is
    the still surface and +y is down. Two sine components at 200 and 100
    units — both divide the 200-unit loop distance exactly, so translating
    the path by -200 lands it back on itself with no visible seam."""
    pts = []
    x = -200.0
    while x <= 400.0:
        y = (amp * math.sin(2 * math.pi * x / 200.0 + phase)
             + amp * second * math.sin(2 * math.pi * x / 100.0 - phase * 1.7))
        pts.append("%.1f,%.2f" % (x, y))
        x += 8.0
    return "M " + " L ".join(pts) + " L 400,420 L -200,420 Z"


_WAVE_FRONT = _wave_d(6.5, 0.0)
_WAVE_BACK = _wave_d(4.8, 2.1, second=0.3)

_HAT_Y, _HAT_B = "#f4c20d", "#2f80d8"

# Fill level for the logo's liquid backdrop (0-1, fraction of the inner
# circle's diameter). Kept shallow so the pigs read as swimming, not
# submerged — the wave's whole point is to be visible above their heads.
_LOGO_FILL = 0.32


def _logo_liquid_layer() -> str:
    """The animated wave-fill sitting behind the three pigs, mapped from the
    same 200x200 wave-design space used everywhere else into the emblem's
    96x96 inner-circle box."""
    p = max(0.10, min(0.90, _LOGO_FILL))
    surface = 200.0 - 200.0 * p
    k = 96.0 / 200.0
    return (
        f'<g transform="translate(12,12) scale({k:.4f})">'
        f'<g class="bob" style="--sy:{surface:.1f}px">'
        f'<path class="wv back" d="{_WAVE_BACK}" fill="#4f9dff" opacity=".4"/>'
        f'<path class="wv front" d="{_WAVE_FRONT}" fill="url(#tcLiquid)"/>'
        f'</g></g>'
    )


_TC_EMBLEM = (
    '<svg class="tc-emblem" viewBox="0 0 120 120" style="width:{w}px;height:{w}px;" '
    'aria-hidden="true">'
    '<defs>'
    '<radialGradient id="tcDisc" cx="0.5" cy="0.4" r="0.75">'
    '<stop offset="0" stop-color="#ff4438"/><stop offset=".7" stop-color="#c1121f"/>'
    '<stop offset="1" stop-color="#5e0a10"/></radialGradient>'
    '<clipPath id="tcInner"><circle cx="60" cy="60" r="46"/></clipPath>'
    '<linearGradient id="tcLiquid" x1="0" y1="0" x2="0.3" y2="1">'
    '<stop offset="0" stop-color="#4f9dff" stop-opacity=".95"/>'
    '<stop offset="1" stop-color="#4f9dff" stop-opacity=".55"/>'
    '</linearGradient>'
    '</defs>'
    '<circle cx="60" cy="60" r="56" fill="url(#tcDisc)" stroke="#3a0608" stroke-width="3"/>'
    '<g clip-path="url(#tcInner)">'
    '<rect x="12" y="12" width="96" height="96" fill="#050b16"/>'   # night sky, not the old cel sky
    + _logo_liquid_layer()                # animated liquid the pigs swim in
    + _pig_svg(38, 70, 0.86, _HAT_Y)      # left pig — yellow hat
    + _pig_svg(82, 70, 0.86, _HAT_B)      # right pig — blue hat
    + _pig_svg(60, 76, 1.02, _HAT_Y)      # middle pig — yellow hat (front)
    + '</g></svg>'
)


def logo_html(size: int = 52, tag: str | None = "The Keeper Hub") -> str:
    t = f'<div class="neon-tag">{tag}</div>' if tag else ""
    letters = "".join(f'<span class="kl">{ch}</span>' for ch in "KREEPER")
    em = int(round(size * 1.5))
    emblem = _TC_EMBLEM.format(w=em)
    return (f'<div class="tc-wrap">{emblem}'
            f'<div class="neon-logo" style="font-size:{size}px;">{letters}</div></div>{t}')


_liq_uid_counter = 0


def liquid_ring_html(pct: float, value_html: str, label: str = "", size: int = 84,
                      accent: str = "#6aa6f0") -> str:
    """A small animated liquid-wave-fill circle gauge (same wave asset as the
    logo), with an HTML value overlaid in the middle. `pct` in [0,1]."""
    global _liq_uid_counter
    _liq_uid_counter += 1
    uid = f"liq{_liq_uid_counter}"
    p = max(0.06, min(0.94, pct))
    surface = 200.0 - 200.0 * p
    inner = size - 8
    k = inner / 200.0
    off = (size - inner) / 2
    cx = cy = size / 2
    sub = f"<small>{label}</small>" if label else ""
    return (
        f'<span class="liq-ring" style="width:{size}px;height:{size}px;">'
        f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" aria-hidden="true">'
        f'<circle cx="{cx}" cy="{cy}" r="{(size-3)/2:.1f}" fill="none" '
        f'stroke="rgba(255,255,255,.12)" stroke-width="1.5"/>'
        f'<defs><clipPath id="{uid}"><circle cx="{cx}" cy="{cy}" r="{inner/2:.1f}"/></clipPath></defs>'
        f'<g clip-path="url(#{uid})">'
        f'<g transform="translate({off:.1f},{off:.1f}) scale({k:.4f})">'
        f'<g class="bob" style="--sy:{surface:.1f}px">'
        f'<path class="wv back" d="{_WAVE_BACK}" fill="{accent}" opacity=".45"/>'
        f'<path class="wv front" d="{_WAVE_FRONT}" fill="{accent}" opacity=".85"/>'
        f'</g></g></g></svg>'
        f'<span class="liq-val"><b>{value_html}</b>{sub}</span>'
        f'</span>'
    )


def section_head(title_html: str, caption: str = "", page: bool = False) -> str:
    """Title + hairline rule + right-aligned micro-caption. `title_html` may
    carry a `<span class="g">` for the two-tone gradient word.

    `caption` is terse metadata ("final scores", "top 4 make the bracket"),
    NOT prose — it's set nowrap so a sentence would squeeze the rule to
    nothing and overflow on a narrow screen. Explanatory copy belongs in a
    caption under the header instead.

    `page=True` for the title at the top of a page, which needs far less
    space above it than a section break further down.
    """
    cap = f'<span class="cap">{caption}</span>' if caption else ""
    cls = "sechead page" if page else "sechead"
    return (f'<div class="{cls}"><h2>{title_html}</h2>'
            f'<span class="rule"></span>{cap}</div>')


def liquid_stat_html(pct: float, value_html: str, ring_label: str, label: str, sub: str = "",
                      size: int = 84, accent: str = "#6aa6f0") -> str:
    """A quick-glance stat: a liquid ring next to a label/sub text block."""
    ring = liquid_ring_html(pct, value_html, ring_label, size=size, accent=accent)
    return (f'<div class="liquid-stat">{ring}'
            f'<div class="txt"><div class="lbl">{label}</div>'
            + (f'<div class="sub">{sub}</div>' if sub else '') + '</div></div>')


_BURN_PALETTE = ["#6aa6f0", "#d4b15e", "#7fd8b4", "#ffb020",
                 "#2a5bb0", "#6aa6f0", "#ff8a3d", "#f0637c"]


def burndown_svg(data: dict, names: dict, highlight: str | None = None,
                  width: int = 720, height: int = 300) -> str:
    """Cumulative FAAB spend as a hand-built line chart — one line per team,
    rising toward the budget ceiling as the pot fills.

    `data` is kreeper.faab.burndown()'s shape; `names` maps owner_id ->
    display name. `highlight` (an owner_id) draws that team thicker and
    leaves everyone else dimmed, so a single line can be followed out of a
    tangle of eight.

    Hand-built rather than a charting lib to stay on the site's own palette
    and inherit its CSS — same reason the liquid rings are hand-built.
    """
    weeks, budget, teams = data["weeks"], data["budget"], data["teams"]
    if not weeks or not teams:
        return ""

    pad_l, pad_r, pad_t, pad_b = 44, 12, 14, 26
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    n = max(1, len(weeks) - 1)
    ceiling = max(budget, max((t["total"] for t in teams), default=0)) or 1

    def x(i):
        return pad_l + (plot_w * i / n)

    def y(v):
        return pad_t + plot_h - (plot_h * min(v, ceiling) / ceiling)

    parts = [f'<svg class="burn-svg" viewBox="0 0 {width} {height}" '
             f'preserveAspectRatio="xMidYMid meet" role="img" '
             f'aria-label="Cumulative FAAB spend by week">']

    # horizontal gridlines + dollar axis
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        gy = y(ceiling * frac)
        parts.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width - pad_r}" y2="{gy:.1f}" '
                     f'stroke="rgba(255,255,255,.08)" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l - 8}" y="{gy + 3.5:.1f}" text-anchor="end" '
                     f'font-size="9" fill="#8a8a95">${int(ceiling * frac)}</text>')
    # the budget ceiling itself, called out
    parts.append(f'<line x1="{pad_l}" y1="{y(budget):.1f}" x2="{width - pad_r}" y2="{y(budget):.1f}" '
                 f'stroke="rgba(255,255,255,.28)" stroke-width="1" stroke-dasharray="4 4"/>')

    # week axis — label sparsely so they never collide
    step = max(1, len(weeks) // 8)
    for i, wk in enumerate(weeks):
        if i % step == 0 or i == len(weeks) - 1:
            parts.append(f'<text x="{x(i):.1f}" y="{height - 8}" text-anchor="middle" '
                         f'font-size="9" fill="#8a8a95">{wk}</text>')

    for idx, t in enumerate(teams):
        color = _BURN_PALETTE[idx % len(_BURN_PALETTE)]
        is_hi = highlight is not None and t["owner"] == highlight
        dim = highlight is not None and not is_hi
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(t["points"]))
        parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" '
            f'stroke-width="{3 if is_hi else 1.8}" stroke-linejoin="round" stroke-linecap="round" '
            f'opacity="{0.28 if dim else 1}"/>'
        )
        if t["points"]:
            parts.append(f'<circle cx="{x(len(t["points"]) - 1):.1f}" cy="{y(t["points"][-1]):.1f}" '
                         f'r="{3.5 if is_hi else 2.5}" fill="{color}" '
                         f'opacity="{0.28 if dim else 1}"/>')
    parts.append("</svg>")

    legend = "".join(
        f'<span class="burn-key{" on" if highlight == t["owner"] else ""}">'
        f'<span class="burn-dot" style="background:{_BURN_PALETTE[i % len(_BURN_PALETTE)]};"></span>'
        f'{names.get(t["owner"], "?")} <b>${t["total"]}</b></span>'
        for i, t in enumerate(teams)
    )
    return f'<div class="burn-wrap">{"".join(parts)}<div class="burn-legend">{legend}</div></div>'


def inject(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
