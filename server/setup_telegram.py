#!/usr/bin/env python3
"""
setup_telegram.py -- point the doorbell at your phone.

Run this once:

    python setup_telegram.py

It asks for your bot token, then works the rest out for itself: it finds your
chat id, sends a test message so you can see it arrive, and writes config.ini.

The one thing it cannot do for you is create the bot. @BotFather only talks to
your own Telegram account, so that part has to be you. It walks you through it.
"""

import configparser
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
CONFIG = HERE / "config.ini"
EXAMPLE = HERE / "config.ini.example"
API = "https://api.telegram.org/bot{token}/{method}"
TIMEOUT = 15


def line(ch="-"):
    print(ch * 62)


def api(token, method, **params):
    r = requests.get(API.format(token=token, method=method),
                     params=params, timeout=TIMEOUT)
    try:
        return r.json()
    except ValueError:
        raise RuntimeError(f"Telegram sent back something unreadable (HTTP {r.status_code})")


def step1_instructions():
    line("=")
    print("  DOORBELL -- TELEGRAM SETUP")
    line("=")
    print("""
  First make the bot. This part has to be you, because BotFather only
  talks to your own Telegram account.

    1. Open Telegram (phone or desktop).
    2. Search for:  @BotFather
    3. Send it:     /newbot
    4. It asks for a name    -> anything, e.g.  Doorbell
    5. It asks for a username-> must end in 'bot', e.g.  melen_doorbell_bot
    6. It replies with a TOKEN that looks like:
           8123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw

  Copy that token and paste it below.
""")


def get_token():
    while True:
        token = input("  Paste your bot token (or press Enter to quit): ").strip()
        if not token:
            print("\n  Nothing entered -- stopping. Run this again when you have the token.")
            sys.exit(0)

        # A token is always <digits>:<letters>. Catch typos before calling out.
        if ":" not in token or not token.split(":")[0].isdigit():
            print("  ! That doesn't look like a token. It should have a colon in it,")
            print("    with digits before the colon. Try pasting it again.\n")
            continue

        print("  Checking the token with Telegram...")
        try:
            info = api(token, "getMe")
        except requests.RequestException as exc:
            print(f"  ! Could not reach Telegram: {exc}")
            print("    Check your internet connection and try again.\n")
            continue

        if not info.get("ok"):
            print(f"  ! Telegram rejected that token: {info.get('description')}")
            print("    Make sure you copied the whole thing, with no spaces.\n")
            continue

        bot = info["result"]
        print(f"  OK -- connected to bot @{bot.get('username')} ({bot.get('first_name')})\n")
        return token, bot.get("username")


def find_chat_id(token, username):
    """Wait for the user to message the bot, then read the chat id from the
    update. This replaces hunting through raw JSON in a browser."""
    line()
    print(f"""
  Now send your bot a message, so it knows where to reach you.

    1. In Telegram, search for:  @{username}
    2. Open the chat and press START (or just send it "hello").

  A bot cannot start a conversation, so this step is required --
  without it Telegram will not tell us your chat id.

  To notify your whole group instead: make a Telegram group, add
  @{username} to it, and send a message IN THE GROUP.
""")
    input("  Press Enter here once you have sent the message... ")

    print("\n  Looking for your message", end="", flush=True)
    for attempt in range(20):
        try:
            updates = api(token, "getUpdates", timeout=0)
        except requests.RequestException:
            updates = {}

        for upd in reversed(updates.get("result", [])):
            msg = upd.get("message") or upd.get("channel_post") or {}
            chat = msg.get("chat") or {}
            if chat.get("id") is not None:
                print(" found it.\n")
                who = chat.get("title") or chat.get("first_name") or "you"
                kind = chat.get("type", "chat")
                print(f"  Chat: {who}  (type: {kind})")
                print(f"  Chat id: {chat['id']}\n")
                return str(chat["id"])

        print(".", end="", flush=True)
        time.sleep(2)

    print(" nothing arrived.\n")
    print("""  Telegram has no message from you yet. The usual reasons:
    - the message went to a different bot (check the @username)
    - you opened the chat but did not actually send anything
    - the bot was added to a group but nobody has posted in it yet
""")
    return None


def send_test(token, chat_id):
    print("  Sending a test message...")
    try:
        r = requests.post(
            API.format(token=token, method="sendMessage"),
            json={"chat_id": chat_id,
                  "text": "\U0001F514 Doorbell Notification System is connected. "
                          "This is a test message."},
            timeout=TIMEOUT)
        body = r.json()
    except (requests.RequestException, ValueError) as exc:
        print(f"  ! Could not send: {exc}")
        return False

    if not body.get("ok"):
        print(f"  ! Telegram refused it: {body.get('description')}")
        return False

    print("  Sent. Check your phone -- it should be there now.\n")
    return True


def write_config(token, chat_id):
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG if CONFIG.exists() else EXAMPLE)

    if not cfg.has_section("telegram"):
        cfg.add_section("telegram")
    cfg.set("telegram", "bot_token", token)
    cfg.set("telegram", "chat_id", chat_id)

    with open(CONFIG, "w") as fh:
        cfg.write(fh)
    print(f"  Saved to {CONFIG.name}")
    print("  (that file holds your token -- do not upload it anywhere)\n")


def main():
    step1_instructions()
    token, username = get_token()

    chat_id = find_chat_id(token, username)
    if chat_id is None:
        print("  Stopping here. Run this again once you have messaged the bot.")
        return 1

    if not send_test(token, chat_id):
        print("  The chat id was found but the test message failed.")
        print("  Saving anyway so you can try running the system.\n")

    write_config(token, chat_id)

    line("=")
    print("  DONE. Now start the system with:\n")
    print("      python main.py\n")
    print("  It should say 'notifications: telegram'.")
    print("  Press the doorbell and the alert lands on your phone.")
    line("=")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n  Cancelled.")
        sys.exit(1)
