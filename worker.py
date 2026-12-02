"""Agent worker: picks up Queued tasks, runs the assigned employee, updates the ledger.
  python worker.py --once   process the queue once and exit
  python worker.py          keep polling every 30 seconds"""
import sys, time, threading
import ledger, llm, employees

_LOCK = threading.Lock()
PRIO = {"Urgent": 0, "High": 1, "Medium": 2, "Low": 3}


def build_prompt(t):
    return (f"Task ID: {t['Task ID']}\nTitle: {t['Title'] or '(none)'}\nPriority: {t['Priority']}\n"
            f"Deadline: {t['Deadline'] or 'none'}\nAssigned by: {t['Assigned By']}\n\n"
            f"Task description:\n{t['Task Description']}")


def process(t):
    tid, name = t["Task ID"], t["Agent Name"]
    emp = employees.BY_NAME.get(name)
    if emp is None:
        ledger.update_task(tid, "Blocked", notes=f"Unknown employee '{name}'")
        return
    ledger.update_task(tid, "In Progress", notes="")
    try:
        text = llm.complete(emp.system_prompt, [{"role": "user", "content": build_prompt(t)}])
        link = ledger.save_output(tid, name, text)
        ledger.update_task(tid, "Completed", output_link=link, notes="")
        print(f"[done] {tid} {name}")
    except Exception as e:  # any failure becomes a visible Blocked task with a reason
        ledger.update_task(tid, "Blocked", notes=f"{type(e).__name__}: {e}"[:300])
        print(f"[blocked] {tid}: {e}")


def run_once():
    with _LOCK:
        now = ledger.now()
        queued = [t for t in ledger.get_tasks() if t["Status"] == "Queued" and not ledger.is_waiting(t, now)]
        queued.sort(key=lambda t: (PRIO.get(t["Priority"], 9), t["Timestamp"]))
        for t in queued:
            process(t)
        return len(queued)


if __name__ == "__main__":
    if "--once" in sys.argv:
        print(f"Processed {run_once()} task(s)")
    else:
        while True:
            run_once()
            time.sleep(30)
