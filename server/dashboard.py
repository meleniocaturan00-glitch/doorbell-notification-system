"""
dashboard.py -- the web view of the system.

Served on 0.0.0.0 so anyone on the same WiFi can open it from a phone, which
is the easiest way to show the "IoT" half of the project working during a
demo. Two routes:
    /            the page itself
    /api/state   JSON, polled by the page every 3 s so it updates live
"""

import csv
import datetime as _dt
import io

from flask import Flask, Response, jsonify, render_template, request

import logbook
import store


def create_app(bridge):
    app = Flask(__name__)
    # Re-read index.html from disk whenever it changes. Flask only does this
    # automatically in debug mode, and we do not run in debug mode -- without
    # this, editing the page does nothing until the whole program is restarted.
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    app.jinja_env.auto_reload = True

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            status=bridge.status(),
            stats=store.stats(),
            presses=store.recent_presses(40),
        )

    @app.route("/api/state")
    def api_state():
        """Always answers. A page that goes blank during a demo is worse than
        one that says which part is unavailable, so a store failure degrades
        to empty lists plus a message rather than a 500."""
        status = bridge.status()
        try:
            return jsonify(
                status=status,
                stats=store.stats(),
                presses=store.recent_presses(40),
                events=store.recent_events(20),
            )
        except Exception as exc:                      # noqa: BLE001
            logbook.get().error("[dash   ] could not read the store: %s", exc)
            status = dict(status)
            status["last_error"] = f"press log unreadable: {exc}"
            return jsonify(
                status=status,
                stats={"total": 0, "today": 0, "failed": 0, "last": None},
                presses=[], events=[],
            )

    @app.route("/api/cooldown", methods=["POST"])
    def api_cooldown():
        """Set the lockout between rings, in seconds. 0 turns it off."""
        data = request.get_json(silent=True) or {}
        try:
            secs = int(data["seconds"])
        except (KeyError, TypeError, ValueError):
            return jsonify(ok=False, error="seconds must be a whole number"), 400
        if not 0 <= secs <= 300:
            return jsonify(ok=False, error="seconds must be between 0 and 300"), 400

        sent = bridge.set_cooldown(secs)
        return jsonify(ok=True, seconds=secs, sent_to_board=sent)

    @app.route("/export.csv")
    def export_csv():
        """The press log as a spreadsheet. Opens straight into Excel, which
        is what you want when the log has to go into a report."""
        buf = io.StringIO()
        w = csv.writer(buf)
        # date_time_local reads on a 12-hour clock; utc_timestamp stays ISO-8601
        # so the file can still be sorted and parsed reliably.
        w.writerow(["press_no", "date_time_local_12h", "utc_timestamp",
                    "device_counter", "device_ms", "notified", "channel", "detail"])
        for i, p in enumerate(store.all_presses(), start=1):
            w.writerow([i, p["ts_local"], p["ts_utc"], p["device_count"],
                        p["device_ms"], "yes" if p["notified"] else "no",
                        p["channel"] or "", p["detail"] or ""])

        stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M")
        return Response(
            buf.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition":
                     f'attachment; filename="doorbell_log_{stamp}.csv"'},
        )

    @app.route("/log.txt")
    def log_txt():
        """The raw text log, viewable in the browser."""
        path = logbook.path()
        if not path.exists():
            return Response("No log file yet.", mimetype="text/plain")
        return Response(path.read_text(encoding="utf-8", errors="replace"),
                        mimetype="text/plain")

    return app
