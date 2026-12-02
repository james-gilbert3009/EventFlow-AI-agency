"""Ledger bridge: read/write layer for the Google Sheet (single source of truth).
Tabs: 'Ledger' (tasks), 'Outputs' (full result text), 'ChatHistory' (saved chats)."""
import os, re, json, datetime as dt
from functools import lru_cache
from zoneinfo import ZoneInfo
from employees import NAMES as AGENTS

TAB, OUT_TAB, CHAT_TAB = "Ledger", "Outputs", "ChatHistory"
FMT = "%Y-%m-%d %H:%M:%S"
HEADERS = [
    "Task ID", "Timestamp", "Assigned By", "Agent Name", "Task Description",
    "Priority", "Status", "Output / Result Link", "Completion Time",
    "Title", "Deadline", "Notes", "Start After",
]
OUT_HEADERS = ["Task ID", "Timestamp", "Agent Name", "Output"]
CHAT_HEADERS = ["Timestamp", "Chat With", "Role", "Message"]
STATUSES = ["Queued", "In Progress", "Blocked", "Completed"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
_checked = set()
_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d.%m.%Y %H:%M:%S",
            "%d.%m.%Y %H:%M", "%d.%m.%Y", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"]


def now():
    return dt.datetime.now(ZoneInfo(os.environ.get("TIMEZONE", "UTC"))).replace(tzinfo=None)


def parse_dt(v):
    """Tolerant date reader (the Sheet's locale may reformat dates). Returns datetime or None."""
    if isinstance(v, dt.datetime):
        return v
    s = str(v or "").strip()
    for f in _FORMATS:
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def normalize_start(v):
    """'' -> '' ; anything readable -> 'YYYY-MM-DD HH:MM:SS' ; garbage -> ValueError."""
    if v in (None, ""):
        return ""
    d = parse_dt(v)
    if d is None:
        raise ValueError(f"Could not read start time '{v}'. Use YYYY-MM-DD HH:MM")
    return d.strftime(FMT)


def is_waiting(task, at=None):
    """True for a Queued task whose Start After time has not arrived yet."""
    if task.get("Status") != "Queued":
        return False
    s = parse_dt(task.get("Start After"))
    return bool(s and s > (at or now()))


def sheet_id():
    v = os.environ["SHEET_ID"]
    m = re.search(r"/d/([A-Za-z0-9_-]+)", v)  # accepts a pasted URL too
    return m.group(1) if m else v.strip()


@lru_cache(maxsize=1)
def _spreadsheet():
    import gspread
    from google.oauth2.service_account import Credentials
    info = json.loads(os.environ["GOOGLE_CREDS_JSON"])
    creds = Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds).open_by_key(sheet_id())


def _tab(name, headers):
    import gspread
    sh = _spreadsheet()
    try:
        ws = sh.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(name, rows=1000, cols=len(headers))
    if name not in _checked:
        if ws.row_values(1) != headers:  # also adds the new 'Start After' header to an older sheet
            ws.update(range_name=f"A1:{chr(64 + len(headers))}1", values=[headers])
        _checked.add(name)
    return ws


def get_tasks():
    return _tab(TAB, HEADERS).get_all_records(expected_headers=HEADERS)


def get_outputs():
    rows = _tab(OUT_TAB, OUT_HEADERS).get_all_records(expected_headers=OUT_HEADERS)
    return {r["Task ID"]: r["Output"] for r in rows}


def add_task(title, description, agent, assigned_by="Boss", priority="Medium", deadline="",
             status="Queued", start_after=""):
    if agent not in AGENTS:
        raise ValueError(f"Unknown agent: {agent}")
    if priority not in PRIORITIES or status not in STATUSES:
        raise ValueError("Invalid priority or status")
    start_after = normalize_start(start_after)
    ws = _tab(TAB, HEADERS)
    nums = [int(v[2:]) for v in ws.col_values(1)[1:] if v.startswith("T-") and v[2:].isdigit()]
    tid = f"T-{(max(nums) if nums else 0) + 1:04d}"
    # RAW keeps dates as plain text so the Sheet's locale never rewrites them
    ws.append_row([tid, now().strftime(FMT), assigned_by, agent, description, priority,
                   status, "", "", title, str(deadline), "", start_after], value_input_option="RAW")
    return tid


def update_task(task_id, status=None, output_link=None, notes=None, start_after=None):
    ws = _tab(TAB, HEADERS)
    cell = ws.find(task_id, in_column=1)
    if cell is None:
        raise KeyError(f"{task_id} not found")
    updates = []
    def put(name, value):
        updates.append({"range": f"{chr(65 + HEADERS.index(name))}{cell.row}", "values": [[value]]})
    if status:
        if status not in STATUSES:
            raise ValueError(f"Status must be one of {STATUSES}")
        put("Status", status)
        if status == "Completed":
            put("Completion Time", now().strftime(FMT))
    if output_link is not None:
        put("Output / Result Link", output_link)
    if notes is not None:
        put("Notes", notes)
    if start_after is not None:
        put("Start After", normalize_start(start_after))  # '' = start immediately
    ws.batch_update(updates, value_input_option="RAW")


def save_output(task_id, agent, text):
    ws = _tab(OUT_TAB, OUT_HEADERS)
    res = ws.append_row([task_id, now().strftime(FMT), agent, text[:45000]], value_input_option="RAW")
    row = re.search(r"!A(\d+)", res["updates"]["updatedRange"]).group(1)
    return f"https://docs.google.com/spreadsheets/d/{sheet_id()}/edit#gid={ws.id}&range=A{row}"


def append_chat(chat_with, role, message):
    _tab(CHAT_TAB, CHAT_HEADERS).append_row(
        [now().strftime(FMT), chat_with, role, message[:45000]], value_input_option="RAW")


def get_chat(chat_with):
    rows = _tab(CHAT_TAB, CHAT_HEADERS).get_all_records(expected_headers=CHAT_HEADERS)
    return [{"role": r["Role"], "content": r["Message"]} for r in rows if r["Chat With"] == chat_with]


if __name__ == "__main__":
    print("Created", add_task("Connection test", "Test row", "Project Manager", "Boss", "Low", status="Completed"))
