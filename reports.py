"""Report calculations shared by the dashboard and the chat (all numbers come from the ledger)."""
import datetime as dt
import pandas as pd
import ledger, employees

DELIVERABLE = {
    "Project Manager": "Plans / summaries delivered",
    "Client Intake Agent": "Client briefs processed",
    "Event Concept Planner": "Event plans delivered",
    "Venue Scout": "Venue shortlists delivered",
    "Vendor Coordinator": "Quote requests drafted",
    "Budget Analyst": "Budgets delivered",
    "Promotions Writer": "Posts / invitations created",
    "Feedback & Reporting Agent": "Reports delivered",
}
PHASES = ["Queued", "Scheduled", "In Progress", "Blocked", "Completed"]


def _dt(s):
    """ISO first, then day-first formats (in case the Sheet's locale rewrote a date)."""
    s = s.astype(str).str.strip()
    a = pd.to_datetime(s.where(s != "", None), format="ISO8601", errors="coerce")
    miss = a.isna() & (s != "")
    if miss.any():
        a[miss] = pd.to_datetime(s[miss], format="mixed", dayfirst=True, errors="coerce")
    return a


def to_df(rows):
    df = pd.DataFrame(rows, columns=ledger.HEADERS)
    df["_ts"], df["_done"] = _dt(df["Timestamp"]), _dt(df["Completion Time"])
    df["_dl"], df["_start"] = _dt(df["Deadline"]), _dt(df["Start After"])
    return df


def in_range(series, start, end):
    return (series >= pd.Timestamp(start)) & (series < pd.Timestamp(end) + pd.Timedelta(days=1))


def waiting_mask(df, now=None):
    """Queued tasks whose Start After time is still in the future."""
    return (df["Status"] == "Queued") & (df["_start"] > pd.Timestamp(now or ledger.now()))


def display_status(df, now=None):
    out = df["Status"].copy()
    out[waiting_mask(df, now)] = "Scheduled"
    return out


def fmt_when(d):
    if not isinstance(d, dt.datetime):
        d = ledger.parse_dt(d)
    if d is None or pd.isna(d):
        return ""
    return f"{d:%a} {d.day} {d:%b}, {d:%H:%M}"


def _round(x, n=1):
    return round(float(x), n) if pd.notna(x) else None


def employee_report(df, today, now=None):
    week_start = today - pd.Timedelta(days=6)
    wait = waiting_mask(df, now)
    rows = []
    for e in employees.EMPLOYEES:
        m = df[df["Agent Name"] == e.name]
        done = m[m["Status"] == "Completed"]
        mins = (done["_done"] - done["_ts"]).dt.total_seconds() / 60
        dl = done.dropna(subset=["_dl"])
        on_time = (dl["_done"].dt.normalize() <= dl["_dl"].dt.normalize()).mean() * 100 if len(dl) else None
        w = int(wait[m.index].sum())
        prog, blk, q = int((m["Status"] == "In Progress").sum()), int((m["Status"] == "Blocked").sum()), int((m["Status"] == "Queued").sum())
        rows.append({
            "Employee": e.name, "Completed": len(done),
            "Today": int(in_range(done["_done"], today, today).sum()),
            "This week": int(in_range(done["_done"], week_start, today).sum()),
            "In progress": prog, "Queued": q - w, "Scheduled": w, "Blocked": blk,
            "Pending": prog + q + blk,
            "Avg completion (min)": _round(mins.mean()), "On-time %": _round(on_time, 0),
        })
    return pd.DataFrame(rows)


def agency_summary(df, start, end, now=None):
    done = (df["Status"] == "Completed") & in_range(df["_done"], start, end)
    w = int(waiting_mask(df, now).sum())
    return {
        "Created": int(in_range(df["_ts"], start, end).sum()),
        "Completed": int(done.sum()),
        "In progress": int((df["Status"] == "In Progress").sum()),
        "Queued": int((df["Status"] == "Queued").sum()) - w,
        "Scheduled": w,
        "Blocked": int((df["Status"] == "Blocked").sum()),
    }


def kpi_table(df, start, end):
    rows = []
    for e in employees.EMPLOYEES:
        m = df[(df["Agent Name"] == e.name) & (df["Status"] == "Completed")]
        rows.append({"Employee": e.name, "KPI": DELIVERABLE[e.name],
                     "Value": int(in_range(m["_done"], start, end).sum())})
    return pd.DataFrame(rows)


def daily_completed(df, days, today):
    today = pd.Timestamp(today).normalize()
    idx = [(today - pd.Timedelta(days=i)).date() for i in range(days - 1, -1, -1)]
    counts = df[df["Status"] == "Completed"]["_done"].dt.date.value_counts()
    return pd.Series([int(counts.get(d, 0)) for d in idx], index=[str(d) for d in idx], name="Completed")


def promotions_detail(df, start, end):
    m = df[(df["Agent Name"] == "Promotions Writer") & (df["Status"] == "Completed")
           & in_range(df["_done"], start, end)]
    return m[["Completion Time", "Task ID", "Title", "Output / Result Link"]].rename(
        columns={"Output / Result Link": "Link"}).sort_values("Completion Time", ascending=False)
