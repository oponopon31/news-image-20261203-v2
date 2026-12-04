"""News image entry: open-magazine spread of Thursday 3 December 2026.

Draws a 1024x1024 PNG with only the Python standard library: a square
open-magazine spread. Left page (white) carries the three lead stories as
big flat-illustration circles (Kyiv building, Riyadh tower, Kim's train),
the date, and a yellow WORLD NEWS footer. Right page (dark) carries the
"ALSO ON THURSDAY 3 DECEMBER" list of stories 4-40 in three columns, each
with its number badge and its source, plus a date-check line and a sources
line. All 40 stories were verified as dated Thursday 3 December 2026.

Run: python3 -P -s main.py
Writes entry.png into MAKEFUN_OUTPUT_DIR when set, else /output when it
exists, else the directory holding this file.
"""

import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

W = 1024
H = 1024

# --- palette ---------------------------------------------------------------
PINK = (232, 210, 213)      # backdrop behind the spread
SHADOW = (208, 182, 186)    # spread drop shadow
WHITE = (255, 255, 255)
DARK = (30, 30, 36)         # right page
DARK2 = (44, 44, 52)        # right page column divider
YELLOW = (248, 196, 24)
YELLOW_D = (232, 176, 12)
BLACK = (18, 18, 20)
GREY = (96, 96, 100)
NAVY = (40, 44, 96)         # night sky in the Kyiv circle
NAVY_D = (26, 29, 66)       # buildings
NAVY_DD = (20, 23, 52)
RED = (198, 52, 40)         # page-number squares
BROWN = (178, 96, 54)       # Riyadh dusk sky
SKY = (142, 200, 235)       # train circle sky
TRAIN_R = (196, 52, 44)
CREAM = (246, 232, 196)
SMOKE = (120, 122, 140)
ORANGE = (232, 120, 52)
SRC_Y = (238, 196, 80)      # source tags on the dark page


