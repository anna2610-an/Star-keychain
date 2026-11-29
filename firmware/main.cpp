// Star smart key - the OLED is the face.
//
// Left alone, the face walks through all seven emotions, one minute each:
//   NEUTRAL -> HAPPY -> LOVE -> ANGRY -> DIZZY -> SAD -> CRY -> ...
// The sensors interrupt that cycle:
//   LOVE    : petting (hand resting on / stroking the forehead touch pad)
//   HAPPY   : a short tap, and for a while after being petted
//   ANGRY   : poked many times in a row
//   DIZZY   : shaken (MPU6050), keeps spinning for a while
// It also runs with no sensors connected: then only the cycle shows.
//
// A WS2812B RGB LED on PIN_LED glows in the colour of the current emotion:
//   neutral white, happy yellow, love pink, angry red, dizzy purple, sad blue, cry cyan.
// It is driven with rgbLedWrite() from the ESP32 Arduino core 3.x and newer
// (on core 2.x the same function is called neopixelWrite()).
//
// The touch pad is a TTP223: its OUT pin is HIGH while touched.

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include "pins.h"

// ---- display ----
const int SCREEN_W = 128;
const int SCREEN_H = 64;
const uint8_t OLED_ADDR = 0x3C;
const int EYE_LEFT_X = 40;
const int EYE_RIGHT_X = 88;
const int EYE_Y = 30;   // keeps the eyes in the blue zone of a yellow/blue OLED (top 16 rows are yellow)
const int EYE_R = 12;
const int MOUTH_X = 64;
const int MOUTH_Y = 52;

// ---- timings (ms) ----
const unsigned long FRAME_MS = 40;
const unsigned long BLINK_EVERY_MS = 3200;
const unsigned long BLINK_LEN_MS = 160;
const unsigned long PET_MIN_MS = 350;        // touch held this long counts as petting
const unsigned long LOVE_HOLD_MS = 2000;     // stays in love after the hand leaves
const unsigned long HAPPY_HOLD_MS = 4000;    // happy after a tap / after love fades
const unsigned long POKE_WINDOW_MS = 2500;   // taps inside this window are counted as pokes
const int POKES_FOR_ANGRY = 5;
const unsigned long ANGRY_HOLD_MS = 4000;
const unsigned long DIZZY_HOLD_MS = 3000;    // stays dizzy after the shaking stops
const unsigned long MOOD_CYCLE_MS = 60000;   // each emotion shows this long when left alone

// ---- mood light (one WS2812B RGB LED on PIN_LED) ----
const uint8_t LED_BRIGHTNESS = 40;           // 0..255, kept low to save the battery
struct Rgb { uint8_t r, g, b; };
const Rgb COLOR_NEUTRAL = {255, 255, 255};   // white
const Rgb COLOR_HAPPY   = {255, 190, 0};     // yellow
const Rgb COLOR_SAD     = {0, 60, 255};      // blue
const Rgb COLOR_LOVE    = {255, 30, 120};    // pink
const Rgb COLOR_ANGRY   = {255, 0, 0};       // red
const Rgb COLOR_CRY     = {0, 200, 255};     // cyan
const Rgb COLOR_DIZZY   = {160, 0, 255};     // purple
const unsigned long LED_REFRESH_MS = 1000;   // re-send the colour this often

// ---- shake detection ----
const float GRAVITY = 9.81f;
const float SHAKE_THRESHOLD = 7.0f;          // m/s^2 away from 1 g counts as a shake
const int SHAKE_HITS_NEEDED = 4;             // hits inside the window to get dizzy
const unsigned long SHAKE_WINDOW_MS = 800;

Adafruit_SSD1306 display(SCREEN_W, SCREEN_H, &Wire, -1);
Adafruit_MPU6050 mpu;
bool imuOk = false;

enum Mood { NEUTRAL, HAPPY, SAD, LOVE, ANGRY, CRY, DIZZY };
Mood mood = NEUTRAL;

// order of the emotions shown when nothing is touching or shaking the key
const Mood MOOD_CYCLE[] = {NEUTRAL, HAPPY, LOVE, ANGRY, DIZZY, SAD, CRY};
const int MOOD_CYCLE_LEN = sizeof(MOOD_CYCLE) / sizeof(MOOD_CYCLE[0]);

