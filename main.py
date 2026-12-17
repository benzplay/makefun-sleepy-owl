#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Sleepy owl barista pouring a crooked-heart latte. Procedural PIL art.

Draws at 3x supersample in a 1024 design space, then downsamples to
exactly 1024x1024 and writes /output/entry.png (falling back to a local
entry.png when /output is not writable, e.g. during local preview).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

S = 3                 # supersample factor
W = 1024              # design-space size
OUT = "/output/entry.png"

# palette
CREAM = (252, 240, 216)
WALL_TOP = (253, 231, 199)
WALL_BOT = (246, 205, 160)
WOOD_D = (122, 74, 42)
WOOD = (160, 102, 58)
WOOD_L = (190, 132, 80)
BROWN = (146, 94, 58)
BROWN_D = (104, 64, 38)
BROWN_L = (184, 132, 84)
FACE = (250, 232, 200)
BELLY = (252, 240, 214)
GREEN = (62, 138, 96)
GREEN_D = (42, 104, 70)
GREEN_L = (96, 172, 122)
CORAL = (244, 110, 92)
CORAL_D = (214, 82, 68)
COFFEE = (110, 66, 38)
COFFEE_L = (150, 96, 56)
STEEL = (196, 206, 214)
STEEL_D = (140, 154, 166)
INK = (58, 38, 28)
WHITE = (255, 252, 244)
SUN = (255, 196, 86)
SKY = (255, 214, 150)


def sc(v):
    return v * S


def box(b):
    return [sc(b[0]), sc(b[1]), sc(b[2]), sc(b[3])]


def pts(p):
    return [(sc(x), sc(y)) for x, y in p]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, W * S), CREAM)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ellipse(self, b, fill, outline=None, width=1):
        self.d.ellipse(box(b), fill=fill, outline=outline,
                       width=max(1, int(sc(width))) if outline else 1)

    def rect(self, b, fill, outline=None, width=1):
        self.d.rectangle(box(b), fill=fill, outline=outline,
                         width=max(1, int(sc(width))) if outline else 1)

    def rrect(self, b, r, fill, outline=None, width=1):
        self.d.rounded_rectangle(box(b), radius=sc(r), fill=fill,
                                 outline=outline,
                                 width=max(1, int(sc(width))) if outline else 1)

    def poly(self, p, fill, outline=None, width=1):
        self.d.polygon(pts(p), fill=fill)
        if outline:
            self.d.line(pts(p + [p[0]]), fill=outline,
                        width=max(1, int(sc(width))), joint="curve")

    def line(self, p, fill, width=3):
        self.d.line(pts(p), fill=fill, width=max(1, int(sc(width))),
                    joint="curve")

    def arc(self, b, a0, a1, fill, width=3):
        self.d.arc(box(b), a0, a1, fill=fill, width=max(1, int(sc(width))))

    def chord(self, b, a0, a1, fill):
        self.d.chord(box(b), a0, a1, fill=fill)

    def pieslice(self, b, a0, a1, fill):
        self.d.pieslice(box(b), a0, a1, fill=fill)

    def text(self, xy, s, size, fill):
        font = None
        for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            if os.path.exists(path):
                font = ImageFont.truetype(path, int(sc(size)))
                break
        if font is None:
            font = ImageFont.load_default()
        self.d.text((sc(xy[0]), sc(xy[1])), s, font=font, fill=fill)


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def heart_points(cx, cy, size, tilt_deg, wobble=0.0, yscale=1.0):
    """Asymmetric heart: left lobe much bigger, tilted, wobbly edge."""
    raw = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        if x < 0:                      # fatten the left lobe only
            x *= 1.38
            y = y * 1.12 + 1.6
        else:                          # squash the right lobe down
            x *= 0.72
            y = y * 0.82 - 1.2
        if wobble:
            r = 1.0 + wobble * math.sin(7 * t + 1.3)
            x *= r
            y *= r
        raw.append((x, -y))
    a = math.radians(tilt_deg)
    k = size / 34.0
    return [(cx + (x * math.cos(a) - y * math.sin(a)) * k,
             cy + (x * math.sin(a) + y * math.cos(a)) * k * yscale)
            for x, y in raw]


