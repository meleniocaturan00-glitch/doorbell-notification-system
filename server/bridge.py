"""
bridge.py -- the link between the Arduino and the internet.

Runs on a background thread: opens the USB serial port, reads one line at a
time, and turns each EV line from the firmware into a database row plus a
push notification. It then replies OK or ERR so the Arduino can blink a
delivery confirmation at whoever is standing at the door.

It also reconnects on its own. A USB cable nudged loose mid-demo should not
end the presentation -- the thread notices the drop, retries every few
seconds and carries on.
"""

import threading
import time

import serial
from serial.tools import list_ports

import logbook
import store

RECONNECT_DELAY_S = 3.0

# A readline() that times out blocks for the full timeout. One that returns
# empty *instantly* means the far end hit EOF -- the USB adapter vanished, or
# the virtual port was closed -- without pyserial raising. Without this check
# the read loop spins at 100% CPU and never reconnects.
EOF_FAST_READ_S = 0.25
EOF_FAST_READ_LIMIT = 20

# Heartbeat. Relying on the OS to raise on unplug is not enough: the port can
# stay open while the board itself is wedged, mid-reset, or the cable is half
# seated. So the bridge proves the link instead of assuming it -- after a
# stretch of silence it sends PING, and the firmware answers RDY. No answer
# within the dead window means the link is gone, so drop it and reconnect.
PING_AFTER_S = 15.0
DEAD_AFTER_S = 40.0

# The lockout between rings, in seconds. The laptop owns this value, not the
# board: opening the serial port resets an Uno, so anything held only in the
# firmware's RAM would be lost every time the bridge connects.
COOLDOWN_KEY = "cooldown_s"
COOLDOWN_MAX_S = 300

# USB vendor IDs / descriptions that indicate an Arduino or a common clone.
_ARDUINO_HINTS = ("arduino", "ch340", "ch341", "wch", "usb serial", "usb2.0-serial")
_ARDUINO_VIDS = {0x2341, 0x2A03, 0x1A86, 0x0403, 0x10C4}


def autodetect_port():
    """Best guess at which COM/tty the Arduino is on. Returns None if unsure."""
    ports = list(list_ports.comports())
    for p in ports:
        if p.vid in _ARDUINO_VIDS:
            return p.device
    for p in ports:
        blob = f"{p.description} {p.manufacturer or ''}".lower()
        if any(h in blob for h in _ARDUINO_HINTS):
            return p.device
    return None


def describe_ports():
    out = []
    for p in list_ports.comports():
        out.append(f"{p.device}  ({p.description})")
    return out or ["<no serial ports found>"]


