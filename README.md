# Star Keychain

A 3D-printable smart keychain in the shape of a chubby five-pointed star. A 0.96" OLED in the
middle of the lid is the star's face. It has seven emotions: it falls in love when you pet its
forehead, gets dizzy when you shake it, and can also be happy, angry, sad or crying. An RGB LED
under the screen glows in the colour of the current emotion.

![Star keychain: iso, front, right and top views](builds/v14/preview.png)

Overall size: 69.7 x 66.6 x 23.4 mm. No fasteners show on the face: the four screws go in from
the back.

## What is in the repo

| Path | What it is |
|---|---|
| `model.py` | Parametric CadQuery model (all dimensions in the `Params` class) |
| `firmware/main.cpp` | Arduino-framework firmware for the face and the mood light |
| `firmware/star_key/` | The same firmware as an Arduino sketch with its `pins.h`, ready for `arduino-cli` |
| `firmware/i2c_scan/` | Wiring check: finds which GPIOs the OLED is on and reports by LED blinks and on the OLED |
| `builds/v14/` | Printable files: `base` and `lid` as STL / STEP, `plates.3mf`, and the preview image |

## Parts to buy

| Part | Assumed size (mm) |
|---|---|
| ESP32-C3 super mini | 22.5 x 18 x 4.5 |
| 0.96" SSD1306 OLED, I2C, 128x64, 4-pin header GND VDD SCK SDA | PCB 27.3 x 27.8, glass 26.7 x 19.3 |
| Type-C LiPo charge + 5 V boost module | 26 x 18 x 8, USB-C on a short edge |
| 1S LiPo battery, about 600 mAh | 30 x 25 x 6 |
| MPU6050 (GY-521), no pin header | 21 x 16 x 3 |
| TTP223 capacitive touch module | 14.5 x 10.5 x 2 |
| WS2812B RGB LED module (one LED) | 10 x 9 x 3 |
| 4 x M3x16 cap screw, 4 x M3 nut | |

These sizes are nominal. Measure your own modules and adjust `Params` in `model.py` before printing.

## Printed parts

| Part | Print orientation |
|---|---|
| `base` | Bottom face on the bed. The MCU deck prints as a bridge. |
| `lid` | Top (outer) face on the bed. |

## Wiring

The OLED can keep its factory pin header: solder the wires to the pin tips, since a Dupont plug
does not fit inside. Wire the other modules straight to their pads.

| From | To |
|---|---|
| LiPo + / - | Charger B+ / B- |
| Charger 5V | ESP32-C3 5V, LED VCC |
| Charger GND | ESP32-C3 GND, OLED GND, MPU6050 GND, TTP223 GND, LED GND |
| ESP32-C3 3V3 | OLED VDD (labelled VCC on some modules), MPU6050 VCC, TTP223 VCC |
| ESP32-C3 GPIO5 | OLED SDA, MPU6050 SDA |
| ESP32-C3 GPIO4 | OLED SCK (same as SCL), MPU6050 SCL |
| ESP32-C3 GPIO3 | TTP223 OUT |
| ESP32-C3 GPIO2 | LED DIN |

## Assembly

1. Flash the ESP32-C3 first: its own USB port ends up inside the case.
2. Drop the MPU6050 into the top arm and slide it down under the deck; tape it to the floor.
3. Tape the charger to the floor with its USB-C port in the bottom notch.
4. Tape the ESP32-C3 onto the deck, lying across.
5. Lay the battery in the cradle above the boards and stick a 2 mm foam pad on it.
6. Rest the OLED on the two cradle posts, glass up, with its pin header dropping into the gap
   above the battery's top edge.
7. Tape the TTP223 under the lid above the screen window (it must touch the lid to sense a
   finger) and the LED under the lid over the light hole below the window.
8. Slide an M3 nut into the side slot of each of the four lid bosses.
9. Close the lid and fit the four M3x16 screws from the back. The heads sink into the base.

## Firmware

`firmware/main.cpp` uses Adafruit SSD1306, Adafruit GFX and Adafruit MPU6050, plus
`rgbLedWrite()` from the ESP32 Arduino core 3.x or newer for the LED. It expects a `pins.h`
defining `PIN_I2C_SDA` (GPIO5), `PIN_I2C_SCL` (GPIO4), `PIN_TOUCH` (GPIO3) and `PIN_LED` (GPIO2).

To build and upload with `arduino-cli`:

```bash
arduino-cli core install esp32:esp32 --additional-urls https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
arduino-cli lib install "Adafruit SSD1306" "Adafruit GFX Library" "Adafruit MPU6050"
arduino-cli compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc -u -p <port> firmware/star_key
```

![The seven faces on the 128x64 OLED](faces.svg)

Left alone, the face walks through all seven emotions, one minute each: neutral, happy, love,
angry, dizzy, sad, cry. This also works with no sensors connected. The sensors interrupt
the cycle:

| Emotion | Sensor trigger | Face | LED colour |
|---|---|---|---|
| Neutral | - | Round eyes that blink | White |
| Love | Petting: hand resting on or stroking the forehead | Pulsing heart eyes, floating hearts | Pink |
| Happy | A short tap, and for 4 s after being petted | `^ ^` eyes and a smile | Yellow |
| Angry | Poked 5 times within 2.5 s | Slanted brows, gritted teeth, shaking | Red |
| Dizzy | Shaking | Spinning spiral eyes, held 3 s after the shaking stops | Purple |
| Sad | - | Drooping eyes and a frown | Blue |
| Cry | - | Shut eyes, streaming tears | Cyan |

All timings, thresholds and colours are named constants at the top of `main.cpp`.

The "smart key" function itself (for example BLE unlock) is not implemented yet.