def background(c):
    # warm wall gradient
    for y in range(W):
        t = y / W
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect((0, y, W, y + 1), col)
    # soft sun glow
    for r, alpha in ((430, 26), (330, 34), (240, 44)):
        c.ellipse((250 - r, 330 - r, 250 + r, 330 + r),
                  (255, 214, 140, alpha))


def arched_window(c):
    # frame
    c.rrect((70, 96, 430, 640), 180, WOOD_D)
    c.rrect((92, 118, 408, 618), 160, SKY)
    # sunrise bands inside the arch (clipped by redrawn frame edge look)
    c.ellipse((92, 330, 408, 618), (255, 186, 110))
    c.ellipse((92, 430, 408, 618), (250, 160, 96))
    c.ellipse((168, 268, 332, 432), SUN)
    c.ellipse((196, 296, 304, 404), (255, 222, 130))
    # distant rooftops
    c.poly([(92, 618), (92, 520), (170, 470), (248, 520), (248, 618)],
           (196, 116, 84))
    c.poly([(238, 618), (238, 540), (330, 492), (408, 540), (408, 618)],
           (176, 98, 72))
    # mullions
    c.line([(250, 118), (250, 618)], WOOD_D, 10)
    c.line([(92, 360), (408, 360)], WOOD_D, 10)
    c.arc((92, 118, 408, 434), 180, 360, WOOD_D, 8)
    # sill with tiny plant
    c.rrect((52, 626, 448, 656), 12, WOOD)
    c.poly([(352, 626), (364, 584), (404, 584), (416, 626)], CORAL)
    for dx, dy in ((-26, -34), (0, -48), (26, -34), (-13, -52), (15, -56)):
        c.ellipse((384 + dx - 15, 584 + dy - 15, 384 + dx + 15, 584 + dy + 15),
                  GREEN)


def bunting(c):
    cols = [CORAL, SUN, GREEN_L, (240, 150, 170), (120, 180, 220)]
    rope = bezier((430, 70), (620, 150), (820, 150), (1010, 60), 60)
    c.line(rope, BROWN_D, 4)
    for i in range(9):
        t = 0.06 + i * 0.11
        idx = min(len(rope) - 2, int(t * len(rope)))
        x, y = rope[idx]
        x2, y2 = rope[idx + 1]
        c.poly([(x - 26, y), (x + 26, y2 + (y - y2)), (x, y + 58)],
               cols[i % len(cols)], outline=BROWN_D, width=2)


def shelf_and_lamp(c):
    # shelf with cups and jars, upper right
    c.rrect((640, 300, 986, 326), 8, WOOD)
    c.poly([(676, 326), (700, 326), (676, 356)], WOOD_D)
    c.poly([(920, 326), (944, 326), (944, 356)], WOOD_D)
    cup_cols = [CORAL, (120, 180, 220), SUN, GREEN_L]
    for i, col in enumerate(cup_cols):
        x = 664 + i * 62
        c.rrect((x, 252, x + 46, 300), 8, col, outline=BROWN_D, width=3)
        c.arc((x + 34, 260, x + 62, 292), -80, 80, BROWN_D, 5)
    for i, col in enumerate(((240, 150, 170), (170, 130, 200))):
        x = 924 + i * 0
        c.rrect((918, 214 - i * 0, 972, 300), 10, (250, 238, 220),
                outline=BROWN_D, width=3)
        c.rrect((914, 200, 976, 220), 8, col, outline=BROWN_D, width=3)
        c.ellipse((932, 244, 958, 274), col)
        break
    # hanging lamp
    c.line([(560, 0), (560, 120)], INK, 5)
    c.poly([(492, 196), (628, 196), (584, 118), (536, 118)], GREEN_D,
           outline=INK, width=3)
    c.ellipse((524, 188, 596, 232), (255, 224, 140))
    for r, alpha in ((150, 22), (105, 30)):
        c.ellipse((560 - r, 212 - r, 560 + r, 212 + r), (255, 220, 140, alpha))


