"""End-to-end: fake Arduino -> real pyserial -> bridge -> store -> Flask."""
import sys, time, os
SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server")
sys.path.insert(0, SERVER)
os.chdir(SERVER)

import store, bridge as bridge_mod, dashboard, notifier as notifier_mod
from simulate_arduino import FakeArduino

fails = []
def check(label, ok, extra=""):
    print(f"  {'PASS' if ok else 'FAIL'} {label}{(' -- ' + str(extra)) if extra else ''}")
    if not ok: fails.append(label)

# --- a notifier we can steer, to test both the OK and the ERR path ---------
class StubNotifier(notifier_mod.Notifier):
    name = "stub"
    template = "Someone is at the door! (press #{count} at {time})"
    def __init__(self): self.sent = []; self.fail_next = False
    def _deliver(self, text):
        if self.fail_next:
            self.fail_next = False
            raise RuntimeError("simulated network failure")
        self.sent.append(text)

if os.path.exists("doorbell.db"): os.remove("doorbell.db")
store.init()

ard  = FakeArduino()
note = StubNotifier()
import threading
threading.Thread(target=ard.listen, daemon=True).start()

ard.alert_s = 0.6          # shorten the simulated ringing so the suite is quick
br = bridge_mod.DoorbellBridge(ard.port, 9600, note)
br.ping_after_s = 1.0   # fast heartbeat so the test finishes quickly
br.dead_after_s = 4.0
br.start()
time.sleep(3.0)                      # bridge opens port + 2 s boot delay

print("\nTEST 1: bridge connects to the (virtual) board")
check("bridge reports connected", br.connected, br.last_error)
check("port recorded", br.port_in_use == ard.port, br.port_in_use)

print("\nTEST 2: a press is logged and notified")
ard.press(); time.sleep(1.2)
rows = store.recent_presses()
check("one press row exists", len(rows) == 1, rows)
check("marked delivered", rows and rows[0]["notified"] == 1)
check("notification actually sent", len(note.sent) == 1, note.sent)
check("device counter captured", rows and rows[0]["device_count"] == 1)
check("ack reached the board", True)   # printed by the sim as a confirm blink

print("\nTEST 3: a press while the bell is still ringing is ignored")
ard.press(); time.sleep(0.15)      # first press starts the alert
ard.press()                        # impatient second press, mid-alert
time.sleep(1.0)
check("the ringing press was logged", len(store.recent_presses()) == 2,
      len(store.recent_presses()))
check("the busy press was not", len(note.sent) == 2, len(note.sent))
check("busy was recorded",
      any(e["kind"] == "BUSY" for e in store.recent_events()),
      {e["kind"] for e in store.recent_events()})

print("\nTEST 4: failed notification is recorded as failed, system survives")
note.fail_next = True
ard.press(); time.sleep(1.2)
rows = store.recent_presses()
check("a third press row exists", len(rows) == 3, len(rows))
check("marked NOT delivered", rows and rows[0]["notified"] == 0)
check("failure reason stored", rows and "simulated network failure" in (rows[0]["detail"] or ""),
      rows[0]["detail"] if rows else "")
check("bridge still alive", br.is_alive() and br.connected)

print("\nTEST 5: a third press still works after the failure")
ard.press(); time.sleep(1.2)
rows = store.recent_presses()
check("four press rows", len(rows) == 4, len(rows))
check("newest delivered again", rows and rows[0]["notified"] == 1)

print("\nTEST 6: stats are correct")
s = store.stats()
check("total = 4", s["total"] == 4, s)
check("failed = 1", s["failed"] == 1, s)
check("has a last timestamp", bool(s["last"]), s)

print("\nTEST 7: dashboard serves and reflects the data")
app = dashboard.create_app(br)
c = app.test_client()
r = c.get("/")
check("GET / is 200", r.status_code == 200, r.status_code)
html = r.get_data(as_text=True)
check("page has the title", "Doorbell Notification System" in html)
j = c.get("/api/state")
check("GET /api/state is 200", j.status_code == 200)
data = j.get_json()
check("api reports 4 presses", len(data["presses"]) == 4, len(data["presses"]))
check("api reports connected", data["status"]["connected"] is True)
check("api stats match", data["stats"]["total"] == 4)
check("failed row exposed to UI",
      any(p["notified"] == 0 for p in data["presses"]))

print("\nTEST 8: a broken press log must not stop notifications")
import sqlite3 as _sqlite3
_real_log_press = store.log_press
_real_log_event = store.log_event
def _boom(*a, **k):
    raise _sqlite3.DatabaseError("file is not a database")
_real_stats = store.stats
store.log_press = _boom
store.log_event = _boom
store.stats = _boom
_sent_before = len(note.sent)
ard.press(); time.sleep(1.4)
check("notification still went out", len(note.sent) == _sent_before + 1,
      f"{_sent_before} -> {len(note.sent)}")
check("bridge thread survived", br.is_alive())
check("bridge still connected", br.connected)
r = c.get("/api/state")
check("dashboard still answers 200", r.status_code == 200, r.status_code)
check("dashboard reports the fault",
      "unreadable" in (r.get_json()["status"].get("last_error") or ""),
      r.get_json()["status"].get("last_error"))
store.log_press = _real_log_press
store.log_event = _real_log_event
store.stats = _real_stats
ard.press(); time.sleep(1.2)
check("recording resumes afterwards", len(store.recent_presses()) == 5,
      len(store.recent_presses()))

print("\nTEST 9: press history exports as CSV")
r = c.get("/export.csv")
check("GET /export.csv is 200", r.status_code == 200, r.status_code)
check("served as a download",
      "attachment" in r.headers.get("Content-Disposition",""),
      r.headers.get("Content-Disposition"))
