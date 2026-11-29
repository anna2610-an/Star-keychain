// Pin map for the ESP32-C3 super mini, matching WIRES in model.py.
#pragma once

#define PIN_I2C_SDA 5   // OLED SDA, MPU6050 SDA
#define PIN_I2C_SCL 4   // OLED SCK/SCL, MPU6050 SCL
#define PIN_TOUCH   3   // TTP223 OUT (HIGH while touched)
#define PIN_LED     2   // WS2812B DIN (mood light)