def counter(c):
    c.rect((0, 742, W, W), WOOD)
    c.rect((0, 742, W, 786), WOOD_L)
    c.line([(0, 786), (W, 786)], WOOD_D, 5)
    for y in (838, 902, 966):
        c.line([(0, y), (W, y)], (140, 88, 50), 4)
    for x, y in ((120, 870), (430, 936), (760, 866), (940, 940), (250, 980)):
        c.arc((x - 42, y - 13, x + 42, y + 13), 0, 360, (140, 88, 50), 3)
    # checked cloth under the mug
    for i in range(6):
        for j in range(2):
            col = (250, 238, 220) if (i + j) % 2 == 0 else (232, 150, 140)
            c.rect((596 + i * 62, 884 + j * 34, 658 + i * 62, 918 + j * 34), col)
    c.rect((596, 884, 968, 952), None, outline=BROWN_D, width=3)


def croissant(c):
    c.ellipse((66, 826, 330, 892), WHITE, outline=BROWN_D, width=4)
    c.ellipse((92, 834, 304, 880), (240, 228, 208))
    body = [(120, 838), (168, 800), (226, 792), (278, 812), (300, 842),
            (262, 862), (196, 866), (140, 860)]
    c.poly(body, (222, 156, 76), outline=BROWN_D, width=4)
    for x in (168, 208, 248):
        c.arc((x - 26, 796, x + 26, 866), 300, 110, (176, 112, 48), 6)
    c.line([(128, 846), (168, 820)], (246, 196, 120), 7)


