# Doorbell Notification System — Video Script

Maximum 10 minutes. Target running time below is about 9 minutes, leaving slack.

Replace Group [No.] and Section [ ] with your real numbers before recording.

| Slide | Who | Time |
|---|---|---|
| 1. Doorbell Notification System | Kerby | 0:30 |
| 2. Background and problem | Kerby | 0:50 |
| 3. Objectives and target users | Kerby | 0:50 |
| 4. Review of related systems | Kerby | 0:45 |
| 5. System block diagram | Jian Keith | 0:55 |
| 6. Why this is an IoT system | Jian Keith | 0:55 |
| 7. Hardware components | Jian Keith | 0:40 |
| 8. Circuit and wiring diagram | Jian Keith | 0:40 |
| 9. Data flow and flowchart | Melenio | 0:45 |
| 10. User interface design | Melenio | 0:45 |
| 11. Software and tools | Melenio | 0:35 |
| 12. System demonstration | All three | about 2:00. This is the longest single part of the video; do not rush it. |
| 13. Thank you | Melenio, then all three on screen | 0:20 |



---

## Slide 1 — Doorbell Notification System

**KERBY — 0:30**

Good day. We are Group [No.] from Section [ ], and this is our IoT project: the Doorbell Notification System.

In one sentence: it is a doorbell that does not just make a noise in the house. It sends a notification to your phone over the internet, and it keeps a written record of every single press.

I will cover the problem and our objectives. Jian Keith will take the hardware and how it is built. Melenio will take the software, the interface, and then we will show you the system actually working.


---

## Slide 2 — Background and problem

**KERBY — 0:50**

Let us start with the problem.

An ordinary doorbell has two limits. First, range: it only works if you are close enough to hear it. If you are wearing headphones, upstairs, in a back room, or outside doing laundry, the visitor is simply missed.

Second, and this is the one people forget: a doorbell has no memory. If you miss a press, you never find out it happened. There is no record at all.

Who does that affect? Households, people selling from home, and students in boarding houses — our own situation — who receive parcels and food deliveries during the day.

And the cost is real: a failed delivery, a courier who leaves after ten seconds, a visitor who gives up. So our goal was to give the doorbell both things it is missing: range, and memory.


---

## Slide 3 — Objectives and target users

**KERBY — 0:50**

Our general objective was to build an internet-connected doorbell that delivers an alert to the occupant's phone within seconds, and records every press for later review.

To get there we set five specific objectives. Detect a press reliably — and I want to flag the phrase "rejecting contact bounce", because a mechanical button does not close cleanly, and if you do not handle that, one press registers as three. Alert at the door itself with a buzzer and an LED. Push a notification over the internet. Record every press with its time and whether the alert actually got through. And present that record on a dashboard.

Our target user is Ana — a nineteen-year-old student in a boarding house. She studies with headphones on, orders food a few times a week, and cannot hear the gate from her room. Riders wait about a minute, then leave. She does not need a louder bell. She needs the alert to arrive on the phone that is already in her hand.


---

## Slide 4 — Review of related systems

**KERBY — 0:45**

We looked at three existing systems.

The Ring Video Doorbell has a camera, two-way audio and a mature app — but history needs a paid subscription, and you are tied to one vendor's cloud. Google's Nest Doorbell is similar: strong hardware, but expensive, and it needs a Google account and solid home WiFi.

At the other end is the generic wireless chime you can buy in any hardware store. Cheap and instant — but it only rings indoors. No phone alert, no record.

So where does ours sit? No subscription, no vendor account, free tools. It keeps its own record of every press, including the ones that failed to send. And it does something none of those three do: it tells the visitor at the door that the message got through.

I want to be honest about the trade-off, though. We have no camera. Our system answers "someone is here" — it does not answer "who is here".

[Hand over to Jian Keith.]


---

## Slide 5 — System block diagram

**JIAN KEITH — 0:55**

