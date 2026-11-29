"""Smart key fob - five-pointed star case, the OLED is the face.

What it is
    A keychain smart key (ESP32-C3, BLE/WiFi) in a star-shaped case. The 0.96" OLED looks out
    of a window in the middle of the lid and is the star's "face". A capacitive touch pad under
    the "forehead" senses petting, an MPU6050 senses shaking (dizzy face).

Envelope
    Compact, chubby star: tips on a 76 mm circle (about 69 x 67 mm), 23.4 mm thick. The user
    asked for about 60 mm if possible; this is as small as the owned parts allow with the
    touch pad on the face: the middle is a stack battery-over-boards-under-screen, the notch
    radius is set by the battery, the OLED board and the charger + MCU column, and the top
    arm must still hold the touch pad and the keyring hole.

Printed parts
    base  - star tub: 2 mm wall, 1.6 mm floor, battery cradle, MCU deck, 4 screw posts,
            solid top tip with the keyring hole, USB-C opening in the bottom notch.
    lid   - 2 mm star plate with the screen window and the mood-light hole,
            screwed down on the 4 posts.

Layout (tip with keyring points +Y)
    floor level : charger (USB-C facing the bottom notch, -Y); above it toward the top arm,
                  the MPU6050 flat on the floor.
    deck        : ESP32-C3 mini lying across, on a bridged deck over the MPU6050.
    middle      : LiPo battery in the cradle, above all the boards.
    top         : OLED resting on the cradle's top posts (and on the battery through foam),
                  glass nested in the lid window. Touch pad taped under the lid above the
                  screen (it must touch the lid to sense a finger through 2 mm of plastic),
                  butted against the top edge of the OLED board.

Joints
    lid on base: 4 x M3x16 cap screws from the BACK, heads sunk in counterbores in the base
    underside, up through the posts into M3 nuts captive in side slots in the lid bosses.
    Nothing shows on the face. No moving joints.

Bought hardware (envelopes are assumptions - measure yours before printing)
    oled     0.96" SSD1306 I2C (GM009605 v4.3), PCB 27.3 x 27.8, glass 26.7 x 19.3,
             4 corner holes, 4-pin header GND VDD SCK SDA on the top edge, pins out the back
    mcu      ESP32-C3 super mini, 22.5 x 18 x 4.5
    charger  Type-C charge + 5 V boost module, 26 x 18 x 8, USB-C on a short edge
    battery  1S LiPo ~600 mAh, 30 x 25 x 6
    imu      MPU6050 GY-521, 21 x 16 x 3 (no pin header)
    touch    TTP223 capacitive touch module, 14.5 x 10.5 x 2
    led      WS2812B RGB LED module (assumed; 10 x 9.5 x 3), taped under the lid below the
             screen, shining through a 4 mm hole: its colour follows the emotion
    4 x M3x16 screw, 4 x M3 nut

Assembly order
    MPU6050 (drop in the top arm, slide under the deck), charger, ESP32-C3 on the deck,
    battery, 2 mm foam pad, OLED, lid with the touch pad.

Assumptions
    - The OLED keeps its factory pin header: the pins hang 8.5 mm behind the PCB in the gap
      above the battery's top edge. Solder the wires to the pin tips (a Dupont plug does not
      fit inside). The other modules are wired straight to their pads, no pin headers.
    - The MCU's own USB port is inside: flash it before closing (or open the 4 screws).
    - Wiring kinds: esp32_devkit stands in for the ESP32-C3 mini, usb_power_bank stands in
      for LiPo + charge/boost module (battery soldered to the module's B+/B-), button stands
      in for the TTP223 (really VCC/GND/OUT, output HIGH when touched).
    - I2C follows the user's real wiring: SDA = GPIO5, SCL/SCK = GPIO4.
"""

import math

import cadquery as cq
from cadsmith import Fit
from cadsmith.cadlib.components import nut, screw


