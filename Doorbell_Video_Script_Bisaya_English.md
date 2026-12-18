# Doorbell Notification System — Video Script (Bisaya + English)

Maximum 10 minutes. Ang target running time ubos niini mga 9 minutos, aduna pay hawan.

**Unsaon paggamit:** Matag slide duha ang version — **Bisaya** ug **English**. Pagpili og usa para sa tibuok video, ayaw pagbalhin-balhin sa tunga. Parehas ra ang timing sa duha.

**Simple ra ang Bisaya diri** — English gihapon ang mga teknikal nga pulong (button, sensor, notification, dashboard, database, decision, record), kay mao gyud nay normal nga sulti ug mas sayon paminawon kaysa lawom nga Binisaya.

**Ilisan ang Group [No.] ug Section [ ] sa inyong tinuod nga numero sa dili pa mag-record.**

| Slide | Kinsa / Who | Oras / Time |
|---|---|---|
| 1. Doorbell Notification System | Kerby | 0:30 |
| 2. Background ug problema | Kerby | 0:50 |
| 3. Objectives ug target users | Kerby | 0:50 |
| 4. Review of related systems | Kerby | 0:45 |
| 5. System block diagram | Jian Keith | 0:55 |
| 6. Ngano nga IoT system kini | Jian Keith | 0:55 |
| 7. Hardware components | Jian Keith | 0:40 |
| 8. Circuit ug wiring diagram | Jian Keith | 0:40 |
| 9. Data flow ug flowchart | Melenio | 0:45 |
| 10. User interface design | Melenio | 0:45 |
| 11. Software ug tools | Melenio | 0:35 |
| 12. System demonstration | Tanan / All | mga 2:00 — kini ang pinakataas nga parte, ayaw dalia |
| 13. Thank you | Melenio, dayon tanan sa screen | 0:20 |

---

## Slide 1 — Doorbell Notification System

**KERBY — 0:30**

### Bisaya

Maayong adlaw. Kami ang Group [No.] sa Section [ ], ug kini ang among IoT project — ang Doorbell Notification System.

Sa usa ka linya: usa ni ka doorbell nga dili lang motingog sulod sa balay. Mupadala ni og notification sa imong phone gamit ang internet, ug mag-save ni og record sa tanang pindot.

Ako ang mag-discuss sa problema ug sa among objectives. Si Jian Keith ang sa hardware ug kung giunsa ni paghimo. Si Melenio ang sa software ug sa interface, dayon i-demo namo ang system nga nag-work gyud.

### English

Good day. We are Group [No.] from Section [ ], and this is our IoT project: the Doorbell Notification System.

In one sentence: it is a doorbell that does not just make a noise in the house. It sends a notification to your phone over the internet, and it keeps a written record of every single press.

I will cover the problem and our objectives. Jian Keith will take the hardware and how it is built. Melenio will take the software, the interface, and then we will show you the system actually working.

---

## Slide 2 — Background ug problema

**KERBY — 0:50**

### Bisaya

Magsugod ta sa problema.

Ang normal nga doorbell duha ka problema. Una, ang range — madungog ra ni kung duol ka. Kung naka-headphones ka, naa sa taas, naa sa likod nga kwarto, o naglaba sa gawas, dili gyud nimo madungog ang bisita.

Ikaduha, ug kini ang sagad malimtan: ang doorbell walay memory. Kung na-miss nimo ang pindot, wala gyud kay kahibaw nga naay miadto. Walay record.

Kinsa may apektado? Ang mga pamilya, ang mga nagbaligya sa balay, ug ang mga estudyante sa boarding house — sama namo — nga naay mga parcel ug food delivery sa maadlaw.

Ug sayang gyud: ma-cancel ang delivery, mohawa ang rider human sa napulo ka segundo, o mopauli na lang ang bisita. Mao nga ang among goal kay hatagan ang doorbell sa duha ka butang nga wala niya: range ug memory.

### English

Let us start with the problem.

