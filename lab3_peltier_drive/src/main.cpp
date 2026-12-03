#include <Arduino.h>

// Peltier drive through the Lab 2 H-bridge. Near-DC: one gate pin carries PWM, the other stays LOW.
// Direction A: GPIO 6 active (Q2+Q3, current R -> L).  Direction B: GPIO 7 active (Q1+Q4, L -> R).
// Which direction heats vs cools depends on how the Peltier leads are wired; find out with the IR camera.
//
// Commands (newline-terminated): a / b  direction, p<0-100> PWM duty, o off, t<sec> idle auto-off, r<sec> timed run (100% for N s, then off), s status
// R<ohms> sets the fixed resistor value, k0/k1 sets which side the thermistor is on (k0: thermistor to GND).
// m<ms> thermistor stream interval (m0 = off), lines are "T,<ms>,<mV>,<ohm>,<degC>".
// Thermistor divider: 3V3 -> 10k fixed -> GPIO0 -> NTC 10k (B=3380) -> GND.
// Boots OFF. Voltage is set by the bench supply (Peltier CP0734-238: Vmax 0.5 V, Imax 0.7 A; start at 0.1 V).
const int PIN_A = 6;
const int PIN_B = 7;
const int CH_A = 0, CH_B = 1;
const int PWM_HZ = 20000;
const int PWM_BITS = 8;
const unsigned long DIR_SWAP_MS = 50;  // both off between direction changes

const int PIN_T = 0;                  // thermistor divider node (ADC1)
const float R_0 = 10000.0f, T_0 = 298.15f, B_VAL = 3380.0f;
float rFixed = 10000.0f;     // fixed resistor in the divider, set with R<ohms>
bool thermHigh = false;      // false: 3V3-Rf-node-NTC-GND. true: 3V3-NTC-node-Rf-GND (set with k1)
unsigned long streamMs = 500, lastStreamMs = 0;

float readMilliVolts() {
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogReadMilliVolts(PIN_T);
  return sum / 16.0f;
}

void streamTemp() {
  float mv = readMilliVolts();
  if (mv <= 1 || mv >= 2850) {  // open or shorted divider
    Serial.printf("T,%lu,%.0f,nan,nan\n", millis(), mv);
    return;
  }
  float rt = thermHigh ? rFixed * (3300.0f - mv) / mv : rFixed * mv / (3300.0f - mv);
  float tc = 1.0f / (1.0f / T_0 + logf(rt / R_0) / B_VAL) - 273.15f;
  Serial.printf("T,%lu,%.0f,%.0f,%.2f\n", millis(), mv, rt, tc);
}

char dir = 'a';
float dutyPct = 0;
unsigned long autoOffMs = 120000;
unsigned long lastCmdMs = 0;
unsigned long runUntilMs = 0;  // 0 = no timed run active

void apply() {
  int v = (int)(dutyPct / 100.0f * ((1 << PWM_BITS) - 1) + 0.5f);
  ledcWrite(CH_A, dir == 'a' ? v : 0);
  ledcWrite(CH_B, dir == 'b' ? v : 0);
}

void off() {
  runUntilMs = 0;
  dutyPct = 0;
  apply();
}

void status() {
  Serial.printf("dir=%c duty=%.0f%% autoOff=%lus Rf=%.0f therm=%s\n", dir, dutyPct, autoOffMs / 1000, rFixed, thermHigh ? "3V3side" : "GNDside");
}

void handle(String line) {
  line.trim();
  if (!line.length()) return;
  char c = line.charAt(0);
  float val = line.substring(1).toFloat();
  lastCmdMs = millis();
  switch (c) {
    case 'a':
    case 'b':
      if (c != dir) {
        float keep = dutyPct;
        off();
        delay(DIR_SWAP_MS);
        dir = c;
        dutyPct = keep;
        apply();
      }
      break;
    case 'p': dutyPct = constrain(val, 0.0f, 100.0f); apply(); break;
    case 'o': off(); break;
    case 't': if (val > 0) autoOffMs = (unsigned long)(val * 1000); break;
    case 'r':
      if (val > 0) {
        dutyPct = 100;
        apply();
        runUntilMs = millis() + (unsigned long)(val * 1000);
        Serial.printf("run %.1f s\n", val);
      }
      break;
    case 'm': streamMs = (unsigned long)val; break;
    case 'R': if (val >= 100) rFixed = val; break;
    case 'k': thermHigh = (val != 0); break;
    case 's': break;
    default:
      Serial.println("? a b p<0-100> o t<sec> r<sec> m<ms> R<ohms> k<0|1> s");
      return;
  }
  status();
}

void setup() {
  Serial.begin(115200);
  analogSetPinAttenuation(PIN_T, ADC_11db);
  ledcSetup(CH_A, PWM_HZ, PWM_BITS);
  ledcSetup(CH_B, PWM_HZ, PWM_BITS);
  ledcAttachPin(PIN_A, CH_A);
  ledcAttachPin(PIN_B, CH_B);
  off();
  delay(200);
  Serial.println("Peltier drive. Commands: a b p<0-100> o t<sec> s");
  status();
  lastCmdMs = millis();
}

void loop() {
  if (streamMs && millis() - lastStreamMs >= streamMs) {
    lastStreamMs = millis();
    streamTemp();
  }
  if (Serial.available()) handle(Serial.readStringUntil('\n'));
  if (runUntilMs && (long)(millis() - runUntilMs) >= 0) {
    off();
    Serial.println("run done");
    status();
  }
  if (dutyPct > 0 && millis() - lastCmdMs > autoOffMs) {
    off();
    Serial.println("auto-off (no command)");
    status();
  }
}
