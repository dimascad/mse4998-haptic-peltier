#include <Arduino.h>

// Two gate-drive pins for the H-bridge. Photo shows jumpers on 6 and 7.
// Safe alternates: 4, 5. Avoid 2, 8, 9 (boot strapping) and 18, 19 (USB).
#ifndef PIN_A_NUM
#define PIN_A_NUM 6
#endif
const int PIN_A = PIN_A_NUM;
const int PIN_B = 7;
const unsigned int DEAD_TIME_US = 50;  // both off between swaps

// Live-tunable over Serial so a frequency/duty sweep doesn't need a reflash per point.
// Commands (newline-terminated): f<Hz> d<percent> p<ms> s (status) h (help)
//   f150   -> drive/toggle frequency = 150 Hz (the resonance search range: ~100-220 Hz)
//   d40    -> duty rate = 40% (fraction of each burst period the actuator is actively toggling)
//   p2000  -> burst period = 2000 ms (the on+off envelope duty rate is measured against)
float driveFreqHz = 150.0;
float dutyPercent = 100.0;
unsigned long burstPeriodMs = 2000;

bool state = false;
unsigned long burstStartMs = 0;

void printStatus() {
  Serial.printf("freq=%.1fHz duty=%.0f%% burstPeriod=%lums\n",
                driveFreqHz, dutyPercent, burstPeriodMs);
}

void printHelp() {
  Serial.println("Commands: f<Hz>  d<0-100>  p<ms>  s(status)  h(help)");
  Serial.println("Example sweep: f150 <enter>, feel it, f160 <enter>, feel it...");
}

void handleSerial() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;
  char cmd = line.charAt(0);
  float value = line.substring(1).toFloat();
  switch (cmd) {
    case 'f':
      if (value > 0) driveFreqHz = value;
      printStatus();
      break;
    case 'd':
      dutyPercent = constrain(value, 0.0f, 100.0f);
      printStatus();
      break;
    case 'p':
      if (value > 0) burstPeriodMs = (unsigned long)value;
      printStatus();
      break;
    case 's':
      printStatus();
      break;
    case 'h':
      printHelp();
      break;
    default:
      Serial.println("? unrecognized command, send 'h' for help");
  }
}

void bothLow() {
  digitalWrite(PIN_A, LOW);
  digitalWrite(PIN_B, LOW);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_A, OUTPUT);
  pinMode(PIN_B, OUTPUT);
  bothLow();
  delay(200);  // let USB-CDC settle before printing
  printHelp();
  printStatus();
  burstStartMs = millis();
}

void loop() {
  handleSerial();

  unsigned long elapsedInBurst = (millis() - burstStartMs) % burstPeriodMs;
  unsigned long onWindowMs = (unsigned long)(burstPeriodMs * (dutyPercent / 100.0f));

  if (elapsedInBurst >= onWindowMs) {
    // Idle portion of the duty-rate envelope: no signal to the bridge.
    bothLow();
    return;
  }

  // Active portion: toggle the bridge at driveFreqHz with break-before-make dead time.
  unsigned long halfPeriodUs = (unsigned long)(500000.0f / driveFreqHz);
  bothLow();
  delayMicroseconds(DEAD_TIME_US);
  digitalWrite(state ? PIN_A : PIN_B, HIGH);
  state = !state;
  if (halfPeriodUs > DEAD_TIME_US) {
    delayMicroseconds(halfPeriodUs - DEAD_TIME_US);
  }
}
