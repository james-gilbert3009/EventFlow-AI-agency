"""EventFlow - Boss Command Center (Streamlit).   Run locally:  streamlit run app.py"""
import os, hmac, time, threading, datetime as dt
from datetime import timedelta
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="EventFlow - Boss Command Center", page_icon="🎟️", layout="wide")

# Make Streamlit secrets visible to ledger.py / llm.py (they read environment variables)
for _k in ["GOOGLE_CREDS_JSON", "SHEET_ID", "LLM_API_KEY", "LLM_MODEL", "TIMEZONE",
           "BOSS_USER", "BOSS_PASSWORD", "WORKER_INTERVAL"]:
    if not os.environ.get(_k):
        try:
            os.environ[_k] = str(st.secrets[_k])
        except Exception:
            pass

import ledger, employees, worker, reports, chat, ui  # noqa: E402

ui.inject()
PAGES = ["Crew", "Assign a task", "Task board", "Reports", "Chat"]


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


# ---------------- login ----------------
def login():
    user, pwd = os.environ.get("BOSS_USER", ""), os.environ.get("BOSS_PASSWORD", "")
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    left.markdown(ui.LOGIN_ART, unsafe_allow_html=True)
    with right:
        st.markdown('<div class="login-head"><h1>Welcome back, boss.</h1><p>Sign in to see what the crew has been up to.</p></div>', unsafe_allow_html=True)
        if not user or not pwd:
            st.error("Login is not set up yet. Add BOSS_USER and BOSS_PASSWORD to the environment or app secrets.")
            return
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary"):
                if hmac.compare_digest(u.encode(), user.encode()) and hmac.compare_digest(p.encode(), pwd.encode()):
                    st.session_state.auth = True
                    st.rerun()
                else:
                    st.error("That username and password don't match. Check them and try again.")


# ---------------- data ----------------
@st.cache_data(ttl=10)
def load_tasks():
    return reports.to_df(ledger.get_tasks())


@st.cache_data(ttl=10)
def load_outputs():
    return ledger.get_outputs()


@st.cache_resource
def start_worker():
    """Background thread: the crew picks up ready Queued tasks automatically."""
    def loop():
        while True:
            try:
                worker.run_once()
            except Exception as e:
                print("worker error:", e)
            time.sleep(int(os.environ.get("WORKER_INTERVAL", "60")))
    threading.Thread(target=loop, daemon=True).start()
    return True


# ---------------- Crew (overview) ----------------
@st.fragment(run_every=15)
def crew_body():
    df, now = load_tasks(), ledger.now()
    today = now.date()
    s = reports.agency_summary(df, today, today, now)
    part = "morning" if now.hour < 12 else "afternoon" if now.hour < 18 else "evening"
    bits = [f"{plural(s['In progress'], 'task')} running"]
    if s["Queued"]: bits.append(f"{s['Queued']} waiting to be picked up")
    if s["Scheduled"]: bits.append(f"{s['Scheduled']} scheduled for later")
    line = f"Good {part}, boss. " + ", ".join(bits) + f". The crew has finished {plural(s['Completed'], 'task')} today."
    if s["Blocked"]:
        line += f" {plural(s['Blocked'], 'task')} blocked and needs you."
    st.markdown(f'<p class="lede">{ui.esc(line)}</p>', unsafe_allow_html=True)
    wait, cards = reports.waiting_mask(df, now), []
    for e in employees.EMPLOYEES:
        m = df[df["Agent Name"] == e.name]
        active = m[m["Status"] == "In Progress"]
        w = wait[m.index]
        nxt = m[w]["_start"].min() if w.any() else None
        cards.append(ui.crew_card(
            e.name, e.title, len(active) > 0,
            (active.iloc[0]["Title"] or active.iloc[0]["Task ID"]) if len(active) else "",
            int(((m["Status"] == "Completed") & reports.in_range(m["_done"], today, today)).sum()),
            int(((m["Status"] == "Queued") & ~w).sum()), int(w.sum()),
            reports.fmt_when(nxt) if nxt is not None and pd.notna(nxt) else ""))
    st.markdown('<div class="crew">' + "".join(cards) + "</div>", unsafe_allow_html=True)


