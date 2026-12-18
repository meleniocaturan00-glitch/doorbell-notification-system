# Doorbell Notification System

An IoT doorbell. Someone presses a button at the door; a buzzer and LED
respond locally, and within about a second a push notification lands on your
phone. Every press is logged, and a web dashboard on your WiFi shows the
history from any device in the house.

```
 ┌──────────────┐   USB serial    ┌──────────────┐   HTTPS / WiFi   ┌─────────┐
 │   ARDUINO    │ ──────────────► │   PYTHON     │ ───────────────► │ TELEGRAM│
 │ button       │   EV PRESS 3    │   BRIDGE     │   sendMessage    │ on your │
 │ buzzer + LED │ ◄────────────── │ (your laptop)│                  │  phone  │
 └──────────────┘   OK / ERR      └──────┬───────┘                  └─────────┘
       ▲                                 │ SQLite
       │ confirm blink                   ▼
   person at                      ┌──────────────┐
    the door                      │  DASHBOARD   │ ◄── phones on the same WiFi
                                  │ :5000        │
                                  └──────────────┘
```

**The split:** the Arduino owns the physical layer and nothing else. It has no
network stack, so it just announces events on the serial port. The Python
bridge owns the network. That is why an Arduino Uno with no WiFi module is
enough for an IoT project — the laptop is the gateway.

---

## 1. Hardware

| Part | Qty | Notes |
|---|---|---|
| Arduino Uno / Nano | 1 | any 5 V board with USB |
| Push button (tactile) | 1 | momentary, normally open |
| Active or passive buzzer | 1 | passive works with `tone()` |
| LED | 1 | any colour |
| 220 Ω resistor | 1 | **required** — in series with the LED |
| 100 Ω resistor | 1 | in series with the buzzer, limits current |
| Breadboard + jumper wires | — | |

### Wiring

| Arduino pin | Connects to |
|---|---|
| D2 | one leg of the button → other leg to **GND** |
| D3 | buzzer **+** → buzzer **−** to GND (through 100 Ω) |
| D5 | LED **anode** → 220 Ω → LED **cathode** → GND |
| GND | common ground rail |

No external pull-up resistor is needed on the button: the sketch uses
`INPUT_PULLUP`, so the pin idles HIGH and reads LOW when pressed.

> **About the LED resistor.** The original sketch drove the LED with
> `analogWrite(pin, 40)` and a comment saying "no resistor". That does not
> work the way it looks. PWM switches the pin fully on and fully off very
> fast; during each "on" pulse the LED still sees the full 5 V with nothing
> limiting the current. It looks dim because your eye averages the pulses,
> but the LED and the pin are both taking the full peak current. Use the
> 220 Ω resistor.

---

## 2. Flash the Arduino

1. Open `firmware/doorbell_firmware/doorbell_firmware.ino` in the Arduino IDE.
2. **Tools → Board** → your board. **Tools → Port** → your port.
3. Upload.
4. Open **Serial Monitor at 9600 baud**. You should see `RDY`.
   Press the button — you should see `EV PRESS 1 12345`.

If the Serial Monitor is open, **close it before starting the Python bridge**.
Only one program can hold a serial port at a time.

---

## 3. Set up Telegram (one command)

Run this and follow what it tells you:

```bash
cd server
python setup_telegram.py
```

It walks you through creating the bot, then does the rest itself: validates
the token, finds your chat id, sends a test message so you can watch it
arrive on your phone, and writes `config.ini`.

The one part it cannot do for you is create the bot — @BotFather only talks
to your own Telegram account. It gives you those steps on screen:

1. In Telegram, search **@BotFather** and send `/newbot`.
2. Give it a name, and a username ending in `bot`.
3. It replies with a **token** — paste that into the script.
4. The script then asks you to send your bot a message, and finds your chat
   id from it. (A bot cannot message you first, so this step is required.)

To notify the whole group instead of one person: make a Telegram group, add
the bot to it, and send a message *in the group* when the script asks.