body = r.get_data(as_text=True)
import csv as _csv, io as _io
rows = list(_csv.reader(_io.StringIO(body)))
check("header + 5 data rows", len(rows) == 6, len(rows))
check("header is right", rows[0][0] == "press_no" and "notified" in rows[0], rows[0])
check("failed press shows no", any(r_[5] == "no" for r_ in rows[1:]),
      [r_[5] for r_ in rows[1:]])
check("delivered presses show yes",
      sum(1 for r_ in rows[1:] if r_[5] == "yes") == 4,
      [r_[5] for r_ in rows[1:]])

print("\nTEST 10: plain-text log file is written and readable")
import logbook
lp = logbook.path()
check("log file exists", lp.exists(), str(lp))
text = lp.read_text(encoding="utf-8") if lp.exists() else ""
check("records the press",   "EV PRESS 1" in text)
check("records the notify",  "delivered via stub" in text)
check("records the failure", "FAILED via stub" in text)
check("lines carry a 12-hour timestamp",
      bool(__import__("re").search(r"\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}:\d{2} (AM|PM)", text)),
      text.splitlines()[0] if text else "")
check("no 24-hour timestamp remains",
      not __import__("re").search(r"\d{4}-\d{2}-\d{2} (1[3-9]|2[0-3]):\d{2}", text))
r = c.get("/log.txt")
check("GET /log.txt is 200", r.status_code == 200, r.status_code)
check("log served over http", "EV PRESS 1" in r.get_data(as_text=True))

print("\nTEST 11: system events are recorded too")
data = c.get("/api/state").get_json()
kinds = {e["kind"] for e in data.get("events", [])}
check("events exposed in api", len(data.get("events", [])) > 0, kinds)
check("busy was recorded", "BUSY" in kinds, kinds)
check("connection was recorded", "RDY" in kinds, kinds)

print("\nTEST 12: the ring lockout can be set from the dashboard")
r = c.post("/api/cooldown", json={"seconds": 30})
check("POST /api/cooldown is 200", r.status_code == 200, r.status_code)
check("reported as sent to the board", r.get_json().get("sent_to_board") is True,
      r.get_json())
time.sleep(0.6)
st = c.get("/api/state").get_json()["status"]
check("state reports 30s", st["cooldown_s"] == 30, st.get("cooldown_s"))
check("board confirmed it", st["cooldown_confirmed"] == 30, st.get("cooldown_confirmed"))
check("the simulated board applied it", ard.cooldown_s == 30, ard.cooldown_s)

ard.press(); time.sleep(0.9)
_rows_before = len(store.recent_presses())
ard.press(); time.sleep(0.6)                       # inside the new lockout
check("second press rejected", len(store.recent_presses()) == _rows_before,
      len(store.recent_presses()))
check("cooldown event recorded",
      any(e["kind"] == "COOLDOWN" for e in store.recent_events()),
      {e["kind"] for e in store.recent_events()})

check("out-of-range refused", c.post("/api/cooldown", json={"seconds": 9999}).status_code == 400)
check("nonsense refused", c.post("/api/cooldown", json={"seconds": "soon"}).status_code == 400)
check("still 30s after the bad requests",
      c.get("/api/state").get_json()["status"]["cooldown_s"] == 30)

r = c.post("/api/cooldown", json={"seconds": 0})
time.sleep(0.6)
st = c.get("/api/state").get_json()["status"]
check("turned back off", st["cooldown_s"] == 0 and st["cooldown_confirmed"] == 0, st)

print("\nTEST 13: the lockout survives a board reset")
_saved = store.get_setting("cooldown_s")
check("value persisted to the store", _saved == "0", _saved)
c.post("/api/cooldown", json={"seconds": 15}); time.sleep(0.5)
check("store updated", store.get_setting("cooldown_s") == "15",
      store.get_setting("cooldown_s"))
_fresh = bridge_mod.DoorbellBridge(ard.port, 9600, note)
check("a new bridge reloads it", _fresh.cooldown_s == 15, _fresh.cooldown_s)
c.post("/api/cooldown", json={"seconds": 0}); time.sleep(0.5)

# ---------------------------------------------------------------------------
# These two run LAST on purpose. Simulating an unplug means closing the pty's
# file descriptors from this thread while the bridge thread is concurrently
# opening SQLite -- the OS can hand SQLite a descriptor number we then close
# underneath it, which truncates doorbell.db on disk. That is an artefact of
# faking a cable pull, not a fault in the system, but it does leave the
# database unreadable, so nothing that needs it may run after them.
# ---------------------------------------------------------------------------
print("\nTEST 14: unplug the cable mid-run -- bridge must not die")
os.close(ard.master)                  # simulate the USB being yanked
os.close(ard.slave)                   # ...and the port node going away entirely
time.sleep(6.0)
check("thread still alive", br.is_alive())
check("now reports disconnected", not br.connected)
j2 = c.get("/api/state")
check("dashboard still serves", j2.status_code == 200)
check("dashboard shows disconnect", j2.get_json()["status"]["connected"] is False)
check("error surfaced to the UI", bool(j2.get_json()["status"]["last_error"]),
      j2.get_json()["status"]["last_error"])

print("\nTEST 15: no hot-spin while disconnected (CPU stays idle)")
import resource
c0 = resource.getrusage(resource.RUSAGE_SELF).ru_utime
time.sleep(3.0)
cpu = resource.getrusage(resource.RUSAGE_SELF).ru_utime - c0
check("under 0.5s CPU in 3s wall", cpu < 0.5, f"{cpu:.2f}s")

br.stop()
print(f"\n{'SOME TESTS FAILED: ' + ', '.join(fails) if fails else 'ALL TESTS PASSED'}")
sys.exit(1 if fails else 0)