class DoorbellBridge:
    """Owns a worker thread rather than subclassing Thread.

    Composition is deliberate: threading.Thread already defines attributes
    named _handle, _stop, _started and name, so a subclass that adds methods
    with those names silently shadows the real ones and breaks the thread in
    ways that only show up at runtime. Holding the thread as a plain
    attribute keeps our namespace entirely our own.
    """

    def __init__(self, port, baud, notifier):
        self.port_setting = port
        self.baud = baud
        self.notifier = notifier
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="doorbell-bridge",
                                        daemon=True)
        # overridable so the test suite can exercise this quickly
        self.ping_after_s = PING_AFTER_S
        self.dead_after_s = DEAD_AFTER_S

        self._ser = None                       # open port, for writes from elsewhere
        self._write_lock = threading.Lock()
        self.cooldown_s = self._load_cooldown()
        self.cooldown_confirmed = None         # what the board last acknowledged

        # live status, read by the dashboard
        self.connected = False
        self.port_in_use = None
        self.last_line = None
        self.last_error = None

    # -- the ring lockout --------------------------------------------------
    def _load_cooldown(self):
        try:
            return max(0, min(COOLDOWN_MAX_S, int(store.get_setting(COOLDOWN_KEY, 0))))
        except Exception:                               # noqa: BLE001
            return 0

    def set_cooldown(self, seconds):
        """Save the new lockout and push it to the board. Returns True if the
        board was told straight away; if it is unplugged the value is still
        saved and sent on the next connect."""
        seconds = max(0, min(COOLDOWN_MAX_S, int(seconds)))
        self.cooldown_s = seconds
        self.cooldown_confirmed = None
        try:
            store.set_setting(COOLDOWN_KEY, seconds)
        except Exception as exc:                        # noqa: BLE001
            logbook.get().warning("[bridge] could not save the lockout: %s", exc)
        sent = self._write(f"CD {seconds}")
        logbook.get().info("[bridge] ring lockout set to %ss%s",
                           seconds, "" if sent else " (board offline, will send on connect)")
        return sent

    def _write(self, line):
        """Send one line to the board. Never raises: a failed write must not
        take down whatever asked for it (a dashboard request, say)."""
        ser = self._ser
        if ser is None:
            return False
        try:
            with self._write_lock:
                ser.write((line + "\n").encode())
                ser.flush()
            return True
        except (serial.SerialException, OSError) as exc:
            logbook.get().warning("[bridge] could not send %r: %s", line, exc)
            return False

    # -- lifecycle ---------------------------------------------------------
    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()

    def is_alive(self):
        return self._thread.is_alive()

    def join(self, timeout=None):
        self._thread.join(timeout)

    def _run(self):
        while not self._stop.is_set():
            ser = self._open()
            if ser is None:
                time.sleep(RECONNECT_DELAY_S)
                continue
            try:
                self._pump(ser)
            except (serial.SerialException, OSError) as exc:
                self.last_error = str(exc)
                self._safe_event("ERROR", f"serial dropped: {exc}")
                logbook.get().warning("[bridge] serial lost: %s -- reconnecting", exc)
            except Exception as exc:                  # noqa: BLE001
                # Anything else at all: reconnect rather than let the thread
                # die. A dead bridge thread is a doorbell that has gone deaf
                # with nothing on screen to say so.
                self.last_error = f"{type(exc).__name__}: {exc}"
                logbook.get().exception("[bridge] unexpected error -- reconnecting")
            finally:
                self.connected = False
                self._ser = None
                try:
                    ser.close()
                except Exception:
                    pass
            if not self._stop.is_set():
                time.sleep(RECONNECT_DELAY_S)

    def _open(self):
        port = self.port_setting
        if port in (None, "", "auto"):
            port = autodetect_port()
            if port is None:
                msg = "no Arduino found. Ports seen: " + "; ".join(describe_ports())
                if self.last_error != msg:
                    logbook.get().warning("[bridge] %s", msg)
                self.last_error = msg
                return None
        try:
            ser = serial.Serial(port, self.baud, timeout=1)
        except (serial.SerialException, OSError) as exc:
            msg = f"cannot open {port}: {exc}"
            if self.last_error != msg:
                logbook.get().warning("[bridge] %s", msg)
            self.last_error = msg
            return None

        # Opening the port resets an Uno; give the bootloader time to finish.
        time.sleep(2.0)
        ser.reset_input_buffer()
        self._ser = ser
        self.connected = True
        self.port_in_use = port
        self.last_error = None
        logbook.get().info("[bridge] connected on %s @ %s baud", port, self.baud)
        self._safe_event("RDY", f"connected on {port}")

        # The board has just reset, so its lockout is back to the compiled
        # default. Push ours over it.
        self.cooldown_confirmed = None
        self._write(f"CD {self.cooldown_s}")
        return ser

    def _safe_event(self, kind, detail):
        """Record an event, but never let that take the bridge down.

        The doorbell's job is to ring and to notify. If the database cannot be
        written -- disk full, file locked, corrupted -- that is worth logging,
        but it must not stop the next press being answered.
        """
        try:
            store.log_event(kind, detail)
        except Exception as exc:                      # noqa: BLE001
            logbook.get().warning("[bridge] could not record event: %s", exc)

    # -- main read loop ----------------------------------------------------
    def _pump(self, ser):
        fast_empties = 0
        last_rx = time.monotonic()
        last_ping = 0.0
        while not self._stop.is_set():
            t0 = time.monotonic()
            raw = ser.readline()
            elapsed = time.monotonic() - t0

            if not raw:
                if elapsed < EOF_FAST_READ_S:        # instant empty = EOF
                    fast_empties += 1
                    if fast_empties >= EOF_FAST_READ_LIMIT:
                        raise serial.SerialException(
                            "port returned EOF -- device disconnected")
                    time.sleep(0.05)                 # never hot-spin
                else:
                    fast_empties = 0                 # ordinary 1 s timeout

                # -- heartbeat ----------------------------------------------
                now = time.monotonic()
                silent = now - last_rx
                if silent > self.dead_after_s:
                    raise serial.SerialException(
                        f"no reply from the board for {silent:.0f}s "
                        "-- link assumed dead")
                if silent > self.ping_after_s and now - last_ping > self.ping_after_s:
                    try:
                        ser.write(b"PING\n")
                        ser.flush()
                    except (serial.SerialException, OSError) as exc:
                        raise serial.SerialException(f"write failed: {exc}")
                    last_ping = now
                continue

            fast_empties = 0
            last_rx = time.monotonic()
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            self.last_line = line
            self._handle_line(line, ser)

    def _handle_line(self, line, ser):
        logbook.get().info("[arduino] %s", line)

        if line == "RDY":
            self._safe_event("RDY", "board ready")
            return

        if not line.startswith("EV "):
            self._safe_event("RAW", line)
            return

        parts = line.split()
        kind = parts[1] if len(parts) > 1 else ""

        if kind == "PRESS":
            count = _to_int(parts, 2)
            dev_ms = _to_int(parts, 3)
            self._on_press(count, dev_ms, ser)
        elif kind == "CD":
            try:
                self.cooldown_confirmed = int(parts[2])
            except (IndexError, ValueError):
                self.cooldown_confirmed = None
            self._safe_event("CD", f"ring lockout now {self.cooldown_confirmed}s")
        elif kind == "BUSY":
            self._safe_event("BUSY", "pressed while the bell was already ringing")
        elif kind == "COOLDOWN":
            left = _to_int(parts, 2)
            self._safe_event("COOLDOWN", f"{left}s remaining")
        elif kind == "DONE":
            pass                              # nothing to do, alert finished
        else:
            self._safe_event("RAW", line)

    def _on_press(self, count, dev_ms, ser):
        # Record first, but notifying matters more: if the database is
        # unwritable the person at the door still needs to be announced.
        press_id = None
        try:
            press_id = store.log_press(count, dev_ms)
        except Exception as exc:                      # noqa: BLE001
            logbook.get().error("[store  ] could not record the press: %s", exc)

        ok, detail = self.notifier.send(count if count is not None else 0)

        if press_id is not None:
            try:
                store.mark_notified(press_id, ok, self.notifier.name, detail or None)
            except Exception as exc:                  # noqa: BLE001
                logbook.get().warning("[store  ] could not update the press: %s", exc)

        if ok:
            logbook.get().info("[notify ] delivered via %s", self.notifier.name)
        else:
            logbook.get().error("[notify ] FAILED via %s: %s",
                                self.notifier.name, detail)

        # Close the loop: let the Arduino blink the delivery result.
        self._write("OK" if ok else "ERR")

    # -- for the dashboard -------------------------------------------------
    def status(self):
        return {
            "connected": self.connected,
            "port": self.port_in_use,
            "last_line": self.last_line,
            "last_error": self.last_error,
            "channel": self.notifier.name,
            "channel_ready": self.notifier.available(),
            "cooldown_s": self.cooldown_s,
            "cooldown_confirmed": self.cooldown_confirmed,
        }


def _to_int(parts, idx):
    try:
        return int(parts[idx])
    except (IndexError, ValueError):
        return None
