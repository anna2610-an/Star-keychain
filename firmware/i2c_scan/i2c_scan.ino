// Wiring check for the OLED, version 2. No serial needed.
//
// It first finds which GPIOs are really connected to the OLED: a powered OLED module pulls
// SDA and SCK up, so those pins still read HIGH with the chip's weak pull-down enabled.
// Then it tries every pair of those pins, both ways round, looking for the OLED.
//
// Blue LED (GPIO8) blink codes (N short blinks, pause, repeat):
//   1 = OLED found - it shows "OK" and which GPIOs it is on
//   2 = two or more pulled-up lines found, but the OLED does not answer
//   3 = only one pulled-up line found (one of SDA / SCK is not making contact)
//   4 = no pulled-up line found (OLED has no power: check GND and VDD)
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int CANDIDATES[] = {0, 1, 2, 3, 4, 5, 6, 7, 10, 20, 21};
const int N_CANDIDATES = sizeof(CANDIDATES) / sizeof(CANDIDATES[0]);
const int PIN_LED = 8;          // on-board LED, active LOW
const unsigned long BLINK_ON_MS = 180;
const unsigned long BLINK_OFF_MS = 250;
const unsigned long PAUSE_MS = 1600;

Adafruit_SSD1306 display(128, 64, &Wire, -1);

uint8_t findOled(int sda, int scl) {
  Wire.end();
  Wire.begin(sda, scl);
  Wire.setTimeOut(50);
  const uint8_t addrs[] = {0x3C, 0x3D};
  for (uint8_t addr : addrs) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) return addr;
  }
  return 0;
}

void blinkCode(int n) {
  for (int i = 0; i < n; i++) {
    digitalWrite(PIN_LED, LOW);
    delay(BLINK_ON_MS);
    digitalWrite(PIN_LED, HIGH);
    delay(BLINK_OFF_MS);
  }
  delay(PAUSE_MS);
}

void showOk(uint8_t addr, int sda, int scl) {
  display.begin(SSD1306_SWITCHCAPVCC, addr, true, false);
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  // A yellow/blue OLED has a yellow band on rows 0-15 with a dark gap under it, so text that
  // crosses row 16 looks cut in two: the heading stays in the band, the rest starts below it.
  display.setTextSize(2);
  display.setCursor(0, 0);
  display.println("OK");
  display.setTextSize(1);
  display.setCursor(0, 20);
  display.printf("SDA = GPIO%d\n", sda);
  display.printf("SCK = GPIO%d\n", scl);
  display.printf("addr 0x%02X\n", addr);
  display.display();
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);
}

void loop() {
  Wire.end();
  int pulled[N_CANDIDATES];
  int nPulled = 0;
  for (int i = 0; i < N_CANDIDATES; i++) {
    pinMode(CANDIDATES[i], INPUT_PULLDOWN);
  }
  delay(30);
  for (int i = 0; i < N_CANDIDATES; i++) {
    if (digitalRead(CANDIDATES[i]) == HIGH) {
      pulled[nPulled++] = CANDIDATES[i];
    }
  }
  for (int i = 0; i < N_CANDIDATES; i++) {
    pinMode(CANDIDATES[i], INPUT);
  }

  for (int a = 0; a < nPulled; a++) {
    for (int b = 0; b < nPulled; b++) {
      if (a == b) continue;
      uint8_t addr = findOled(pulled[a], pulled[b]);
      if (addr) {
        showOk(addr, pulled[a], pulled[b]);
        blinkCode(1);
        return;
      }
    }
  }
  Wire.end();
  if (nPulled >= 2) {
    blinkCode(2);
  } else if (nPulled == 1) {
    blinkCode(3);
  } else {
    blinkCode(4);
  }
}
