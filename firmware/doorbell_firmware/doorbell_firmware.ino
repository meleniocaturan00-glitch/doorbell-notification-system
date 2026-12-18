/* ============================================================================
   DOORBELL NOTIFICATION SYSTEM  --  Arduino firmware
   ----------------------------------------------------------------------------
   Role of this sketch:
     Owns the physical layer only -- button, buzzer, status LED.
     It has no network of its own. Every doorbell press is announced as a
     one-line event on the USB serial port. A Python program on the laptop
     ("the bridge") reads those lines and pushes the notification over WiFi.

   WHY THE REWRITE (vs. the original sketch):
     1. The beeps used delay(). That froze the board for ~4 seconds, so it
        could not read the serial reply from Python or notice a second press.
        Replaced with a millis() state machine -- loop() never blocks.
     2. The debounce was `delay(20)` plus a second digitalRead(). A bounce
        landing in that window could swallow or double-count a press.
        Replaced with a proper edge detector on a stable, debounced level.
     3. Serial output was human prose ("Press #3 at 00:01:07"). Prose is
        awkward and fragile to parse. Replaced with a tiny fixed protocol.
     4. The cooldown timer started when the beeping *finished*. It now starts
        when the button is *pressed*, so the 30 s window matches the timestamp
        Python records. (Behaviour change -- noted in the README.)

   SERIAL PROTOCOL -- 9600 baud, newline terminated
     Arduino  ->  Python
       RDY                        board booted / responding to PING
       EV PRESS <count> <ms>      press accepted, alert starting
       EV BUSY                    press ignored, the bell is already ringing
       EV CD <seconds>            lockout changed, confirming the new value
       EV COOLDOWN <secs_left>    press rejected by the optional lockout
       EV DONE <count>            alert finished
     Python   ->  Arduino
       OK           notification delivered   -> 2 slow confirm blinks
       ERR          notification failed      -> 4 fast warning blinks
       PING         are you alive            -> replies RDY
       CD <seconds> set the lockout (0 = off) -> replies EV CD <seconds>

     The OK / ERR reply is what makes this a closed loop: the person at the
     door gets visual confirmation that the message actually left the house,
     not just that the button worked.
   ========================================================================== */

/* ---- wiring ------------------------------------------------------------- */
const uint8_t BUTTON_PIN = 2;   // to GND through the button, uses INPUT_PULLUP
const uint8_t BUZZER_PIN = 3;   // active-low piezo via 100 ohm resistor
const uint8_t LED_PIN    = 5;   // PWM pin, LED via 220 ohm resistor to GND

/* ---- behaviour ---------------------------------------------------------- */
const uint8_t  LED_LEVEL   = 40;      // PWM duty for the "ringing" LED

/* ---- the chime ----------------------------------------------------------
   The alert is a table of steps, so the tune is changed by editing this one
   list and nothing else moves. hz is the pitch, ms how long the step lasts,
   and hz 0 means silence.

   PASSIVE vs ACTIVE BUZZER -- this decides whether a melody is possible at
   all. A passive buzzer (a bare piezo disc) has no oscillator of its own, so
   tone() sets the pitch and it can play notes. An ACTIVE buzzer contains its
   own oscillator and sounds at one fixed pitch whenever it is driven, so
   every note below comes out identical and you hear the rhythm only.
   Quick test: upload this and listen. If the notes rise and fall, the buzzer
   is passive and music works. If it is all one pitch, it is active -- either
   accept the rhythm or swap in a passive piezo, which costs about 20 pesos.

   Below: the original five even beeps -- one pitch, evenly spaced. Plain,
   unmistakably a buzzer, and it carries clearly on a phone camera.

   Other tunes; swap one in and re-upload:
     Fur Elise      { 659,150 },{ 0,30 },{ 622,150 },{ 0,30 },{ 659,150 },
                    { 0,30 },{ 622,150 },{ 0,30 },{ 659,150 },{ 0,30 },
                    { 494,150 },{ 0,30 },{ 587,150 },{ 0,30 },{ 523,150 },
                    { 0,30 },{ 440,520 },{ 0,200 },{ 523,150 },{ 0,30 },
                    { 659,150 },{ 0,30 },{ 440,150 },{ 0,30 },{ 494,620 }
     Westminster    { 415,330 },{ 0,50 },{ 370,330 },{ 0,50 },{ 330,330 },
                    { 0,50 },{ 247,650 },{ 0,250 },{ 330,330 },{ 0,50 },
                    { 415,330 },{ 0,50 },{ 370,330 },{ 0,50 },{ 247,700 }
     Ding-dong      { 659,420 },{ 0,70 },{ 523,680 },{ 0,320 },
                    { 659,420 },{ 0,70 },{ 523,680 }
     Urgent triple  { 880,140 },{ 0,90 },{ 880,140 },{ 0,90 },{ 880,420 }

     Groaning moan -- a novelty "haunted" doorbell. Not separate notes but a
     glissando: the pitch slides without silence in between, swells, wavers
     at the top, then sags away. 2.0 s.
                    { 170,  40 }, { 187,  40 }, { 204,  40 }, { 222,  40 },
                    { 239,  40 }, { 256,  40 }, { 274,  40 }, { 291,  40 },
                    { 308,  40 }, { 325,  40 }, { 343,  40 }, { 360,  40 },
                    { 377,  40 }, { 395,  40 }, { 412,  40 }, { 429,  40 },
                    { 430,  65 }, { 398,  65 }, { 430,  65 }, { 398,  65 },
                    { 420,  55 }, { 405,  55 }, { 391,  55 }, { 377,  55 },
                    { 363,  55 }, { 348,  55 }, { 334,  55 }, { 320,  55 },
                    { 306,  55 }, { 292,  55 }, { 277,  55 }, { 263,  55 },
                    { 249,  55 }, { 235,  55 }, { 221,  55 }, { 206,  55 },
                    { 192,  55 }, { 178,  55 }, { 164,  55 }, { 149,  55 },
*/
struct ChimeStep { uint16_t hz; uint16_t ms; };
const ChimeStep CHIME[] = {
  { 1000, 400 },     // five even beeps at 1 kHz -- the original doorbell sound
  {    0, 400 },
  { 1000, 400 },
  {    0, 400 },
  { 1000, 400 },
  {    0, 400 },
  { 1000, 400 },
  {    0, 400 },
  { 1000, 400 },
};
const uint8_t CHIME_LEN = sizeof(CHIME) / sizeof(CHIME[0]);   // 3.6 s total
/* Lockout after an accepted press. 0 disables it: every press rings, as fast
   as the person can press. Set it back to 30000UL for a 30-second lockout.
   Note this is NOT what stops a double-ring: a press arriving while the bell
   is already ringing is ignored regardless, below. */