An ordinary doorbell has two limits. First, range: it only works if you are close enough to hear it. If you are wearing headphones, upstairs, in a back room, or outside doing laundry, the visitor is simply missed.

Second, and this is the one people forget: a doorbell has no memory. If you miss a press, you never find out it happened. There is no record at all.

Who does that affect? Households, people selling from home, and students in boarding houses — our own situation — who receive parcels and food deliveries during the day.

And the cost is real: a failed delivery, a courier who leaves after ten seconds, a visitor who gives up. So our goal was to give the doorbell both things it is missing: range, and memory.

---

## Slide 3 — Objectives ug target users

**KERBY — 0:50**

### Bisaya

Ang among general objective kay maghimo og doorbell nga naka-connect sa internet, nga mupadala og alert sa phone sa tag-balay sulod sa pipila ka segundo, ug mag-record sa tanang pindot para matan-aw unya.

Para maabot na, lima ang among specific objectives. Una, ma-detect ang pindot nga sakto — gusto nakong i-point out ang "contact bounce", kay ang mechanical button dili mosira og limpyo, ug kung dili ni i-handle, usa ka pindot mahimong tulo. Ikaduha, mag-alert sa pultahan mismo gamit ang buzzer ug LED. Ikatulo, mupadala og notification agi sa internet. Ikaupat, i-record ang tanang pindot — ang oras, ug kung nakalusot ba gyud ang alert. Ikalima, ipakita ni tanan sa dashboard.

Ang among target user kay si Ana — 19 anyos nga estudyante sa boarding house. Mag-study siya nga naka-headphones, mag-order og pagkaon pila ka beses sa usa ka semana, ug dili niya madungog ang gate gikan sa iyang kwarto. Ang rider muhulat mga usa ka minuto, dayon mohawa. Dili niya kinahanglan og mas kusog nga bell. Kinahanglan niya nga muabot ang alert sa phone nga gunit na niya.

### English

Our general objective was to build an internet-connected doorbell that delivers an alert to the occupant's phone within seconds, and records every press for later review.

To get there we set five specific objectives. Detect a press reliably — and I want to flag the phrase "rejecting contact bounce", because a mechanical button does not close cleanly, and if you do not handle that, one press registers as three. Alert at the door itself with a buzzer and an LED. Push a notification over the internet. Record every press with its time and whether the alert actually got through. And present that record on a dashboard.

Our target user is Ana — a nineteen-year-old student in a boarding house. She studies with headphones on, orders food a few times a week, and cannot hear the gate from her room. Riders wait about a minute, then leave. She does not need a louder bell. She needs the alert to arrive on the phone that is already in her hand.

---

## Slide 4 — Review of related systems

**KERBY — 0:45**

### Bisaya

Nagtan-aw mi og tulo ka system nga naa na.

Ang Ring Video Doorbell naay camera, two-way audio, ug nindot nga app — pero kinahanglan og bayad nga subscription para makita ang history, ug ma-stuck ka sa cloud sa usa ra ka company. Parehas ra ang Nest Doorbell sa Google: nindot ang hardware, pero mahal, ug kinahanglan og Google account ug kusog nga WiFi.

Sa pikas, naa ang ordinaryong wireless chime nga mapalit sa bisan asang hardware store. Barato ug dali — pero sulod ra sa balay motingog. Walay phone alert, walay record.

Asa man ang amoa? Walay subscription, walay account, libre ang among mga tools. Mag-save ni og record sa tanang pindot, apil ang mga wala nakalusot. Ug naa ni usa ka butang nga wala sa tulo: masulti niya sa bisita sa gawas nga nakadawat gyud ang tag-balay.

Pero tinuoron nato ang trade-off: wala miy camera. Ang among system motubag sa "naay tawo sa gawas" — dili sa "kinsa ang naa sa gawas".

[Pasa kang Jian Keith.]

### English

We looked at three existing systems.