unsigned long loveUntil = 0;
unsigned long happyUntil = 0;
unsigned long angryUntil = 0;
unsigned long dizzyUntil = 0;
unsigned long lastInteraction = 0;

bool wasTouched = false;
unsigned long touchStart = 0;
unsigned long pokeWindowStart = 0;
int pokeCount = 0;

unsigned long shakeWindowStart = 0;
int shakeHits = 0;
unsigned long lastFrame = 0;

// ---------- drawing helpers ----------

void thickLine(int x0, int y0, int x1, int y1) {
  for (int t = 0; t < 3; t++) {
    display.drawLine(x0, y0 + t, x1, y1 + t, SSD1306_WHITE);
  }
}

void drawHeart(int cx, int cy, int s) {
  display.fillCircle(cx - s / 2, cy, s / 2, SSD1306_WHITE);
  display.fillCircle(cx + s / 2, cy, s / 2, SSD1306_WHITE);
  display.fillTriangle(cx - s, cy + 1, cx + s, cy + 1, cx, cy + s + 2, SSD1306_WHITE);
}

// mouth as an arc: curve > 0 smiles, curve < 0 frowns
void drawMouth(int halfWidth, int curve) {
  for (int dx = -halfWidth; dx <= halfWidth; dx++) {
    float k = 1.0f - (float)(dx * dx) / (float)(halfWidth * halfWidth);
    int y = MOUTH_Y + (int)(curve * k) - curve / 2;
    display.drawPixel(MOUTH_X + dx, y, SSD1306_WHITE);
    display.drawPixel(MOUTH_X + dx, y + 1, SSD1306_WHITE);
  }
}

void drawRoundEye(int cx, bool closed) {
  if (closed) {
    display.fillRect(cx - EYE_R, EYE_Y - 1, EYE_R * 2, 3, SSD1306_WHITE);
  } else {
    display.fillCircle(cx, EYE_Y, EYE_R, SSD1306_WHITE);
    display.fillCircle(cx + 3, EYE_Y - 3, 4, SSD1306_BLACK);
  }
}

// ---------- faces ----------

void faceNeutral(unsigned long now) {
  bool closed = (now % BLINK_EVERY_MS) < BLINK_LEN_MS;
  drawRoundEye(EYE_LEFT_X, closed);
  drawRoundEye(EYE_RIGHT_X, closed);
  display.fillRect(MOUTH_X - 6, MOUTH_Y, 12, 2, SSD1306_WHITE);
}

void faceHappy(unsigned long now) {
  // "^ ^" eyes, bouncing a little
  int bob = ((now / 250) % 2) ? 1 : 0;
  for (int side = 0; side < 2; side++) {
    int cx = side ? EYE_RIGHT_X : EYE_LEFT_X;
    thickLine(cx - EYE_R, EYE_Y + 6 + bob, cx, EYE_Y - 6 + bob);
    thickLine(cx, EYE_Y - 6 + bob, cx + EYE_R, EYE_Y + 6 + bob);
  }
  drawMouth(14, 9);
}

void faceSad(unsigned long now) {
  // round eyes with drooping lids, looking down
  for (int side = 0; side < 2; side++) {
    int cx = side ? EYE_RIGHT_X : EYE_LEFT_X;
    display.fillCircle(cx, EYE_Y + 2, EYE_R - 2, SSD1306_WHITE);
    display.fillCircle(cx, EYE_Y + 6, 4, SSD1306_BLACK);
    // lid slopes down toward the outside
    int outer = side ? cx + EYE_R + 2 : cx - EYE_R - 2;
    int inner = side ? cx - EYE_R - 2 : cx + EYE_R + 2;
    display.fillTriangle(outer, EYE_Y - 12, inner, EYE_Y - 12, outer, EYE_Y + 2, SSD1306_BLACK);
    thickLine(inner, EYE_Y - 14, outer, EYE_Y - 8);
  }
  drawMouth(10, -6);
}

void faceLove(unsigned long now) {
  // heart eyes that pulse, small hearts floating up
  int pulse = ((now / 300) % 2) ? 11 : 9;
  drawHeart(EYE_LEFT_X, EYE_Y - 4, pulse);
  drawHeart(EYE_RIGHT_X, EYE_Y - 4, pulse);
  drawMouth(10, 7);
  int rise = (now / 60) % 20;
  drawHeart(10, 30 - rise, 4);
  drawHeart(118, 38 - rise, 4);
  drawHeart(64, 14 - rise / 2, 3);
}