# ---------------- Assign a task ----------------
TEMPLATES = {
    "Wedding venue shortlist": ("Find the perfect wedding venue", "Research what a 120-guest wedding needs from a venue (capacity, catering access, accessibility, parking, weather backup) and propose the venue types that fit, with a checklist to verify each one.", "Venue Scout"),
    "Launch invitations": ("Invitations for the product launch", "Write a short invitation email and 3 LinkedIn posts for a product launch workshop. Friendly, professional tone.", "Promotions Writer"),
    "Workshop budget": ("Budget for a 50-person workshop", "Build a budget by category for a one-day, 50-person workshop with a 10% contingency. Flag the biggest overspend risks.", "Budget Analyst"),
}


def _fill(key):
    t, d, e = TEMPLATES[key]
    st.session_state.a_title, st.session_state.a_desc, st.session_state.a_emp = t, d, e


def _submit():
    ss = st.session_state
    title, desc = ss.a_title.strip(), ss.a_desc.strip()
    if not title or not desc:
        ss.a_flash = ("err", "Add a title and a description so the employee knows what to do.")
        return
    start, start_dt = "", None
    if ss.a_sched:
        start_dt = dt.datetime.combine(ss.a_sd, ss.a_st)
        if start_dt <= ledger.now():
            ss.a_flash = ("err", "That start time has already passed. Pick a later time or turn scheduling off.")
            return
        start = start_dt.strftime(ledger.FMT)
    try:
        tid = ledger.add_task(title, desc, ss.a_emp, "Boss", ss.a_pr, ss.a_dl.isoformat(), start_after=start)
    except Exception as e:
        ss.a_flash = ("err", f"The task could not be saved: {e}")
        return
    load_tasks.clear()
    when = f"It starts {reports.fmt_when(start_dt)}." if start_dt else "It will be picked up within a minute."
    ss.a_flash = ("ok", f"{tid} is with {ss.a_emp}. {when}")
    ss.a_title, ss.a_desc, ss.a_sched = "", "", False


def assign_page():
    ss = st.session_state
    tomorrow = ledger.now().date() + timedelta(days=1)
    for k, v in {"a_title": "", "a_desc": "", "a_emp": employees.NAMES[3], "a_pr": "Medium", "a_dl": tomorrow,
                 "a_sched": False, "a_sd": tomorrow, "a_st": dt.time(9, 0)}.items():
        ss.setdefault(k, v)
    st.markdown(ui.header("Assign a task", "Give any employee a job. It lands in the Google Sheet ledger straight away."), unsafe_allow_html=True)
    flash = ss.pop("a_flash", None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])
        if flash[0] == "ok":
            st.toast(flash[1])
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        st.text_input("Title", key="a_title", placeholder="e.g. Find the perfect wedding venue")
        st.text_area("What should they do?", key="a_desc", height=140)
        c1, c2, c3 = st.columns(3)
        c1.selectbox("Assign to", employees.NAMES, key="a_emp")
        c2.selectbox("Priority", ledger.PRIORITIES, key="a_pr")
        c3.date_input("Due date", key="a_dl")
        st.toggle("Start later", key="a_sched", help="The employee begins at the time you pick, so the result lands then and not before.")
        if ss.a_sched:
            d1, d2 = st.columns(2)
            d1.date_input("Start date", key="a_sd")
            d2.time_input("Start time", key="a_st", step=900)
            st.caption("Times use the agency's timezone. The employee does the work at this moment, and nothing is spent before then.")
        st.button("Assign task", type="primary", on_click=_submit)
    with right:
        st.markdown('<div class="sub">Quick starts</div>', unsafe_allow_html=True)
        for k in TEMPLATES:
            st.button(k, key=f"tpl-{k}", on_click=_fill, args=(k,))
        st.caption("A quick start fills in the form. Change anything before you assign.")