class Params:
    # star
    tip_r = 38.0            # tips circle radius
    notch_r = 25.84         # concave corners radius (0.68 x tip_r: a chubby star)
    wall = 2.0
    floor = 1.6
    base_h = 21.4           # base height (lid sits on top)
    lid_t = 2.0
    corner_r = 3.0          # outline rounding
    edge_break = 0.6

    # charger module (on the floor, USB-C toward -Y)
    chg_l, chg_w, chg_h = 26.0, 18.0, 8.0
    chg_end_y = -23.3       # port end of the board
    usb_w, usb_h = 13.0, 7.0  # opening big enough for the plug overmold

    # MPU6050 flat on the floor above the charger, long side across
    imu_x, imu_y, imu_t = 21.0, 16.0, 3.0
    imu_y0 = 3.9

    # ESP32-C3 super mini lying across on a deck over the MPU6050
    mcu_x, mcu_y, mcu_h = 22.5, 18.0, 4.5
    mcu_y0 = 3.7
    deck_z0, deck_z1 = 4.8, 6.4
    deck_half_x = 12.1
    deck_y0, deck_y1 = 3.5, 10.5   # short deck: the MPU6050 slides in under it from +Y

    # battery
    bat_x, bat_y, bat_h = 30.0, 25.0, 6.0
    bat_clear = 0.3
    bat_cy = -2.6           # battery sits low to leave room for the OLED pin header
    rail_z = 11.2           # battery rests here (above the boards)

    # OLED
    pcb_x, pcb_y, pcb_t = 27.3, 27.8, 1.6
    glass_x, glass_y, glass_t = 26.7, 19.3, 1.5
    glass_off_y = -0.3      # glass centre on the PCB
    oled_hole_d = 2.2
    oled_hole_x, oled_hole_y = 11.65, 11.9
    oled_notch_w, oled_notch_h = 14.0, 2.5   # flex cut-out in the bottom edge
    hdr_w, hdr_t, hdr_len = 10.2, 2.6, 8.5   # 4-pin header behind the PCB
    hdr_y = 12.3            # header row centre
    shelf_z = 19.6          # PCB underside
    window_clear = 0.3

    # cradle blocks (mirrored in X): battery rails, side fences and the OLED's top posts
    cradle_x_low = 9.6      # inner face beside the charger
    cradle_x_high = 11.6    # inner face beside the MCU
    cradle_x1 = 17.3
    cradle_y_low = -16.8    # stops short of the lower screw posts and lid bosses
    cradle_y = 15.6

    # touch pad under the lid
    touch_x, touch_y, touch_t = 14.5, 10.5, 2.0
    touch_y0 = 14.5

    # mood light: RGB LED module taped under the lid below the screen, shining out a hole
    led_x, led_y, led_t = 10.0, 9.0, 3.0
    led_cy = -18.8          # clear of the wall at the bottom notch
    led_hole_d = 4.0

    # lid screws
    screw_size = "M3"
    post_d = 10.4           # 1.7 mm of wall around the nut pocket
    post_dist = 27.8        # along the arm axis
    post_angles = (18.0, 162.0, 234.0, 306.0)
    screw_hole = 3.4
    screw_len = 16.0
    # screws go in from the back: heads sunk in the base underside, nuts captive in the lid
    # bosses, so the face of the star shows no fasteners
    head_cbore_d = 6.2      # screw head sinks into the base underside
    head_cbore_h = 3.2
    boss_h = 6.9            # lid boss hanging over each post (posts are this much shorter)
    nut_floor = 1.6         # boss material under the nut, which the nut pulls against
    nut_slot_h = 2.6        # side slot the nut slides into
    nut_slot_w = 5.8        # across flats + clearance
    nut_slot_len = 8.0      # slot runs this far toward the centre, out of the boss side

    # keyring
    tip_fill_y = 27.0       # top tip is solid above this
    ring_y = 31.0
    ring_d = 4.5


P = Params