void faceAngry(unsigned long now) {
  // slanted brows, narrowed eyes, shaking with rage
  int shake = ((now / 60) % 2) ? 1 : -1;
  for (int side = 0; side < 2; side++) {
    int cx = (side ? EYE_RIGHT_X : EYE_LEFT_X) + shake;
    int outer = side ? cx + EYE_R + 2 : cx - EYE_R - 2;
    int inner = side ? cx - EYE_R - 2 : cx + EYE_R + 2;
    display.fillCircle(cx, EYE_Y + 2, EYE_R - 2, SSD1306_WHITE);
    display.fillCircle(cx, EYE_Y + 3, 3, SSD1306_BLACK);
    // brow cuts the top of the eye, low at the nose side
    display.fillTriangle(outer, EYE_Y - 12, inner, EYE_Y - 12, inner, EYE_Y + 2, SSD1306_BLACK);
    thickLine(outer, EYE_Y - 12, inner, EYE_Y - 2);
  }
  // gritted mouth
  display.drawRect(MOUTH_X - 12 + shake, MOUTH_Y - 3, 24, 8, SSD1306_WHITE);
  for (int x = -8; x <= 8; x += 4) {
    display.drawLine(MOUTH_X + x + shake, MOUTH_Y - 3, MOUTH_X + x + shake, MOUTH_Y + 4,
                     SSD1306_WHITE);
  }
}

void faceCry(unsigned long now) {
  // squeezed-shut eyes with tears streaming down
  for (int side = 0; side < 2; side++) {
    int cx = side ? EYE_RIGHT_X : EYE_LEFT_X;
    int outer = side ? cx + EYE_R : cx - EYE_R;
    int inner = side ? cx - EYE_R : cx + EYE_R;
    thickLine(outer, EYE_Y - 5, inner, EYE_Y);
    thickLine(outer, EYE_Y + 5, inner, EYE_Y);
    // tear stream + falling drop
    display.fillRect(cx - 2, EYE_Y + 6, 4, SCREEN_H - EYE_Y - 6, SSD1306_WHITE);
    int drop = (now / 30 + side * 11) % 30;
    display.fillCircle(cx + (side ? 8 : -8), EYE_Y + 8 + drop, 3, SSD1306_WHITE);
  }
  // wailing open mouth
  int open = ((now / 200) % 2) ? 7 : 5;
  display.fillCircle(MOUTH_X, MOUTH_Y, open, SSD1306_WHITE);
  display.fillCircle(MOUTH_X, MOUTH_Y + 3, open - 3, SSD1306_BLACK);
}

void faceDizzy(unsigned long now) {
  // spinning spiral eyes, wobbly mouth
  float phase = now * 0.012f;
  for (int side = 0; side < 2; side++) {
    int cx = side ? EYE_RIGHT_X : EYE_LEFT_X;
    float dir = side ? -1.0f : 1.0f;
    float prevX = cx, prevY = EYE_Y;
    for (int i = 1; i <= 40; i++) {
      float a = dir * phase + i * 0.45f;
      float r = EYE_R * i / 40.0f;
      float x = cx + r * cosf(a);
      float y = EYE_Y + r * sinf(a);
      display.drawLine((int)prevX, (int)prevY, (int)x, (int)y, SSD1306_WHITE);
      prevX = x;
      prevY = y;
    }
  }
  for (int x = MOUTH_X - 14; x < MOUTH_X + 14; x++) {
    int y = MOUTH_Y + (int)(3 * sinf(x * 0.6f + now * 0.01f));
    display.drawPixel(x, y, SSD1306_WHITE);
    display.drawPixel(x, y + 1, SSD1306_WHITE);
  }
}

void drawFace(unsigned long now) {
  display.clearDisplay();
  switch (mood) {
    case HAPPY: faceHappy(now); break;
    case SAD:   faceSad(now);   break;
    case LOVE:  faceLove(now);  break;
    case ANGRY: faceAngry(now); break;
    case CRY:   faceCry(now);   break;
    case DIZZY: faceDizzy(now); break;
    default:    faceNeutral(now); break;
  }
  display.display();
}