# ---------------- Task board ----------------
@st.fragment(run_every=15)
def board_body():
    df, now = load_tasks().copy(), ledger.now()
    df["Phase"] = reports.display_status(df, now)
    st.markdown(ui.status_strip(df["Phase"].value_counts()), unsafe_allow_html=True)
    f1, f2, f3, f4 = st.columns(4)
    emp = f1.multiselect("Employee", employees.NAMES)
    sts = f2.multiselect("Status", reports.PHASES)
    pri = f3.multiselect("Priority", ledger.PRIORITIES)
    rng = None
    if f4.toggle("Filter by created date"):
        today = now.date()
        rng = f4.date_input("Created between", value=(today - timedelta(days=7), today))
    view = df
    if emp: view = view[view["Agent Name"].isin(emp)]
    if sts: view = view[view["Phase"].isin(sts)]
    if pri: view = view[view["Priority"].isin(pri)]
    if rng and isinstance(rng, tuple) and len(rng) == 2:
        view = view[reports.in_range(view["_ts"], rng[0], rng[1])]
    view = view.sort_values("_ts", ascending=False).reset_index(drop=True)
    if view.empty:
        st.info("No tasks match these filters. Clear a filter, or assign a new task.")
        return

    show = pd.DataFrame({
        "Task": view["Task ID"], "Title": view["Title"], "Employee": view["Agent Name"], "Status": view["Phase"],
        "Priority": view["Priority"], "Starts": view["_start"].map(reports.fmt_when),
        "Due": view["Deadline"].map(lambda v: reports.fmt_when(v).split(",")[0]), "Created": view["_ts"].map(reports.fmt_when),
    })
    cell = lambda v: f"background-color:{ui.CELL[v][0]};color:{ui.CELL[v][1]};font-weight:600" if v in ui.CELL else ""
    tcol, dcol = st.columns([1.5, 1], gap="large")
    with tcol:
        ev = st.dataframe(show.style.map(cell, subset=["Status", "Priority"]), hide_index=True,
                          on_select="rerun", selection_mode="single-row", key="board_tbl", height=480)
        st.caption("Click a row to open the task.")
    ss = st.session_state
    if ev.selection.rows:
        ss.sel_tid = view.iloc[ev.selection.rows[0]]["Task ID"]
    if ss.get("sel_tid") not in set(view["Task ID"]):
        ss.sel_tid = view.iloc[0]["Task ID"]
    t = view[view["Task ID"] == ss.sel_tid].iloc[0]
    with dcol:
        task_detail(t, now)


def task_detail(t, now):
    tid, phase = t["Task ID"], t["Phase"]
    steps = [("Created", reports.fmt_when(t["_ts"]), True)]
    if pd.notna(t["_start"]):
        steps.append(("Starts", reports.fmt_when(t["_start"]), phase != "Scheduled"))
    if t["Status"] == "In Progress":
        steps.append(("In progress", "right now", True))
    steps.append(("Completed", reports.fmt_when(t["_done"]) or "not yet", t["Status"] == "Completed"))
    wait = f"Waiting for its start time: {reports.fmt_when(t['_start'])}. Nothing runs until then." if phase == "Scheduled" else ""
    st.markdown(ui.detail_card(t["Title"] or tid, tid, t["Agent Name"], t["Assigned By"], phase, t["Priority"],
                               reports.fmt_when(t["_dl"]).split(",")[0], steps,
                               t["Notes"] or "No reason was logged." if t["Status"] == "Blocked" else "", wait), unsafe_allow_html=True)
    st.write("")
    if t["Status"] == "Blocked" and st.button("Retry this task", key=f"retry-{tid}"):
        ledger.update_task(tid, "Queued", notes="")
        load_tasks.clear(); st.rerun()
    if phase == "Scheduled" and st.button("Start it now", key=f"now-{tid}"):
        ledger.update_task(tid, start_after="")
        load_tasks.clear(); st.rerun()
    st.markdown("**What was asked**")
    st.write(t["Task Description"])
    st.markdown("**What came back**")
    out = load_outputs().get(tid)
    with st.container(border=True):
        st.markdown('<span class="out-mark"></span>', unsafe_allow_html=True)
        st.markdown(out if out else "Nothing yet. The output shows up here as soon as the employee finishes.")
    if out and t["Output / Result Link"]:
        st.caption(f"[Open in the Google Sheet]({t['Output / Result Link']})")