The Ring Video Doorbell has a camera, two-way audio and a mature app — but history needs a paid subscription, and you are tied to one vendor's cloud. Google's Nest Doorbell is similar: strong hardware, but expensive, and it needs a Google account and solid home WiFi.

At the other end is the generic wireless chime you can buy in any hardware store. Cheap and instant — but it only rings indoors. No phone alert, no record.

So where does ours sit? No subscription, no vendor account, free tools. It keeps its own record of every press, including the ones that failed to send. And it does something none of those three do: it tells the visitor at the door that the message got through.

I want to be honest about the trade-off, though. We have no camera. Our system answers "someone is here" — it does not answer "who is here".

[Hand over to Jian Keith.]

---

## Slide 5 — System block diagram

**JIAN KEITH — 0:55**

### Bisaya

Salamat. Ako ang mag-discuss kung giunsa ni paghimo.

Kini ang among system block diagram, ug tulo ka parte ni.

Sa wala, ang door unit. Push button sa pin D2, buzzer sa D3, status LED sa D5 — tanan gi-control sa Arduino Uno.

Sa tunga, ang laptop — mao ni ang among gateway. Upat ka Python files: ang bridge dot py mubasa sa serial port, ang notifier dot py mupadala sa alert, ang store dot py mag-save sa database ug sa log, ug ang dashboard dot py mu-serve sa web page.

Sa tuo, diri na mugawas sa balay: ang Telegram servers, dayon ang notification padulong sa phone. Sa ubos, ang dashboard makita sa bisan unsang phone o laptop nga parehas og WiFi.

Sunda ninyo ang orange nga linya: button, Arduino, bridge, notifier, Telegram, phone. Usa ka pindot na, gikan sa button hangtod sa phone.

Ug tan-awa ang gray nga arrow nga mubalik — gikan sa bridge padulong sa Arduino. Mao na ang acknowledgement. Balikan nako na, kay mao ni ang parte sa among design nga labing ganahan mi.

### English

Thank you. I will take the build.

This is our system block diagram, and it splits into three zones.

On the left is the door unit. A push button on pin D2, a buzzer on D3, a status LED on D5, all driven by an Arduino Uno.

In the middle is the laptop, acting as our gateway. Four Python modules: bridge dot py reads the serial port, notifier dot py sends the alert, store dot py writes the database and the log, dashboard dot py serves the web page.

On the right is where it leaves the house: the Telegram servers, and from there the notification to the phone. Underneath, the dashboard is served to any phone or laptop on the same WiFi.

Follow the orange path: button, to Arduino, to bridge, to notifier, to Telegram, to phone. That is one press travelling end to end.

And notice the grey arrow coming back — from the bridge to the Arduino. That is the acknowledgement, and I will come back to it, because it is the part of our design we are most pleased with.

---

## Slide 6 — Ngano nga IoT system kini

**JIAN KEITH — 0:55**

### Bisaya

Upat ka butang ang kinahanglan sa matag IoT system, mao nga i-check nato ang amoa.

Sensor — push button sa D2. Microcontroller — Arduino Uno. Actuator — ang buzzer ug ang LED. Connectivity — HTTPS padulong sa Telegram API.

Karon, basin naghunahuna na mo: ang Arduino Uno walay WiFi. Tinuod na, ug tubagon namo ni diretso imbis nga maghulat nga walay makamatikod.

Dili ni kinahanglan og WiFi kay gateway architecture ang among gigamit. Ang gamay nga edge device mosulti og simple nga local protocol — sa amoa, agi sa USB serial — ug ang gateway mao ang mudala sa data sa internet. Dili ni shortcut; mao gyud ni ang gigamit sa kadaghanan sa tinuod nga mga system. Ang Zigbee ug Bluetooth sensors dili sad maka-connect sa internet. Mao gyud na nga ang tanang smart home naay hub.

Ang test sa IoT system kay kung mugawas ba ang data sa local network, muabot sa cloud service, ug musulod sa device bisan asa sa kalibotan. Ang amoa, natuman ang tanan tulo.

