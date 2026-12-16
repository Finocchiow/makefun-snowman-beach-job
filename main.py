#!/usr/bin/env python3
"""First Shift, Already a Puddle - make.fun entry.

One original 1024x1024 picture: a snowman on his first day selling ice
cream at the beach, bravely waving at customers while he melts into a
puddle. Drawn with the Python standard library only (own rasterizer +
PNG writer), supersampled 2x, deterministic: every run writes the
same bytes to /output/entry.png.
"""

import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = 1024 * S
H = 1024 * S
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

px = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        else:
            px[i] = int(px[i] * (1 - a) + color[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + color[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + color[2] * a)


def hspan(y, x0, x1, color, a=1.0):
    y = int(round(y))
    if not (0 <= y < H):
        return
    x0 = max(0, int(round(x0)))
    x1 = min(W - 1, int(round(x1)))
    if a >= 1.0:
        row = bytes(color) * (x1 - x0 + 1)
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, color, a)


def ellipse(cx, cy, rx, ry, color, a=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hspan(y, cx - dx, cx + dx, color, a)


def circle(cx, cy, r, color, a=1.0):
    ellipse(cx, cy, r, r, color, a)


def polygon(pts, color, a=1.0):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, xs[i], xs[i + 1], color, a)


def line(x1, y1, x2, y2, w, color, a=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, color, a)


def arc(cx, cy, rx, ry, a0, a1, w, color, a=1.0):
    steps = 90
    prev = None
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, color, a)
        prev = p


def rect(x, y, w, h, color, a=1.0):
    polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, a)


def gradient(y0, y1, top, bottom):
    for y in range(int(y0 * S), int(y1 * S)):
        t = (y / S - y0) / max(1, (y1 - y0))
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        hspan(y, 0, W - 1, c)


# palette
SKY_T, SKY_B = (92, 186, 240), (205, 240, 252)
SEA_T, SEA_B = (28, 160, 196), (86, 205, 220)
SAND_T, SAND_B = (250, 226, 160), (238, 198, 120)
WHITE = (255, 255, 255)
SNOW = (252, 253, 255)
SNOW_SH = (203, 226, 242)
INK = (38, 44, 58)
CARROT = (244, 120, 32)
RED = (226, 62, 78)
PINK = (248, 150, 178)
CREAM = (255, 244, 214)
BROWN = (122, 78, 44)
DARK_BROWN = (92, 56, 30)
TEAL = (24, 150, 160)
YELLOW = (255, 205, 60)


def cloud(cx, cy, scale=1.0):
    for dx, dy, r in [(-52, 8, 34), (-18, -8, 44), (24, -4, 40), (56, 10, 30)]:
        circle(cx + dx * scale, cy + dy * scale, r * scale, WHITE, 0.92)
    ellipse(cx, cy + 16 * scale, 78 * scale, 22 * scale, WHITE, 0.92)


def cone(cx, cy, scoop, size=1.0):
    # waffle cone
    polygon([(cx - 26 * size, cy), (cx + 26 * size, cy),
             (cx, cy + 74 * size)], (222, 160, 92))
    for i in range(-2, 3):
        line(cx + i * 11 * size, cy + 4 * size,
             cx + i * 4 * size, cy + 62 * size, 3 * size, (190, 126, 64), 0.7)
    # scoop with a drip
    circle(cx, cy - 22 * size, 34 * size, scoop)
    ellipse(cx, cy - 2 * size, 36 * size, 16 * size, scoop)
    ellipse(cx + 24 * size, cy + 14 * size, 7 * size, 15 * size, scoop)
    circle(cx - 12 * size, cy - 36 * size, 10 * size, WHITE, 0.45)


