import math
import os
import random
import struct
import zlib

# "His Majesty Denies Everything" -- an editorial cartoon drawn by code.
# A golden retriever has crowned himself with the exploded cushion:
# fluff crown, torn cushion halves as throne wings, spring sceptre,
# chin high and eyes shut in royal calm. Rendered at double size and
# box-averaged down, so every edge lands smooth in the final square.
SS = 2
W = 1024 * SS
pix = bytearray(W * W * 3)


def C(hexcode):
    return bytes((int(hexcode[0:2], 16), int(hexcode[2:4], 16),
                  int(hexcode[4:6], 16)))


INK = C('331d0d')
TEAL = C('0e3a42')
TEAL_D = C('092a31')
TEAL_L = C('17525c')
GLOW = C('f6dd9e')
GLOW_L = C('fbeec4')
RED = C('b5312a')
RED_D = C('7e1d18')
RED_L = C('d65447')
RED_X = C('5c130f')
GOLD = C('eda83a')
GOLD_D = C('c67c1c')
GOLD_L = C('f8cd6d')
GOLD_X = C('9c5c10')
CREAM = C('fff1cf')
FLUFF = C('fffaf1')
FLUFF_S = C('e6d7b8')
WHITE = C('ffffff')
PINK = C('efa3a0')
PAD = C('a63d46')
BRASS = C('d9a441')


def hline(xa, xb, y, col):
    xa = max(0, xa)
    xb = min(W, xb)
    if 0 <= y < W and xb > xa:
        at = (y * W + xa) * 3
        pix[at:at + (xb - xa) * 3] = col * (xb - xa)


