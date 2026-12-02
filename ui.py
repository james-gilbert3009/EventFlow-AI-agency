"""Look and feel for the Boss Command Center: CSS plus small HTML builders.
Palette: ink navy, cobalt, sunflower, coral, mint, pink. Type: Bricolage Grotesque + Figtree."""
import html, re

INK, COBALT, SUN, CORAL, MINT, PINK = "#101D42", "#2340FF", "#FFC53D", "#FF5C39", "#19B37C", "#FF4D9D"

# employee -> (colour, readable text colour on that colour)
CREW = {
    "Project Manager": (INK, "#FFFFFF"),
    "Client Intake Agent": (CORAL, INK),
    "Event Concept Planner": (SUN, INK),
    "Venue Scout": ("#3DDBC9", INK),
    "Vendor Coordinator": (PINK, INK),
    "Budget Analyst": (COBALT, "#FFFFFF"),
    "Promotions Writer": ("#8FE388", INK),
    "Feedback & Reporting Agent": ("#6EC1FF", INK),
}
PILL = {"Queued": "q", "Scheduled": "s", "In Progress": "p", "Blocked": "b", "Completed": "c"}
CELL = {  # table cell colours (background, text)
    "Queued": ("#E6E9F4", "#3A4570"), "Scheduled": ("#FFEBB0", "#7A5200"), "In Progress": ("#D6DEFF", "#1630CC"),
    "Blocked": ("#FFD9D0", "#A3200A"), "Completed": ("#C9F4E1", "#0A6B49"),
    "Urgent": ("#FFD9D0", "#A3200A"), "High": ("#FFE2C2", "#8A4300"), "Medium": ("#D6EEFF", "#0B4F7A"), "Low": ("#E6E9F4", "#3A4570"),
}
SEG = {"Queued": ("#C9D0EA", INK), "Scheduled": (SUN, INK), "In Progress": (COBALT, "#FFFFFF"),
       "Blocked": (CORAL, INK), "Completed": (MINT, INK)}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Figtree:wght@400;500;600;700&display=swap');