// ---------- mood light ----------

Rgb moodColor(Mood m) {
  switch (m) {
    case HAPPY: return COLOR_HAPPY;
    case SAD:   return COLOR_SAD;
    case LOVE:  return COLOR_LOVE;
    case ANGRY: return COLOR_ANGRY;
    case CRY:   return COLOR_CRY;
    case DIZZY: return COLOR_DIZZY;
    default:    return COLOR_NEUTRAL;
  }
}

void updateLed(unsigned long now) {
  static Mood shown = NEUTRAL;
  static unsigned long lastSent = 0;
  static bool first = true;
  if (!first && shown == mood && now - lastSent < LED_REFRESH_MS) return;
  first = false;
  shown = mood;
  lastSent = now;
  Rgb c = moodColor(mood);
  rgbLedWrite(PIN_LED,
              (uint8_t)((uint16_t)c.r * LED_BRIGHTNESS / 255),
              (uint8_t)((uint16_t)c.g * LED_BRIGHTNESS / 255),
              (uint8_t)((uint16_t)c.b * LED_BRIGHTNESS / 255));
}

// ---------- sensors ----------

void readTouch(unsigned long now) {
  bool touched = digitalRead(PIN_TOUCH) == HIGH;
  if (touched) {
    lastInteraction = now;
    if (!wasTouched) {
      touchStart = now;
    }
    if (now - touchStart >= PET_MIN_MS) {
      // a resting / stroking hand: petting
      loveUntil = now + LOVE_HOLD_MS;
      happyUntil = loveUntil + HAPPY_HOLD_MS;
      pokeCount = 0;
    }
  } else if (wasTouched) {
    // released: a short touch is a tap (poke)
    if (now - touchStart < PET_MIN_MS) {
      if (now - pokeWindowStart > POKE_WINDOW_MS) {
        pokeWindowStart = now;
        pokeCount = 0;
      }
      pokeCount++;
      if (pokeCount >= POKES_FOR_ANGRY) {
        angryUntil = now + ANGRY_HOLD_MS;
        happyUntil = 0;
        pokeCount = 0;
      } else if (now >= angryUntil) {
        happyUntil = now + HAPPY_HOLD_MS;
      }
    }
  }
  wasTouched = touched;
}

void readShake(unsigned long now) {
  if (!imuOk) return;
  sensors_event_t a, g, t;
  mpu.getEvent(&a, &g, &t);
  float mag = sqrtf(a.acceleration.x * a.acceleration.x +
                    a.acceleration.y * a.acceleration.y +
                    a.acceleration.z * a.acceleration.z);
  if (now - shakeWindowStart > SHAKE_WINDOW_MS) {
    shakeWindowStart = now;
    shakeHits = 0;
  }
  if (fabsf(mag - GRAVITY) > SHAKE_THRESHOLD) {
    shakeHits++;
    if (shakeHits >= SHAKE_HITS_NEEDED) {
      dizzyUntil = now + DIZZY_HOLD_MS;
      lastInteraction = now;
    }
  }
}

Mood pickMood(unsigned long now) {
  // strongest reaction first
  if (now < dizzyUntil) return DIZZY;
  if (now < loveUntil) return LOVE;
  if (now < angryUntil) return ANGRY;
  if (now < happyUntil) return HAPPY;
  // nothing is reacting: walk through every emotion, one minute each
  return MOOD_CYCLE[(now / MOOD_CYCLE_MS) % MOOD_CYCLE_LEN];
}

void setup() {
  // pull-down so the pin reads "not touched" while the touch module is not connected yet
  pinMode(PIN_TOUCH, INPUT_PULLDOWN);
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  // periphBegin = false: keep the I2C pins chosen above instead of the board defaults
  display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR, true, false);
  display.clearDisplay();
  display.display();
  imuOk = mpu.begin();
  if (imuOk) {
    mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
    mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  }
  lastInteraction = millis();
}

void loop() {
  unsigned long now = millis();
  if (now - lastFrame < FRAME_MS) return;
  lastFrame = now;

  readTouch(now);
  readShake(now);
  mood = pickMood(now);
  drawFace(now);
  updateLed(now);
}