Thank you. I will take the build.

This is our system block diagram, and it splits into three zones.

On the left is the door unit. A push button on pin D2, a buzzer on D3, a status LED on D5, all driven by an Arduino Uno.

In the middle is the laptop, acting as our gateway. Four Python modules: bridge dot py reads the serial port, notifier dot py sends the alert, store dot py writes the database and the log, dashboard dot py serves the web page.

On the right is where it leaves the house: the Telegram servers, and from there the notification to the phone. Underneath, the dashboard is served to any phone or laptop on the same WiFi.

Follow the orange path: button, to Arduino, to bridge, to notifier, to Telegram, to phone. That is one press travelling end to end.

And notice the grey arrow coming back — from the bridge to the Arduino. That is the acknowledgement, and I will come back to it, because it is the part of our design we are most pleased with.


---

## Slide 6 — Why this is an IoT system

**JIAN KEITH — 0:55**

Every IoT system needs four things, so let us check ours off.

Sensor — a push button on D2. Microcontroller — an Arduino Uno. Actuator — the buzzer and the LED. Connectivity — HTTPS to the Telegram API.

Now, you may already be thinking: the Arduino Uno has no WiFi. That is correct, and we want to answer it directly rather than hope nobody notices.

It does not need WiFi, because ours is a gateway architecture. A constrained edge device speaks a simple local protocol — in our case over USB serial — and a gateway carries that data to the internet. This is not a workaround; it is how most real deployments work. Zigbee and Bluetooth sensors cannot reach the internet either. That is exactly why every smart home has a hub.

The test of an IoT system is whether the data leaves the local network, reaches a cloud service, and arrives on a device anywhere in the world. Ours does all three.

The trade-off we accept is that our gateway is a laptop, so it has to be switched on. An ESP32 would put WiFi directly on the board and remove that dependency, and that is our stated future work.


---

## Slide 7 — Hardware components

**JIAN KEITH — 0:40**

These are our components.

The Arduino Uno is the core. The push button is the sensor, on D2. The buzzer and the LED are our actuators, on D3 and D5.

Two resistors — and I want to point out the 220 ohm one in particular, because we got this wrong at first. Our original sketch dimmed the LED using PWM with a comment saying no resistor was needed. That is not how it works. PWM switches the pin fully on and fully off very quickly. During each pulse the LED still sees the full five volts with nothing limiting the current. It only looks dim because your eye averages the pulses. The resistor is not optional.

Breadboard, jumper wires, and a USB cable that carries both the power and the serial data.

And the laptop, which as I said is our gateway.

Power supply is simple: five volts from the laptop's USB port. The circuit needs no separate supply.


---

## Slide 8 — Circuit and wiring diagram

**JIAN KEITH — 0:40**

Here are the actual pin connections.

D2 goes to one leg of the push button, and the other leg goes to ground. There is no external pull-up resistor, because we use the Arduino's internal one — we set the pin to INPUT_PULLUP, so it idles high and reads low when pressed.

D3 drives the buzzer through a 100 ohm resistor. D5 drives the LED through the 220 ohm resistor I mentioned. Everything returns to the common ground rail.

The USB cable at the top does two jobs at once: it powers the board, and it carries the serial data to the laptop.

[If asked which tool: say honestly what you used — Tinkercad, Fritzing, or hand-drawn.]

[Hand over to Melenio.]


---

## Slide 9 — Data flow and flowchart

**MELENIO — 0:45**

Thank you. I will take the software side.

This is the data flow, and there are two decisions in it.

The visitor presses the button. First decision: is the bell already ringing? If yes, we ignore the press and log it as EV BUSY. This matters — without it, somebody pressing three times impatiently would send you three separate notifications. One visitor should reach you once.

Second decision: are we inside the lockout period? That is an optional cooling-off time between rings. If yes, we ignore and log it. If no, we proceed.

