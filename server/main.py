#!/usr/bin/env python3
"""
main.py -- start the Doorbell Notification System.

    python main.py                 # normal run, auto-detect the Arduino
    python main.py --port COM3     # force a specific serial port
    python main.py --list-ports    # show what serial ports exist, then exit

Starts two things: the serial bridge on a background thread, and the Flask
dashboard in the foreground. Ctrl-C stops both.
"""

import argparse
import configparser
import socket
import sys
from pathlib import Path

import bridge as bridge_mod
import dashboard
import logbook
import notifier as notifier_mod
import store

HERE = Path(__file__).parent
CONFIG = HERE / "config.ini"
EXAMPLE = HERE / "config.ini.example"


def load_config():
    cfg = configparser.ConfigParser()
    if CONFIG.exists():
        cfg.read(CONFIG)
    elif EXAMPLE.exists():
        print(f"  [config] {CONFIG.name} not found -- falling back to "
              f"{EXAMPLE.name}. Copy it and add your Telegram token.")
        cfg.read(EXAMPLE)
    else:
        print("  [config] no config file found, using built-in defaults.")
    return cfg


def lan_ip():
    """The address groupmates should type into their phones."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))          # no packet is actually sent
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    ap = argparse.ArgumentParser(description="Doorbell Notification System")
    ap.add_argument("--port", help="serial port (overrides config.ini)")
    ap.add_argument("--baud", type=int, help="baud rate (default from config)")
    ap.add_argument("--list-ports", action="store_true",
                    help="list serial ports and exit")
    args = ap.parse_args()

    if args.list_ports:
        print("Serial ports on this machine:")
        for line in bridge_mod.describe_ports():
            print("   ", line)
        return 0

    cfg = load_config()
    log = logbook.init()
    store.init()

    port = args.port or cfg.get("serial", "port", fallback="auto")
    baud = args.baud or cfg.getint("serial", "baud", fallback=9600)
    host = cfg.get("dashboard", "host", fallback="0.0.0.0")
    web_port = cfg.getint("dashboard", "port", fallback=5000)

    note = notifier_mod.build(cfg)
    br = bridge_mod.DoorbellBridge(port, baud, note)
    br.start()

    shown = lan_ip() if host == "0.0.0.0" else host
    print("\n" + "=" * 58)
    print("  DOORBELL NOTIFICATION SYSTEM")
    print("=" * 58)
    print(f"  serial       : {port} @ {baud} baud")
    print(f"  notifications: {note.name}")
    print(f"  dashboard    : http://{shown}:{web_port}")
    if host == "0.0.0.0":
        print(f"                 (open that on any phone on the same WiFi)")
    print(f"  log file     : {logbook.path()}")
    print("=" * 58 + "\n  Ctrl-C to stop.\n")

    log.info("=== system started (serial=%s, notifier=%s) ===", port, note.name)

    app = dashboard.create_app(br)
    try:
        app.run(host=host, port=web_port, debug=False, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        br.stop()
        log.info("=== system stopped ===")
        print("\n  stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