def box(xa, ya, xb, yb, col):
    for y in range(max(0, int(ya * SS)), min(W, int(yb * SS))):
        hline(int(xa * SS), int(xb * SS), y, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            hline(int(cx - dx), int(cx + dx) + 1, y, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def polygon(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    top = int(min(p[1] for p in pts))
    bot = int(max(p[1] for p in pts)) + 1
    for y in range(max(0, top), min(W, bot)):
        hits = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            hline(int(hits[i]), int(hits[i + 1]) + 1, y, col)


def line(xa, ya, xb, yb, thick, col):
    steps = int(max(abs(xb - xa), abs(yb - ya)) * SS) + 1
    for i in range(steps + 1):
        f = i / steps
        circle(xa + (xb - xa) * f, ya + (yb - ya) * f, thick / 2, col)


def curve(cx, cy, rx, ry, a0, a1, thick, col):
    steps = 110
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            line(prev[0], prev[1], pt[0], pt[1], thick, col)
        prev = pt


def round_box(xa, ya, xb, yb, r, col):
    box(xa + r, ya, xb - r, yb, col)
    box(xa, ya + r, xb, yb - r, col)
    for cx, cy in ((xa + r, ya + r), (xb - r, ya + r),
                   (xa + r, yb - r), (xb - r, yb - r)):
        circle(cx, cy, r, col)


def outline_ellipse(cx, cy, rx, ry, thick, col):
    curve(cx, cy, rx, ry, 0, 6.2832, thick, col)


def puff(cx, cy, r, seed, shade=True):
    rnd = random.Random(seed)
    if shade:
        ellipse(cx, cy + r * 0.42, r * 0.82, r * 0.30, FLUFF_S)
    for _ in range(11):
        ang = rnd.uniform(0, 6.283)
        dist = rnd.uniform(0, r * 0.52)
        circle(cx + dist * math.cos(ang),
               cy + dist * math.sin(ang) * 0.60,
               r * rnd.uniform(0.34, 0.56), FLUFF)
    circle(cx, cy, r * 0.47, FLUFF)
    circle(cx - r * 0.27, cy - r * 0.24, r * 0.30, WHITE)


def spring(x, y, height, col, thick=13):
    pts = []
    for i in range(9):
        pts.append((x + (25 if i % 2 else -25), y - height * i / 8))
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
             thick, col)


def fur(cx, cy, rx, ry, seed, col, count=46, length=34):
    rnd = random.Random(seed)
    for _ in range(count):
        ang = rnd.uniform(0, 6.283)
        rad = rnd.uniform(0.35, 0.96)
        x = cx + rx * rad * math.cos(ang)
        y = cy + ry * rad * math.sin(ang)
        sway = rnd.uniform(-9, 9)
        line(x, y, x + sway, y + length * rnd.uniform(0.6, 1.15),
             5, col)


def backdrop():
    box(0, 0, 1024, 1024, TEAL)
    for x in range(-40, 1064, 172):
        box(x, 0, x + 86, 1024, TEAL_D)
    # coronation spotlight: layered warm discs behind the throne
    circle(512, 452, 468, TEAL_L)
    circle(512, 452, 430, GLOW)
    circle(512, 452, 384, GLOW_L)
    # faint rays so the glow reads as ceremony, not a plain disc
    for i in range(24):
        a = i * 6.2832 / 24
        line(512 + 398 * math.cos(a), 452 + 398 * math.sin(a),
             512 + 452 * math.cos(a), 452 + 452 * math.sin(a),
             10, GLOW)
    box(0, 918, 1024, 1024, TEAL_D)
    ellipse(512, 952, 470, 58, C('062026'))


def throne():
    # the wrecked sofa itself, promoted to a throne: tall arched back
    round_box(66, 238, 958, 1024, 120, RED_X)
    round_box(92, 264, 932, 1024, 104, RED_D)
    round_box(118, 292, 906, 1024, 88, RED)
    # gold piping following the arch
    curve(512, 470, 388, 196, 3.35, 6.08, 12, BRASS)
    line(124, 452, 124, 990, 12, BRASS)
    line(900, 452, 900, 990, 12, BRASS)
    # button tufts either side of the king
    for bx in (196, 300, 724, 828):
        for by in (470, 596, 722):
            circle(bx, by, 17, RED_D)
            circle(bx - 5, by - 6, 6, RED_L)
    # torn cushion halves flung open like throne wings, stuffing out
    polygon([(118, 640), (318, 540), (352, 760), (150, 900)], RED_D)
    polygon([(906, 640), (706, 540), (672, 760), (874, 900)], RED_D)
    polygon([(150, 656), (310, 572), (336, 744), (178, 862)], RED_L)
    polygon([(874, 656), (714, 572), (688, 744), (846, 862)], RED_L)
    for cx, cy, r, s in ((238, 640, 92, 11), (786, 640, 92, 12),
                         (196, 770, 76, 13), (828, 770, 76, 14)):
        puff(cx, cy, r, s)
    spring(252, 700, 150, BRASS)
    spring(772, 700, 150, BRASS)
    # burst seams: pale stitch dashes along the torn edges
    for i in range(7):
        t = i / 6
        line(150 + 160 * t, 656 - 84 * t, 168 + 160 * t, 640 - 84 * t,
             7, CREAM)
        line(874 - 160 * t, 656 - 84 * t, 856 - 160 * t, 640 - 84 * t,
             7, CREAM)


def dog_body():
    # tail sweeping out of the fluff, wagging with total innocence
    curve(742, 884, 150, 74, -0.4, 2.4, 74, GOLD_D)
    curve(742, 884, 150, 74, -0.4, 2.4, 52, GOLD)
    puff(884, 822, 54, 21)
    # seated body: broad haunches tapering to a proud chest
    ellipse(512, 800, 262, 238, GOLD_X)
    ellipse(512, 788, 246, 228, GOLD_D)
    ellipse(512, 772, 228, 214, GOLD)
    ellipse(448, 716, 150, 168, GOLD_L)
    fur(512, 790, 220, 200, 31, GOLD_D, count=60, length=40)
    fur(452, 720, 130, 150, 32, C('f6c15e'), count=34, length=34)
    # cream chest ruff, layered like a royal robe front
    for cy, rx, ry in ((640, 118, 128), (716, 138, 140),
                       (800, 150, 138)):
        ellipse(512, cy, rx, ry, CREAM)
    fur(512, 740, 128, 150, 33, FLUFF_S, count=40, length=38)
    # front legs planted straight, paws side by side on the fluff
    for lx in (420, 604):
        round_box(lx - 52, 742, lx + 52, 952, 48, GOLD_D)
        round_box(lx - 42, 742, lx + 42, 944, 40, GOLD)
        ellipse(lx, 952, 72, 40, GOLD_L)
        outline_ellipse(lx, 952, 72, 40, 7, INK)
        for tx in (-30, 0, 30):
            line(lx + tx, 928, lx + tx, 958, 6, GOLD_X)
    # haunch paws peeking from the drift
    for hx in (282, 742):
        ellipse(hx, 946, 86, 44, GOLD)
        outline_ellipse(hx, 946, 86, 44, 7, INK)
        for tx in (-36, 0, 36):
            line(hx + tx, 922, hx + tx, 954, 6, GOLD_X)


def dog_head():
    # long floppy ears framing the face, darker than the crown fur
    for ex, flip in ((318, -1), (706, 1)):
        ellipse(ex, 470, 104, 218, GOLD_X)
        ellipse(ex + 8 * flip, 462, 88, 198, GOLD_D)
        ellipse(ex + 16 * flip, 448, 62, 158, C('d98f26'))
        fur(ex, 480, 70, 180, 40 + flip, GOLD_X, count=42, length=52)
    # skull and cheeks, held high
    ellipse(512, 408, 232, 212, GOLD_D)
    ellipse(512, 396, 218, 200, GOLD)
    ellipse(452, 356, 150, 140, GOLD_L)
    ellipse(372, 500, 104, 96, GOLD)
    ellipse(652, 500, 104, 96, GOLD)
    fur(512, 420, 205, 185, 44, C('e8b95a'), count=30, length=26)
    # soft cheek ruff: short rounded tufts, never star points
    for sx, sy in ((330, 560), (694, 560), (366, 626), (658, 626)):
        ellipse(sx, sy, 58, 44, GOLD)
    # muzzle lifted: the chin is up, the verdict is beneath him
    ellipse(512, 520, 138, 104, GOLD_L)
    ellipse(512, 548, 116, 82, CREAM)
    ellipse(512, 478, 62, 44, INK)
    ellipse(490, 462, 22, 13, C('6b4a33'))
    line(512, 518, 512, 552, 8, INK)
    # the smirk: one corner of the mouth curls higher than the other
    curve(470, 548, 46, 30, 0.25, 2.5, 9, INK)
    curve(556, 542, 48, 34, 0.55, 2.95, 9, INK)
    circle(604, 560, 8, INK)
    # eyes shut in serene denial, brows raised in mild surprise
    curve(408, 404, 58, 40, 0.35, 2.8, 13, INK)
    curve(616, 404, 58, 40, 0.35, 2.8, 13, INK)
    curve(408, 338, 62, 34, 3.55, 5.9, 11, GOLD_X)
    curve(616, 338, 62, 34, 3.55, 5.9, 11, GOLD_X)
    # blush of a dog who has never done anything, ever
    ellipse(356, 520, 44, 26, PINK)
    ellipse(668, 520, 44, 26, PINK)
    # evidence: fluff stuck to nose, ear and cheek
    puff(566, 452, 34, 51, shade=False)
    puff(300, 392, 42, 52, shade=False)
    puff(690, 566, 38, 53, shade=False)


def cape():
    # royal cape: torn cushion fabric draped over both shoulders as two
    # red side panels with gold trim and a fluff collar, drawn over the
    # body flanks so the coronation reads at thumbnail size
    for flip in (-1, 1):
        cx = 512 + 232 * flip
        polygon([(cx - 118 * flip, 596), (cx + 96 * flip, 640),
                 (cx + 128 * flip, 936), (cx - 40 * flip, 972),
                 (cx - 108 * flip, 780)], RED_D)
        polygon([(cx - 100 * flip, 614), (cx + 78 * flip, 656),
                 (cx + 106 * flip, 916), (cx - 34 * flip, 948),
                 (cx - 88 * flip, 778)], RED)
        line(cx - 88 * flip, 778, cx - 34 * flip, 948, 10, BRASS)
        puff(cx - 66 * flip, 626, 52, 95 + flip, shade=False)
    circle(512, 668, 28, BRASS)
    circle(504, 660, 9, C('f4d488'))


def crown_and_sceptre():
    # the crown: five gold spikes tipped with fluff, red cushion band.
    # A classic crown silhouette, not a hat: tall points, wide base.
    spikes = [(348, 252), (392, 120), (448, 252), (512, 92),
              (576, 252), (632, 120), (676, 252)]
    polygon(spikes + [(676, 292), (348, 292)], BRASS)
    polygon([(392, 120), (448, 252), (420, 252)], C('c78f2e'))
    polygon([(632, 120), (576, 252), (604, 252)], C('c78f2e'))
    polygon([(512, 92), (576, 252), (512, 252)], C('e8b95a'))
    for tx, ty in ((392, 112), (512, 84), (632, 112)):
        puff(tx, ty, 40, 60 + tx // 100, shade=False)
    round_box(340, 248, 684, 312, 12, RED)
    round_box(340, 248, 684, 282, 10, RED_L)
    for sx in (408, 512, 616):
        circle(sx, 282, 18, BRASS)
        circle(sx - 6, 276, 6, C('f4d488'))
    curve(512, 310, 168, 26, 0.15, 2.99, 9, RED_X)
    # springs bursting from the throne arms either side of the king
    spring(206, 760, 210, BRASS, thick=15)
    spring(818, 760, 210, BRASS, thick=15)
    puff(206, 528, 46, 71, shade=False)
    puff(818, 528, 46, 72, shade=False)


def fluff_field():
    # the drift he sits in: deep foreground mounds burying the sofa base
    for cx, cy, r, s in ((120, 946, 150, 81), (330, 972, 170, 82),
                         (512, 958, 190, 83), (700, 972, 170, 84),
                         (904, 946, 150, 85), (214, 884, 110, 86),
                         (812, 884, 110, 87)):
        puff(cx, cy, r, s)
    # still airborne: the explosion is fresh, the calm is total
    rnd = random.Random(99)
    for i in range(46):
        x = rnd.uniform(40, 984)
        y = rnd.uniform(60, 760)
        if 300 < x < 724 and 120 < y < 640:
            continue
        puff(x, y, rnd.uniform(16, 44), 200 + i, shade=False)
    # a few big hero tufts framing the throne
    puff(108, 330, 66, 91)
    puff(916, 330, 66, 92)
    puff(140, 540, 52, 93)
    puff(884, 470, 52, 94)


def render():
    backdrop()
    throne()
    dog_body()
    cape()
    dog_head()
    crown_and_sceptre()
    # foreground drift last, so the king sits IN the fluff, not on it
    fluff_field()


def downscale():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        src = (2 * y) * W * 3
        dst = y * 1024 * 3
        for x in range(1024):
            i = src + 2 * x * 3
            j = i + W * 3
            o = dst + x * 3
            out[o] = (pix[i] + pix[i + 3] + pix[j] + pix[j + 3]) >> 2
            out[o + 1] = (pix[i + 1] + pix[i + 4] + pix[j + 1]
                          + pix[j + 4]) >> 2
            out[o + 2] = (pix[i + 2] + pix[i + 5] + pix[j + 2]
                          + pix[j + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 3072:(y + 1) * 3072]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack('>I', len(data)) + body
                + struct.pack('>I', zlib.crc32(body) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


def main():
    render()
    data = png_bytes(downscale())
    folder = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'entry.png'), 'wb') as fh:
        fh.write(data)


if __name__ == '__main__':
    main()