> Doing it by hand instead? Open
> `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser after
> messaging the bot, find `"chat":{"id":123456789`, and put the token and
> that number into `config.ini` yourself.

## 4. Run the Python side

```bash
cd server
pip install -r requirements.txt
python main.py
```

(`config.ini` was written for you by `setup_telegram.py` in the previous
step. If you skipped that, the system still runs — it just prints alerts to
the terminal instead of your phone.)

On start you will see something like:

```
  serial       : auto @ 9600 baud
  notifications: telegram
  dashboard    : http://192.168.1.14:5000
                 (open that on any phone on the same WiFi)
  log file     : .../server/logs/doorbell.log
```

Open that address on your phone. Press the doorbell. The notification arrives,
the row appears in the dashboard, and the LED blinks twice to confirm the
message actually left the house.

### Useful flags

```bash
python main.py --list-ports      # show every serial port, to find the Arduino
python main.py --port COM3       # force a port if auto-detect picks wrong
```

**If you have not set up Telegram yet,** leave `bot_token` blank. The system
still runs: it logs presses and serves the dashboard, printing the alert to
the terminal instead. Good for testing the wiring before the bot exists.

---

## 5. Testing without the hardware

You can develop and rehearse the demo with nothing plugged in:

```bash
# terminal 1
python simulate_arduino.py
#   -> virtual port : /dev/pts/4

# terminal 2
python main.py --port /dev/pts/4
```

Press **Enter** in terminal 1 to ring the doorbell. The simulator speaks the
same protocol as the real firmware, cooldown included.
(Linux/macOS only — it uses a pseudo-terminal.)

---

## 6. Changing the ring lockout

The **Ring lockout** control on the dashboard sets how long the doorbell
ignores further presses after it rings &mdash; `Off`, a preset, or any value up
to 300 seconds. It takes effect immediately; nothing needs re-flashing.

The **laptop owns this value, not the board.** Opening the serial port resets
an Arduino Uno, so anything held only in the firmware's memory would be lost
every time the bridge connects. Instead it is saved in `doorbell.db` and
pushed to the board on every connect. The control shows *Board confirmed* once
the Arduino has acknowledged it with `EV CD`.

Independently of this, a press arriving **while the bell is still ringing** is
always ignored and logged as `EV BUSY`. That is not the lockout and cannot be
switched off: without it, one impatient visitor pressing three times would
send you three notifications.

## 7. Where the logs are

Every event is written to **three** places, so nothing depends on the
terminal window staying open.

| What | Where | Use it for |
|---|---|---|
| Plain text log | `server/logs/doorbell.log` | Opening in Notepad, pasting into a report |
| Database | `server/doorbell.db` | What the dashboard reads; queryable with any SQLite viewer |
| CSV export | **Download CSV** button on the dashboard | Opening in Excel |

The text log looks like this:

```
2026-12-17 6:38:43 PM  INFO     [bridge] connected on COM5 @ 9600 baud
2026-12-17 6:38:43 PM  INFO     [arduino] RDY
2026-12-17 6:39:12 PM  INFO     [arduino] EV PRESS 1 55874
2026-12-17 6:39:12 PM  INFO     [notify ] delivered via telegram
2026-12-17 6:39:16 PM  INFO     [arduino] EV DONE 1
2026-12-17 6:41:02 PM  ERROR    [notify ] FAILED via telegram: ConnectionError
```

Times are on a 12-hour clock throughout. The CSV keeps a second
`utc_timestamp` column in ISO-8601 (`2026-12-17T10:39:12+00:00`), which is the
one to sort or chart by &mdash; `8:46 PM` sorts before `9:00 AM` as plain text.

It rotates at 1 MB and keeps 5 files, so it records years of doorbell use
but can never fill the disk. Failed notifications are recorded as `ERROR`
with the reason — a press is never silently lost just because the WiFi was
down when it happened.

The dashboard also has a **View raw log** button and a **System events**
panel showing connections, cooldowns and errors as they happen.

## 8. How it talks — the serial protocol

9600 baud, one event per line.

**Arduino → Python**

| Line | Meaning |
|---|---|
| `RDY` | board booted, or answering a `PING` |
| `EV PRESS <count> <ms>` | press accepted, alert starting |
| `EV BUSY` | press ignored, the bell is already ringing |
| `EV CD <seconds>` | lockout changed, confirming the new value |
| `EV COOLDOWN <secs>` | press rejected by the optional lockout (off by default) |
| `EV DONE <count>` | the 4 seconds of beeping finished |

**Python → Arduino**

| Line | Meaning |
|---|---|
| `OK` | notification delivered → 2 slow confirm blinks |
| `ERR` | notification failed → 4 fast warning blinks |
| `PING` | heartbeat → board replies `RDY` |

The `OK`/`ERR` reply is what makes this a closed loop rather than a one-way
buzzer. The visitor gets confirmation that the message actually went out.

---

## 9. What changed from the first sketch, and why

The original worked, but four things would have caused trouble in a demo.

**1. `delay()` froze the board for 4 seconds.**
The beep loop was `tone(); delay(400); noTone(); delay(400);` five times. For
those 4 seconds the Arduino cannot read the serial port or check the button.
That is why the acknowledgement feature was impossible before: the reply from
Python arrived while the board was asleep. Rewritten as a `millis()` state
machine, so `loop()` always returns immediately.

**2. The debounce could miscount.**
The original read the pin, did `delay(20)`, then read it *again* into
`wasPressed`. A bounce landing in that window could register two presses or
none. Replaced with an edge detector over a debounced, settled level. There
is a regression test for exactly this (`TEST 5`, bouncy press → one event).

**3. Serial output was prose.**
`Press #3 at 00:01:07` is for humans. Parsing it in Python is fragile.
Replaced with the fixed protocol above.

**4. The cooldown started at the wrong moment, and is now off by default.**
`lastActivation` was set *after* the beeping, so the real lockout was 34
seconds rather than 30, and it did not line up with the timestamp Python
records. It now starts at the press — and `COOLDOWN_MS` ships as `0`, so every
press rings. What stops a double-ring instead is a busy check: a press
arriving while the bell is still sounding is ignored and logged as `EV BUSY`,
so three impatient presses reach you as one notification rather than three.
Set `COOLDOWN_MS` back to `30000UL` if you want the old lockout.

Also: `timeNow()` was removed. It formatted `millis()` since power-on, which
is not a clock — after an hour it would read `01:00:00` regardless of the
actual time. Real timestamps come from the laptop, which knows the date.

---

## 10. Project structure

```
doorbell_system/
├── firmware/doorbell_firmware/
│   └── doorbell_firmware.ino   Arduino sketch
├── server/
│   ├── main.py                 start here
│   ├── setup_telegram.py       one-command Telegram setup
│   ├── bridge.py               serial ↔ notification, reconnect, heartbeat
│   ├── notifier.py             Telegram / console  ← swap channels here
│   ├── store.py                SQLite press log
│   ├── logbook.py              plain-text rotating log file
│   ├── logs/doorbell.log       the written record (created on first run)
│   ├── dashboard.py            Flask routes
│   ├── templates/index.html    the dashboard page
│   ├── simulate_arduino.py     fake board for hardware-free testing
│   ├── config.ini.example      copy to config.ini
│   └── requirements.txt
└── README.md
```

### Swapping the notification channel

Everything channel-specific is in `notifier.py`. To use email instead, add a
class with a `name` and a `_deliver(self, text)` method, and return it from
`build()`. Nothing else in the system changes.

---

## 11. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `no Arduino found` | Run `python main.py --list-ports` and pass `--port` explicitly. On Linux you may need `sudo usermod -a -G dialout $USER`, then log out and back in. |
| `could not open port … Access is denied` / `Resource busy` | The Arduino IDE Serial Monitor is still open. Close it. |
| Notification says failed, `Telegram refused: chat not found` | You have not messaged the bot yet, or the chat id is wrong. Run `python setup_telegram.py` again. |
| Want to check a press was recorded | Open `server/logs/doorbell.log` in Notepad, or click **Download CSV** on the dashboard. |
| Dashboard works on the laptop but not on a phone | Both must be on the same WiFi, and `host` must be `0.0.0.0`. A laptop firewall may also be blocking port 5000. |
| Board resets when the bridge connects | Normal on an Uno — opening the serial port triggers a reset. The bridge waits 2 s for the bootloader. |
| A second press does nothing | If the bell is still ringing, the press is ignored on purpose and logged as `EV BUSY` — otherwise one impatient visitor would send you three notifications. It lasts only the 4 seconds of beeping. |
| Want a lockout between rings | Use the **Ring lockout** control on the dashboard &mdash; no re-flashing. It ships off, so every press rings. |
| The dashboard says the board has not confirmed the lockout | The board is unplugged, or still running older firmware that does not understand `CD`. The value is saved either way and sent on the next connect. |
| Buzzer sounds when nobody pressed the button | Something is resetting the board — most often the bridge reconnecting, which reopens the serial port. Check the terminal for `link assumed dead -- reconnecting`. If you see it, the board is running the *old* sketch, which cannot answer `PING`; flash the current firmware. The firmware also ignores the button for 300 ms after boot so a reset cannot fake a press. |
| Buzzer silent but LED works | A passive buzzer needs `tone()` (which this sketch uses); an *active* buzzer with a built-in oscillator wants a plain `digitalWrite(HIGH)`. Check which one you have. |

---

## 12. Known limits

Worth stating in your report rather than hiding:

- **The laptop must be on.** It is the gateway. An ESP32 would remove that
  dependency by putting WiFi on the board itself.
- **No internet, no notification.** The press is still logged locally and the
  LED blinks the failure pattern, but the alert is not retried later.
- **The dashboard has no password.** Anyone on your WiFi can open it &mdash; and
  now change the ring lockout from it. Fine for a class demo, not for a real
  front door.
- **One doorbell per bridge.** Supporting several would mean one bridge
  thread per serial port.