Ang trade-off namo kay laptop ang among gateway, mao nga kinahanglan naka-on ni. Ang ESP32 mubutang og WiFi direkta sa board para mawala na na — ug mao na ang among future work.

### English

Every IoT system needs four things, so let us check ours off.

Sensor — a push button on D2. Microcontroller — an Arduino Uno. Actuator — the buzzer and the LED. Connectivity — HTTPS to the Telegram API.

Now, you may already be thinking: the Arduino Uno has no WiFi. That is correct, and we want to answer it directly rather than hope nobody notices.

It does not need WiFi, because ours is a gateway architecture. A constrained edge device speaks a simple local protocol — in our case over USB serial — and a gateway carries that data to the internet. This is not a workaround; it is how most real deployments work. Zigbee and Bluetooth sensors cannot reach the internet either. That is exactly why every smart home has a hub.

The test of an IoT system is whether the data leaves the local network, reaches a cloud service, and arrives on a device anywhere in the world. Ours does all three.

The trade-off we accept is that our gateway is a laptop, so it has to be switched on. An ESP32 would put WiFi directly on the board and remove that dependency, and that is our stated future work.

---

## Slide 7 — Hardware components

**JIAN KEITH — 0:40**

### Bisaya

Kini ang among mga components.

Ang Arduino Uno mao ang sentro. Ang push button mao ang sensor, naa sa D2. Ang buzzer ug ang LED mao ang among actuators, naa sa D3 ug D5.

Duha ka resistor — gusto nakong i-point out ang 220 ohm, kay sayop mi ani sa una. Ang among unang code nag-dim sa LED gamit ang PWM, naay comment nga wala kuno kinahanglan og resistor. Dili ingon ana. Ang PWM mu-on ug mu-off sa pin og paspas kaayo. Sa matag pulso, full 5 volts gihapon ang madawat sa LED, walay nagpugong sa current. Murag dim lang kay ang imong mata ang nag-average. Ang resistor dili optional.

Breadboard, jumper wires, ug USB cable nga mudala sa power ug sa serial data.

Ug ang laptop, nga mao ang among gateway sama sa akong gi-ingon.

Simple ra ang power: 5 volts gikan sa USB port sa laptop. Walay kinahanglan nga separate nga power supply.

### English

These are our components.

The Arduino Uno is the core. The push button is the sensor, on D2. The buzzer and the LED are our actuators, on D3 and D5.

Two resistors — and I want to point out the 220 ohm one in particular, because we got this wrong at first. Our original sketch dimmed the LED using PWM with a comment saying no resistor was needed. That is not how it works. PWM switches the pin fully on and fully off very quickly. During each pulse the LED still sees the full five volts with nothing limiting the current. It only looks dim because your eye averages the pulses. The resistor is not optional.

Breadboard, jumper wires, and a USB cable that carries both the power and the serial data.

And the laptop, which as I said is our gateway.

Power supply is simple: five volts from the laptop's USB port. The circuit needs no separate supply.

---

## Slide 8 — Circuit ug wiring diagram

**JIAN KEITH — 0:40**

### Bisaya

Kini ang tinuod nga mga pin connections.

Ang D2 padulong sa usa ka leg sa push button, ug ang pikas leg padulong sa ground. Walay external pull-up resistor kay gigamit namo ang internal nga naa sa Arduino — gi-set namo ang pin sa INPUT_PULLUP, mao nga high ni kung walay mupindot ug mahimong low kung pinduton.

Ang D3 padulong sa buzzer, agi sa 100 ohm nga resistor. Ang D5 padulong sa LED, agi sa 220 ohm nga akong gihisgotan. Tanan mubalik sa parehas nga ground rail.

Ang USB cable sa ibabaw duha ang trabaho: mu-power sa board, ug mudala sa serial data padulong sa laptop.

[Kung mangutana unsay tool nga gigamit: isulti ang tinuod — Tinkercad, Fritzing, o kinamot nga drawing.]

[Pasa kang Melenio.]

### English

Here are the actual pin connections.

