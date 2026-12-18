#!/usr/bin/env python3
"""
simulate_arduino.py -- a fake Arduino on a virtual serial port.

Lets you develop, test and rehearse the demo with no hardware plugged in.
It speaks exactly the protocol the real firmware speaks, including the
30 second cooldown and the OK/ERR acknowledgement.

    Terminal 1:  python simulate_arduino.py
                 -> prints the port name it created, e.g. /dev/pts/4
    Terminal 2:  python main.py --port /dev/pts/4

Then press Enter in terminal 1 to simulate someone pressing the doorbell.

Linux and macOS only -- it uses a pseudo-terminal pair. On Windows, use the
com0com utility, or just test with the real Arduino.
"""

import os
import pty
import sys
import threading
import time

COOLDOWN_S = 0.0          # 0 = no lockout, same as the firmware's default
BEEP_COUNT = 5
BEEP_ON = 0.4
BEEP_OFF = 0.4


class FakeArduino:
    def __init__(self):
        self.master, self.slave = pty.openpty()
        self.port = os.ttyname(self.slave)
        self.count = 0
        self.last_press = None
        self.busy = False                       # ringing right now
        self.cooldown_s = 0.0                   # set by the bridge over serial
        self.alert_s = BEEP_COUNT * (BEEP_ON + BEEP_OFF)
        self.boot = time.monotonic()
        self._lock = threading.Lock()

    # -- wire helpers ------------------------------------------------------
    def _tx(self, line):
        try:
            os.write(self.master, (line + "\n").encode())
        except OSError:
            return          # port closed (bridge quit / cable "unplugged")
        print(f"  tx> {line}")

    def _ms(self):
        return int((time.monotonic() - self.boot) * 1000)

    # -- behaviour ---------------------------------------------------------
    def press(self):
        with self._lock:
            if self.busy:                       # already ringing
                self._tx("EV BUSY")
                return
            now = time.monotonic()
            lock = self.cooldown_s or COOLDOWN_S
            if lock > 0 and self.last_press is not None \
                    and now - self.last_press < lock:
                left = int(lock - (now - self.last_press)) + 1
                self._tx(f"EV COOLDOWN {left}")
                return
            self.count += 1
            self.last_press = now
            self.busy = True
            self._tx(f"EV PRESS {self.count} {self._ms()}")
        threading.Thread(target=self._alert, daemon=True).start()

    def _alert(self):
        time.sleep(self.alert_s)                # the beeping
        self.busy = False
        self._tx(f"EV DONE {self.count}")

    def listen(self):
        """Read commands the bridge sends us."""
        buf = b""
        while True:
            try:
                chunk = os.read(self.master, 64)
            except OSError:
                return
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                cmd = line.decode(errors="replace").strip()
                if not cmd:
                    continue
                print(f"  rx< {cmd}")
                if cmd == "PING":
                    self._tx("RDY")
                elif cmd.startswith("CD "):
                    try:
                        self.cooldown_s = max(0, min(300, int(cmd[3:])))
                    except ValueError:
                        continue
                    self._tx(f"EV CD {int(self.cooldown_s)}")
                elif cmd == "OK":
                    print("      (LED: 2 slow confirm blinks)")
                elif cmd == "ERR":
                    print("      (LED: 4 fast warning blinks)")


def main():
    ard = FakeArduino()
    print("=" * 58)
    print("  FAKE ARDUINO -- Doorbell Notification System")
    print("=" * 58)
    print(f"  virtual port : {ard.port}")
    print(f"  run the bridge with:  python main.py --port {ard.port}")
    print("=" * 58)
    print("  Press ENTER to ring the doorbell.  Ctrl-C to quit.\n")

    threading.Thread(target=ard.listen, daemon=True).start()
    time.sleep(0.3)
    ard._tx("RDY")

    # auto mode: ring N times on a timer, for unattended testing
    if "--auto" in sys.argv:
        n = int(sys.argv[sys.argv.index("--auto") + 1])
        for i in range(n):
            time.sleep(2)
            ard.press()
        time.sleep(6)
        return

    try:
        for _ in sys.stdin:
            ard.press()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
