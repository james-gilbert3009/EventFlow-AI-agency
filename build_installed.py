"""Generates .installed.json from employees.py so the config never drifts from the code.
Run:  python build_installed.py"""
import json, datetime as dt
import employees, ledger

cfg = {
    "schema": "eventflow-agency/1",
    "agency": employees.AGENCY,
    "generated": dt.datetime.utcnow().strftime("%Y-%m-%d"),
    "boss": "Boss",
    "llm": {"provider": "gemini", "wrapper": "llm.py", "env": ["LLM_API_KEY", "LLM_MODEL"]},
    "ledger": {"tab": ledger.TAB, "outputs_tab": ledger.OUT_TAB, "columns": ledger.HEADERS,
               "statuses": ledger.STATUSES, "priorities": ledger.PRIORITIES},
    "employees": [
        {"id": i, "name": e.name, "title": e.title, "responsibilities": e.responsibilities,
         "inputs": e.inputs, "outputs": e.outputs, "tools": e.tools, "kpis": e.kpis,
         "reports_to": e.reports_to, "hands_off_to": e.hands_off_to}
        for i, e in enumerate(employees.EMPLOYEES, 1)
    ],
    "bridges": {"sheets": "ledger.py", "email": "daily_report.py", "worker": "worker.py",
                "dashboard": "app.py (next)", "chat": "chat.py (next)"},
}
json.dump(cfg, open(".installed.json", "w"), indent=2)
print("Wrote .installed.json")
