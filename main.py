#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure-stdlib picture entry. Draws one close-up cartoon frame and writes it
to /output/entry.png (1024x1024), plus a one-line caption to
/output/entry.txt. No third-party packages, no network, no randomness:
every run is byte-identical.

Chosen gag (from six drafted candidates): the cat's paw is still planted
on the glowing ENTER key, its other paw is raised in a palm-out denial,
and the screen behind it shows the gibberish it typed under a red
"SENT TO EVERYONE!" banner.
"""

import os
import struct
import zlib

W = H = 1024
PX = bytearray(W * H * 3)

# Palette
WALL = (23, 63, 74)
WALL_D = (16, 48, 58)
GLOW = (42, 107, 116)
DESK = (107, 63, 42)
DESK_D = (84, 48, 32)
FRAME = (20, 35, 46)
SCREEN = (223, 247, 255)
SCREEN_D = (174, 226, 240)
INK = (24, 42, 56)
RED = (214, 48, 49)
RED_D = (168, 32, 38)
YELLOW = (255, 205, 66)
KEYBD = (34, 56, 74)
KEYBD_D = (24, 40, 54)
KEY = (232, 238, 242)
KEY_D = (196, 208, 216)
CAT = (244, 141, 52)
CAT_D = (214, 104, 34)
CAT_DD = (176, 76, 26)
CREAM = (255, 238, 214)
PINK = (247, 150, 160)
PINK_D = (232, 110, 128)
TEAL = (20, 160, 166)
WHITE = (255, 255, 255)
BLACK = (26, 24, 28)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PX[i], PX[i + 1], PX[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PX[i] = int(PX[i] * (1 - a) + c[0] * a)
        PX[i + 1] = int(PX[i + 1] * (1 - a) + c[1] * a)
        PX[i + 2] = int(PX[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, x0), min(W - 1, x1)
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        i = (y * W + x0) * 3
        PX[i:i + len(row)] = row


def rrect(x0, y0, x1, y1, r, c):
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        cy = min(max(y, y0 + r), y1 - r)
        for x in range(max(0, x0), min(W - 1, x1) + 1):
            cx = min(max(x, x0 + r), x1 - r)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                put(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(max(0, cy - ry), min(H - 1, cy + ry) + 1):
        t = 1.0 - ((y - cy) / ry) ** 2
        if t < 0:
            continue
        dx = int(rx * t ** 0.5)
        rect(cx - dx, y, cx + dx, y, c)


def ring(cx, cy, rx, ry, thick, c):
    for y in range(max(0, cy - ry), min(H - 1, cy + ry) + 1):
        for x in range(max(0, cx - rx), min(W - 1, cx + rx) + 1):
            v = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            inner = 1.0 - thick / max(rx, ry)
            if inner * inner <= v <= 1.0:
                put(x, y, c)


def polygon(points, c):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        nodes = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]), y, c)


def capsule(x0, y0, x1, y1, r, c):
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(max(0, min(y0, y1) - r), min(H - 1, max(y0, y1) + r) + 1):
        for x in range(max(0, min(x0, x1) - r), min(W - 1, max(x0, x1) + r) + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                put(x, y, c)


def polyline(points, r, c):
    for a, b in zip(points, points[1:]):
        capsule(a[0], a[1], b[0], b[1], r, c)


# 5x7 bitmap font for the screen text and key labels.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    ";": "00000 00110 00110 00000 00110 00110 01100",
    ":": "00000 00110 00110 00000 00110 00110 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    "[": "00111 00100 00100 00100 00100 00100 00111",
    "]": "11100 00100 00100 00100 00100 00100 11100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(s, cx, y, scale, c):
    width = len(s) * 6 * scale - scale
    x = cx - width // 2
    for ch in s:
        glyph = FONT[ch].split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale,
                         x + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, c)
        x += 6 * scale
    return width


def draw():
    # Room: wall, screen glow, desk.
    rect(0, 0, W - 1, H - 1, WALL)
    for i in range(0, W, 128):
        rect(i, 0, i + 3, 700, WALL_D)
    rrect(38, 28, 986, 578, 48, GLOW)
    rect(0, 700, W - 1, H - 1, DESK)
    rect(0, 700, W - 1, 724, DESK_D)

    # Monitor and glowing screen.
    rrect(66, 52, 958, 552, 38, FRAME)
    rrect(98, 84, 926, 508, 22, SCREEN)
    rect(98, 84, 926, 126, SCREEN_D)
    ellipse(140, 105, 13, 13, RED)
    ellipse(182, 105, 13, 13, YELLOW)
    ellipse(224, 105, 13, 13, TEAL)
    text("ASDFGHJKL;;;", 512, 140, 9, INK)
    text("QWERTYUIOP[]", 512, 212, 9, INK)
    rrect(150, 288, 874, 362, 24, RED)
    text("SENT TO EVERYONE!", 512, 303, 6, WHITE)
    # Monitor stand, mostly hidden behind the cat.
    polygon([(462, 552), (562, 552), (600, 700), (424, 700)], FRAME)

    # Keyboard in perspective, keys in four rows.
    polygon([(52, 1023), (128, 742), (896, 742), (972, 1023)], KEYBD_D)
    polygon([(66, 1010), (140, 756), (884, 756), (958, 1010)], KEYBD)
    rows = [(782, 40, 168, 856), (840, 44, 148, 876),
            (902, 48, 126, 898), (968, 42, 104, 920)]
    for row_y, key_h, x_left, x_right in rows:
        n = 11
        step = (x_right - x_left) / n
        for i in range(n):
            kx = int(x_left + i * step)
            rrect(kx + 4, row_y, int(kx + step) - 5, row_y + key_h, 8, KEY)
            rrect(kx + 4, row_y + key_h - 9, int(kx + step) - 5,
                  row_y + key_h, 6, KEY_D)
    # Spacebar.
    rrect(330, 968, 694, 1010, 10, KEY)

    # (No tail: it read as a third arm and hid the front keys.)

    # Body sitting squarely on the keys.
    ellipse(512, 858, 302, 238, CAT)
    ellipse(512, 900, 188, 168, CREAM)
    # Haunches spilling over the side keys.
    ellipse(252, 918, 128, 96, CAT)
    ellipse(772, 918, 128, 96, CAT)
    capsule(206, 862, 252, 918, 12, CAT_D)
    capsule(818, 862, 772, 918, 12, CAT_D)

    # Raised left paw: palm out, "wasn't me".
    capsule(348, 792, 222, 612, 52, CAT)
    ellipse(208, 548, 82, 100, CAT)
    ellipse(208, 574, 48, 54, CREAM)
    for tx, ty in [(152, 470), (196, 448), (242, 452), (278, 486)]:
        ellipse(tx, ty, 24, 34, CAT)
        ellipse(tx, ty + 6, 12, 18, PINK)
    ellipse(208, 584, 30, 26, PINK)
    # Denial motion arcs beside the raised paw.
    polyline([(104, 452), (72, 548), (104, 644)], 9, YELLOW)
    polyline([(322, 452), (354, 548), (322, 644)], 9, YELLOW)

    # Head: big, close-up, ears up (one flopping in alarm).
    polygon([(322, 470), (312, 330), (452, 392)], CAT)
    polygon([(342, 440), (338, 372), (418, 406)], PINK)
    polygon([(648, 478), (764, 344), (796, 508)], CAT)
    polygon([(678, 452), (750, 386), (764, 474)], PINK)
    ellipse(512, 584, 228, 200, CAT)
    # Forehead tabby stripes.
    capsule(452, 398, 452, 442, 12, CAT_DD)
    capsule(512, 390, 512, 436, 12, CAT_DD)
    capsule(572, 398, 572, 442, 12, CAT_DD)
    capsule(300, 540, 356, 556, 11, CAT_D)
    capsule(724, 540, 668, 556, 11, CAT_D)

    # Collar and bell.
    polyline([(372, 742), (512, 786), (652, 742)], 24, TEAL)
    ellipse(512, 792, 34, 34, YELLOW)
    capsule(488, 806, 536, 806, 6, CAT_DD)
    ellipse(512, 820, 8, 8, CAT_DD)

    # Innocent denying face: huge eyes glancing away, brows up, tiny O.
    ellipse(512, 654, 136, 96, CREAM)
    ellipse(420, 548, 62, 76, WHITE)
    ellipse(604, 548, 62, 76, WHITE)
    ellipse(396, 524, 28, 42, BLACK)
    ellipse(580, 524, 28, 42, BLACK)
    ellipse(406, 506, 10, 14, WHITE)
    ellipse(590, 506, 10, 14, WHITE)
    capsule(386, 456, 446, 440, 7, CAT_DD)
    capsule(578, 440, 638, 456, 7, CAT_DD)
    polygon([(486, 612), (538, 612), (512, 642)], PINK_D)
    ellipse(512, 682, 24, 30, (120, 44, 44))
    ellipse(512, 696, 16, 14, PINK)
    ellipse(344, 640, 42, 24, PINK)
    ellipse(680, 640, 42, 24, PINK)
    # Whiskers.
    for x0, y0, x1, y1 in [(392, 636, 292, 618), (392, 662, 300, 676),
                           (632, 636, 758, 618), (632, 662, 750, 676)]:
        capsule(x0, y0, x1, y1, 5, WHITE)
    # (No shock ticks: they fought the banner text.)

    # Front keyboard panel in front of the belly: the cat sits in the
    # middle of the keyboard, front key rows spilling toward the viewer.
    polygon([(44, 1023), (96, 852), (928, 852), (980, 1023)], KEYBD_D)
    polygon([(58, 1012), (108, 864), (916, 864), (966, 1012)], KEYBD)
    front_rows = [(880, 46, 128, 896, "QWERTYUIOP"),
                  (940, 50, 108, 916, "ASDFGHJKL;")]
    for row_y, key_h, x_left, x_right, letters in front_rows:
        step = (x_right - x_left) / len(letters)
        for i, ch in enumerate(letters):
            kx = int(x_left + i * step)
            rrect(kx + 4, row_y, int(kx + step) - 5, row_y + key_h, 9, KEY)
            rrect(kx + 4, row_y + key_h - 10, int(kx + step) - 5,
                  row_y + key_h, 6, KEY_D)
            text(ch, int(kx + step / 2), row_y + 10, 3, INK)
    # Spacebar row.
    rrect(120, 998, 300, 1023, 8, KEY)
    rrect(330, 998, 694, 1023, 8, KEY)
    rrect(724, 998, 904, 1023, 8, KEY)

    # Left front paw resting on the QWERTY row, balancing the ENTER paw.
    ellipse(196, 912, 72, 48, CAT)
    for tx in (152, 196, 240):
        ellipse(tx, 882, 24, 30, CAT)
    capsule(174, 864, 174, 902, 5, CAT_DD)
    capsule(218, 864, 218, 902, 5, CAT_DD)

    # Right paw planted on the glowing ENTER key: the smoking gun.
    # The key is drawn over the front rows; its label stays readable
    # beside the paw.
    rrect(688, 866, 940, 964, 16, YELLOW)
    rrect(698, 874, 930, 956, 13, RED)
    capsule(652, 768, 740, 880, 54, CAT)
    ellipse(748, 912, 82, 58, CAT)
    for tx in (698, 748, 798):
        ellipse(tx, 876, 28, 36, CAT)
    capsule(723, 858, 723, 904, 6, CAT_DD)
    capsule(773, 858, 773, 904, 6, CAT_DD)
    text("ENTER", 882, 904, 3, WHITE)
    # Key-press burst where the paw lands.
    for x0, y0, x1, y1 in [(676, 848, 642, 818), (952, 848, 986, 818)]:
        capsule(x0, y0, x1, y1, 9, YELLOW)


def png_bytes():
    raw = b"".join(b"\x00" + bytes(PX[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


CAPTION = "Me? I was only stopping the email my paw sent to everyone."


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(png_bytes())
    with open("/output/entry.txt", "w", encoding="utf-8") as fh:
        fh.write(CAPTION + "\n")


if __name__ == "__main__":
    main()