:root{--ink:#101D42;--cobalt:#2340FF;--sun:#FFC53D;--coral:#FF5C39;--paper:#F6F7FB;--soft:#3A4570}
html,body,.stApp,[data-testid="stAppViewContainer"],.stMarkdown,.stButton button,input,textarea{font-family:'Figtree',system-ui,'Segoe UI',sans-serif}
.stApp{background:var(--paper);color:var(--ink)}
h1,h2,h3,h4,.brand,.tile-n,.av,.stats b,.art h2{font-family:'Bricolage Grotesque','Figtree',system-ui,sans-serif;letter-spacing:-0.02em;color:var(--ink)}
header[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"]{visibility:hidden}
.block-container{padding-top:2.2rem;max-width:1240px}
:focus-visible{outline:3px solid var(--sun)!important;outline-offset:2px}

/* sidebar */
section[data-testid="stSidebar"]{background:var(--cobalt);border-right:2px solid var(--ink)}
section[data-testid="stSidebar"] *{color:#fff}
.brand{font-weight:800;font-size:32px;line-height:1;color:#fff!important}
.brand .dot{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--sun);margin-left:5px}
.brand-sub{color:#CBD3FF!important;font-size:14px;margin:6px 0 22px}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:6px}
section[data-testid="stSidebar"] div[role="radiogroup"] label{padding:10px 14px;border-radius:12px;width:100%;cursor:pointer;transition:background .12s}
section[data-testid="stSidebar"] div[role="radiogroup"] label>div:first-child,section[data-testid="stSidebar"] [data-baseweb="radio"]>div:first-child,section[data-testid="stSidebar"] [data-baseweb="radio"]>span:first-child{display:none!important}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(255,255,255,.16)}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:var(--sun)}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) *{color:var(--ink)!important;font-weight:700}
section[data-testid="stSidebar"] .stButton{width:100%}
section[data-testid="stSidebar"] .stButton>button{width:100%;background:transparent;border:2px solid #fff;color:#fff;box-shadow:none}
section[data-testid="stSidebar"] .stButton>button:hover{background:#fff;color:var(--cobalt);transform:none;box-shadow:none}
section[data-testid="stSidebar"] .stButton>button:hover *{color:var(--cobalt)!important}
.live{display:flex;align-items:center;gap:10px;font-size:14px;color:#E3E8FF!important;margin:22px 0 14px}

/* buttons and inputs */
.stButton>button,.stDownloadButton>button{border:2px solid var(--ink);border-radius:999px;background:#fff;color:var(--ink);font-weight:700;box-shadow:3px 3px 0 var(--ink);transition:transform .12s,box-shadow .12s}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translate(-1px,-1px);box-shadow:4px 4px 0 var(--ink);border-color:var(--ink);color:var(--ink)}
.stButton>button:active,.stDownloadButton>button:active{transform:translate(2px,2px);box-shadow:0 0 0 var(--ink)}
[data-testid="stBaseButton-primary"],button[kind="primary"]{background:var(--coral)!important;color:var(--ink)!important;border:2px solid var(--ink)!important}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{border:2px solid var(--ink)!important;border-radius:10px!important;background:#fff!important}
[data-testid="stForm"]{border:2px solid var(--ink);border-radius:20px;background:#fff;box-shadow:6px 6px 0 var(--ink)}
.stTabs [data-baseweb="tab-list"]{gap:8px;border-bottom:2px solid var(--ink)}
.stTabs [data-baseweb="tab"]{font-weight:700;padding:8px 18px;border-radius:10px 10px 0 0}
.stTabs [aria-selected="true"]{background:var(--sun)}
.stTabs [data-baseweb="tab-highlight"]{background:var(--ink)}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] .out-mark){border:2px solid var(--ink);border-radius:14px;background:#fff}

/* headings and copy */
.phead h1{font-size:46px;font-weight:800;margin:0;line-height:1.05}
.phead p{font-size:18px;color:var(--soft);margin:.4rem 0 1.2rem;max-width:62ch}
.lede{font-size:21px;line-height:1.4;max-width:58ch;margin:0 0 1.6rem}
.sub{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:22px;margin:1.6rem 0 .6rem}

/* crew cards */
.crew{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:22px}
.card{background:#fff;border:2px solid var(--ink);border-radius:18px;padding:18px;box-shadow:5px 5px 0 var(--accent,var(--ink))}
.card.lead{grid-column:1/-1;background:var(--ink);color:#fff;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.card.lead .body{flex:1;min-width:240px}.card.lead .name{color:#fff}.card.lead .role,.card.lead .stats{color:#C9D0EA}.card.lead .stats b{color:#fff}
.card.lead .av{border-color:#fff}
.top{display:flex;gap:12px;align-items:center}
.av{width:46px;height:46px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:17px;border:2px solid var(--ink);flex:none}
.name{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:19px;line-height:1.15}
.role{font-size:14px;color:var(--soft)}
.now{margin-top:14px;font-size:15px;display:flex;align-items:flex-start;line-height:1.35}
.cue{flex:none;width:11px;height:11px;border-radius:50%;background:#B8BFD6;margin:5px 9px 0 0}
.cue.on{background:#19B37C;animation:pulse 1.6s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(25,179,124,.6)}70%{box-shadow:0 0 0 9px rgba(25,179,124,0)}100%{box-shadow:0 0 0 0 rgba(25,179,124,0)}}
@media (prefers-reduced-motion:reduce){.cue.on{animation:none}}
.stats{display:flex;gap:20px;margin-top:14px;font-size:13px;color:var(--soft)}
.stats b{display:block;font-size:22px;line-height:1.05;color:var(--ink)}

/* pills, strip, tiles */
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 11px;border-radius:999px;font-size:13px;font-weight:700;margin-right:6px}
.pill i{width:8px;height:8px;border-radius:50%;background:currentColor}
.pill-q{background:#E6E9F4;color:#3A4570}.pill-s{background:#FFEBB0;color:#7A5200}.pill-p{background:#D6DEFF;color:#1630CC}.pill-b{background:#FFD9D0;color:#A3200A}.pill-c{background:#C9F4E1;color:#0A6B49}
.strip{display:flex;height:46px;border:2px solid var(--ink);border-radius:12px;overflow:hidden;background:#fff}
.strip div{display:flex;align-items:center;justify-content:center;font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:18px;border-right:2px solid var(--ink);min-width:34px}
.strip div:last-child{border-right:0}
.legend{margin:10px 0 18px;font-size:14px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:16px;margin:6px 0 20px}
.tile{border:2px solid var(--ink);border-radius:16px;padding:14px 16px;box-shadow:4px 4px 0 var(--ink)}
.tile-n{font-weight:800;font-size:40px;line-height:1}
.tile-l{font-size:14px;margin-top:6px;font-weight:600}

/* detail panel */
.dcard{background:#fff;border:2px solid var(--ink);border-radius:18px;padding:20px;box-shadow:6px 6px 0 var(--accent,var(--ink))}
.dcard h3{font-size:26px;margin:0 0 4px;font-weight:800}
.dmeta{color:var(--soft);font-size:14px;margin:0 0 12px}
.tl{list-style:none;padding:0;margin:16px 0 0 6px;border-left:2px solid var(--ink)}
.tl li{position:relative;padding:0 0 12px 18px;font-size:14px}
.tl li::before{content:"";position:absolute;left:-8px;top:3px;width:12px;height:12px;border-radius:50%;background:#fff;border:2px solid var(--ink)}
.tl li.done::before{background:var(--ink)}
.alert{background:#FFD9D0;border:2px solid var(--ink);border-radius:12px;padding:10px 14px;margin:12px 0;font-size:14px}
.wait{background:#FFEBB0;border:2px solid var(--ink);border-radius:12px;padding:10px 14px;margin:12px 0;font-size:14px}

/* chat */
[data-testid="stChatMessage"]{background:#fff;border:2px solid var(--ink);border-radius:16px;padding:12px 16px}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:#FFF1C2}
.chead{display:flex;align-items:center;gap:14px;margin:4px 0 14px}

/* login poster */
.art{position:relative;overflow:hidden;min-height:540px;border:2px solid var(--ink);border-radius:28px;background:var(--cobalt);padding:36px;box-shadow:8px 8px 0 var(--ink)}
.art h2{font-size:68px;line-height:.95;color:#fff;margin:0;font-weight:800}
.art p{font-size:19px;max-width:26ch;margin-top:18px;color:#E3E8FF}
.art .s1{position:absolute;width:230px;height:230px;border-radius:50%;background:var(--sun);right:-50px;bottom:-50px;border:2px solid var(--ink)}
.art .s2{position:absolute;width:170px;height:85px;border-radius:170px 170px 0 0;background:var(--coral);left:46px;bottom:0;border:2px solid var(--ink);border-bottom:0}
.art .s3{position:absolute;width:130px;height:46px;border-radius:999px;background:#FF4D9D;right:80px;bottom:215px;transform:rotate(-18deg);border:2px solid var(--ink)}
.login-head h1{font-size:40px;font-weight:800;margin:0 0 6px}
.login-head p{color:var(--soft);font-size:17px;margin:0 0 18px}
/* force a light, readable UI even when the browser or Windows is in dark mode */
:root{color-scheme:light}
[data-testid="stWidgetLabel"] *,[data-testid="stCheckbox"] *,[data-testid="stToggle"] *,[data-testid="stRadio"] label p{color:var(--ink)!important}
section[data-testid="stSidebar"] [data-testid="stRadio"] label p{color:#fff!important}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{color:var(--ink)!important}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:var(--soft)!important}
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#fff!important}
div[data-baseweb="input"] input,div[data-baseweb="textarea"] textarea,div[data-baseweb="select"] *{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;background:transparent!important;caret-color:var(--ink)}
input::placeholder,textarea::placeholder{color:#6B7599!important;-webkit-text-fill-color:#6B7599!important;opacity:1}
div[data-baseweb="popover"],div[data-baseweb="popover"] ul,ul[role="listbox"]{background:#fff!important}
div[data-baseweb="popover"] li,ul[role="listbox"] li,div[data-baseweb="popover"] li *{color:var(--ink)!important;background:#fff}
div[data-baseweb="popover"] li:hover,ul[role="listbox"] li:hover{background:#FFEBB0!important}
div[data-baseweb="calendar"],div[data-baseweb="calendar"] *{background-color:#fff;color:var(--ink)}
span[data-baseweb="tag"]{background:var(--sun)!important}
span[data-baseweb="tag"] *{color:var(--ink)!important}
[data-testid="stChatMessage"] :is(p,li,span,div,h1,h2,h3,h4,td,th,strong,em){color:var(--ink)!important}
[data-testid="stBottom"],[data-testid="stBottom"]>div{background:var(--paper)!important}
[data-testid="stChatInput"]{background:#fff!important;border:2px solid var(--ink)!important;border-radius:14px!important}
[data-testid="stChatInput"] textarea{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;background:#fff!important}
[data-testid="stAlert"] *{color:var(--ink)!important}
[data-testid="stForm"] [data-testid="stWidgetLabel"] *{color:var(--ink)!important}
.stTabs [data-baseweb="tab"] p{color:var(--ink)!important}
"""

LOGIN_ART = """<div class="art"><h2>Event<br>Flow</h2><p>Eight crew members, one ledger. Nothing happens off the record.</p>
<span class="s3"></span><span class="s2"></span><span class="s1"></span></div>"""


def inject():
    import streamlit as st
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def esc(x):
    return html.escape(str(x if x is not None else ""))


def initials(name):
    return "".join(w[0] for w in re.findall(r"[A-Za-z]+", name)[:2]).upper()


def avatar(name):
    bg, fg = CREW.get(name, (INK, "#fff"))
    return f'<span class="av" style="background:{bg};color:{fg}">{esc(initials(name))}</span>'


def pill(label):
    return f'<span class="pill pill-{PILL.get(label, "q")}"><i></i>{esc(label)}</span>'


def header(title, sub=""):
    return f'<div class="phead"><h1>{esc(title)}</h1>' + (f"<p>{esc(sub)}</p>" if sub else "") + "</div>"


def crew_card(name, title, working, current, done_today, waiting, scheduled, next_when):
    bg, _ = CREW.get(name, (INK, "#fff"))
    if working:
        now = f'<span class="cue on"></span><span>Working on <b>{esc(current)}</b></span>'
    elif next_when:
        now = f'<span class="cue"></span><span>Idle. Next job starts {esc(next_when)}</span>'
    else:
        now = '<span class="cue"></span><span>Idle</span>'
    stats = (f'<div class="stats"><span><b>{done_today}</b>done today</span>'
             f'<span><b>{waiting}</b>waiting</span><span><b>{scheduled}</b>scheduled</span></div>')
    if name == "Project Manager":
        return (f'<div class="card lead">{avatar(name)}<div class="body"><div class="name">{esc(name)}</div>'
                f'<div class="role">{esc(title)}</div><div class="now">{now}</div></div>{stats.replace("margin-top:14px", "")}</div>')
    return (f'<div class="card" style="--accent:{bg}"><div class="top">{avatar(name)}<div><div class="name">{esc(name)}</div>'
            f'<div class="role">{esc(title)}</div></div></div><div class="now">{now}</div>{stats}</div>')


def status_strip(counts):
    segs, legend = "", ""
    for p in ["Queued", "Scheduled", "In Progress", "Blocked", "Completed"]:
        n = int(counts.get(p, 0))
        if n:
            bg, fg = SEG[p]
            segs += f'<div style="flex:{n} 1 0;background:{bg};color:{fg}" title="{p}: {n}">{n}</div>'
        legend += f'{pill(p)}<span style="margin-right:14px">{n}</span>'
    if not segs:
        segs = '<div style="flex:1;color:#3A4570;font-weight:600;font-size:15px">No tasks yet</div>'
    return f'<div class="strip">{segs}</div><div class="legend">{legend}</div>'


def tiles(items):
    """items: (label, value, background, text colour)"""
    return '<div class="tiles">' + "".join(
        f'<div class="tile" style="background:{bg};color:{fg}"><div class="tile-n">{esc(v)}</div><div class="tile-l">{esc(l)}</div></div>'
        for l, v, bg, fg in items) + "</div>"


def detail_card(title, tid, agent, by, phase, priority, deadline, steps, blocked_note="", wait_note=""):
    bg, _ = CREW.get(agent, (INK, "#fff"))
    tl = "".join(f'<li class="{"done" if done else ""}"><b>{esc(l)}</b> {esc(w)}</li>' for l, w, done in steps)
    extra = (f'<div class="alert"><b>Blocked.</b> {esc(blocked_note)}</div>' if blocked_note else "") + \
            (f'<div class="wait">{esc(wait_note)}</div>' if wait_note else "")
    return (f'<div class="dcard" style="--accent:{bg}"><h3>{esc(title)}</h3>'
            f'<p class="dmeta">{esc(tid)}. With {esc(agent)}, assigned by {esc(by)}. Due {esc(deadline or "no deadline")}.</p>'
            f'{pill(phase)}<span class="pill" style="background:{CELL.get(priority, CELL["Low"])[0]};color:{CELL.get(priority, CELL["Low"])[1]}"><i></i>{esc(priority)} priority</span>'
            f'{extra}<ul class="tl">{tl}</ul></div>')