# ---------------- Reports ----------------
def _bar(d, x, y, color, **kw):
    return alt.Chart(d).mark_bar(cornerRadiusEnd=5, stroke=ui.INK, strokeWidth=2, **kw).encode(x=x, y=y, color=color)


@st.fragment(run_every=30)
def reports_body():
    df, now = load_tasks(), ledger.now()
    today = now.date()
    week = today - timedelta(days=6)
    ss_, sw = reports.agency_summary(df, today, today, now), reports.agency_summary(df, week, today, now)
    st.markdown(ui.header("Reports", f"Today the crew finished {plural(ss_['Completed'], 'task')}. Over the last 7 days it finished {sw['Completed']} and opened {sw['Created']}."), unsafe_allow_html=True)
    t1, t2, t3 = st.tabs(["Agency summary", "Per employee", "Download"])
    colors = [(ui.SUN, ui.INK), (ui.COBALT, "#fff"), (ui.MINT, ui.INK), (ui.CORAL, ui.INK), ("#FFFFFF", ui.INK), (ui.PINK, ui.INK)]
    with t1:
        for label, s in (("Today", ss_), ("Last 7 days", sw)):
            st.markdown(f'<div class="sub">{label}</div>', unsafe_allow_html=True)
            st.markdown(ui.tiles([(k, v, *colors[i]) for i, (k, v) in enumerate(s.items())]), unsafe_allow_html=True)
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.markdown('<div class="sub">Finished per day</div>', unsafe_allow_html=True)
            s = reports.daily_completed(df, 14, today)
            d = pd.DataFrame({"Day": pd.to_datetime(s.index).strftime("%a %d"), "Completed": s.values})
            st.altair_chart(alt.Chart(d).mark_bar(cornerRadiusEnd=5, color=ui.COBALT, stroke=ui.INK, strokeWidth=2).encode(
                x=alt.X("Day:N", sort=None, title=None), y=alt.Y("Completed:Q", axis=alt.Axis(tickMinStep=1, title=None)),
                tooltip=["Day", "Completed"]).properties(height=240, width="container"))
        with c2:
            st.markdown('<div class="sub">Where every task stands</div>', unsafe_allow_html=True)
            d = reports.display_status(df, now).value_counts().reindex(reports.PHASES).fillna(0).reset_index()
            d.columns = ["Status", "Tasks"]
            st.altair_chart(_bar(d, alt.X("Tasks:Q", axis=alt.Axis(tickMinStep=1, title=None)), alt.Y("Status:N", sort=reports.PHASES, title=None),
                                 alt.Color("Status:N", legend=None, scale=alt.Scale(domain=reports.PHASES, range=[ui.SEG[p][0] for p in reports.PHASES])),
                                 size=24).properties(height=240, width="container"))
        k1, k2 = st.columns(2, gap="large")
        k1.markdown('<div class="sub">Delivered today</div>', unsafe_allow_html=True)
        k1.dataframe(reports.kpi_table(df, today, today), hide_index=True)
        k2.markdown('<div class="sub">Delivered in the last 7 days</div>', unsafe_allow_html=True)
        k2.dataframe(reports.kpi_table(df, week, today), hide_index=True)
        st.markdown('<div class="sub">Posts and invitations created this week</div>', unsafe_allow_html=True)
        pdx = reports.promotions_detail(df, week, today)
        if pdx.empty:
            st.info("No posts or invitations yet. Assign the Promotions Writer a task to see them here.")
        else:
            st.dataframe(pdx, hide_index=True)
    with t2:
        er = reports.employee_report(df, today, now)
        st.dataframe(er, hide_index=True)
        m = er.melt(id_vars="Employee", value_vars=["Completed", "Pending"], var_name="Kind", value_name="Tasks")
        st.altair_chart(_bar(m, alt.X("Tasks:Q", axis=alt.Axis(tickMinStep=1, title=None)), alt.Y("Employee:N", sort=employees.NAMES, title=None),
                             alt.Color("Kind:N", scale=alt.Scale(domain=["Completed", "Pending"], range=[ui.MINT, ui.SUN]), legend=alt.Legend(orient="top", title=None)),
                             size=22).properties(height=330, width="container"))
    with t3:
        st.caption("CSV files that open in Excel or Google Sheets.")
        st.download_button("Full task ledger", df[ledger.HEADERS].to_csv(index=False), "ledger.csv", "text/csv")
        st.download_button("Per-employee report", reports.employee_report(df, today, now).to_csv(index=False), "employee_report.csv", "text/csv")
        st.download_button("Weekly KPIs", reports.kpi_table(df, week, today).to_csv(index=False), "weekly_kpis.csv", "text/csv")