D2 goes to one leg of the push button, and the other leg goes to ground. There is no external pull-up resistor, because we use the Arduino's internal one — we set the pin to INPUT_PULLUP, so it idles high and reads low when pressed.

D3 drives the buzzer through a 100 ohm resistor. D5 drives the LED through the 220 ohm resistor I mentioned. Everything returns to the common ground rail.

The USB cable at the top does two jobs at once: it powers the board, and it carries the serial data to the laptop.

[If asked which tool: say honestly what you used — Tinkercad, Fritzing, or hand-drawn.]

[Hand over to Melenio.]

---

## Slide 9 — Data flow ug flowchart

**MELENIO — 0:45**

### Bisaya

Salamat. Ako na ang sa software.

Kini ang data flow, ug duha ka decision ang naa diri.

Mupindot ang bisita sa button. Unang decision: nagtingog na ba ang bell? Kung oo, dili namo tagdon ang pindot ug i-log namo isip EV BUSY. Importante ni — kung wala ni, ang tawo nga mupindot og tulo ka beses kay naglagot, tulo sad ka notification imong madawat. Usa ka bisita, kausa ra unta.

Ikaduhang decision: naa pa ba ta sa lockout period? Kana ang optional nga pahulay tali sa mga pagtingog. Kung oo, dili namo tagdon ug i-log namo. Kung dili, mupadayon mi.

Dayon ang main path: patingogon ang buzzer ug pasigaon ang LED, ipadala ang press event agi sa serial, mu-notify agi sa Telegram, ug i-save sa database — mao sad ni ang gibasa sa dashboard.

Busa duha ka if-else, ug pareho silang naay rason nga ma-defend namo, dili lang para naay if-else.

### English

Thank you. I will take the software side.

This is the data flow, and there are two decisions in it.

The visitor presses the button. First decision: is the bell already ringing? If yes, we ignore the press and log it as EV BUSY. This matters — without it, somebody pressing three times impatiently would send you three separate notifications. One visitor should reach you once.

Second decision: are we inside the lockout period? That is an optional cooling-off time between rings. If yes, we ignore and log it. If no, we proceed.

Then the main path: ring the buzzer and light the LED, send the press event over serial, notify through Telegram, and write it to the database — which is what the dashboard reads.

So two if-else decisions, and both of them exist for a reason we can defend, not just to satisfy the requirement.

---

## Slide 10 — User interface design

**MELENIO — 0:45**

### Bisaya

Kini ang among interface. Mudagan ni sa laptop ug makita sa tanang device nga parehas og WiFi, mao nga ang imong phone makabukas sa parehas nga page.

Ang among design intent kay mahibaw-an dayon sa tawo unsay nahitabo sa pultahan nga dili na kinahanglan mobasa. Mao na ang banner sa ibabaw: mahimong amber ni ug mu-ingon og "Someone is at the door" kung naay mupindot, dayon mubalik sa "Listening".

Sa ubos, naa ang counts, ang delivery rate, ug ang live chart sa mga pindot sulod sa milabay nga usa ka oras, nga mag-update matag tulo ka segundo.

Upat ka butang ang among giusab gikan sa unang design, ug ang matag usa naay rason.

Una, 24-hour format ang among oras sa una. Gihimo namo nga 12-hour kay mao gyud na ang pagbasa sa among mga user sa oras — pero tinuyo namong gibilin ang log file ug ang CSV export sa 24-hour, kay kinahanglan nga mu-sort ni og sakto.

Ikaduha, sa phone, naputol ang channel column sa kilid, mao nga gitangtang namo ni sa gagmay nga screen. Makita man sad ni sa status pill, mao nga walay nawala.

Ikatulo, berde ang among gigamit para sa delivered ug pula para sa failed. Gi-check namo ni sa colour-blindness validator ug nahagbong — mao gyud ni ang klasikong problema sa pula ug berde. Mao nga karon, ang kolor mu-support lang sa butang nga gi-ingon na sa teksto, naa poy tick o cross nga icon tapad sa pulong.

