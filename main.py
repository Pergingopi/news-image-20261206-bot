#!/usr/bin/env python3
"""The World Today - Sunday 6 December 2026.

Draws a 1024x1024 newspaper front page summing up the day's world news,
using only the Python standard library (a hand-rolled PNG encoder and a
5x7 bitmap font). No network, no installed packages, deterministic output.

Layout is flow-based: every section returns the y where it ends, so wrapped
headlines and body text can never overlap the next section.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (178, 34, 34)
BLUE = (30, 64, 120)
ORANGE = (214, 96, 20)
GOLD = (176, 141, 28)
GREY = (90, 86, 78)

# --- 5x7 bitmap font: each glyph is 7 rows of 5 bits -----------------------
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "01100"),
    ";": ("00000", "01100", "00000", "01100", "00100", "01000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, t, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t <= d <= r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts

        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(ay, cy + 1):
            if y < by:
                xa, xb = edge(ax, ay, bx, by, y), edge(ax, ay, cx, cy, y)
            else:
                xa, xb = edge(bx, by, cx, cy, y), edge(ax, ay, cx, cy, y)
            for x in range(int(min(xa, xb)), int(max(xa, xb)) + 1):
                self.set(x, y, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s.upper():
            g = FONT.get(ch, FONT[" "])
            for r, row in enumerate(g):
                for col, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + col * scale, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_center(self, y, s, scale, c, cx=512):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, c)

    def wrap(self, x, y, s, scale, color, max_w, leading=None):
        """Word-wrap text; returns y after the last line."""
        if leading is None:
            leading = 9 * scale
        words = s.split(" ")
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        for ln in lines:
            self.text(x, y, ln, scale, color)
            y += leading
        return y

    def png_bytes(self):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * self.w * 3:(y + 1) * self.w * 3]

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(
                ">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# --- pictograms: each draws inside a ~64x64 box at (x, y) -------------------
def icon_scales(cv, x, y):
    cv.rect(x + 28, y + 6, 8, 40, INK)
    cv.rect(x + 6, y + 6, 52, 8, INK)
    cv.triangle(x + 6, y + 46, x + 30, y + 46, x + 18, y + 22, INK)
    cv.triangle(x + 34, y + 46, x + 58, y + 46, x + 46, y + 22, INK)
    cv.rect(x + 14, y + 52, 36, 8, INK)


def icon_flame(cv, x, y):
    cv.triangle(x + 32, y + 2, x + 6, y + 52, x + 58, y + 52, ORANGE)
    cv.triangle(x + 32, y + 24, x + 20, y + 52, x + 44, y + 52, RED)
    cv.rect(x + 4, y + 52, 56, 8, INK)


def icon_pickaxe(cv, x, y):
    cv.rect(x + 8, y + 12, 48, 8, INK)
    cv.rect(x + 28, y + 8, 8, 48, INK)
    cv.triangle(x + 4, y + 12, x + 16, y + 24, x + 4, y + 24, INK)
    cv.triangle(x + 60, y + 12, x + 48, y + 24, x + 60, y + 24, INK)
    cv.rect(x + 16, y + 52, 32, 8, GOLD)


def icon_bitcoin(cv, x, y):
    cv.disc(x + 32, y + 32, 30, GOLD)
    cv.ring(x + 32, y + 32, 30, 4, INK)
    cv.text(x + 22, y + 18, "B", 2, INK)


# --- sections: each returns the y where it ends -----------------------------
def kicker(cv, x, y, w, label, color, fg=PAPER, right=None):
    cv.rect(x, y, w, 30, color)
    cv.text(x + 12, y + 7, label, 2, fg)
    if right:
        cv.text(x + w - 12 - cv.text_width(right, 2), y + 7, right, 2, fg)
    return y + 30


def draw():
    cv = Canvas(W, H, PAPER)
    cv.hline(14, 14, W - 28, INK, 3)
    cv.hline(14, H - 15, W - 28, INK, 3)
    cv.vline(14, 14, H - 28, INK, 3)
    cv.vline(W - 15, 14, H - 28, INK, 3)

    # Masthead
    cv.text_center(34, "THE WORLD TODAY", 8, INK)
    cv.hline(40, 128, W - 80, INK, 4)
    cv.text_center(142, "SUNDAY 6 DECEMBER 2026", 3, RED)
    cv.text_center(168, "THE DAY IN FOUR STORIES - FORT HOOD - FUJIAN - REKO DIQ - BITCOIN",
                   2, GREY)
    cv.hline(40, 196, W - 80, INK, 2)

    # Story 1: Fort Hood execution (lead, full width)
    y = 214
    y = kicker(cv, 40, y, 944, "FORT HOOD, TEXAS", INK, right="THE LEAD STORY")
    y += 12
    icon_scales(cv, 900, y)
    y = cv.wrap(40, y, "ARMY EXECUTES FORT HOOD GUNMAN BY FIRING SQUAD", 5,
                INK, 840, leading=44)
    y += 10
    y = cv.wrap(40, y, "NIDAL HASAN, THE FORMER ARMY MAJOR WHO SHOT DEAD 13 PEOPLE AT FORT HOOD IN "
                   "2009, WAS EXECUTED BY FIRING SQUAD ON SATURDAY. THE U.S. SUPREME COURT REFUSED "
                   "A FINAL PLEA TO HALT THE EXECUTION.", 2, INK, 944, leading=20)
    y += 8
    cv.hline(40, y, 944, INK, 2)

    # Stories 2 and 3: two columns
    y += 10
    top = y
    col_w, gap = 462, 20
    left_end = right_end = top
    # --- China tunnel fire (left)
    x = 40
    yy = kicker(cv, x, top, col_w, "FUJIAN, CHINA", RED)
    yy += 10
    icon_flame(cv, x + col_w - 68, yy)
    yy = cv.wrap(x, yy, "TUNNEL BLAZE KILLS 26 IN CHINA", 4, INK, col_w - 76,
                 leading=36)
    yy += 8
    yy = cv.wrap(x, yy, "A LORRY CAUGHT FIRE INSIDE A HIGHWAY TUNNEL ON THE SHENYANG-HAIKOU "
                   "EXPRESSWAY IN FUDING, FUJIAN PROVINCE. 26 PEOPLE DIED IN THE BLAZE AND SMOKE, "
                   "STATE MEDIA SAID.", 2, INK, col_w, leading=20)
    left_end = yy
    # --- Pakistan mine attack (right)
    x = 40 + col_w + gap
    yy = kicker(cv, x, top, col_w, "REKO DIQ, PAKISTAN", BLUE)
    yy += 10
    icon_pickaxe(cv, x + col_w - 68, yy)
    yy = cv.wrap(x, yy, "MINE ATTACK: 8 HOSTAGES KILLED", 4, INK, col_w - 76,
                 leading=36)
    yy += 8
    yy = cv.wrap(x, yy, "GUNMEN STORMED THE REKO DIQ COPPER MINE IN BALOCHISTAN AND HELD ABOUT 30 "
                   "STAFF HOSTAGE. EIGHT HOSTAGES DIED, INCLUDING AUSTRALIAN AND SOUTH AFRICAN "
                   "NATIONALS, BEFORE SECURITY FORCES KILLED THE ATTACKERS.", 2, INK, col_w,
                 leading=20)
    right_end = yy
    y = max(left_end, right_end) + 8
    cv.hline(40, y, 944, INK, 2)

    # Story 4: Bitcoin (full width)
    y += 10
    y = kicker(cv, 40, y, 944, "MARKETS", GOLD, fg=INK)
    y += 12
    icon_bitcoin(cv, 900, y)
    y = cv.wrap(40, y, "BITCOIN BELOW $48,000", 5, INK, 840, leading=44)
    y += 10
    y = cv.wrap(40, y, "THE QUANTUM SCARE DEEPENS THE ROUT: AFTER THE NSA WARNED AI BREAKTHROUGHS "
                   "COULD THREATEN TODAY'S ENCRYPTION, BITCOIN FELL BELOW $50,000 ON FRIDAY AND KEPT "
                   "SLIDING TO ITS LOWEST SINCE EARLY 2024 - ABOUT 60% BELOW ITS OCTOBER 2025 PEAK.",
                2, INK, 944, leading=20)
    y += 8
    cv.hline(40, y, 944, INK, 2)

    # Footer ticker: four more stories
    y += 10
    cv.text(40, y, "ALSO TODAY:", 2, RED)
    y += 24
    y = cv.wrap(40, y, "TRUMP NAMES MIKE WALTZ PRESS SECRETARY * U.S. F-16 DOWN OVER STRAIT OF "
                   "HORMUZ, PILOT RESCUED * MI6 CHIEF: OVER 600,000 RUSSIAN TROOPS KILLED IN "
                   "UKRAINE * EX-TRUMP ADVISER JOHN BOLTON JAILED FOR SIX MONTHS", 2, INK, 944,
                leading=18)
    y += 8
    cv.text_center(y, "THE WORLD TODAY - SUNDAY 6 DECEMBER 2026", 2, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = draw().png_bytes()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, 1024x1024")


if __name__ == "__main__":
    main()