def draw():
    gradient(0, 560, SKY_T, SKY_B)
    # sun with rays, top right
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        line(872 + 92 * math.cos(t), 138 + 92 * math.sin(t),
             872 + 128 * math.cos(t), 138 + 128 * math.sin(t), 13, YELLOW, 0.85)
    circle(872, 138, 82, (255, 218, 84))
    circle(872, 138, 68, (255, 232, 130))
    cloud(180, 128, 1.0)
    cloud(520, 84, 0.72)
    cloud(700, 236, 0.55)
    # seagulls
    for gx, gy, gs in [(330, 210, 1.0), (430, 258, 0.7), (120, 300, 0.8)]:
        arc(gx - 20 * gs, gy, 22 * gs, 13 * gs, 200, 345, 5, INK, 0.75)
        arc(gx + 20 * gs, gy, 22 * gs, 13 * gs, 195, 340, 5, INK, 0.75)
    # sea
    gradient(470, 700, SEA_T, SEA_B)
    for wy, phase in [(520, 0), (572, 60), (626, 20), (672, 90)]:
        for wx in range(-40 + phase, 1080, 150):
            arc(wx, wy, 42, 12, 15, 165, 6, WHITE, 0.55)
    # sand
    gradient(680, 1024, SAND_T, SAND_B)
    ellipse(512, 700, 640, 46, (252, 238, 190))
    for sx, sy in [(90, 880), (210, 950), (880, 930), (960, 850), (620, 975)]:
        ellipse(sx, sy, 26, 7, (226, 182, 104), 0.6)

    # ---- ice cream cart (right) ----
    # shadow
    ellipse(792, 918, 196, 30, (214, 170, 96), 0.75)
    # canopy poles
    line(664, 470, 664, 700, 12, DARK_BROWN)
    line(928, 470, 928, 700, 12, DARK_BROWN)
    # striped canopy
    polygon([(622, 482), (972, 482), (946, 392), (648, 392)], WHITE)
    for i in range(7):
        x0 = 622 + i * 50
        col = RED if i % 2 == 0 else WHITE
        polygon([(x0, 478), (x0 + 50, 478), (x0 + 38, 398), (x0 + 12, 398)], col)
        ellipse(x0 + 25, 480, 25, 14, col)
    polygon([(622, 478), (972, 478), (950, 398), (644, 398)], INK, 0.0)
    # cart body
    rect(648, 690, 300, 168, TEAL)
    rect(648, 690, 300, 26, (16, 116, 126))
    rect(648, 812, 300, 46, (16, 116, 126))
    # serving window with cones on display
    rect(676, 600, 244, 96, CREAM)
    rect(676, 600, 244, 10, DARK_BROWN)
    cone(726, 648, PINK, 0.62)
    cone(798, 648, (168, 224, 178), 0.62)
    cone(870, 648, (255, 224, 150), 0.62)
    # big sign cone on the cart front
    cone(798, 756, PINK, 0.95)
    # wheels
    for wx in (700, 896):
        circle(wx, 884, 34, INK)
        circle(wx, 884, 15, (190, 198, 208))
    # a fallen, melting scoop by the cart wheel
    ellipse(640, 916, 44, 13, PINK)
    ellipse(618, 908, 22, 12, PINK)

    # ---- snowman seller (center-left), melting ----
    # puddle he stands in, with a drip trail toward the cart
    ellipse(392, 926, 228, 40, (168, 216, 240))
    ellipse(392, 918, 188, 32, (196, 232, 248))
    ellipse(588, 936, 66, 16, (168, 216, 240), 0.9)
    ellipse(648, 948, 40, 11, (168, 216, 240), 0.8)
    # sagging body: wide melted base, smaller middle, tilted head
    ellipse(392, 838, 168, 104, SNOW)
    ellipse(392, 838, 168, 104, SNOW_SH, 0.0)
    ellipse(448, 884, 104, 56, SNOW_SH, 0.55)          # shade, lower right
    ellipse(392, 838, 150, 92, SNOW)                    # re-light centre
    ellipse(392, 676, 122, 108, SNOW)
    ellipse(440, 720, 74, 62, SNOW_SH, 0.5)
    ellipse(386, 664, 104, 94, SNOW)
    # melt drips running down the body
    for dx, dy, ln in [(-118, 730, 64), (104, 700, 84), (-70, 830, 52), (128, 820, 44)]:
        ellipse(392 + dx, dy + ln // 2, 11, ln // 2, (214, 236, 250))
        circle(392 + dx, dy + ln, 13, (214, 236, 250))
    # coal buttons, sliding out of line as he slumps
    for bx, by in [(392, 640), (404, 700), (420, 762)]:
        circle(bx, by, 11, INK)
    # head, tilted toward the sun
    ellipse(408, 486, 96, 90, SNOW)
    ellipse(452, 522, 56, 48, SNOW_SH, 0.5)
    ellipse(400, 478, 82, 76, SNOW)
    # a melt drip off the chin
    ellipse(452, 566, 9, 26, (214, 236, 250))
    circle(452, 596, 11, (214, 236, 250))
    # straw boater hat, slipping
    ellipse(392, 420, 118, 26, (240, 204, 118))
    polygon([(330, 420), (336, 362), (448, 352), (462, 412)], (246, 216, 138))
    polygon([(334, 398), (458, 388), (462, 412), (330, 420)], RED)
    # brave face: raised brows, coal eyes looking at the sun, grin
    arc(362, 452, 20, 12, 195, 330, 6, INK)
    arc(432, 446, 20, 12, 195, 330, 6, INK)
    circle(366, 478, 10, INK)
    circle(436, 472, 10, INK)
    circle(370, 474, 3, WHITE)
    circle(440, 468, 3, WHITE)
    # carrot nose, drooping in the heat
    polygon([(398, 492), (486, 528), (402, 516)], CARROT)
    line(428, 504, 424, 518, 4, (204, 88, 20), 0.8)
    line(452, 514, 448, 526, 4, (204, 88, 20), 0.8)
    # grin with one drip escaping
    arc(398, 512, 44, 34, 18, 128, 7, INK)
    ellipse(362, 540, 7, 16, (214, 236, 250))
    # rosy cheeks
    ellipse(330, 516, 20, 13, PINK, 0.75)
    ellipse(466, 504, 18, 12, PINK, 0.75)
    # sweat drops flying off
    for dx, dy in [(292, 440), (516, 420), (540, 486), (268, 512)]:
        polygon([(dx, dy - 20), (dx - 11, dy + 8), (dx + 11, dy + 8)], (110, 196, 238))
        circle(dx, dy + 8, 11, (110, 196, 238))
    # scarf, one end already a wet ribbon in the puddle
    ellipse(396, 572, 84, 24, RED)
    polygon([(448, 584), (492, 584), (478, 700), (438, 688)], RED)
    for fy in (690, 700):
        line(442, fy - 6, 440, fy + 12, 5, RED)
        line(462, fy - 4, 462, fy + 14, 5, RED)
    ellipse(516, 932, 40, 10, RED, 0.55)
    # stick arms: left waving at customers, right holding a scoop
    line(300, 660, 196, 556, 13, BROWN)
    line(196, 556, 158, 500, 9, BROWN)
    line(196, 556, 210, 492, 9, BROWN)
    line(196, 556, 248, 512, 9, BROWN)
    line(486, 668, 592, 606, 13, BROWN)
    line(592, 606, 626, 560, 9, BROWN)
    line(592, 606, 640, 596, 9, BROWN)
    # the scoop he is serving, melting onto his twig fingers
    cone(634, 540, (168, 224, 178), 0.8)
    ellipse(612, 604, 8, 22, (168, 224, 178))
    circle(612, 630, 9, (168, 224, 178))

    # beach props: bucket + starfish
    polygon([(120, 862), (196, 862), (184, 934), (132, 934)], RED)
    ellipse(158, 862, 38, 11, (244, 110, 124))
    arc(158, 862, 34, 30, 180, 360, 6, YELLOW)
    cx, cy = 262, 962
    for ang in range(-90, 270, 72):
        t = math.radians(ang)
        line(cx, cy, cx + 30 * math.cos(t), cy + 30 * math.sin(t), 17, (250, 150, 84))
    circle(cx, cy, 13, (250, 150, 84))


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4
    return out


def png_bytes(rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