const uint32_t COOLDOWN_MS   = 0UL;
const uint16_t MAX_COOLDOWN_S = 300;   // 5 minutes, the most the bridge may set
const uint8_t  DEBOUNCE_MS = 25;      // contact settling time

/* Ignore the button for a moment after power-on or reset. Opening the USB
   serial port resets an Uno, so the bridge connecting (or reconnecting)
   reboots the board. Without this guard, a button that happens to read LOW
   at that instant -- held down, or just ringing on a long wire -- is taken
   for a fresh press, and the buzzer sounds with nobody at the door. */
const uint16_t STARTUP_IGNORE_MS = 300;

/* ---- confirm-blink timing ----------------------------------------------- */
const uint16_t CONFIRM_OK_MS  = 180;  // slow = delivered
const uint16_t CONFIRM_ERR_MS = 70;   // fast = failed

/* ---- state -------------------------------------------------------------- */
enum Mode : uint8_t { IDLE, ALERTING, CONFIRMING };
Mode mode = IDLE;

uint16_t pressCount     = 0;
uint32_t cooldownStart  = 0;
bool     everPressed    = false;
uint32_t cooldownMs     = COOLDOWN_MS;   // live value; the bridge can change it

// alert sequencer -- cursor into CHIME[]
uint8_t  stepIndex  = 0;
uint32_t phaseStart = 0;

// confirm sequencer
uint8_t  confirmLeft  = 0;      // half-steps remaining (on+off = 2 steps)
uint16_t confirmStep  = 0;
bool     confirmLit   = false;
uint32_t confirmStart = 0;
char     pendingAck   = 0;      // 'O' or 'E' queued while still alerting

// button debounce
uint8_t  rawLast    = HIGH;
uint8_t  stableNow  = HIGH;
uint32_t lastEdge   = 0;

// serial line assembly
char     lineBuf[16];
uint8_t  lineLen = 0;


/* ---- forward declarations ----------------------------------------------
   The Arduino IDE normally generates these for you. Declaring them explicitly
   keeps the sketch valid plain C++ as well, which is what lets it be unit
   tested off-device against stubbed Arduino functions.                      */
bool buttonWasPressed();
void handlePress();
void playChimeStep(uint8_t i);
void startAlert();
void serviceAlert();
void startConfirm(char kind);
void serviceConfirm();
void readSerialCommand();
void dispatch(const char *cmd);

/* ========================================================================== */
void setup() {
  pinMode(BUTTON_PIN, INPUT_PULLUP);   // LOW = pressed
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);
  analogWrite(LED_PIN, 0);

  /* Seed the debouncer from what the pin actually reads right now. If the
     button is already held at boot, the settled level starts LOW, so there is
     no HIGH->LOW edge to report and no phantom alert. The first real press is
     then the next genuine release-and-press. */
  rawLast   = digitalRead(BUTTON_PIN);
  stableNow = rawLast;
  lastEdge  = millis();

  Serial.begin(9600);
  while (!Serial) { ; }                // needed on Leonardo/Micro, harmless on Uno
  Serial.println(F("RDY"));
}

void loop() {
  readSerialCommand();                 // never blocks
  if (buttonWasPressed()) handlePress();
  serviceAlert();
  serviceConfirm();
}


