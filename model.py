"""Smart key fob - five-pointed star case, the OLED is the face.

What it is
    A keychain smart key (ESP32-C3, BLE/WiFi) in a star-shaped case. The 0.96" OLED looks out
    of a window in the middle of the lid and is the star's "face". A capacitive touch pad under
    the "forehead" senses petting, an MPU6050 senses shaking (dizzy face).

Envelope
    Star with tips on a 112 mm circle (about 107 x 101 mm), 20.8 mm thick plus screw heads.
    The size is set by the parts the user owns (battery + charger + MCU + OLED + 2 sensors).

Printed parts
    base  - star tub: 2 mm wall, 1.6 mm floor, battery cradle, sensor deck in the top arm,
            4 screw posts, solid top tip with the keyring hole, USB-C opening in the bottom notch.
    lid   - 2 mm star plate with the screen window and a locating frame for the touch pad,
            screwed down on the 4 posts.

Layout (tip with keyring points +Y)
    floor level : charger (USB-C facing the bottom notch, -Y) and behind it the ESP32-C3 mini,
                  both in a column on the centre line, held by double-sided tape.
    middle      : LiPo battery lying in the cradle above the boards; MPU6050 on a bridged deck
                  over the MCU, in the top arm.
    top         : OLED resting on the cradle's end posts, glass nested in the lid window.
                  Touch pad taped under the lid above the screen (it must touch the lid to
                  sense a finger through 2 mm of plastic), located by a frame on the lid.

Joints
    lid on base: 4 x M3x16 cap screws from the top, heads sunk flush in counterbores (the lid
    has a boss under each one), through the posts, into M3 nuts pushed up deep hex pockets
    in the underside. No moving joints.

Bought hardware (envelopes are assumptions - measure yours before printing)
    oled     0.96" SSD1306 I2C (GM009605 v4.3), PCB 27.3 x 27.8, glass 26.7 x 19.3,
             4 corner holes, 4-pin header GND VDD SCK SDA on the top edge, pins out the back
    mcu      ESP32-C3 super mini, 22.5 x 18 x 4.5
    charger  Type-C charge + 5 V boost module, 26 x 18 x 8, USB-C on a short edge
    battery  1S LiPo ~600 mAh, 30 x 25 x 6
    imu      MPU6050 GY-521, 21 x 16 x 3 (no pin header)
    touch    TTP223 capacitive touch module, 14.5 x 10.5 x 2
    4 x M3x16 screw, 4 x M3 nut

Assumptions
    - The OLED keeps its factory pin header: the pins hang 8.5 mm behind the PCB in a gap
      left between the battery and the sensor deck. Solder the wires to the pin tips (a
      Dupont plug does not fit inside). The other modules are wired straight to their pads.
    - The OLED's top edge rests on the cradle posts; its lower edge rests on the battery
      through a 1 mm foam pad, and the lid holds it down.
    - The MCU's own USB port is inside: flash it before closing (or open the 4 screws).
    - Wiring kinds: esp32_devkit stands in for the ESP32-C3 mini, usb_power_bank stands in
      for LiPo + charge/boost module (battery soldered to the module's B+/B-), button stands
      in for the TTP223 (really VCC/GND/OUT, output HIGH when touched).
"""

import math

import cadquery as cq
from cadsmith import Fit
from cadsmith.cadlib.components import nut, screw