# ---------------- Chat ----------------
CHIPS = [
    ("Running tasks", "How many tasks are currently running?"),
    ("Leads today", "What is the status of the sales team? How many leads were generated today? Give me the details."),
    ("Posts today", "How many posts were published today, and on which platforms?"),
    ("Blocked tasks", "Which tasks are blocked, and why?"),
    ("Top performer", "Which employee completed the most tasks this week?"),
    ("Assign a task", "Assign a new task to the Promotions Writer: write 3 LinkedIn posts about our new service, due tomorrow."),
]


def chat_page():
    who = st.selectbox("Who do you want to talk to?", employees.NAMES, index=0)
    role = employees.BY_NAME[who].title
    st.markdown(f'<div class="chead">{ui.avatar(who)}<div><div class="name">{ui.esc(who)}</div><div class="role">{ui.esc(role)}. Answers come from the live ledger.</div></div></div>', unsafe_allow_html=True)
    key = f"chat-{who}"
    if key not in st.session_state:
        st.session_state[key] = ledger.get_chat(who)  # saved history
    clicked = None
    if who == "Project Manager":
        for row in (CHIPS[:3], CHIPS[3:]):
            for col, (label, q) in zip(st.columns(3), row):
                if col.button(label, key=f"chip-{label}"):
                    clicked = q
    for m in st.session_state[key]:
        st.chat_message(m["role"]).markdown(m["content"])
    prompt = st.chat_input(f"Ask the {who} anything about the work") or clicked
    if prompt:
        st.chat_message("user").markdown(prompt)
        try:
            with st.spinner("Checking the ledger..."):
                reply, changed = chat.respond(who, st.session_state[key], prompt)
        except Exception as e:
            st.error(f"The chat could not answer: {e}")
            return
        st.chat_message("assistant").markdown(reply)
        st.session_state[key] += [{"role": "user", "content": prompt}, {"role": "assistant", "content": reply}]
        if changed:
            load_tasks.clear()


# ---------------- main ----------------
if not st.session_state.get("auth"):
    login()
    st.stop()

start_worker()
st.session_state.setdefault("page", PAGES[0])
with st.sidebar:
    st.markdown('<div class="brand">EventFlow<span class="dot"></span></div><div class="brand-sub">Boss Command Center</div>', unsafe_allow_html=True)
    page = st.radio("Go to", PAGES, key="page", label_visibility="collapsed")
    st.markdown(f'<div class="live"><span class="cue on"></span><span>The crew checks the queue every {os.environ.get("WORKER_INTERVAL", "60")} seconds</span></div>', unsafe_allow_html=True)
    if st.button("Run the queue now"):
        with st.spinner("The crew is working..."):
            n = worker.run_once()
        load_tasks.clear(); load_outputs.clear()
        st.toast(f"{plural(n, 'task')} processed")
    if st.button("Refresh data"):
        load_tasks.clear(); load_outputs.clear()
    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()

if page == "Crew":
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.markdown(ui.header("The crew", "Eight AI employees, and what each one is doing right now."), unsafe_allow_html=True)
    c2.button("New task", type="primary", on_click=lambda: st.session_state.update(page="Assign a task"))
    crew_body()
elif page == "Assign a task":
    assign_page()
elif page == "Task board":
    st.markdown(ui.header("Task board", "Every task from every employee. Updates on its own."), unsafe_allow_html=True)
    board_body()
elif page == "Reports":
    reports_body()
else:
    st.markdown(ui.header("Chat", "Ask the Project Manager about the work, or hand out a task in plain words."), unsafe_allow_html=True)
    chat_page()