# --- canvas ----------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.pix = bytearray(w * h * 3)
        for i in range(w * h):
            self.pix[i * 3] = colour[0]
            self.pix[i * 3 + 1] = colour[1]
            self.pix[i * 3 + 2] = colour[2]
        self.clip = None  # (cx, cy, r) circle clip, or None

    def set(self, x, y, colour):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        if self.clip is not None:
            cx, cy, r = self.clip
            dx = x - cx
            dy = y - cy
            if dx * dx + dy * dy > r * r:
                return
        i = (y * self.w + x) * 3
        self.pix[i] = colour[0]
        self.pix[i + 1] = colour[1]
        self.pix[i + 2] = colour[2]

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, colour)

    def circle(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            half = int(math.sqrt(max(0, r * r - dy * dy)))
            for xx in range(cx - half, cx + half + 1):
                self.set(xx, yy, colour)

    def ring(self, cx, cy, r, thick, colour):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = math.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
                if r - thick <= d <= r:
                    self.set(xx, yy, colour)

    def line(self, x0, y0, x1, y1, colour, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = int(round(x0 + dx * s / steps))
            y = int(round(y0 + dy * s / steps))
            for ty in range(thick):
                for tx in range(thick):
                    self.set(x + tx, y + ty, colour)

    def poly(self, pts, colour):
        # scanline fill of a simple polygon
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.set(x, y, colour)

    def star(self, cx, cy, r_out, r_in, colour, points=8):
        pts = []
        for i in range(points * 2):
            ang = math.pi * i / points - math.pi / 2
            r = r_out if i % 2 == 0 else r_in
            pts.append((int(cx + r * math.cos(ang)),
                        int(cy + r * math.sin(ang))))
        self.poly(pts, colour)


# --- 5x7 bitmap font (uppercase, digits, punctuation) ----------------------
def _g(*rows):
    return rows


FONT = {
    "A": _g(".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": _g("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": _g(".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": _g("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": _g("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": _g("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": _g(".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": _g("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": _g(".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": _g("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": _g("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": _g("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": _g("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": _g("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": _g(".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": _g("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": _g(".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": _g("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": _g(".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": _g("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": _g("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": _g("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "X": _g("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": _g("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": _g("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": _g(".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": _g("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": _g(".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": _g("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": _g("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": _g("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": _g("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": _g("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": _g(".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": _g(".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": _g(".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": _g(".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": _g(".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": _g(".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": _g(".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": _g("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": _g(".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": _g("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": _g("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "$": _g("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": _g(".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": _g("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": _g(".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "(": _g("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": _g(".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "+": _g(".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": _g(".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "·": _g(".....", ".....", ".....", ".##..", ".##..", ".....", "....."),
    '"': _g(".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
}


def text_width(s, scale, adv=None):
    if adv is None:
        adv = 6 * scale
    return len(s) * adv if s else 0


def draw_text(cv, x, y, s, scale, colour, adv=None):
    if adv is None:
        adv = 6 * scale
    s = s.upper().replace("’", "'").replace("—", "-")
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "#":
                    cv.rect(cx + c * scale, y + r * scale, scale, scale,
                            colour)
        cx += adv
    return cx - x


def wrap_text(s, scale, maxw, adv=None):
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(trial, scale, adv) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_block(cv, x, y, s, scale, colour, maxw, leading=None, adv=None):
    if leading is None:
        leading = 7 * scale + 2
    lines = wrap_text(s, scale, maxw, adv)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * leading, ln, scale, colour, adv)
    return len(lines) * leading


def draw_centred(cv, cx, y, s, scale, colour):
    w = text_width(s, scale)
    draw_text(cv, cx - w // 2, y, s, scale, colour)


# --- story data ------------------------------------------------------------
# (number, short title, source) -- every story verified dated 3 Dec 2026.
ITEMS = [
    (4, "NATO SPLIT ON INTERCEPTS", "AL JAZEERA"),
    (5, "UAE QUITS SUDAN QUAD", "JFEED"),
    (6, "OIL CLIMBS A THIRD DAY", "REUTERS"),
    (7, "DOLLAR HITS 21-MONTH HIGH", "REUTERS"),
    (8, "BITCOIN SLIPS BELOW $60K", "GAZEWIRE"),
    (9, "NVIDIA CHIEF FACES SENATE", "TECHSTRONG"),
    (10, "PAPUA RIOT TOLL HITS 10", "REUTERS"),
    (11, "CLIPPER FLIES PAST EARTH", "NASA"),
    (12, "SEOUL ADMITS 2024 FAIL", "AJU PRESS"),
    (13, "ISS CREW TESTS DRUGS", "NASA"),
    (14, "EGYPT SETS ISRAEL TERMS", "JERUSALEM POST"),
    (15, "CHINA DROPS DENUCLEAR", "JOONGANG"),
    (16, "TWO MORE TANKERS HIT MINES", "AJU PRESS"),
    (17, "TRUMP PARDONS JOE LOUIS", "REUTERS"),
    (18, "BURNHAM DEFENDS UK-EU DEAL", "BBC"),
    (19, "BENNETT BLOCKS EISENKOT", "REUTERS"),
    (20, "US $126M FOR PHILIPPINES", "BUSINESSWORLD"),
    (21, "INDONESIA EYES 6% GROWTH", "ANTARA"),
    (22, "RAJYA SABHA TO VOTE", "IANS"),
    (23, "LEADERS ARRIVE IN BALI", "INDONESIA NOW"),
    (24, "DELTA: SINGAPORE-SEATTLE", "STRAITS TIMES"),
    (25, "SPM LEAK CULPRITS TO COURT", "MALAY MAIL"),
    (26, "MP WARNS OF PAPUA HOAXES", "ANTARA"),
    (27, "S. KOREA TIGHTENS CRYPTO", "JOONGANG"),
    (28, "FONTERRA POSTS BIG PROFIT", "FARMERS WKLY"),
    (29, "CHINA SERVICES GROW", "REUTERS"),
    (30, "JAPAN SERVICES SLOW", "REUTERS"),
    (31, "GOLD AND SILVER REBOUND", "UPSTOX"),
    (32, "CRYPTO CAP FALLS 3.5%", "INDUSTRYLINK"),
    (33, "TESLA VOTES ON MUSK PAY", "LONGBRIDGE"),
    (34, "OLD-CELL CLEARING CUTS BP", "INDIANA LEADER"),
    (35, "NORWAY OUSTS NOBEL CHAIR", "BBC"),
    (36, "TRUMP CLEARS SYRIA AID", "REUTERS"),
    (37, "DENMARK JOINS FRANCE PACT", "REUTERS"),
    (38, "UK BANS HOSPITAL RANSOMS", "GOV.UK"),
    (39, "CHINA PLANS ROBOT RULES", "BBC"),
    (40, "GIANTS URGE ENCRYPT FIX", "BBC"),
]

SOURCES_LINE = ("SOURCES: REUTERS · BBC · AL JAZEERA · NASA · GOV.UK · "
                "STRAITS TIMES · IANS · AJU PRESS")
DATE_CHECK = ("DATE CHECK: EVERY STORY HERE HAPPENED, OR WAS FIRST "
              "REPORTED, ON THURSDAY 3 DECEMBER 2026")


# --- illustration helpers --------------------------------------------------
def badge(cv, cx, cy, r, label, scale=1):
    cv.circle(cx, cy, r, YELLOW)
    cv.ring(cx, cy, r, 2, YELLOW_D)
    draw_centred(cv, cx, cy - 3 * scale, label, scale, BLACK)


def draw_kyiv(cv, cx, cy, r):
    cv.circle(cx, cy, r, NAVY)
    cv.clip = (cx, cy, r)
    # distant skyline
    cv.rect(cx - r, cy + 10, 2 * r, r, NAVY_DD)
    cv.rect(cx - r, cy + 40, 70, r, NAVY_D)
    cv.rect(cx + r - 80, cy + 55, 80, r, NAVY_D)
    # main building
    bx, by, bw, bh = cx - 95, cy - 55, 190, r + 55
    cv.rect(bx, by, bw, bh, NAVY_D)
    cv.rect(bx - 8, by - 10, bw + 16, 10, NAVY_DD)
    # lit windows
    for row in range(5):
        for col in range(7):
            wx = bx + 14 + col * 25
            wy = by + 18 + row * 26
            if (row * 7 + col) % 4 != 3:
                cv.rect(wx, wy, 13, 14, YELLOW)
    # ground glow
    cv.rect(cx - r, cy + r - 34, 2 * r, 34, ORANGE)
    # smoke
    cv.circle(cx + 55, cy - 95, 26, SMOKE)
    cv.circle(cx + 78, cy - 115, 20, SMOKE)
    cv.circle(cx + 38, cy - 118, 16, SMOKE)
    # explosion star
    cv.star(cx + 62, cy - 62, 26, 10, YELLOW)
    cv.star(cx + 62, cy - 62, 14, 6, ORANGE)
    cv.clip = None
    cv.ring(cx, cy, r, 7, YELLOW)


def draw_tower(cv, cx, cy, r):
    cv.circle(cx, cy, r, BROWN)
    cv.clip = (cx, cy, r)
    # tower
    tx, ty, tw = cx - 22, cy - 62, 44
    cv.rect(tx, ty, tw, 2 * r, NAVY_DD)
    cv.rect(tx - 4, ty - 8, tw + 8, 8, NAVY_DD)
    for row in range(7):
        for col in range(2):
            cv.rect(tx + 8 + col * 20, ty + 12 + row * 16, 10, 9, YELLOW)
    cv.star(cx, ty + 4, 12, 5, YELLOW)
    # falling debris streaks
    cv.line(cx - 55, cy - 55, cx - 30, cy - 20, WHITE, 2)
    cv.line(cx + 58, cy - 48, cx + 34, cy - 12, WHITE, 2)
    cv.line(cx + 48, cy + 30, cx + 62, cy + 58, YELLOW, 2)
    cv.clip = None
    cv.ring(cx, cy, r, 6, YELLOW)


def draw_train(cv, cx, cy, r):
    cv.circle(cx, cy, r, SKY)
    cv.clip = (cx, cy, r)
    # sun
    cv.circle(cx - 42, cy - 42, 14, YELLOW)
    # ground
    cv.rect(cx - r, cy + 28, 2 * r, r, (96, 96, 100))
    # train
    tx, ty, tw, th = cx - 52, cy - 18, 104, 40
    cv.rect(tx, ty, tw, th, TRAIN_R)
    cv.rect(tx, ty + 26, tw, 6, CREAM)
    for i in range(4):
        cv.rect(tx + 8 + i * 25, ty + 8, 17, 14, CREAM)
    cv.circle(tx + 18, ty + th, 9, BLACK)
    cv.circle(tx + tw - 18, ty + th, 9, BLACK)
    cv.line(cx - r, cy + 32, cx + r, cy + 32, BLACK, 3)
    cv.clip = None
    cv.ring(cx, cy, r, 6, YELLOW)


# --- page layout -----------------------------------------------------------
def draw_left(cv):
    cv.rect(24, 36, 446, 952, WHITE)
    # yellow decorative blobs
    cv.circle(250, 430, 182, YELLOW)
    cv.circle(66, 648, 54, YELLOW)

    # lead 2
    badge(cv, 52, 76, 16, "2", 2)
    draw_block(cv, 80, 56, "MISSILE DEBRIS RAINS ON RIYADH TOWER",
               2, BLACK, 380)
    # lead 1
    badge(cv, 52, 138, 16, "1", 2)
    draw_block(cv, 80, 120, "RUSSIA POUNDS UKRAINE, 19 KILLED",
               3, BLACK, 380)
    # tower inset + big Kyiv circle + train inset
    draw_tower(cv, 140, 288, 72)
    draw_kyiv(cv, 258, 418, 156)
    draw_train(cv, 388, 592, 68)
    # lead 3
    badge(cv, 52, 700, 16, "3", 2)
    draw_block(cv, 80, 682, "KIM ENDS FIRST STATE VISIT TO CHINA",
               2, BLACK, 380)
    # date
    draw_text(cv, 40, 736, "THURSDAY", 6, GREY)
    draw_text(cv, 40, 784, "3 DECEMBER", 6, GREY)
    draw_text(cv, 40, 832, "2026", 11, BLACK)
    # yellow footer bar + page number
    cv.rect(24, 940, 446, 28, YELLOW)
    cv.rect(30, 944, 24, 20, RED)
    draw_centred(cv, 42, 948, "14", 1, WHITE)
    draw_text(cv, 170, 947, "WORLD NEWS · 40", 2, BLACK)


def draw_right(cv):
    cv.rect(470, 36, 530, 952, DARK)
    draw_text(cv, 490, 56, "ALSO ON THURSDAY", 3, YELLOW)
    draw_text(cv, 490, 82, "3 DECEMBER", 3, YELLOW)
    # column dividers
    cv.rect(656, 122, 2, 700, DARK2)
    cv.rect(832, 122, 2, 700, DARK2)
    cols = [(486, ITEMS[0:13]), (662, ITEMS[13:25]), (838, ITEMS[25:37])]
    for colx, items in cols:
        y = 126
        for num, title, src in items:
            badge(cv, colx + 10, y + 9, 10, str(num), 1)
            h = draw_block(cv, colx + 22, y, title, 2, WHITE, 142, adv=10)
            draw_text(cv, colx + 22, y + h + 1, "(" + src + ")", 1, SRC_Y)
            y += h + 12
    # date check + sources
    draw_block(cv, 490, 852, DATE_CHECK, 1, WHITE, 492)
    draw_block(cv, 490, 880, SOURCES_LINE, 1, WHITE, 492)
    # yellow footer bar + page number
    cv.rect(470, 940, 530, 28, YELLOW)
    draw_text(cv, 560, 947, "40 STORIES · 3 DECEMBER 2026", 2, BLACK)
    cv.rect(970, 944, 24, 20, RED)
    draw_centred(cv, 982, 948, "15", 1, WHITE)


# --- PNG encoding ----------------------------------------------------------
def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.pix[y * cv.w * 3:(y + 1) * cv.w * 3])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H, PINK)
    # spread shadow + spine
    cv.rect(28, 40, 976, 952, SHADOW)
    draw_left(cv)
    draw_right(cv)
    cv.rect(468, 36, 4, 952, (12, 12, 16))
    data = png_bytes(cv)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not outdir:
        outdir = "/output" if os.path.isdir("/output") else os.path.dirname(
            os.path.abspath(__file__))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