def _star_points(scale=1.0):
    pts = []
    for k in range(10):
        rad = (P.tip_r if k % 2 == 0 else P.notch_r) * scale
        a = math.radians(90.0 + 36.0 * k)
        pts.append((rad * math.cos(a), rad * math.sin(a)))
    return pts


def _star_prism(height, scale=1.0, radius=0.0):
    s = cq.Workplane("XY").polyline(_star_points(scale)).close().extrude(height)
    if radius > 0:
        try:
            s = s.edges("|Z").fillet(radius)
        except Exception:
            s = s.edges("|Z").fillet(radius * 0.5)
    return s


def _inner_scale(offset=None):
    """Scale that offsets the star outline inward by `offset` (default: the wall thickness)."""
    if offset is None:
        offset = P.wall
    R, r = P.tip_r, P.notch_r
    edge = math.sqrt(R * R + r * r - 2 * R * r * math.cos(math.radians(36)))
    d = R * r * math.sin(math.radians(36)) / edge   # distance origin -> every edge
    return (d - offset) / d


def _post_points():
    return [(P.post_dist * math.cos(math.radians(a)), P.post_dist * math.sin(math.radians(a)))
            for a in P.post_angles]


def _box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def base():
    outer = _star_prism(P.base_h, radius=P.corner_r)
    try:
        outer = outer.faces("<Z").chamfer(P.edge_break)
    except Exception:
        pass

    cavity = _star_prism(P.base_h, scale=_inner_scale(), radius=1.5).translate((0, 0, P.floor))
    cavity = cavity.cut(_box(-30, 30, P.tip_fill_y, P.tip_r + 5, 0, P.base_h + 5))
    body = outer.cut(cavity)

    # cradle blocks: narrow gap beside the charger, wider gap beside the MCU
    split_y = P.mcu_y0 - 0.4
    for sx in (1, -1):
        x0, x1 = sorted((sx * P.cradle_x_low, sx * P.cradle_x1))
        body = body.union(_box(x0, x1, P.cradle_y_low, split_y, P.floor - 0.5, P.shelf_z))
        x0, x1 = sorted((sx * P.cradle_x_high, sx * P.cradle_x1))
        body = body.union(_box(x0, x1, split_y - 0.5, P.cradle_y, P.floor - 0.5, P.shelf_z))
    # MCU deck bridging between the two blocks, over the MPU6050
    body = body.union(_box(-P.deck_half_x, P.deck_half_x, P.deck_y0, P.deck_y1,
                           P.deck_z0, P.deck_z1))

    # battery pocket: leaves rails under the battery, fences beside it, posts above its top edge
    bx = P.bat_x / 2 + P.bat_clear
    by = P.bat_y / 2 + P.bat_clear
    body = body.cut(_box(-bx, bx, P.bat_cy - by, P.bat_cy + by, P.rail_z, P.base_h + 1))

    # screw posts
    for (x, y) in _post_points():
        body = body.union(cq.Workplane("XY").circle(P.post_d / 2).extrude(P.base_h - P.boss_h)
                          .translate((x, y, 0)))
    for (x, y) in _post_points():
        body = body.cut(cq.Workplane("XY").circle(P.screw_hole / 2).extrude(P.base_h + 2)
                        .translate((x, y, -1)))
        body = body.cut(cq.Workplane("XY").circle(P.head_cbore_d / 2).extrude(P.head_cbore_h + 1)
                        .translate((x, y, -1)))

    # USB-C opening through the bottom notch
    body = body.cut(_box(-P.usb_w / 2, P.usb_w / 2, -P.notch_r - 8, P.chg_end_y + 0.5,
                         P.floor, P.floor + P.usb_h))

    # keyring hole
    body = body.cut(cq.Workplane("XY").circle(P.ring_d / 2).extrude(P.base_h + 2)
                    .translate((0, P.ring_y, -1)))
    return body


