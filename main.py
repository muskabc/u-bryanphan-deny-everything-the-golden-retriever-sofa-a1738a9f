#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded cushion, zero remorse.

Pure-stdlib procedural editorial cartoon. Drawn at 2x and box-downsampled
to exactly 1024x1024 for clean anti-aliased edges. Deterministic.
"""
import math
import os
import random
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS

# ---- palette -------------------------------------------------------------
INK    = (38, 44, 54)      # confident outline
WALL   = (247, 231, 199)
WALL_D = (238, 216, 176)
FLOOR  = (176, 116, 72)
FLOOR_D= (150, 94, 56)
TEAL   = (31, 111, 120)
TEAL_D = (22, 82, 92)
TEAL_L = (52, 140, 148)
CORAL  = (224, 84, 66)     # the exploded cushion
CORAL_D= (184, 58, 46)
GOLD   = (233, 168, 58)    # retriever
GOLD_D = (196, 126, 34)
GOLD_L = (246, 196, 96)
CREAM  = (252, 240, 214)
FLUFF  = (255, 253, 248)
FLUFF_S= (205, 216, 228)   # fluff shadow
PINK   = (238, 150, 140)
WHITE  = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, c):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0); x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(c) * n

    def fill(self, c):
        self.buf[:] = bytes(c) * (W * H)

    def ellipse(self, cx, cy, rx, ry, c, outline=None, ow=5):
        if outline is not None:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - dx), int(cx + dx), c)

    def circle(self, cx, cy, r, c, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, c, outline, ow)

    def rrect(self, x, y, w, h, r, c, outline=None, ow=5):
        if outline is not None:
            self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        # body spans + corner circles
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS), int((y + h) * SS)
        rr = int(r * SS)
        for yy in range(y0, y1 + 1):
            if yy < y0 + rr:
                dy = (y0 + rr - yy) / rr
                inset = rr - int(rr * math.sqrt(max(0.0, 1 - dy * dy)))
            elif yy > y1 - rr:
                dy = (yy - (y1 - rr)) / rr
                inset = rr - int(rr * math.sqrt(max(0.0, 1 - dy * dy)))
            else:
                inset = 0
            self.span(yy, x0 + inset, x1 - inset, c)

    def poly(self, pts, c, outline=None, ow=5):
        P = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in P]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(P)
            for i in range(n):
                x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(xs[i]), int(xs[i + 1]), c)
        if outline is not None:
            self.polyline(pts + [pts[0]], ow, outline)

    def line(self, p1, p2, width, c):
        x1, y1 = p1; x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, c)

    def polyline(self, pts, width, c):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, c)

    def bezier(self, p0, p1, p2, p3, width, c):
        pts = []
        for i in range(41):
            t = i / 40; u = 1 - t
            pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                        3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] +
                        3 * u * t * t * p2[1] + t**3 * p3[1]))
        self.polyline(pts, width, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        pts = []
        steps = max(8, int(abs(a1 - a0) * 30))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, c)


def fluff(cv, cx, cy, r, rng, shadow=True):
    """One cloud of cushion stuffing: shadow lobes, white lobes, inner curls."""
    lobes = [(0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
              (-0.3, -0.42, 0.62), (0.34, -0.4, 0.6), (0, 0.42, 0.72)]
    if shadow:
        for dx, dy, s in lobes:
            cv.circle(cx + dx * r, cy + dy * r + r * 0.14, r * s, FLUFF_S)
    for dx, dy, s in lobes:
        cv.circle(cx + dx * r, cy + dy * r, r * s, FLUFF)
    # soft inner curls so it reads as stuffing, not snowballs
    for _ in range(3):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.1, 0.5) * r
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        cv.arc(x, y, r * 0.22, r * 0.15, rng.uniform(0, 3), rng.uniform(3.4, 5.6),
               max(2.5, r * 0.07), FLUFF_S)


def draw():
    cv = Canvas()
    rng = random.Random(20261217)

    # ---- room ------------------------------------------------------------
    cv.fill(WALL)
    for x in range(0, 1024, 128):                     # faint wallpaper stripes
        cv.rrect(x, 0, 58, 760, 0, WALL_D)
    cv.rrect(0, 742, 1024, 282, 0, FLOOR)
    cv.line((0, 742), (1024, 742), 7, INK)
    for i, y in enumerate((800, 862, 930)):           # floor boards
        cv.line((0, y), (1024, y), 4, FLOOR_D)
    for x in (150, 430, 700, 920):
        cv.line((x, 800), (x - 40, 1024), 4, FLOOR_D)

    # crooked picture: the explosion knocked it askew
    cv.poly([(96, 96), (300, 72), (316, 248), (112, 274)], CREAM, INK, 6)
    cv.poly([(118, 116), (284, 96), (296, 232), (130, 254)], (168, 205, 214))
    # little bone portrait inside
    cv.line((168, 196), (240, 150), 20, WHITE)
    for bx, by in ((160, 184), (176, 208), (232, 138), (248, 162)):
        cv.circle(bx, by, 15, WHITE, INK, 3)
    cv.line((168, 196), (240, 150), 13, WHITE)

    # wall clock, hands at the moment of the crime
    cv.circle(856, 168, 72, WHITE, INK, 7)
    for a in range(12):
        t = a * math.pi / 6
        cv.line((856 + 56 * math.cos(t), 168 + 56 * math.sin(t)),
                (856 + 64 * math.cos(t), 168 + 64 * math.sin(t)), 5, INK)
    cv.line((856, 168), (856, 118), 8, INK)
    cv.line((856, 168), (894, 188), 8, INK)
    cv.circle(856, 168, 8, CORAL, INK, 3)

    # burst rays behind the dog's head: the moment, frozen
    for a in (-2.6, -2.2, -1.85, -1.3, -0.95, -0.55):
        x1 = 512 + 196 * math.cos(a); y1 = 340 + 196 * math.sin(a)
        x2 = 512 + 238 * math.cos(a); y2 = 340 + 238 * math.sin(a)
        cv.line((x1, y1), (x2, y2), 7, CORAL)

    # ---- sofa ------------------------------------------------------------
    cv.ellipse(512, 872, 440, 42, (120, 74, 44))                 # floor shadow
    cv.rrect(128, 352, 768, 330, 56, TEAL, INK, 7)               # backrest
    cv.rrect(150, 374, 330, 250, 42, TEAL_L, INK, 5)             # left back cushion
    cv.rrect(544, 374, 330, 250, 42, TEAL_L, INK, 5)             # right back cushion
    for bx in (315, 709):                                        # buttons
        for by in (440, 540):
            cv.circle(bx, by, 9, TEAL_D, INK, 3)
    cv.rrect(104, 648, 816, 168, 36, TEAL_D, INK, 7)             # seat base
    cv.rrect(104, 648, 816, 40, 18, TEAL, None)
    for lx in (168, 856):                                        # legs
        cv.poly([(lx - 16, 812), (lx + 16, 812), (lx + 10, 868), (lx - 10, 868)],
                (92, 58, 36), INK, 5)

    # ---- the exploded cushion: two torn coral halves ---------------------
    # left half, peeled open, jagged burst seam facing the dog
    cv.poly([(212, 636), (238, 540), (300, 512), (352, 548), (330, 586),
             (376, 600), (338, 632), (384, 652), (330, 676), (352, 706),
             (268, 716), (216, 692)], CORAL, INK, 6)
    cv.poly([(244, 626), (262, 566), (306, 546), (332, 572), (312, 600),
             (344, 616), (314, 640), (344, 660), (300, 682), (256, 676)],
            CORAL_D)
    # right half, mirror image
    cv.poly([(812, 636), (786, 540), (724, 512), (672, 548), (694, 586),
             (648, 600), (686, 632), (640, 652), (694, 676), (672, 706),
             (756, 716), (808, 692)], CORAL, INK, 6)
    cv.poly([(780, 626), (762, 566), (718, 546), (692, 572), (712, 600),
             (680, 616), (710, 640), (680, 660), (724, 682), (768, 676)],
            CORAL_D)
    # burst seams: pale stitching ripped apart, dangling threads
    for sx, sy, ex, ey in ((352, 548, 396, 520), (376, 600, 424, 596),
                           (384, 652, 428, 664), (672, 548, 628, 520),
                           (648, 600, 600, 596), (640, 652, 596, 664)):
        cv.bezier((sx, sy), ((sx + ex) / 2, sy - 26), ((sx + ex) / 2, ey + 20),
                  (ex, ey), 4, CREAM)
    # a sprung spring boinging out of the wreckage
    pts = []
    for i in range(61):
        t = i / 60
        pts.append((268 + 24 * math.sin(t * 25), 580 - t * 150))
    cv.polyline(pts, 6, (120, 130, 145))
    cv.polyline(pts, 2.5, (210, 218, 228))

    # stuffing mound erupting behind / around where the dog will sit
    for cx, cy, r in ((372, 560, 74), (652, 560, 74), (420, 500, 62),
                      (604, 500, 62), (512, 668, 96), (356, 650, 78),
                      (668, 650, 78), (452, 700, 72), (572, 700, 72)):
        fluff(cv, cx, cy, r, rng)

    # ---- tail: wagging, utterly unbothered -------------------------------
    cv.bezier((636, 700), (760, 720), (806, 620), (756, 540), 52, INK)
    cv.bezier((636, 700), (760, 720), (806, 620), (756, 540), 40, GOLD)
    cv.bezier((700, 668), (776, 648), (788, 588), (756, 540), 22, GOLD_L)
    for a0 in (-0.5, -0.05, 0.4):                    # wag arcs
        cv.arc(756, 540, 74, 74, a0 - 0.9, a0 - 0.25, 6, INK)

    # ---- the dog: planted dead centre, proud as a statue -----------------
    # hindquarters + hind paws splayed in the fluff
    cv.ellipse(512, 628, 178, 168, GOLD, INK, 7)
    cv.ellipse(352, 742, 74, 40, GOLD, INK, 6)
    cv.ellipse(672, 742, 74, 40, GOLD, INK, 6)
    for px in (330, 362, 650, 682):                  # toes
        cv.line((px, 722), (px, 748), 5, INK)
    # chest bib
    cv.ellipse(512, 612, 104, 138, CREAM)
    cv.ellipse(512, 560, 78, 92, CREAM)
    # front legs ramrod straight, paws together: the posture of innocence
    cv.rrect(438, 596, 56, 168, 26, GOLD, INK, 6)
    cv.rrect(530, 596, 56, 168, 26, GOLD, INK, 6)
    cv.ellipse(466, 770, 44, 26, GOLD_L, INK, 6)
    cv.ellipse(558, 770, 44, 26, GOLD_L, INK, 6)
    for px in (452, 480, 544, 572):
        cv.line((px, 754), (px, 776), 5, INK)

    # ears first (behind head): long, silky, darker gold
    for side in (-1, 1):
        ex = 512 + side * 138
        for i in range(9):
            t = i / 8
            cv.circle(ex + side * 26 * math.sin(t * 2.2), 300 + t * 168,
                      52 - 14 * t, GOLD_D)
        for i in range(9):
            t = i / 8
            cv.circle(ex + side * 26 * math.sin(t * 2.2), 300 + t * 168,
                      44 - 12 * t, GOLD_D)
        # ear outline strokes + inner shading
        cv.bezier((512 + side * 104, 252), (512 + side * 196, 320),
                  (512 + side * 188, 440), (512 + side * 140, 486), 6, INK)
        cv.bezier((512 + side * 128, 300), (512 + side * 168, 380),
                  (512 + side * 160, 440), (512 + side * 138, 470), 5, GOLD)

    # head, held high
    cv.ellipse(512, 356, 152, 136, GOLD, INK, 7)
    cv.ellipse(512, 300, 118, 84, GOLD_L)            # forehead light
    # cheek ruffs
    for side in (-1, 1):
        for i in range(4):
            cv.circle(512 + side * (128 - i * 6), 420 + i * 26, 34 - i * 4, GOLD)

    # muzzle
    cv.ellipse(512, 432, 88, 62, CREAM, INK, 5)
    cv.ellipse(512, 402, 40, 27, (52, 40, 44), INK, 4)   # nose
    cv.ellipse(498, 392, 13, 8, (150, 140, 150))         # nose shine
    cv.line((512, 428), (512, 452), 6, INK)
    # the smug little asymmetric smile: 'I have never seen this cushion'
    cv.bezier((512, 452), (486, 478), (452, 476), (438, 456), 7, INK)
    cv.bezier((512, 452), (540, 480), (578, 474), (588, 448), 7, INK)
    cv.circle(588, 448, 6, INK)                          # smirk dimple
    # a wisp of stuffing stuck to the chin -- evidence, denied
    fluff(cv, 560, 492, 20, rng, shadow=False)

    # eyes: wide, innocent, looking pointedly AWAY from the wreckage
    for side in (-1, 1):
        ex = 512 + side * 64
        cv.ellipse(ex, 344, 30, 34, WHITE, INK, 5)
        cv.circle(ex - 11, 332, 15, (44, 34, 30))        # pupils up-and-away
        cv.circle(ex - 16, 326, 5, WHITE)
        cv.arc(ex, 330, 32, 34, math.pi * 1.08, math.pi * 1.92, 7, INK)  # lid
    # raised brows: who, me?
    cv.bezier((408, 282), (440, 258), (478, 260), (496, 280), 9, GOLD_D)
    cv.bezier((528, 280), (548, 256), (588, 256), (618, 282), 9, GOLD_D)
    # blush of pure innocence
    cv.ellipse(402, 420, 26, 15, PINK)
    cv.ellipse(622, 420, 26, 15, PINK)

    # fluff crown: one tuft landed on his head like a wig
    fluff(cv, 470, 216, 44, rng)
    fluff(cv, 540, 200, 34, rng)
    fluff(cv, 640, 452, 24, rng, shadow=False)       # on the ear, too

    # ---- sofa arms in front, fluff spilling over everything --------------
    cv.rrect(84, 472, 128, 318, 52, TEAL, INK, 7)
    cv.rrect(812, 472, 128, 318, 52, TEAL, INK, 7)
    cv.ellipse(148, 492, 62, 34, TEAL_L, INK, 5)
    cv.ellipse(876, 492, 62, 34, TEAL_L, INK, 5)
    fluff(cv, 150, 470, 40, rng)                     # fluff on both arms
    fluff(cv, 878, 466, 46, rng)
    fluff(cv, 512, 806, 66, rng)                     # spilling off the seat
    fluff(cv, 380, 792, 52, rng)
    fluff(cv, 648, 792, 52, rng)
    # torn cushion flaps hanging over the seat front, burst seams zigzagged
    cv.poly([(246, 650), (318, 676), (398, 648), (384, 700), (350, 686),
             (340, 748), (304, 716), (286, 774), (256, 728), (230, 752),
             (238, 694)], CORAL, INK, 6)
    cv.poly([(778, 650), (706, 676), (626, 648), (640, 700), (674, 686),
             (684, 748), (720, 716), (738, 774), (768, 728), (794, 752),
             (786, 694)], CORAL, INK, 6)
    # ripped stitching following the torn top edge of each flap
    cv.polyline([(262, 672), (318, 692), (382, 668)], 5, CREAM)
    cv.polyline([(762, 672), (706, 692), (642, 668)], 5, CREAM)
    # front paws planted proudly ON TOP of the spill: he owns this throne
    cv.ellipse(466, 782, 46, 27, GOLD_L, INK, 6)
    cv.ellipse(558, 782, 46, 27, GOLD_L, INK, 6)
    for px in (452, 480, 544, 572):
        cv.line((px, 766), (px, 788), 5, INK)

    # ---- airborne fluff: still settling ----------------------------------
    airborne = [(250, 300, 30), (340, 190, 24), (700, 210, 28), (790, 330, 34),
                (180, 430, 26), (856, 420, 24), (440, 120, 20), (620, 110, 22),
                (300, 420, 20), (730, 440, 20), (130, 250, 20), (920, 260, 26),
                (512, 92, 18), (226, 150, 18), (806, 140, 18)]
    for cx, cy, r in airborne:
        fluff(cv, cx, cy, r, rng)
        # drift trail
        cv.arc(cx, cy + r + 16, r * 0.9, 12, math.pi * 1.15, math.pi * 1.85,
               4, FLUFF_S)

    # ---- floor drifts: the blast radius ----------------------------------
    for cx, cy, r in ((196, 902, 74), (330, 946, 60), (512, 918, 70),
                      (700, 948, 62), (842, 900, 76), (120, 838, 44),
                      (916, 840, 46), (430, 868, 44), (606, 866, 44)):
        fluff(cv, cx, cy, r, rng)
    # stray tufts + one escaped cushion button on the floor
    for _ in range(26):
        x = rng.uniform(40, 984); y = rng.uniform(770, 990)
        fluff(cv, x, y, rng.uniform(9, 17), rng, shadow=False)
    cv.circle(742, 884, 15, CORAL, INK, 4)
    cv.circle(737, 880, 3, INK); cv.circle(747, 880, 3, INK)
    cv.circle(737, 890, 3, INK); cv.circle(747, 890, 3, INK)

    return cv


def encode_png(cv):
    """Box-downsample SSx and write a 1024x1024 RGB PNG."""
    src, out_w = cv.buf, 1024
    raw = bytearray()
    for y in range(out_w):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        row = bytearray(out_w * 3)
        for x in range(out_w):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = 3 * x
            row[j]     = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            row[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            row[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
        raw += row

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as f:
            f.write(png)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        with open(path, "wb") as f:
            f.write(png)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