/* ---- button ------------------------------------------------------------- */
/* Returns true exactly once per debounced HIGH->LOW transition. */
bool buttonWasPressed() {
  if (millis() < STARTUP_IGNORE_MS) return false;   // settle after reset

  uint8_t raw = digitalRead(BUTTON_PIN);

  if (raw != rawLast) {                // contact is still moving -- restart timer
    rawLast  = raw;
    lastEdge = millis();
    return false;
  }
  if (millis() - lastEdge < DEBOUNCE_MS) return false;   // not settled yet
  if (raw == stableNow) return false;                    // no change to report

  stableNow = raw;                     // commit the new settled level
  return (stableNow == LOW);           // falling edge = a real press
}

void handlePress() {
  /* Already ringing (or showing the delivery blinks)? Ignore it. Without this
     a second press would restart the beeps and send a second notification --
     someone pressing three times impatiently should reach you once, not three
     times. This is a busy signal, not a cooldown: it lasts only as long as
     the bell actually rings. */
  if (mode != IDLE) {
    Serial.println(F("EV BUSY"));
    return;
  }

  if (cooldownMs > 0) {
    uint32_t since = millis() - cooldownStart;
    if (everPressed && since < cooldownMs) {
      uint16_t left = (cooldownMs - since) / 1000 + 1;
      Serial.print(F("EV COOLDOWN "));
      Serial.println(left);
      return;                          // ignored -- no buzzer, no notification
    }
  }
  startAlert();
}

/* ---- alert sequencer ---------------------------------------------------- */
void playChimeStep(uint8_t i) {
  if (CHIME[i].hz == 0) noTone(BUZZER_PIN);
  else                  tone(BUZZER_PIN, CHIME[i].hz);
  phaseStart = millis();
}

void startAlert() {
  pressCount++;
  cooldownStart = millis();            // cooldown runs from the press itself
  everPressed   = true;

  Serial.print(F("EV PRESS "));
  Serial.print(pressCount);
  Serial.print(' ');
  Serial.println(millis());

  analogWrite(LED_PIN, LED_LEVEL);     // LED stays lit for the whole chime
  stepIndex = 0;
  playChimeStep(0);
  mode = ALERTING;
}

void serviceAlert() {
  if (mode != ALERTING) return;
  if (millis() - phaseStart < CHIME[stepIndex].ms) return;   // step still running

  stepIndex++;
  if (stepIndex >= CHIME_LEN) {        // chime complete
    noTone(BUZZER_PIN);
    analogWrite(LED_PIN, 0);
    Serial.print(F("EV DONE "));
    Serial.println(pressCount);
    mode = IDLE;
    if (pendingAck) {                  // Python replied mid-chime -- show it now
      startConfirm(pendingAck);
      pendingAck = 0;
    }
    return;
  }
  playChimeStep(stepIndex);
}

/* ---- confirm blinks ----------------------------------------------------- */
void startConfirm(char kind) {
  confirmStep  = (kind == 'E') ? CONFIRM_ERR_MS : CONFIRM_OK_MS;
  confirmLeft  = (kind == 'E') ? 8 : 4;    // 4 blinks vs 2 blinks (2 steps each)
  confirmLit   = true;
  analogWrite(LED_PIN, LED_LEVEL);
  confirmStart = millis();
  mode = CONFIRMING;
}

void serviceConfirm() {
  if (mode != CONFIRMING) return;
  if (millis() - confirmStart < confirmStep) return;

  confirmLit = !confirmLit;
  analogWrite(LED_PIN, confirmLit ? LED_LEVEL : 0);
  confirmStart = millis();

  if (--confirmLeft == 0) {
    analogWrite(LED_PIN, 0);
    mode = IDLE;
  }
}

/* ---- serial input ------------------------------------------------------- */
void readSerialCommand() {
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\n' || c == '\r') {
      if (lineLen == 0) continue;
      lineBuf[lineLen] = '\0';
      dispatch(lineBuf);
      lineLen = 0;
      continue;
    }
    if (lineLen < sizeof(lineBuf) - 1) lineBuf[lineLen++] = c;
    // over-long lines are truncated rather than overflowing the buffer
  }
}

void dispatch(const char *cmd) {
  if (strcmp(cmd, "PING") == 0) {
    Serial.println(F("RDY"));
    return;
  }

  /* "CD <seconds>" sets the lockout between rings, 0 to turn it off. The
     bridge owns the value and re-sends it on every connect, so the setting
     survives the reset that opening the serial port causes. */
  if (strncmp(cmd, "CD ", 3) == 0) {
    long secs = atol(cmd + 3);
    if (secs < 0) secs = 0;
    if (secs > (long)MAX_COOLDOWN_S) secs = MAX_COOLDOWN_S;
    cooldownMs = (uint32_t)secs * 1000UL;
    Serial.print(F("EV CD "));
    Serial.println(secs);
    return;
  }
  char kind = 0;
  if      (strcmp(cmd, "OK")  == 0) kind = 'O';
  else if (strcmp(cmd, "ERR") == 0) kind = 'E';
  else return;                          // unknown command -- ignore silently

  if (mode == ALERTING) pendingAck = kind;   // queue until the beeps finish
  else                  startConfirm(kind);
}