Ikaupat, nagdugang mi og theme control — dark o light — ug lahi nga text size control. Wala mi mag-ingon nga ang dark mas sayon sa mata. Para sa mga naay cataracts o astigmatism, nga kasagaran sa mga tigulang, ang light nga teksto sa itom nga background mulabo ug lisod basahon. Mao nga pilianan ni, dili default. Mu-follow ni sa setting sa operating system sa unang pagbukas, ug mahinumdoman sa matag device. Ang pinakaubos nga contrast sa light theme kay 5.4 to 1, samtang ang minimum kay 4.5 to 1.

### English

This is our interface. It runs on the laptop and is served to every device on the same WiFi, so your phone opens the same page.

Our design intent was that the person should learn the state of the door without reading anything. That is the banner across the top: it turns amber and says "Someone is at the door" when a press lands, then settles back to "Listening".

Below that are the counts, the delivery rate, and a live chart of presses in the last hour, which redraws every three seconds.

Four things changed from our first design, and each for a reason.

First, we had the time in 24-hour format. We changed it to 12-hour because that is how our users actually read a clock — but we deliberately left the log file and the CSV export in 24-hour, because those have to sort correctly.

Second, on a phone the channel column was being cut off at the edge, so we drop it on narrow screens. It was already shown in the status pill, so nothing is lost.

Third, we originally used green for delivered and red for failed. We checked it against a colour-blindness validator and that pair failed: it is the classic red-green confusion. So the colour now only ever reinforces something the text already says, with a tick or a cross icon beside the word.

Fourth, we added a theme control — dark or light — and a separate text-size control. We did not assume dark is easier on the eyes. For readers with cataracts or astigmatism, which are common with age, light text on a dark background smears and is harder to read. That is why it is a choice and not a default. It follows the operating system's setting on a first visit and is remembered per device. The lowest contrast in the light theme is 5.4 to 1, against the 4.5 to 1 minimum.

---

## Slide 11 — Software ug tools

**MELENIO — 0:35**

### Bisaya

Sa mubo, unsa may among gigamit.

Duha ka language: C++ para sa Arduino firmware, Python para sa gateway. Tulo ka Python libraries: ang pyserial para mubasa sa serial port, ang Flask para mu-serve sa dashboard, ug ang requests para mutawag sa Telegram API.

Ang among tools kay Arduino IDE, VS Code, ug Git.

Para sa platform: ang SQLite mao ang among database — usa ra ka file nga naa ang tanang pindot ug tanang system event. Ug ang Telegram Bot API mao ang mudala sa notification. Gipili namo ni kay libre ug walay kinahanglan nga kaugalingong server.

Usa ka butang nga ganahan mi i-highlight: nagsulat mi og duha ka automated test suites. 33 ka checks sa firmware logic, nga mudagan bisan walay board, gamit ang simulated clock. Ug 70 ka checks sa Python, nga mudagan batok sa simulated Arduino. Pareho ni silang mudagan nga walay hardware — mao nga nakapadayon mi og trabaho bisan usa ra among board.

### English

Briefly, what we built it with.

Two languages: C++ for the Arduino firmware, Python for the gateway. Three Python libraries: pyserial to read the serial port, Flask to serve the dashboard, requests to call the Telegram API.

Tools were the Arduino IDE, VS Code, and Git.

For the platform: SQLite is our database — a single file holding every press and every system event. And the Telegram Bot API carries the notification. We chose it because it is free and needs no server of our own.

One thing we would like to highlight: we wrote two automated test suites. Thirty-three checks on the firmware logic, which run off the device against a simulated clock, and seventy checks on the Python side, which run against a simulated Arduino. Both run with no hardware attached — which meant we could keep working when we only had one board between us.

---

## Slide 12 — System demonstration

**TANAN / ALL MEMBERS — mga 2:00. Kini ang pinakataas nga parte sa video; ayaw dalia.**

### Bisaya

