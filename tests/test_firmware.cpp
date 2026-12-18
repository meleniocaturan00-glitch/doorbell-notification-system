// Compiles the real .ino against stubbed Arduino functions and drives it with a
// virtual clock, so the state machine can be verified without hardware.
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>
#include <cstdarg>
#include <type_traits>

#define F(x) x
typedef uint8_t byte;
const int HIGH=1, LOW=0, OUTPUT=1, INPUT_PULLUP=2;

static uint32_t g_now = 0;
static int  g_pinState[20];
static int  g_ledLevel = 0;
static int  g_toneHz   = 0;
static std::string g_rx;              // bytes Python would send to Arduino
static std::vector<std::string> g_tx; // lines Arduino printed

uint32_t millis(){ return g_now; }
void pinMode(uint8_t,uint8_t){}
int  digitalRead(uint8_t p){ return g_pinState[p]; }
void analogWrite(uint8_t p,int v){ (void)p; g_ledLevel=v; }
static int g_lastNote = 0;   // last note sounded
static int g_firstNote = 0;  // first note of the current chime
void tone(uint8_t,unsigned int hz){ g_toneHz=hz; g_lastNote=hz;
                                    if(!g_firstNote) g_firstNote=hz; }
void noTone(uint8_t){ g_toneHz=0; }

struct SerialStub {
  std::string cur;
  void begin(long){}
  operator bool(){ return true; }
  int available(){ return (int)g_rx.size(); }
  int read(){ int c=g_rx[0]; g_rx.erase(0,1); return c; }
  void print(const char*s){ cur+=s; }
  void print(char c){ cur+=c; }
  template<class T, class=typename std::enable_if<std::is_integral<T>::value>::type>
  void print(T v){ cur+=std::to_string((long long)v); }
  void println(const char*s){ cur+=s; g_tx.push_back(cur); cur.clear(); }
  template<class T, class=typename std::enable_if<std::is_integral<T>::value>::type>
  void println(T v){ cur+=std::to_string((long long)v); g_tx.push_back(cur); cur.clear(); }
} Serial;

#include "sketch.inc"

// ---- test driver ----------------------------------------------------------
static void advance(uint32_t ms){ for(uint32_t i=0;i<ms;i++){ g_now++; loop(); } }
static void press(uint32_t holdMs){ g_firstNote=0;   // new chime starts here
                                    g_pinState[BUTTON_PIN]=LOW; advance(holdMs);
                                    g_pinState[BUTTON_PIN]=HIGH; advance(60); }
static void bouncyPress(){
  // 6 ms of contact chatter, then a clean hold -- must still count as ONE press
  for(int i=0;i<6;i++){ g_pinState[BUTTON_PIN]= (i%2)?HIGH:LOW; advance(1); }
  g_pinState[BUTTON_PIN]=LOW; advance(200);
  for(int i=0;i<4;i++){ g_pinState[BUTTON_PIN]= (i%2)?LOW:HIGH; advance(1); }
  g_pinState[BUTTON_PIN]=HIGH; advance(60);
}
static int countTx(const char*prefix){
  int n=0; for(auto&l:g_tx) if(l.rfind(prefix,0)==0) n++; return n;
}
static void dumpTx(const char*label){
  printf("  [%s] ", label);
  for(auto&l:g_tx) printf("<%s> ", l.c_str());
  printf("\n");
}
static int failures=0;
static void check(const char*what,bool ok){
  printf("  %s %s\n", ok?"PASS":"FAIL", what); if(!ok) failures++;
}