def owl(c):
    cx, cy = 392, 512          # body centre; owl stands on the counter
    # tail feathers peeking behind, ruffled
    for dx, ang in ((-150, -30), (-118, -12), (150, 30), (118, 12)):
        c.poly([(cx + dx, cy + 150), (cx + dx * 1.28, cy + 248),
                (cx + dx * 0.72, cy + 236)], BROWN_D)
    # round body
    c.ellipse((cx - 196, cy - 216, cx + 196, cy + 238), BROWN,
              outline=BROWN_D, width=6)
    # ruffled feather scallops on the body sides
    for side in (-1, 1):
        for i in range(5):
            x = cx + side * (168 - i * 7)
            y = cy - 96 + i * 62
            c.arc((x - 34, y - 30, x + 34, y + 34),
                  300 if side < 0 else 150, 120 if side < 0 else 330,
                  BROWN_D, 5)
            c.arc((x - 24, y - 20, x + 24, y + 24),
                  300 if side < 0 else 150, 120 if side < 0 else 330,
                  BROWN_L, 4)
    # ear tufts, sticking up at sleepy angles
    c.poly([(cx - 148, cy - 160), (cx - 178, cy - 258), (cx - 82, cy - 204)],
           BROWN, outline=BROWN_D, width=5)
    c.poly([(cx + 136, cy - 168), (cx + 184, cy - 246), (cx + 74, cy - 208)],
           BROWN, outline=BROWN_D, width=5)
    c.poly([(cx - 138, cy - 184), (cx - 154, cy - 234), (cx - 102, cy - 200)],
           BROWN_L)
    c.poly([(cx + 128, cy - 188), (cx + 160, cy - 226), (cx + 94, cy - 202)],
           BROWN_L)
    # stray ruffled head feathers
    for x, y, dx, dy in ((-40, -224, -18, -44), (6, -234, 4, -50),
                         (52, -222, 30, -40)):
        c.line(bezier((cx + x, cy + y), (cx + x + dx, cy + y + dy),
                      (cx + x + dx * 1.7, cy + y + dy * 0.7),
                      (cx + x + dx * 2.1, cy + y + dy * 1.15), 24),
               BROWN_D, 7)
    # face disc (two overlapping lobes, classic owl mask)
    c.ellipse((cx - 148, cy - 196, cx + 6, cy + 6), FACE)
    c.ellipse((cx - 6, cy - 196, cx + 148, cy + 6), FACE)
    c.ellipse((cx - 118, cy - 52, cx + 118, cy + 92), FACE)
    # belly
    c.ellipse((cx - 118, cy + 66, cx + 118, cy + 226), BELLY)
    # --- eyes: left big and open, right half-shut and droopy ---
    ex, ey = cx - 72, cy - 96
    c.ellipse((ex - 46, ey - 52, ex + 46, ey + 52), WHITE,
              outline=BROWN_D, width=5)
    c.ellipse((ex - 27, ey - 32, ex + 27, ey + 32), (70, 44, 30))
    c.ellipse((ex - 15, ey - 20, ex + 15, ey + 20), INK)
    c.ellipse((ex - 12, ey - 26, ex + 6, ey - 8), WHITE)
    c.ellipse((ex + 6, ey + 8, ex + 16, ey + 18), WHITE)
    # raised brow over the open eye (trying so hard to stay awake)
    c.arc((ex - 52, ey - 88, ex + 52, ey - 18), 195, 345, BROWN_D, 9)
    rx, ry = cx + 74, cy - 92
    c.ellipse((rx - 46, ry - 52, rx + 46, ry + 52), WHITE,
              outline=BROWN_D, width=5)
    c.ellipse((rx - 24, ry - 6, rx + 24, ry + 40), (70, 44, 30))
    c.ellipse((rx - 13, ry + 8, rx + 13, ry + 34), INK)
    c.ellipse((rx - 9, ry + 12, rx + 3, ry + 24), WHITE)
    # heavy droopy lid covering the top two thirds, sagging lower outside
    lid = [(rx - 50, ry - 26), (rx - 44, ry - 58), (rx + 20, ry - 62),
           (rx + 50, ry - 44), (rx + 52, ry + 14), (rx + 18, ry + 2),
           (rx - 20, ry - 8), (rx - 50, ry - 4)]
    c.poly(lid, BROWN_L, outline=BROWN_D, width=5)
    c.line([(rx - 50, ry - 4), (rx - 20, ry - 8), (rx + 18, ry + 2),
            (rx + 52, ry + 14)], BROWN_D, 7)
    # lashes fluttering on the droopy lid
    for dx, dy, exx, eyy in ((-40, 0, -58, 16), (-8, -4, -16, 14),
                             (26, 4, 26, 24), (48, 12, 62, 30)):
        c.line([(rx + dx, ry + dy), (rx + exx, ry + eyy)], INK, 6)
    # sleepy bag under the droopy eye
    c.arc((rx - 36, ry + 26, rx + 36, ry + 74), 15, 165, BROWN_L, 5)
    # beak, small and earnest
    c.poly([(cx - 24, cy - 38), (cx + 24, cy - 38), (cx, cy + 2)],
           (240, 150, 60), outline=BROWN_D, width=4)
    c.line([(cx - 24, cy - 38), (cx + 24, cy - 38)], BROWN_D, 4)
    # cheeks
    c.ellipse((cx - 150, cy - 34, cx - 92, cy + 2), (244, 150, 140, 170))
    c.ellipse((cx + 92, cy - 34, cx + 150, cy + 2), (244, 150, 140, 170))
    # --- green cafe apron ---
    apron = [(cx - 78, cy + 52), (cx + 78, cy + 52), (cx + 104, cy + 128),
             (cx + 128, cy + 228), (cx - 128, cy + 228), (cx - 104, cy + 128)]
    c.poly(apron, GREEN, outline=GREEN_D, width=6)
    # neck straps and waist ties
    c.line([(cx - 70, cy + 56), (cx - 46, cy + 14)], GREEN_D, 12)
    c.line([(cx + 70, cy + 56), (cx + 46, cy + 14)], GREEN_D, 12)
    c.line([(cx - 104, cy + 128), (cx + 104, cy + 128)], GREEN_D, 10)
    c.poly([(cx - 128, cy + 118), (cx - 176, cy + 96), (cx - 168, cy + 150),
            (cx - 126, cy + 142)], GREEN_L, outline=GREEN_D, width=4)
    # bib top edge + pocket with a spoon
    c.line([(cx - 78, cy + 52), (cx + 78, cy + 52)], GREEN_L, 8)
    c.rrect((cx - 52, cy + 156, cx + 52, cy + 216), 12, GREEN_L,
            outline=GREEN_D, width=5)
    c.line([(cx + 30, cy + 158), (cx + 46, cy + 112)], STEEL_D, 8)
    c.ellipse((cx + 34, cy + 92, cx + 62, cy + 120), STEEL, outline=STEEL_D,
              width=3)
    # little heart patch, stitched on crooked (foreshadowing)
    c.poly(heart_points(cx - 66, cy + 96, 44, -18), CORAL,
           outline=CORAL_D, width=3)
    # left wing resting on the counter, feathers splayed
    wing = bezier((cx - 178, cy + 40), (cx - 238, cy + 130),
                  (cx - 226, cy + 226), (cx - 140, cy + 238), 30)
    wing += bezier((cx - 140, cy + 238), (cx - 120, cy + 160),
                   (cx - 128, cy + 84), (cx - 150, cy + 30), 30)
    c.poly(wing, BROWN, outline=BROWN_D, width=5)
    for i in range(3):
        c.arc((cx - 224 + i * 8, cy + 120 + i * 36,
               cx - 140 + i * 8, cy + 196 + i * 36), 60, 300, BROWN_D, 4)
    # feet gripping the counter edge
    for fx in (cx - 86, cx + 52):
        for toe in (-26, 0, 26):
            c.ellipse((fx + toe - 15, cy + 228, fx + toe + 15, cy + 262),
                      (240, 150, 60), outline=BROWN_D, width=4)
    # floating Zzz, drifting up from the droopy side
    c.text((cx + 158, cy - 252), "z", 50, (110, 130, 190))
    c.text((cx + 196, cy - 330), "Z", 70, (90, 112, 180))
    c.text((cx + 248, cy - 428), "Z", 96, (70, 94, 168))