def lid():
    plate = _star_prism(P.lid_t, radius=P.corner_r)
    try:
        plate = plate.faces(">Z").chamfer(P.edge_break)
    except Exception:
        pass

    # bosses over the posts carrying the captive nuts; the face of the lid stays unbroken
    # each boss is trimmed to stay 0.4 mm inside the base walls
    inside = _star_prism(P.boss_h + 2, scale=_inner_scale(P.wall + 0.4), radius=1.5).translate(
        (0, 0, -P.boss_h - 1))
    for (x, y) in _post_points():
        boss = (cq.Workplane("XY").circle(P.post_d / 2).extrude(P.boss_h + 0.5)
                .translate((x, y, -P.boss_h)))
        plate = plate.union(boss.intersect(inside))
    # nut slots: a hex seat on the screw axis plus a channel out of the boss side facing the
    # centre, so the nut slides in sideways before the lid goes on
    slot_z0 = -P.boss_h + P.nut_floor
    for (x, y), ang in zip(_post_points(), P.post_angles):
        seat = (cq.Workplane("XY").polygon(6, P.nut_slot_w / math.cos(math.radians(30)))
                .extrude(P.nut_slot_h))
        channel = (cq.Workplane("XY").box(P.nut_slot_len, P.nut_slot_w, P.nut_slot_h,
                                          centered=(False, True, False)))
        slot = (seat.union(channel).translate((0, 0, slot_z0))
                .rotate((0, 0, 0), (0, 0, 1), ang + 180.0).translate((x, y, 0)))
        plate = plate.cut(slot)

    wx = P.glass_x / 2 + P.window_clear
    wy = P.glass_y / 2 + P.window_clear
    plate = plate.cut(_box(-wx, wx, P.glass_off_y - wy, P.glass_off_y + wy, -1, P.lid_t + 1))
    for (x, y) in _post_points():
        # blind screw hole: stops 1 mm below the lid plate, nothing shows on the face
        plate = plate.cut(cq.Workplane("XY").circle(P.screw_hole / 2).extrude(P.boss_h)
                          .translate((x, y, -P.boss_h - 1)))
    # light hole for the mood LED
    plate = plate.cut(cq.Workplane("XY").circle(P.led_hole_d / 2).extrude(P.lid_t + 2)
                      .translate((0, P.led_cy, -1)))
    plate = plate.cut(cq.Workplane("XY").circle(P.ring_d / 2).extrude(P.lid_t + 2)
                      .translate((0, P.ring_y, -1)))
    return plate.translate((0, 0, P.base_h))


def oled():
    pcb = _box(-P.pcb_x / 2, P.pcb_x / 2, -P.pcb_y / 2, P.pcb_y / 2, 0, P.pcb_t)
    for sx in (1, -1):
        for sy in (1, -1):
            pcb = pcb.cut(cq.Workplane("XY").circle(P.oled_hole_d / 2).extrude(P.pcb_t + 2)
                          .translate((sx * P.oled_hole_x, sy * P.oled_hole_y, -1)))
    pcb = pcb.cut(_box(-P.oled_notch_w / 2, P.oled_notch_w / 2,
                       -P.pcb_y / 2 - 1, -P.pcb_y / 2 + P.oled_notch_h, -1, P.pcb_t + 1))
    glass = _box(-P.glass_x / 2, P.glass_x / 2,
                 P.glass_off_y - P.glass_y / 2, P.glass_off_y + P.glass_y / 2,
                 P.pcb_t - 0.5, P.pcb_t + P.glass_t)
    # factory pin header: GND VDD SCK SDA on the top edge, pins hanging behind the PCB
    header = _box(-P.hdr_w / 2, P.hdr_w / 2, P.hdr_y - P.hdr_t / 2, P.hdr_y + P.hdr_t / 2,
                  -P.hdr_len, 0.5)
    return pcb.union(glass).union(header).translate((0, 0, P.shelf_z))


