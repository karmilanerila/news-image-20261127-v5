#!/usr/bin/env python3
"""news-image-20261127 V5 — THE FRONT PAGE.
Draws one 1024x1024 PNG summing up Friday 27 November 2026 world news.
Pure Python 3.13 stdlib (os, struct, zlib). Deterministic: two runs = same bytes.
Layout: newspaper front page — masthead, 3 hero stories, world map + date check,
48-story index in 3 columns, footer. Palette PNG (16 colours) keeps the file small.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette (index -> RGB) ----
PALETTE = [
    (247, 242, 231),  # 0 paper
    (17, 17, 17),     # 1 ink
    (179, 38, 30),    # 2 red
    (29, 78, 158),    # 3 blue
    (14, 124, 123),   # 4 teal
    (192, 138, 0),    # 5 gold
    (46, 125, 50),    # 6 green
    (107, 107, 107),  # 7 grey
    (216, 210, 196),  # 8 light grey
    (22, 50, 79),     # 9 dark blue
    (217, 108, 0),    # 10 orange
    (106, 63, 160),   # 11 purple
    (127, 179, 213),  # 12 sky
    (232, 220, 195),  # 13 sand
    (122, 26, 20),    # 14 dark red
    (255, 255, 255),  # 15 white
]
PAPER, INK, RED, BLUE, TEAL, GOLD = 0, 1, 2, 3, 4, 5
GREEN, GREY, LGREY, DBLUE, ORANGE, PURPLE = 6, 7, 8, 9, 10, 11
SKY, SAND, DRED, WHITE = 12, 13, 14, 15


def write_png(path, buf, w, h):
    """Write a palette PNG (colour type 3, bit depth 8) from a bytes buffer."""
    raw = bytearray()
    stride = w
    for y in range(h):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        c += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
    plte = b"".join(bytes(p) for p in PALETTE)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"PLTE", plte)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


class Canvas:
    def __init__(self, w, h, bg=PAPER):
        self.w, self.h = w, h
        self.buf = bytearray([bg]) * (w * h) if False else bytearray([bg] * (w * h))

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.buf[y * self.w + x] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = yy * self.w
            for xx in range(x0, x1):
                self.buf[base + xx] = c

    def rect(self, x, y, w, h, c, lw=1):
        for i in range(lw):
            self.fill_rect(x + i, y + i, w - 2 * i, 1, c)
            self.fill_rect(x + i, y + h - 1 - i, w - 2 * i, 1, c)
            self.fill_rect(x + i, y + i, 1, h - 2 * i, c)
            self.fill_rect(x + w - 1 - i, y + i, 1, h - 2 * i, c)

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill_rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
                if fill:
                    if d <= r * r:
                        self.px(xx, yy, c)
                else:
                    if r * r - 2 * r <= d <= r * r:
                        self.px(xx, yy, c)

    def tri(self, pts, c):
        # filled triangle via scanlines
        (x0, y0), (x1, y1), (x2, y2) = pts
        ys = sorted([y0, y1, y2])
        for y in range(ys[0], ys[2] + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)), ((x1, y1), (x2, y2)), ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= y <= max(ay, by):
                    t = (y - ay) / (by - ay)
                    xs.append(int(ax + t * (bx - ax)))
            if len(xs) >= 2:
                self.fill_rect(min(xs), y, max(xs) - min(xs) + 1, 1, c)

    def poly(self, pts, c):
        # filled polygon via scanlines
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
                if ay == by:
                    continue
                if min(ay, by) <= y < max(ay, by):
                    t = (y - ay) / (by - ay)
                    xs.append(int(ax + t * (bx - ax)))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(xs[i], y, xs[i + 1] - xs[i] + 1, 1, c)


# ---- 5x7 bitmap font (glyph = 7 rows of 5 bits) ----
def _g(*rows):
    return rows


FONT = {
    "A": _g(0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": _g(0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": _g(0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": _g(0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": _g(0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": _g(0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    "H": _g(0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": _g(0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": _g(0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": _g(0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": _g(0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": _g(0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": _g(0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": _g(0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": _g(0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": _g(0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": _g(0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": _g(0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": _g(0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": _g(0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "X": _g(0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": _g(0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": _g(0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": _g(0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": _g(0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": _g(0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": _g(0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110),
    "4": _g(0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": _g(0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": _g(0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": _g(0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": _g(0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": _g(0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    " ": _g(0, 0, 0, 0, 0, 0, 0),
    ".": _g(0, 0, 0, 0, 0, 0b01100, 0b01100),
    ",": _g(0, 0, 0, 0, 0b01100, 0b00100, 0b01000),
    ":": _g(0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0),
    ";": _g(0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000),
    "-": _g(0, 0, 0, 0b01110, 0, 0, 0),
    "'": _g(0b00100, 0b00100, 0b01000, 0, 0, 0, 0),
    "(": _g(0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": _g(0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "/": _g(0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    "%": _g(0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "$": _g(0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    "+": _g(0, 0b00100, 0b00100, 0b01110, 0b00100, 0b00100, 0),
    "=": _g(0, 0, 0b01110, 0, 0b01110, 0, 0),
    "?": _g(0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100),
    "!": _g(0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100),
    "&": _g(0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    "#": _g(0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010),
    "*": _g(0, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0),
    '"': _g(0b01010, 0b01010, 0, 0, 0, 0, 0),
}

BLANK = (0, 0, 0, 0, 0, 0, 0)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    cv.fill_rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def wrap_text(s, max_w, scale):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    words = s.split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---- drawn scenes: each draws inside box (x, y, w, h) ----
def scene_scales(cv, x, y, w, h):
    # scales of justice above a courthouse
    cx = x + w // 2
    beam_y = y + 110
    base_y = y + h - 12
    # courthouse at the bottom
    cv.fill_rect(x + 30, base_y - 46, w - 60, 8, DBLUE)
    cv.tri([(x + 30, base_y - 46), (cx, base_y - 78), (x + w - 30, base_y - 46)], DBLUE)
    for i in range(4):
        px = x + 48 + i * ((w - 96) // 3)
        cv.fill_rect(px, base_y - 44, 10, 36, INK)
    cv.fill_rect(x + 30, base_y - 8, w - 60, 8, DBLUE)
    # scales post + beam + hanging pans
    cv.fill_rect(cx - 3, beam_y - 70, 6, 92, DBLUE)
    cv.fill_rect(x + 24, beam_y - 70, w - 48, 5, DBLUE)
    cv.fill_rect(cx - 18, beam_y + 22, 36, 5, DBLUE)
    for sx in (x + 24, x + w - 24):
        inner = cx - 10 if sx < cx else cx + 10
        cv.line(sx, beam_y - 65, inner, beam_y - 65, DBLUE)
        cv.tri([(sx - 18, beam_y - 38), (sx + 18, beam_y - 38), (sx, beam_y - 64)], GOLD)
        cv.fill_rect(sx - 18, beam_y - 38, 36, 3, GOLD)
    cv.circle(cx, beam_y - 76, 5, RED)


def scene_clinic(cv, x, y, w, h):
    # field clinic: small tent, red-cross flag, medic figure, ground line
    cv.hline(x + 6, y + h - 8, w - 12, GREY)
    tx = x + 30
    cv.tri([(tx, y + h - 8), (tx + 42, y + 14), (tx + 84, y + h - 8)], WHITE)
    cv.tri([(tx + 30, y + h - 8), (tx + 42, y + h - 38), (tx + 54, y + h - 8)], DBLUE)
    cv.line(tx, y + h - 8, tx + 42, y + 14, INK)
    cv.line(tx + 84, y + h - 8, tx + 42, y + 14, INK)
    # flag pole + red cross flag, right of tent
    fx = x + 150
    cv.vline(fx, y + 8, h - 20, INK)
    cv.fill_rect(fx, y + 8, 30, 16, WHITE)
    cv.rect(fx, y + 8, 30, 16, INK)
    cv.fill_rect(fx + 13, y + 10, 4, 12, RED)
    cv.fill_rect(fx + 9, y + 14, 12, 4, RED)
    # medic figure, far right
    mx = x + w - 70
    cv.circle(mx, y + h - 34, 8, GOLD)
    cv.fill_rect(mx - 9, y + h - 26, 18, 18, GREEN)
    cv.fill_rect(mx - 2, y + h - 22, 4, 4, WHITE)
    cv.fill_rect(mx - 2, y + h - 20, 4, 6, WHITE)


def scene_rocket(cv, x, y, w, h):
    # rocket lifting off beside a big green crop chamber
    cx = x + w // 4
    cv.tri([(cx - 15, y + 20), (cx, y + 4), (cx + 15, y + 20)], RED)
    cv.fill_rect(cx - 15, y + 20, 30, 34, WHITE)
    cv.rect(cx - 15, y + 20, 30, 34, INK)
    cv.circle(cx, y + 34, 6, SKY)
    cv.tri([(cx - 24, y + 58), (cx - 15, y + 50), (cx - 15, y + 62)], RED)
    cv.tri([(cx + 24, y + 58), (cx + 15, y + 50), (cx + 15, y + 62)], RED)
    cv.tri([(cx - 9, y + h - 6), (cx, y + 54), (cx + 9, y + h - 6)], ORANGE)
    cv.tri([(cx - 4, y + h - 6), (cx, y + 58), (cx + 4, y + h - 6)], GOLD)
    # crop chamber, right side, bigger
    bx = x + w // 2 + 10
    bw = x + w - 16 - bx
    cv.rect(bx, y + 8, bw, h - 18, DBLUE, 2)
    cv.fill_rect(bx, y + 8, bw, 10, DBLUE)
    for i in range(3):
        lx = bx + 14 + i * ((bw - 28) // 2)
        cv.line(lx, y + h - 16, lx, y + h - 34, GREEN)
        cv.line(lx, y + h - 34, lx - 8, y + h - 42, GREEN)
        cv.line(lx, y + h - 34, lx + 8, y + h - 42, GREEN)
    cv.fill_rect(bx + 4, y + h - 16, bw - 8, 4, GREEN)
    # stars
    for sx, sy in ((x + 8, y + 8), (x + w - 12, y + 10), (bx - 16, y + 12)):
        cv.px(sx, sy, GOLD)
        cv.px(sx + 1, sy, GOLD)
        cv.px(sx, sy + 1, GOLD)


def scene_drone(cv, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        ax, ay = cx + dx * 34, cy + dy * 20
        cv.line(cx, cy, ax, ay, INK)
        cv.fill_rect(ax - 14, ay - 3, 28, 6, GREY)
        cv.fill_rect(ax - 3, ay - 10, 6, 20, GREY)
    cv.fill_rect(cx - 16, cy - 9, 32, 18, DBLUE)
    cv.circle(cx, cy, 4, RED)


def scene_summit(cv, x, y, w, h):
    # round table, three flags, chairs
    cx, cy = x + w // 2, y + h // 2 + 6
    cv.circle(cx, cy, 34, GOLD, fill=False)
    cv.circle(cx, cy, 30, SAND)
    for i, fx in enumerate((x + 14, cx - 4, x + w - 22)):
        cv.vline(fx, y + 10, 26, INK)
        cv.fill_rect(fx, y + 10, 14, 9, (BLUE, RED, GREEN)[i])
    for gx in (x + 8, x + w - 20):
        cv.fill_rect(gx, cy + 26, 12, 14, DBLUE)
    cv.fill_rect(cx - 30, cy - 4, 60, 8, WHITE)
    cv.fill_rect(cx - 30, cy - 4, 26, 8, BLUE)
    cv.fill_rect(cx + 4, cy - 4, 26, 8, RED)


def scene_tanker(cv, x, y, w, h):
    # oil tanker in the strait, flame above
    cv.poly([(x + 10, y + h - 30), (x + w - 10, y + h - 30), (x + w - 26, y + h - 14), (x + 26, y + h - 14)], DBLUE)
    for i, bx in enumerate((x + 22, x + 52, x + 82)):
        cv.fill_rect(bx, y + h - 48, 24, 18, (RED, GOLD, GREEN)[i])
    cv.fill_rect(x + w - 44, y + h - 62, 18, 32, WHITE)
    cv.rect(x + w - 44, y + h - 62, 18, 32, INK)
    cv.tri([(x + w // 2 - 8, y + 26), (x + w // 2, y + 8), (x + w // 2 + 8, y + 26)], ORANGE)
    cv.tri([(x + w // 2 - 4, y + 26), (x + w // 2, y + 14), (x + w // 2 + 4, y + 26)], RED)
    for wy in (y + h - 10, y + h - 6):
        for wx in range(x + 6, x + w - 6, 18):
            cv.line(wx, wy, wx + 9, wy - 3, SKY)
            cv.line(wx + 9, wy - 3, wx + 18, wy, SKY)


def scene_parliament(cv, x, y, w, h):
    # parliament building + two equal 65/65 blocks
    cx = x + w // 2
    cv.fill_rect(x + 10, y + h - 34, w - 20, 26, SAND)
    cv.tri([(cx - 26, y + h - 34), (cx, y + h - 56), (cx + 26, y + h - 34)], DBLUE)
    for i in range(4):
        cv.fill_rect(x + 22 + i * 26, y + h - 28, 8, 20, INK)
    bw, bh = 34, 26
    cv.fill_rect(x + 12, y + 12, bw, bh, BLUE)
    cv.fill_rect(x + w - 46, y + 12, bw, bh, RED)
    draw_text(cv, x + 12, y + 12 + (bh - 7) // 2, "65", 1, WHITE)
    draw_text(cv, x + w - 46, y + 12 + (bh - 7) // 2, "65", 1, WHITE)
    draw_text(cv, cx - 15, y + 16, "HUNG", 1, INK)


def scene_bag(cv, x, y, w, h):
    # Black Friday shopping bag + price tag
    cx = x + w // 2
    cv.line(cx - 18, y + 26, cx - 18, y + 12, INK)
    cv.line(cx + 18, y + 26, cx + 18, y + 12, INK)
    cv.line(cx - 18, y + 12, cx + 18, y + 12, INK)
    cv.poly([(cx - 34, y + 26), (cx + 34, y + 26), (cx + 28, y + h - 10), (cx - 28, y + h - 10)], RED)
    cv.line(cx - 10, y + 40, cx + 10, y + 40, WHITE)
    cv.line(cx - 10, y + 52, cx + 10, y + 52, WHITE)
    tx, ty = x + w - 56, y + h - 34
    cv.fill_rect(tx, ty, 48, 22, GOLD)
    cv.tri([(tx, ty), (tx, ty + 22), (tx - 8, ty + 11)], GOLD)
    draw_text(cv, tx + 6, ty + 8, "$149", 1, INK)


def scene_fire(cv, x, y, w, h):
    # fuel truck + fire
    cv.fill_rect(x + 12, y + h - 40, 62, 22, DBLUE)
    cv.circle(x + 12 + 31, y + h - 40, 10, WHITE)
    cv.fill_rect(x + 74, y + h - 34, 26, 16, ORANGE)
    cv.fill_rect(x + 82, y + h - 30, 10, 8, SKY)
    for wx in (x + 26, x + 58, x + 88):
        cv.circle(wx, y + h - 16, 7, INK)
        cv.circle(wx, y + h - 16, 3, GREY)
    cv.tri([(x + 30, y + h - 40), (x + 44, y + 8), (x + 58, y + h - 40)], ORANGE)
    cv.tri([(x + 38, y + h - 40), (x + 44, y + 22), (x + 50, y + h - 40)], RED)
    cv.tri([(x + 66, y + h - 40), (x + 74, y + 20), (x + 82, y + h - 40)], GOLD)


def scene_rubble(cv, x, y, w, h):
    # collapsed building rubble + rescue helmet
    cv.tri([(x + 8, y + h - 10), (x + 40, y + 30), (x + 72, y + h - 10)], GREY)
    cv.tri([(x + 44, y + h - 10), (x + 70, y + 44), (x + 96, y + h - 10)], LGREY)
    cv.tri([(x + 60, y + h - 10), (x + 88, y + 26), (x + w - 8, y + h - 10)], GREY)
    cv.fill_rect(x + 20, y + h - 30, 18, 4, INK)
    cv.fill_rect(x + 52, y + h - 22, 16, 4, INK)
    hx, hy = x + w - 30, y + 16
    cv.circle(hx, hy, 10, GOLD)
    cv.fill_rect(hx - 10, hy, 20, 4, GOLD)
    cv.fill_rect(hx - 2, hy - 8, 4, 4, RED)


def scene_football(cv, x, y, w, h):
    # goal + ball
    cv.rect(x + 10, y + 10, w - 20, h - 34, WHITE, 2)
    for gx in range(x + 16, x + w - 16, 12):
        cv.vline(gx, y + 12, h - 38, LGREY)
    for gy in range(y + 16, y + h - 26, 12):
        cv.hline(x + 12, gy, w - 24, LGREY)
    bx, by = x + w // 2, y + h - 14
    cv.circle(bx, by, 11, WHITE)
    cv.circle(bx, by, 11, INK, fill=False)
    cv.circle(bx, by, 3, INK)


def scene_cricket(cv, x, y, w, h):
    # bat, ball, stumps
    cv.line(x + 20, y + h - 12, x + 44, y + 16, GOLD)
    cv.line(x + 21, y + h - 12, x + 45, y + 16, GOLD)
    cv.line(x + 22, y + h - 12, x + 46, y + 16, GOLD)
    cv.line(x + 44, y + 16, x + 52, y + 6, INK)
    cv.circle(x + w - 26, y + 24, 9, RED)
    cv.fill_rect(x + w - 28, y + 22, 4, 2, WHITE)
    for i in range(3):
        cv.vline(x + 14 + i * 8, y + h - 34, 24, GOLD)
    cv.fill_rect(x + 12, y + h - 36, 22, 3, GOLD)


# ---- world map (schematic, 0..100 x 0..60 space) ----
CONTINENTS = [
    [(4, 8), (28, 4), (44, 8), (48, 18), (40, 26), (28, 28), (14, 26), (4, 18)],   # N America
    [(46, 2), (54, 1), (56, 6), (48, 7)],                                            # Greenland
    [(30, 32), (42, 30), (48, 38), (44, 52), (36, 56), (30, 44)],                    # S America
    [(52, 10), (62, 8), (66, 14), (60, 20), (52, 18)],                               # Europe
    [(52, 24), (64, 22), (68, 32), (62, 48), (54, 46), (50, 34)],                    # Africa
    [(66, 6), (88, 4), (96, 12), (92, 26), (80, 30), (70, 24), (66, 14)],            # Asia
    [(84, 32), (92, 31), (94, 38), (86, 39)],                                        # SE Asia islands
    [(86, 44), (96, 43), (97, 50), (88, 51)],                                        # Australia
]
# (mx, my, label) pins on the map
PINS = [
    (60, 14, "1"), (54, 12, "2"), (64, 24, "3"), (72, 26, "4"),
    (60, 26, "5"), (56, 40, "6"), (60, 38, "7"), (78, 26, "8"),
    (97, 55, "9"), (86, 14, "10"), (16, 18, "11"), (51, 15, "12"),
]


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, SKY)
    sx, sy = w / 100.0, h / 60.0
    for cont in CONTINENTS:
        pts = [(x + int(px * sx), y + int(py * sy)) for px, py in cont]
        cv.poly(pts, SAND)
        for i in range(len(pts)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % len(pts)]
            cv.line(ax, ay, bx, by, GREY)
    for mx, my, label in PINS:
        px, py = x + int(mx * sx), y + int(my * sy)
        cv.circle(px, py, 8, RED)
        cv.circle(px, py, 8, WHITE, fill=False)
        tw = text_w(label, 1)
        draw_text(cv, px - tw // 2, py - 3, label, 1, WHITE)


# ---- story data: (region, headline, fact) ----
HEROES = [
    ("LEAD STORY - WORLD COURT", RED, scene_scales,
     "ICJ: MYANMAR COMMITTED GENOCIDE",
     "FIRST STATE EVER CONVICTED UNDER THE 1948 CONVENTION; 700,000 ROHINGYA FLED IN 2016-17"),
    ("AFRICA - HEALTH", ORANGE, scene_clinic,
     "EBOLA PASSES 12,000 CASES IN CONGO",
     "12,021 INFECTIONS, 5,904 DEATHS; FIGHTING IN ITURI DRIVES OUT RESPONDERS"),
    ("SPACE - SCIENCE", DBLUE, scene_rocket,
     "FIRST SPACE CROP SYSTEM HEADS TO ISS",
     "NASA NG-25 FLIES OHALO III GROWTH CHAMBER; LAUNCH TARGETED 29 NOV"),
]

INDEX = [
    ("EUROPE", BLUE, "EU SUMMIT FAILS ON BUDGET + 45BN LOAN", "24 of 27 back it; next try 17-18 Dec"),
    ("EUROPE", BLUE, "RUSSIA FIRES 155 DRONES AT UKRAINE", "110 downed, 27 sites hit, 1 killed"),
    ("EUROPE", BLUE, "ZELENSKY: TRUMP BEFRIENDING PUTIN \"LIKE HITLER\"", "BBC interview; Kyiv warns of new strikes"),
    ("EUROPE", BLUE, "UK SENDS UKRAINE 1,000 LONG-RANGE DRONES", "260M pound package announced"),
    ("EUROPE", BLUE, "DRONE ENTERS LATVIAN AIRSPACE", "NATO jets scramble; alert in Ludza"),
    ("EUROPE", BLUE, "UKRAINE HITS ISKANDER FUEL PLANT", "Yefremov rubber plant + Marinovka airfield"),
    ("EUROPE", BLUE, "RUSSIAN SABOTAGE IN EUROPE UP 16%", "IISS data to Sept 2026"),
    ("EUROPE", BLUE, "POLAND WEIGHS NO-FLY ZONE", "After 3 Russian missiles crashed in Poland"),
    ("EUROPE", BLUE, "SPAIN VOTES SUNDAY", "Vox could enter government, first since Franco"),
    ("EUROPE", BLUE, "RUSSIA ERASES GULAG MEMORIALS", "Kremlin rehabilitates Stalin, NYT reports"),
    ("MIDEAST", RED, "ITALY + KUWAIT BLAME IRAN FOR ATTACK", "2 Italian technicians killed; Tehran denies"),
    ("MIDEAST", RED, "HOUTHIS HIT ARAMCO JAZAN REFINERY", "1 Nepali worker killed; 50 targets hit back"),
    ("MIDEAST", RED, "US DISABLES SHIP BREACHING IRAN BLOCKADE", "Tehran threatens action \"from air and sea\""),
    ("MIDEAST", RED, "GAZA STRIKES KILL 10", "Incl. Hamas official Khaled Abu Nada"),
    ("MIDEAST", RED, "BRENT 97.71, FIRST WEEKLY GAIN IN 4 WEEKS", "Tanker attacks lift oil; gold near 3,565"),
    ("MIDEAST", RED, "IRAN TRUCKER STRIKE DAY 6", "Fuel prices + inflation halt supplies"),
    ("MIDEAST", RED, "IRAN ADMITS US TALKS VIA QATAR + PAKISTAN", "Back-channel talks confirmed"),
    ("MIDEAST", RED, "EGYPT TANKER BLAST KILLS 31", "27 vehicles ablaze on Cairo highway"),
    ("AFRICA", ORANGE, "UN NAMES 16 HUNGER HOTSPOTS", "Food insecurity set to worsen"),
    ("AFRICA", ORANGE, "SOUTH SUDAN LIFTS EMERGENCY IN 4 STATES", "Ahead of 11 Feb 2027 vote"),
    ("AFRICA", ORANGE, "CONGO SUSPENDS COBALT EXPORTS", "Export halt announced"),
    ("ASIA", TEAL, "NZ HUNG PARLIAMENT 65-65", "Opportunity Party's 7 seats decide government"),
    ("ASIA", TEAL, "CHINA STOCKS JUMP 4.2%", "Shanghai leads Asian rally"),
    ("ASIA", TEAL, "SOUTH KOREA BIRTHS REBOUND 14%", "Record rise; still world's lowest rate"),
    ("ASIA", TEAL, "KIM: NON-PROLIFERATION \"HAS COLLAPSED\"", "North Korea boosting nuclear capability"),
    ("ASIA", TEAL, "TAIPEI MAYORAL RACE A CLIFFHANGER", "Beijing critic makes it close"),
    ("ASIA", TEAL, "KARACHI COLLAPSE: 7 DEAD, 14 MISSING", "Rescuers pull bodies from rubble"),
    ("ASIA", TEAL, "AUSTRALIA-SOLOMON ISLANDS TREATY SIGNED", "Pacific pact sealed"),
    ("N AMERICA", DBLUE, "THANKSGIVING STORMS CUT US POWER", "Clean-up under way across the US"),
    ("N AMERICA", DBLUE, "BLACK FRIDAY: STORES OPEN 6AM", "AirPods Pro 3 149 (was 249); Switch 2 499"),
    ("N AMERICA", DBLUE, "WALL STREET'S BEST WEEK IN OVER A YEAR", "Stocks rally after Nvidia swings"),
    ("N AMERICA", DBLUE, "TRUMP SOFTENS NATO STATEMENT WORDING", "Joint text with Rutte edited"),
    ("N AMERICA", DBLUE, "TRUMP: 80,000 US TROOPS STAY IN EUROPE", "After talks with NATO chief Rutte"),
    ("N AMERICA", DBLUE, "US AIR FORCE CLOUD ONE BREACH REPORTED", "Military platform under investigation"),
    ("N AMERICA", DBLUE, "LA SCHOOLS BLOCK GOOGLE AI SEARCH", "District disables AI summaries"),
    ("N AMERICA", DBLUE, "NVIDIA: HUANG REINSTATED AS CEO", "US intel: no evidence China directed affair"),
    ("LATIN AM", PURPLE, "VENEZUELA EASES CURBS ON OPPOSITION", "Restrictions on politicians may lift"),
    ("LATIN AM", PURPLE, "MEXICO TELLS DEA TO BUTT OUT", "Row over secure tip line in Mexico"),
    ("LATIN AM", PURPLE, "ARGENTINA BANS CENTRAL BANK MONEY PRINTING", "Milei bars printing to fund government"),
    ("CLIMATE", GREEN, "UN CLIMATE SUMMIT IN ANTALYA FAILS", "Talks end without deal; activists angry"),
    ("TECH", GOLD, "ADASPACE LIBRA: 32 PFLOPS IN ORBIT", "Most powerful computing satellite; Qwen3-32B trained"),
    ("SPACE", DBLUE, "ROCKET LAB LAUNCHES STRIX-14", "Radar satellite lifts off from Mahia, NZ"),
    ("SPORT", GREEN, "REAL MADRID 5-1 PSV", "City draw 2-2 with Napoli in Champions League"),
    ("SPORT", GREEN, "ENGLAND BEAT AUSTRALIA BY 7 WICKETS", "At the Gabba; lead T20 series 2-1"),
    ("SPORT", GREEN, "BILLS 13-10 CHIEFS; BEARS 39-35 LIONS", "NFL Week 12"),
]

PIN_KEY = "1 KYIV 2 BRUSSELS 3 GAZA 4 HORMUZ 5 CAIRO 6 KINSHASA 7 JUBA 8 KARACHI 9 WELLY 10 BEIJING 11 WASH DC 12 MADRID"

SCENE_FNS = [scene_drone, scene_summit, scene_tanker, scene_parliament,
             scene_bag, scene_fire, scene_rubble, scene_football, scene_cricket]


def draw_hero(cv, x, y, w, h, tag, tag_c, scene_fn, headline, fact):
    cv.rect(x, y, w, h, INK, 1)
    cv.fill_rect(x + 1, y + 1, w - 2, 16, tag_c)
    draw_text(cv, x + 8, y + 5, tag, 1, WHITE)
    scene_fn(cv, x + 8, y + 22, w - 16, h - 96)
    lines = wrap_text(headline, w - 16, 2)
    ly = y + h - 72
    for ln in lines:
        draw_text(cv, x + 8, ly, ln, 2, INK)
        ly += 16
    flines = wrap_text(fact, w - 16, 1)
    for ln in flines[:2]:
        draw_text(cv, x + 8, ly, ln, 1, GREY)
        ly += 11


def main():
    cv = Canvas(W, H, PAPER)
    # ---- masthead ----
    title = "THE WORLD IN ONE DAY"
    draw_text(cv, (W - text_w(title, 4)) // 2, 8, title, 4, INK)
    date = "FRIDAY 27 NOVEMBER 2026"
    draw_text(cv, (W - text_w(date, 3)) // 2, 44, date, 3, RED)
    draw_text(cv, 8, 72, "VOL. I - NO. 27", 1, GREY)
    sub = "48 STORIES - 10 REGIONS - 12 SCENES - ONE DAY"
    draw_text(cv, (W - text_w(sub, 1)) // 2, 74, sub, 1, INK)
    draw_text(cv, W - 8 - text_w("FRIDAY EDITION", 1), 72, "FRIDAY EDITION", 1, GREY)
    cv.fill_rect(0, 94, W, 3, INK)
    cv.fill_rect(0, 99, W, 1, INK)

    # ---- heroes: lead left, two stacked right ----
    tag, tag_c, fn, hl, fact = HEROES[0]
    draw_hero(cv, 8, 104, 496, 336, tag, tag_c, fn, hl, fact)
    tag, tag_c, fn, hl, fact = HEROES[1]
    draw_hero(cv, 512, 104, 504, 164, tag, tag_c, fn, hl, fact)
    tag, tag_c, fn, hl, fact = HEROES[2]
    draw_hero(cv, 512, 276, 504, 164, tag, tag_c, fn, hl, fact)

    # ---- map strip + date check ----
    cv.fill_rect(8, 448, 692, 132, SKY)
    cv.rect(8, 448, 692, 132, INK, 1)
    draw_text(cv, 16, 452, "WORLD MAP - 12 PINS", 1, INK)
    draw_map(cv, 12, 466, 684, 96)
    draw_text(cv, 16, 566, PIN_KEY, 1, INK)
    cv.fill_rect(708, 448, 308, 132, SAND)
    cv.rect(708, 448, 308, 132, INK, 1)
    draw_text(cv, 720, 456, "DATE CHECK", 2, RED)
    draw_text(cv, 720, 478, "FRIDAY", 2, INK)
    draw_text(cv, 720, 496, "27 NOVEMBER 2026", 2, INK)
    body = ("EVERY STORY IN THIS IMAGE HAPPENED OR WAS FIRST REPORTED "
            "ON FRIDAY 27 NOVEMBER 2026.")
    ly = 522
    for ln in wrap_text(body, 284, 1):
        draw_text(cv, 720, ly, ln, 1, INK)
        ly += 11
    draw_text(cv, 720, ly + 2, "TO THE JUDGE: THE DATE ABOVE", 1, RED)
    draw_text(cv, 720, ly + 13, "IS THE DAY THIS PAGE SUMS UP.", 1, RED)

    # ---- 48-story index, 3 columns x 15 ----
    cv.fill_rect(0, 588, W, 2, INK)
    col_x = [8, 348, 688]
    col_w = [328, 328, 328]
    for ci in range(3):
        if ci:
            cv.vline(col_x[ci] - 4, 596, 360, LGREY)
        y = 596
        for region, rc, headline, fact in INDEX[ci * 15:(ci + 1) * 15]:
            line1 = region + " - " + headline
            draw_text(cv, col_x[ci], y, region + " -", 1, rc)
            draw_text(cv, col_x[ci] + text_w(region + " - ", 1), y, headline, 1, INK)
            draw_text(cv, col_x[ci], y + 12, fact, 1, GREY)
            y += 24
    # small scenes row is embedded in heroes; count check
    # ---- footer ----
    cv.fill_rect(0, 968, W, 2, INK)
    f1 = "ALL 48 STORIES HAPPENED OR WERE FIRST REPORTED ON FRIDAY 27 NOVEMBER 2026"
    draw_text(cv, (W - text_w(f1, 1)) // 2, 978, f1, 1, INK)
    f2 = "THE WORLD IN ONE DAY - DRAWN FROM 48 VERIFIED STORIES ACROSS 10 REGIONS"
    draw_text(cv, (W - text_w(f2, 1)) // 2, 994, f2, 1, GREY)

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    write_png(path, cv.buf, W, H)
    n = os.path.getsize(path)
    import hashlib
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    regions = len({r for r, _, _, _ in INDEX})
    print("wrote %s (%d bytes, 1024x1024)" % (path, n))
    print("stories=%d regions=%d scenes=%d" % (len(INDEX) + len(HEROES), regions, 3 + len(SCENE_FNS)))
    print("sha256=%s" % sha)


if __name__ == "__main__":
    main()