class Params:
    # star
    tip_r = 56.0            # tips circle radius
    notch_r = 30.0          # concave corners radius
    wall = 2.0
    floor = 1.6
    base_h = 18.8           # base height (lid sits on top)
    lid_t = 2.0
    corner_r = 3.0          # outline rounding
    edge_break = 0.6

    # charger module (on the floor, USB-C toward -Y)
    chg_l, chg_w, chg_h = 26.0, 18.0, 8.0
    chg_end_y = -27.3       # port end of the board
    usb_w, usb_h = 13.0, 7.0  # opening big enough for the plug overmold

    # ESP32-C3 super mini (on the floor behind the charger)
    mcu_l, mcu_w, mcu_h = 22.5, 18.0, 4.5
    board_gap = 1.0

    # battery
    bat_x, bat_y, bat_h = 30.0, 25.0, 6.0
    bat_clear = 0.3
    bat_cy = -2.6           # battery sits low to leave room for the OLED pin header
    rail_z = 10.0           # battery rests here (above the boards)

    # OLED
    pcb_x, pcb_y, pcb_t = 27.3, 27.8, 1.6
    glass_x, glass_y, glass_t = 26.7, 19.3, 1.5
    glass_off_y = -0.3      # glass centre on the PCB
    oled_hole_d = 2.2
    oled_hole_x, oled_hole_y = 11.65, 11.9
    oled_notch_w, oled_notch_h = 14.0, 2.5   # flex cut-out in the bottom edge
    hdr_w, hdr_t, hdr_len = 10.2, 2.6, 8.5   # 4-pin header behind the PCB
    hdr_y = 12.3            # header row centre
    shelf_z = 17.0          # PCB underside
    window_clear = 0.3

    # cradle blocks (mirrored in X)
    cradle_x0, cradle_x1 = 9.6, 17.3
    cradle_y = 15.6         # top end of the cradle blocks
    cradle_y_low = -18.2    # bottom end

    # sensor deck over the MCU (top arm) + MPU6050
    deck_z0, deck_z1 = 7.0, 8.6
    deck_half_x = 10.1
    deck_y0 = 13.9
    pillar_x1 = 12.5
    pillar_y1 = 24.0
    imu_x, imu_y, imu_t = 16.0, 21.0, 3.0
    imu_y0 = 14.2

    # touch pad under the lid
    touch_x, touch_y, touch_t = 14.5, 10.5, 2.0
    touch_y0 = 16.5
    frame_wall = 1.2
    frame_h = 1.2
    frame_clear = 0.3

    # lid screws
    screw_size = "M3"
    post_d = 10.4           # 1.7 mm of wall around the nut pocket
    post_dist = 36.0        # along the arm axis
    post_angles = (18.0, 162.0, 234.0, 306.0)
    screw_hole = 3.4
    screw_len = 16.0
    nut_pocket_d = 6.9      # hex, across corners
    nut_pocket_h = 5.7      # deep pocket: the nut is pushed up to its end
    nut_z = 3.1             # nut underside
    boss_h = 3.0            # lid boss hanging under each screw (posts are this much shorter)
    cbore_d = 6.2           # screw head sinks into the lid
    cbore_h = 3.2

    # keyring
    tip_fill_y = 37.0       # top tip is solid above this
    ring_y = 44.5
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