def mug_and_pour(c):
    # big coral polka-dot mug, foreground right
    mx, my = 758, 742           # mug top centre
    # handle behind body
    c.arc((mx + 118, my + 44, mx + 252, my + 196), -78, 78, CORAL_D, 34)
    c.arc((mx + 118, my + 44, mx + 252, my + 196), -78, 78, CORAL, 22)
    # body, slightly tapered
    body = [(mx - 168, my), (mx + 168, my), (mx + 146, my + 196),
            (mx - 146, my + 196)]
    c.poly(body, CORAL, outline=CORAL_D, width=6)
    c.rrect((mx - 150, my + 178, mx + 150, my + 208), 14, CORAL_D)
    # polka dots (kept inside the taper by hand)
    dots = [(-118, 52), (-38, 40), (46, 52), (122, 44), (-82, 108),
            (2, 100), (86, 110), (-118, 158), (-30, 156), (58, 158),
            (126, 150)]
    for dx, dy in dots:
        c.ellipse((mx + dx - 17, my + dy - 17, mx + dx + 17, my + dy + 17),
                  (255, 238, 224))
    # coffee surface
    c.ellipse((mx - 168, my - 46, mx + 168, my + 46), CORAL_D)
    c.ellipse((mx - 154, my - 40, mx + 154, my + 40), COFFEE)
    c.ellipse((mx - 154, my - 40, mx + 60, my + 18), COFFEE_L)
    # THE crooked heart: tilted, one lobe huge, wobbly, off-centre,
    # flattened to lie on the coffee surface
    heart = heart_points(mx - 26, my - 16, 172, -16, wobble=0.05, yscale=0.80)
    c.poly(heart, (255, 246, 228), outline=(214, 178, 132), width=5)
    # a sad little foam drip escaping the heart's small side
    c.ellipse((mx + 96, my + 16, mx + 128, my + 36), (255, 246, 228))
    c.ellipse((mx + 122, my + 26, mx + 140, my + 40), (255, 246, 228))
    # steam curls
    for sx, ph in ((mx - 96, 0), (mx + 108, 2)):
        curl = [(sx + 22 * math.sin(ph + t * 4.6), my - 66 - t * 118)
                for t in [i / 40 for i in range(41)]]
        c.line(curl, (255, 255, 255, 190), 9)
    # owl's right wing stretched out first, so the pitcher sits in front
    wing = bezier((540, 566), (596, 512), (640, 486), (672, 492), 30)
    wing += bezier((672, 492), (656, 556), (606, 610), (552, 644), 30)
    c.poly(wing, BROWN, outline=BROWN_D, width=5)
    for i in range(3):   # feather grooves along the stretched wing
        c.line(bezier((572, 588 + i * 20), (612, 540 + i * 18),
                      (644, 516 + i * 14), (660, 514 + i * 12), 24),
               BROWN_D, 4)
    # steel pitcher tilted over the mug, spout low on the right
    px, py = 706, 512
    c.arc((px - 118, py - 58, px - 30, py + 58), 96, 264, STEEL_D, 14)
    pitcher = [(px - 62, py - 66), (px + 66, py - 34), (px + 46, py + 92),
               (px - 46, py + 84)]
    c.poly(pitcher, STEEL, outline=STEEL_D, width=6)
    c.poly([(px + 52, py - 40), (px + 116, py - 6), (px + 58, py + 18)],
           STEEL, outline=STEEL_D, width=5)          # pouring spout
    c.ellipse((px - 68, py - 86, px + 72, py - 38), STEEL_D)
    c.ellipse((px - 56, py - 80, px + 60, py - 44), WHITE)   # milk surface
    c.line([(px - 28, py - 26), (px - 16, py + 72)], WHITE, 12)  # shine
    c.line([(px - 46, py + 84), (px + 46, py + 92)], STEEL_D, 7)
    # wing-tip feathers wrapped over the handle
    for i, dy in enumerate((-34, -4, 26)):
        c.ellipse((px - 112, py + dy, px - 66, py + dy + 38), BROWN_L,
                  outline=BROWN_D, width=4)
    # white milk stream falling from the spout into the mug
    stream = bezier((px + 108, py + 2), (px + 96, py + 96),
                    (mx + 22, my - 130), (mx - 6, my - 20), 48)
    c.line(stream, (255, 255, 255, 120), 17)
    c.line(stream, WHITE, 10)
    c.ellipse((mx - 28, my - 32, mx + 14, my - 8), WHITE)    # splash blob
    for dx, dy, r in ((-44, -46, 8), (24, -54, 6), (-8, -68, 5)):
        c.ellipse((mx + dx - r, my + dy - r, mx + dx + r, my + dy + r), WHITE)


def main():
    c = Canvas()
    background(c)
    arched_window(c)
    bunting(c)
    shelf_and_lamp(c)
    counter(c)
    croissant(c)
    owl(c)
    mug_and_pour(c)
    img = c.img.resize((W, W), Image.LANCZOS)
    try:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        img.save(OUT, "PNG", optimize=True)
        print("wrote", OUT, img.size, os.path.getsize(OUT))
    except OSError:
        img.save("entry.png", "PNG", optimize=True)
        print("wrote entry.png", img.size, os.path.getsize("entry.png"))


if __name__ == "__main__":
    main()
