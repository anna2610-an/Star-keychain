# Star Keychain

A 3D-printable smart keychain in the shape of a five-pointed star. A 0.96" OLED in the middle of
the lid is the star's face. It has seven emotions: it falls in love when you pet its forehead,
gets dizzy when you shake it, and can also be happy, angry, sad or crying.

![Star keychain: iso, front, right and top views](builds/v6/preview.png)

Overall size: about 100.8 x 96.2 x 20.8 mm.

## What is in the repo

| Path | What it is |
|---|---|
| `model.py` | Parametric CadQuery model (all dimensions in the `Params` class) |
| `firmware/main.cpp` | Arduino-framework firmware for the face effects |
| `firmware/star_key/` | The same firmware as an Arduino sketch with its `pins.h`, ready for `arduino-cli` |
| `firmware/i2c_scan/` | Wiring check: finds which GPIOs the OLED is on and reports by LED blinks and on the OLED |
| `builds/v6/` | Printable files: `base` and `lid` as STL / STEP, `plates.3mf`, and the preview image |

## Parts to buy

| Part | Assumed size (mm) |
|---|---|
| ESP32-C3 super mini | 22.5 x 18 x 4.5 |
| 0.96" SSD1306 OLED, I2C, 128x64 | PCB 27.3 x 27.8, glass 26.7 x 19.3 |
| Type-C LiPo charge + 5 V boost module | 26 x 18 x 8, USB-C on a short edge |
| 1S LiPo battery, about 600 mAh | 30 x 25 x 6 |
| MPU6050 (GY-521), no pin header | 21 x 16 x 3 |
| TTP223 capacitive touch module | 14.5 x 10.5 x 2 |
| 4 x M3x16 cap screw, 4 x M3 nut | |

These sizes are nominal. Measure your own modules and adjust `Params` in `model.py` before printing.

## Printed parts

| Part | Print orientation |
|---|---|
| `base` | Bottom face on the bed. The sensor deck over the MCU prints as a bridge. |
| `lid` | Top (outer) face on the bed. |

## Wiring

The OLED header reads GND, VDD, SCK, SDA. It can keep its factory pin header: solder the wires
to the pin tips, since a Dupont plug does not fit inside. Wire the other modules straight to
their pads.

| From | To |
|---|---|
| LiPo + / - | Charger B+ / B- |
| Charger 5V | ESP32-C3 5V |
| Charger GND | ESP32-C3 GND, OLED GND, MPU6050 GND, TTP223 GND |
| ESP32-C3 3V3 | OLED VDD (labelled VCC on some modules), MPU6050 VCC, TTP223 VCC |
| ESP32-C3 GPIO5 | OLED SDA, MPU6050 SDA |
| ESP32-C3 GPIO4 | OLED SCK (same as SCL), MPU6050 SCL |
| ESP32-C3 GPIO3 | TTP223 OUT |

## Assembly

1. Flash the ESP32-C3 first: its own USB port ends up inside the case.
2. Tape the charger to the floor with its USB-C port in the bottom notch, then slide the
   ESP32-C3 in behind it, under the sensor deck.
3. Tape the MPU6050 onto the deck in the top arm.
4. Lay the battery in the cradle above the boards.
5. Stick a 1 mm foam pad on the battery, then rest the OLED on the cradle posts, glass up,
   with its pin header dropping into the gap above the battery's top edge.
6. Tape the TTP223 inside the frame under the lid (it must touch the lid to sense a finger).
7. Push an M3 nut to the end of each hex pocket in the underside, close the lid and fit the
   four M3x16 screws. The heads sit flush in the lid.

## Firmware

`firmware/main.cpp` is built with PlatformIO (Arduino framework) and uses Adafruit SSD1306,
Adafruit GFX and Adafruit MPU6050. It expects an `include/pins.h` that defines `PIN_I2C_SDA`
(GPIO5), `PIN_I2C_SCL` (GPIO4) and `PIN_TOUCH` (GPIO3); the cadsmith build generates this file
together with the PlatformIO project.

The generated project targets a generic ESP32 devkit. Change the board in `platformio.ini`
to an ESP32-C3 board (for example `esp32-c3-devkitm-1`) before uploading.

![The seven faces on the 128x64 OLED](faces.svg)

Left alone, the face walks through all seven emotions, one minute each: neutral, happy, love,
angry, dizzy, sad, cry. This also works with no sensors connected. The sensors interrupt
the cycle:

| Emotion | Sensor trigger | Face |
|---|---|---|
| Neutral | - | Round eyes that blink |
| Love | Petting: hand resting on or stroking the forehead | Pulsing heart eyes, floating hearts |
| Happy | A short tap, and for 4 s after being petted | `^ ^` eyes and a smile |
| Angry | Poked 5 times within 2.5 s | Slanted brows, gritted teeth, shaking |
| Dizzy | Shaking | Spinning spiral eyes, held 3 s after the shaking stops |
| Sad | - | Drooping eyes and a frown |
| Cry | - | Shut eyes, streaming tears |

All timings and thresholds are named constants at the top of `main.cpp`.

The "smart key" function itself (for example BLE unlock) is not implemented yet.