int main(){
  for(int i=0;i<20;i++) g_pinState[i]=HIGH;
  setup();
  advance(400);          // clear STARTUP_IGNORE_MS before the first press
  g_tx.clear();

  printf("\nTEST 1: single clean press fires one alert\n");
  press(200);
  check("EV PRESS emitted once", countTx("EV PRESS")==1);
  check("chime is playing",      mode==ALERTING);
  check("opened on first note",  g_firstNote==CHIME[0].hz);
  check("LED lit during alert",  g_ledLevel==LED_LEVEL);
  { uint32_t t=600; for(uint8_t i=0;i<CHIME_LEN;i++) t+=CHIME[i].ms; advance(t); }
  check("EV DONE when tune ends",     countTx("EV DONE")==1);
  check("buzzer silent after",   g_toneHz==0);
  check("LED off after",         g_ledLevel==0);
  dumpTx("tx");

  /* Derive what to expect from CHIME[] itself rather than hardcoding a count,
     so changing the tune does not silently invalidate this test.

     Count RUNS of consecutive sounding steps, not notes. A tune of separate
     notes has one run each; a glissando (a slide with no silence between its
     steps) is a single run even though it is many steps. Either way the
     buzzer rises once and falls once per run, which is what the edge counter
     below actually observes. */
  { int runs = 0, sounding = 0; uint32_t total = 0;
    for (uint8_t i = 0; i < CHIME_LEN; i++) {
      if (CHIME[i].hz != 0) {
        sounding++;
        if (i == 0 || CHIME[i-1].hz == 0) runs++;
      }
      total += CHIME[i].ms;
    }
    printf("\nTEST 2: chime plays the whole table (%d steps, %d runs, %lu ms)\n",
           sounding, runs, (unsigned long)total);
    g_tx.clear();
    advance(31000);                     // clear cooldown
    int transitions=0, last=0;
    g_firstNote=0;
    g_pinState[BUTTON_PIN]=LOW;
    for(int i=0;i<40;i++){ g_now++; loop(); }
    g_pinState[BUTTON_PIN]=HIGH;
    for(uint32_t i=0;i<total+600;i++){ g_now++; loop();
      if((g_toneHz!=0)!=(last!=0)){ transitions++; last=g_toneHz; } }
    check("one rise + one fall per run", transitions == runs*2);
    check("buzzer silent when finished", g_toneHz==0);
    check("tune actually has sound",     sounding > 0);
  }

  printf("\nTEST 3: a press while the bell is still ringing is ignored\n");
  g_tx.clear();
  advance(6000);                        // make sure we are idle
  press(200);                           // starts a ~4 s alert
  advance(900);                         // still ringing
  press(200);                           // impatient second press
  check("only one EV PRESS",     countTx("EV PRESS")==1);
  check("EV BUSY reported",      countTx("EV BUSY")==1);
  check("still only one alert",  g_toneHz!=0 || g_ledLevel==LED_LEVEL);
  advance(4200);
  dumpTx("tx");

  printf("\nTEST 4: the next press is accepted as soon as the bell stops\n");
  g_tx.clear();
  advance(1500);                        // confirm blinks, if any, finish
  press(200);
  check("EV PRESS emitted",      countTx("EV PRESS")==1);
  check("no EV COOLDOWN",        countTx("EV COOLDOWN")==0);
  check("chime is playing",      mode==ALERTING);
  check("opened on first note",  g_firstNote==CHIME[0].hz);
  advance(4300);

  printf("\nTEST 5: contact bounce counts as ONE press, not several\n");
  g_tx.clear();
  advance(31000);
  bouncyPress();
  check("exactly one EV PRESS",  countTx("EV PRESS")==1);
  advance(4200);
  dumpTx("tx");

  printf("\nTEST 6: loop() never blocks -- serial is read during the alert\n");
  g_tx.clear();
  advance(31000);
  g_pinState[BUTTON_PIN]=LOW; advance(40); g_pinState[BUTTON_PIN]=HIGH; advance(60);
  g_rx = "OK\n";                        // Python replies 1s into the 4s alert
  advance(900);
  check("OK consumed mid-alert", g_rx.empty());
  advance(4000);
  check("alert still completed", countTx("EV DONE")==1);
  advance(900);
  check("confirm blinks ran",    g_ledLevel==0);

  printf("\nTEST 9: button HELD at boot must not fire an alert\n");
  { // full reset with the button already down -- the reconnect scenario
    g_now = 0; g_tx.clear(); g_toneHz = 0; g_ledLevel = 0;
    mode = IDLE; pressCount = 0; cooldownStart = 0; everPressed = false;
    stepIndex = 0; pendingAck = 0;
    confirmLeft = 0; lineLen = 0;
    g_pinState[BUTTON_PIN] = LOW;          // held down as the board boots
    setup();
    g_tx.clear();
    advance(1500);
    check("no EV PRESS on boot",  countTx("EV PRESS")==0);
    check("buzzer stayed silent", g_toneHz==0);

    // releasing then pressing again IS a real press and must work
    g_pinState[BUTTON_PIN] = HIGH; advance(100);
    press(200);
    check("next real press fires", countTx("EV PRESS")==1);
    advance(4300);
  }

  printf("\nTEST 10: noise spike during the startup window is ignored\n");
  { g_now = 0; g_tx.clear(); g_toneHz = 0;
    mode = IDLE; pressCount = 0; cooldownStart = 0; everPressed = false;
    stepIndex = 0; pendingAck = 0;
    confirmLeft = 0; lineLen = 0;
    g_pinState[BUTTON_PIN] = HIGH;
    setup();
    g_tx.clear();
    for(int i=0;i<10;i++){ g_pinState[BUTTON_PIN]=(i%2)?HIGH:LOW; advance(8); }
    g_pinState[BUTTON_PIN]=HIGH;
    advance(400);
    check("no EV PRESS from noise", countTx("EV PRESS")==0);
    check("buzzer stayed silent",   g_toneHz==0);
  }

  printf("\nTEST 11: the bridge can set the lockout over serial\n");
  { g_now = 0; g_tx.clear(); g_toneHz = 0;
    mode = IDLE; pressCount = 0; cooldownStart = 0; everPressed = false;
    stepIndex = 0; pendingAck = 0; confirmLeft = 0;
    lineLen = 0; cooldownMs = COOLDOWN_MS;
    g_pinState[BUTTON_PIN] = HIGH;
    setup(); advance(400); g_tx.clear();

    check("ships with no lockout", cooldownMs == 0);

    g_rx = "CD 30\n"; advance(5);
    check("CD 30 acknowledged",   countTx("EV CD 30")==1);
    check("value applied",        cooldownMs == 30000UL);

    press(200); advance(4300);                 // one accepted press
    g_tx.clear();
    press(200); advance(50);                   // second, now inside the lockout
    check("second press rejected", countTx("EV PRESS")==0);
    check("EV COOLDOWN reported",  countTx("EV COOLDOWN")==1);

    g_rx = "CD 0\n"; advance(5);
    check("CD 0 acknowledged",     countTx("EV CD 0")==1);
    g_tx.clear();
    press(200); advance(50);
    check("press accepted again",  countTx("EV PRESS")==1);
    advance(4300);

    g_rx = "CD 9999\n"; advance(5);
    check("out-of-range clamped",  cooldownMs == 300000UL);
    g_rx = "CD 0\n"; advance(5);
  }

  printf("\nTEST 7: PING answered while idle\n");
  g_tx.clear();
  g_rx = "PING\n";
  advance(5);
  check("RDY replied",           countTx("RDY")==1);

  printf("\nTEST 8: unknown command ignored, no crash\n");
  g_tx.clear();
  g_rx = "GARBAGE_COMMAND_THAT_IS_LONGER_THAN_THE_BUFFER\n";
  advance(5);
  check("no output, survived",   g_tx.empty());

  printf("\n%s  (%d failure%s)\n", failures?"SOME TESTS FAILED":"ALL TESTS PASSED",
         failures, failures==1?"":"s");
  return failures?1:0;
}