**[JIAN KEITH — ipakita ang hardware]**
Kini ang tinuod nga hardware. Ang Arduino Uno, ang push button nga mao ang doorbell, ang buzzer, ang status LED, ug ang USB cable padulong sa laptop nga mudala sa power ug sa data.

**[MELENIO — naa sa laptop]**
Gi-start nako karon ang system. Makita ninyo nga na-detect niya ang board sa COM5, ug ang board mutubag og RDY — ready.

Kini ang dashboard, naa na ang press history gikan sa among testing. Ipakita sad nako ang phone sa screen.

**[KERBY — mupindot sa button]**
Mupindot na ko.

**[Hunong. Padungga ang buzzer. Ipakita ang notification sa phone.]**

Nadungog ninyo ang buzzer ug nakita ang LED. Sa phone, miabot na ang notification — "Someone is at the door", naa sad ang oras.

Karon tan-awa ang LED. Kadtong duha ka blink, mao na ang acknowledgement nga mibalik gikan sa laptop. Mao na ang detalye nga ganahan gyud mi: ang bisita sa gawas kahibaw nga nakagawas gyud ang message sa balay. Dili lang nga ni-work ang button.

Ug sa dashboard: nahimong amber ang banner, misaka ang counter, ug naay bag-ong bar sa chart.

**[KERBY — mupindot og duha ka beses nga paspas]**
Kung mupindot ko og usab dayon samtang nagtingog pa, walay mahitabo. Mao na ang busy guard. Usa ka bisita, kausa ra, dili tulo.

**[MELENIO]**
Ug sa kataposan — ang lockout ma-adjust gikan mismo sa dashboard. I-set nako sa 30 segundos — ug mu-confirm ang board. Dili na kinahanglan mag-upload pag-usab sa firmware.

### English

**[JIAN KEITH — hold up the hardware]**
This is the actual hardware. The Arduino Uno, the push button that acts as the doorbell, the buzzer, the status LED, and the USB cable running to the laptop, which carries both power and data.

**[MELENIO — at the laptop]**
I am starting the system now. You can see it detect the board on COM5, and the board replies RDY — ready.

Here is the dashboard, with the press history from our testing. I will put the phone on screen as well.

**[KERBY — presses the button]**
Pressing now.

**[Pause. Let the buzzer be heard. Let the phone notification be visible.]**

You heard the buzzer and saw the LED. On the phone, the notification has arrived — "Someone is at the door", with the time.

Now watch the LED. Those two blinks are the acknowledgement coming back from the laptop. That is the detail we are proud of: the visitor at the door gets confirmation that the message actually left the house. Not just that the button worked.

And on the dashboard: the banner has turned amber, the counter has gone up, and a new bar has appeared on the chart.

**[KERBY — presses twice quickly]**
If I press again straight away while it is still ringing, nothing happens. That is the busy guard. One visitor reaches you once, not three times.

**[MELENIO]**
And finally, the lockout is adjustable from the dashboard itself. I will set it to thirty seconds — and the board confirms it. No re-uploading the firmware to change it.

---

## Slide 13 — Thank you

**MELENIO, dayon tanan tulo sa screen — 0:20**

### Bisaya

Mao na ang among Doorbell Notification System. Salamat sa pagpaminaw.

Ang among repository ug design links naa sa screen.

Ug para mahuman sa limitation nga among gi-ingon ganina: ang laptop mao ang among gateway, mao nga kinahanglan naka-on ni para mugawas ang notification. Kung mubalhin mi sa ESP32, direkta na ang WiFi sa board ug mawala na na nga problema. Mao na ang sunod namong buhaton.

Andam mi mutubag og bisan unsang pangutana.

### English

That is our Doorbell Notification System. Thank you for listening.

Our repository and design links are on screen.

And to close on the limitation we named earlier: the laptop is our gateway, so it has to be switched on for notifications to go out. Moving to an ESP32 would put WiFi directly on the board and remove that dependency. That is where we would take it next.

We are happy to take any questions.