Then the main path: ring the buzzer and light the LED, send the press event over serial, notify through Telegram, and write it to the database — which is what the dashboard reads.

So two if-else decisions, and both of them exist for a reason we can defend, not just to satisfy the requirement.


---

## Slide 10 — User interface design

**MELENIO — 0:45**

This is our interface. It runs on the laptop and is served to every device on the same WiFi, so your phone opens the same page.

Our design intent was that the person should learn the state of the door without reading anything. That is the banner across the top: it turns amber and says "Someone is at the door" when a press lands, then settles back to "Listening".

Below that are the counts, the delivery rate, and a live chart of presses in the last hour, which redraws every three seconds.

Three things changed from our first design, and each for a reason.

First, we had the time in 24-hour format. We changed it to 12-hour because that is how our users actually read a clock — but we deliberately left the log file and the CSV export in 24-hour, because those have to sort correctly.

Second, on a phone the channel column was being cut off at the edge, so we drop it on narrow screens. It was already shown in the status pill, so nothing is lost.

Third — and this is the one we are most pleased with — we originally used green for delivered and red for failed. We checked it against a colour-blindness validator and that pair failed: it is the classic red-green confusion. So the colour now only ever reinforces something the text already says, with a tick or a cross icon beside the word.

[Note: slide 13 asks for a Figma link. Add yours, or say the interface was designed directly in HTML and show this screen instead.]


---

## Slide 11 — Software and tools

**MELENIO — 0:35**

Briefly, what we built it with.

Two languages: C++ for the Arduino firmware, Python for the gateway. Three Python libraries: pyserial to read the serial port, Flask to serve the dashboard, requests to call the Telegram API.

Tools were the Arduino IDE, VS Code, and Git.

For the platform: SQLite is our database — a single file holding every press and every system event. And the Telegram Bot API carries the notification. We chose it because it is free and needs no server of our own.

One thing we would like to highlight: we wrote two automated test suites. Thirty-three checks on the firmware logic, which run off the device against a simulated clock, and seventy checks on the Python side, which run against a simulated Arduino. Both run with no hardware attached — which meant we could keep working when we only had one board between us.


---

## Slide 12 — System demonstration

**ALL THREE — about 2:00. This is the longest single part of the video; do not rush it.**

[JIAN KEITH — hold up the hardware]
This is the actual hardware. The Arduino Uno, the push button that acts as the doorbell, the buzzer, the status LED, and the USB cable running to the laptop, which carries both power and data.

[MELENIO — at the laptop]
I am starting the system now. You can see it detect the board on COM5, and the board replies RDY — ready.

Here is the dashboard, with the press history from our testing. I will put the phone on screen as well.

[KERBY — presses the button]
Pressing now.

[Pause. Let the buzzer be heard. Let the phone notification be visible.]

You heard the buzzer and saw the LED. On the phone, the notification has arrived — "Someone is at the door", with the time.

Now watch the LED. Those two blinks are the acknowledgement coming back from the laptop. That is the detail we are proud of: the visitor at the door gets confirmation that the message actually left the house. Not just that the button worked.

And on the dashboard: the banner has turned amber, the counter has gone up, and a new bar has appeared on the chart.

[KERBY — presses twice quickly]
If I press again straight away while it is still ringing, nothing happens. That is the busy guard. One visitor reaches you once, not three times.

[MELENIO]
And finally, the lockout is adjustable from the dashboard itself. I will set it to thirty seconds — and the board confirms it. No re-uploading the firmware to change it.


---

## Slide 13 — Thank you

**MELENIO, then all three on screen — 0:20**

That is our Doorbell Notification System. Thank you for listening.

Our repository and design links are on screen.

And to close on the limitation we named earlier: the laptop is our gateway, so it has to be switched on for notifications to go out. Moving to an ESP32 would put WiFi directly on the board and remove that dependency. That is where we would take it next.

We are happy to take any questions.