def _inner_scale():
    """Scale that offsets the star outline inward by the wall thickness."""
    R, r = P.tip_r, P.notch_r
    edge = math.sqrt(R * R + r * r - 2 * R * r * math.cos(math.radians(36)))
    d = R * r * math.sin(math.radians(36)) / edge   # distance origin -> every edge
    return (d - P.wall) / d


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

    # battery cradle + OLED shelf, one block each side of the board column
    for sx in (1, -1):
        x0, x1 = sorted((sx * P.cradle_x0, sx * P.cradle_x1))
        body = body.union(_box(x0, x1, P.cradle_y_low, P.cradle_y, P.floor - 0.5, P.shelf_z))
        # pillars carrying the sensor deck
        x0, x1 = sorted((sx * P.cradle_x0, sx * P.pillar_x1))
        body = body.union(_box(x0, x1, P.cradle_y - 0.5, P.pillar_y1, P.floor - 0.5, P.deck_z1))
    # sensor deck bridging over the MCU, running back into the solid tip
    body = body.union(_box(-P.deck_half_x, P.deck_half_x, P.deck_y0, P.tip_fill_y + 0.5,
                           P.deck_z0, P.deck_z1))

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
        body = body.cut(cq.Workplane("XY").polygon(6, P.nut_pocket_d).extrude(P.nut_pocket_h + 1)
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

    # locating frame for the touch pad, hanging under the lid
    ix = P.touch_x / 2 + P.frame_clear
    iy0 = P.touch_y0 - P.frame_clear
    iy1 = P.touch_y0 + P.touch_y + P.frame_clear
    fw = P.frame_wall
    frame = _box(-ix - fw, ix + fw, iy0 - fw, iy1 + fw, -P.frame_h, 0.5)
    frame = frame.cut(_box(-ix, ix, iy0, iy1, -P.frame_h - 1, 0))
    plate = plate.union(frame)

    # bosses under the screws so the heads can sit in counterbores, flush with the face
    for (x, y) in _post_points():
        plate = plate.union(cq.Workplane("XY").circle(P.post_d / 2).extrude(P.boss_h + 0.5)
                            .translate((x, y, -P.boss_h)))
    for (x, y) in _post_points():
        plate = plate.cut(cq.Workplane("XY").circle(P.cbore_d / 2).extrude(P.cbore_h + 1)
                          .translate((x, y, P.lid_t - P.cbore_h)))

    wx = P.glass_x / 2 + P.window_clear
    wy = P.glass_y / 2 + P.window_clear
    plate = plate.cut(_box(-wx, wx, P.glass_off_y - wy, P.glass_off_y + wy, -1, P.lid_t + 1))
    for (x, y) in _post_points():
        plate = plate.cut(cq.Workplane("XY").circle(P.screw_hole / 2).extrude(P.lid_t + P.boss_h + 2)
                          .translate((x, y, -P.boss_h - 1)))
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
    y0 = P.chg_end_y + P.chg_l + P.board_gap
    pcb = _box(-P.mcu_w / 2, P.mcu_w / 2, y0, y0 + P.mcu_l, 0, 1.2)
    usb = _box(-4.5, 4.5, y0 + P.mcu_l - 7.5, y0 + P.mcu_l, 0.7, P.mcu_h)
    chip = _box(-5, 5, y0 + 3, y0 + 12, 0.7, 3.0)
    return pcb.union(usb).union(chip).translate((0, 0, P.floor))


def battery():
    return _box(-P.bat_x / 2, P.bat_x / 2, P.bat_cy - P.bat_y / 2, P.bat_cy + P.bat_y / 2,
                P.rail_z, P.rail_z + P.bat_h)


def imu():
    return _box(-P.imu_x / 2, P.imu_x / 2, P.imu_y0, P.imu_y0 + P.imu_y,
                P.deck_z1, P.deck_z1 + P.imu_t)


def touch():
    return _box(-P.touch_x / 2, P.touch_x / 2, P.touch_y0, P.touch_y0 + P.touch_y,
                P.base_h - P.touch_t, P.base_h)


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
    }
    for i, (x, y) in enumerate(_post_points(), start=1):
        out[f"screw_{i}"] = screw(P.screw_size, P.screw_len).translate(
            (x, y, P.base_h + P.lid_t - P.cbore_h))
        out[f"nut_{i}"] = nut(P.screw_size).translate((x, y, P.nut_z))
    return out


FITS = [Fit("lid", "base", min_clearance=0.0, seat="z")]
ORIENT = {"base": "-Z", "lid": "+Z"}
BOUGHT = {"oled", "mcu", "charger", "battery", "imu", "touch",
          "screw_1", "screw_2", "screw_3", "screw_4",
          "nut_1", "nut_2", "nut_3", "nut_4"}

DEVICES = {
    "mcu": "esp32_devkit",          # nearest kind to the ESP32-C3 super mini
    "oled": "ssd1306",
    "imu": "mpu6050",
    "touch": "button",              # nearest kind to a TTP223 touch module
    "charger": "usb_power_bank",    # LiPo + Type-C charge/boost module = 5 V source
}
WIRES = [
    ("charger.+", "mcu.VIN"),
    ("charger.-", "mcu.GND", "oled.GND", "imu.GND", "touch.B"),
    ("mcu.3V3", "oled.VCC", "imu.VCC"),
    ("mcu.GPIO4", "oled.SDA", "imu.SDA"),
    ("mcu.GPIO5", "oled.SCL", "imu.SCL"),
    ("mcu.GPIO3", "touch.A"),
]