def charger():
    y0 = P.chg_end_y
    pcb = _box(-P.chg_w / 2, P.chg_w / 2, y0, y0 + P.chg_l, 0, 1.6)
    usb = _box(-4.5, 4.5, y0, y0 + 7.5, 1.1, 1.6 + 3.2)
    parts_block = _box(-P.chg_w / 2 + 1, P.chg_w / 2 - 1, y0 + 8, y0 + P.chg_l - 1, 1.1, P.chg_h)
    return pcb.union(usb).union(parts_block).translate((0, 0, P.floor))


def mcu():
    y0 = P.mcu_y0
    hx = P.mcu_x / 2
    pcb = _box(-hx, hx, y0, y0 + P.mcu_y, 0, 1.2)
    usb = _box(hx - 7.5, hx, y0 + P.mcu_y / 2 - 4.5, y0 + P.mcu_y / 2 + 4.5, 0.7, P.mcu_h)
    chip = _box(-hx + 3, -hx + 12, y0 + 4, y0 + 14, 0.7, 3.0)
    return pcb.union(usb).union(chip).translate((0, 0, P.deck_z1))


def battery():
    return _box(-P.bat_x / 2, P.bat_x / 2, P.bat_cy - P.bat_y / 2, P.bat_cy + P.bat_y / 2,
                P.rail_z, P.rail_z + P.bat_h)


def imu():
    return _box(-P.imu_x / 2, P.imu_x / 2, P.imu_y0, P.imu_y0 + P.imu_y,
                P.floor, P.floor + P.imu_t)


def touch():
    return _box(-P.touch_x / 2, P.touch_x / 2, P.touch_y0, P.touch_y0 + P.touch_y,
                P.base_h - P.touch_t, P.base_h)


def led():
    return _box(-P.led_x / 2, P.led_x / 2, P.led_cy - P.led_y / 2, P.led_cy + P.led_y / 2,
                P.base_h - P.led_t, P.base_h)


def parts():
    out = {
        "base": base(),
        "lid": lid(),
        "oled": oled(),
        "mcu": mcu(),
        "charger": charger(),
        "battery": battery(),
        "imu": imu(),
        "touch": touch(),
        "led": led(),
    }
    nut_z = P.base_h - P.boss_h + P.nut_floor + 0.1
    for i, ((x, y), ang) in enumerate(zip(_post_points(), P.post_angles), start=1):
        # head down in the base underside, shank pointing up into the lid boss
        out[f"screw_{i}"] = (screw(P.screw_size, P.screw_len)
                             .rotate((0, 0, 0), (1, 0, 0), 180.0)
                             .translate((x, y, P.head_cbore_h)))
        out[f"nut_{i}"] = (nut(P.screw_size).rotate((0, 0, 0), (0, 0, 1), ang + 180.0)
                           .translate((x, y, nut_z)))
    return out


FITS = [Fit("lid", "base", min_clearance=0.0, seat="z")]
ORIENT = {"base": "-Z", "lid": "+Z"}
BOUGHT = {"oled", "mcu", "charger", "battery", "imu", "touch", "led",
          "screw_1", "screw_2", "screw_3", "screw_4",
          "nut_1", "nut_2", "nut_3", "nut_4"}

DEVICES = {
    "mcu": "esp32_devkit",          # nearest kind to the ESP32-C3 super mini
    "oled": "ssd1306",
    "imu": "mpu6050",
    "touch": "button",              # nearest kind to a TTP223 touch module
    "led": "SG90",                  # nearest kind to a WS2812B RGB LED: 5 V, GND, one signal
    "charger": "usb_power_bank",    # LiPo + Type-C charge/boost module = 5 V source
}
WIRES = [
    ("charger.+", "mcu.VIN", "led.V+"),
    ("charger.-", "mcu.GND", "oled.GND", "imu.GND", "touch.B", "led.GND"),
    ("mcu.GPIO2", "led.signal"),
    ("mcu.3V3", "oled.VCC", "imu.VCC"),
    ("mcu.GPIO5", "oled.SDA", "imu.SDA"),
    ("mcu.GPIO4", "oled.SCL", "imu.SCL"),
    ("mcu.GPIO3", "touch.A"),
]
