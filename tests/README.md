# Tests

Two suites, both runnable with no hardware attached.

## Firmware tests (18 assertions)

Compiles the real `.ino` against stubbed Arduino functions and drives it with
a virtual clock, so the state machine can be checked off-device.

```bash
cd tests
cp ../firmware/doorbell_firmware/doorbell_firmware.ino sketch.inc
g++ -O1 -std=c++17 -Wall -o harness test_firmware.cpp
./harness
```

Covers: one alert per press, exactly five beeps, cooldown rejection, cooldown
expiry, **contact bounce counted once**, serial read during an alert (proving
`loop()` never blocks), `PING`/`RDY`, and an over-long garbage command.

## End-to-end tests (32 assertions)

Runs a fake Arduino on a virtual serial port, through real pyserial, the real
bridge, a real SQLite file and a real Flask app.

```bash
cd tests
python test_end_to_end.py
```

Covers: connection, press logged + notified, acknowledgement returned to the
board, cooldown not double-logged, **failed notification recorded without
taking the system down**, recovery on the next press, stats, both dashboard
routes, cable unplugged mid-run, and no CPU hot-spin while disconnected.

Linux/macOS only — both suites use a pseudo-terminal pair.
