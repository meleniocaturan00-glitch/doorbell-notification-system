"""
notifier.py -- pushes the alert out over WiFi.

Everything channel-specific lives behind one function, send(). To swap
Telegram for email or MQTT you replace exactly one class here and change
nothing anywhere else in the system -- that is the point of the split.

Telegram is the default because it needs no server, no port forwarding and
no paid account: the bot talks outbound to api.telegram.org, so it works
from behind any home router or campus NAT.
"""

import datetime as _dt

import requests

import logbook

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
TIMEOUT_S = 10


class Notifier:
    """Base class. A channel implements name and _deliver()."""
    name = "base"

    def available(self):
        return True

    def _deliver(self, text):
        raise NotImplementedError

    def send(self, count):
        """Returns (ok: bool, detail: str). Never raises -- a failed
        notification must not take the doorbell down with it."""
        now = _dt.datetime.now()
        text = self.template.format(
            count=count,
            time=now.strftime("%I:%M:%S %p").lstrip("0"),
            date=now.strftime("%Y-%m-%d"),
        )
        try:
            self._deliver(text)
            return True, ""
        except Exception as exc:                       # noqa: BLE001
            return False, f"{type(exc).__name__}: {exc}"


class TelegramNotifier(Notifier):
    name = "telegram"

    def __init__(self, token, chat_id, template):
        self.token = (token or "").strip()
        self.chat_id = (chat_id or "").strip()
        self.template = template

    def available(self):
        return bool(self.token and self.chat_id)

    def _deliver(self, text):
        resp = requests.post(
            TELEGRAM_API.format(token=self.token),
            json={"chat_id": self.chat_id, "text": "\U0001F514 " + text},
            timeout=TIMEOUT_S,
        )
        # Telegram answers 200 + {"ok":false,...} for bad chat_id, so check both.
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:120]}")
        body = resp.json()
        if not body.get("ok"):
            raise RuntimeError(f"Telegram refused: {body.get('description')}")


class ConsoleNotifier(Notifier):
    """Fallback when no bot token is configured. Keeps the whole system
    runnable (and demo-able) before anyone has set up Telegram."""
    name = "console"

    def __init__(self, template):
        self.template = template

    def _deliver(self, text):
        logbook.get().info("[NOTIFY] %s", text)


def build(cfg):
    """Choose a channel from the config, falling back to console."""
    template = cfg.get("alerts", "message",
                       fallback="Someone is at the door! (press #{count} at {time})")
    tg = TelegramNotifier(
        cfg.get("telegram", "bot_token", fallback=""),
        cfg.get("telegram", "chat_id", fallback=""),
        template,
    )
    if tg.available():
        return tg
    logbook.get().info(
        "[notifier] no Telegram token configured -- using console output.")
    return ConsoleNotifier(template)
