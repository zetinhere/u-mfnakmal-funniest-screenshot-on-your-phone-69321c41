#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone — make.fun entry.

Draws a phone screenshot that simply happened: a chat where a friend's
phone dies mid-sentence, with the low-battery alert popping up over it.
Pure Python 3.13 standard library only (os/struct/zlib) — no network, no
fonts, no image libraries. Text is rendered from bitmap glyphs shipped in
font_data.py (Noto Sans, rendered on the build machine), so the output
bytes are identical on every run.

Writes /output/entry.png (600x1024, well under the 1 MiB gate).
"""
import base64
import os
import struct
import sys
import zlib

# The grader runs `python3 -P -s /bot/main.py` from cwd=/, so /bot is not
# on sys.path and a plain `from font_data import ...` fails. Add this
# file's own directory first so the shipped font_data module is found.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from font_data import EMOJI, FONTS

W, H = 600, 1024
OUT = os.path.join(os.environ.get("OUTPUT_DIR", "/output"), "entry.png")

# ---------------------------------------------------------------- palette
GREEN = (7, 94, 84)          # WhatsApp header
GREEN_DARK = (6, 78, 70)
HEADER_SUB = (191, 227, 208)  # "last seen" text
CHAT_BG = (236, 229, 221)    # WhatsApp chat beige
BUBBLE_L = (255, 255, 255)
BUBBLE_R = (217, 253, 211)   # outgoing green
INK = (17, 27, 33)           # message text
GREY = (134, 150, 160)       # timestamps
BLUE_TICK = (83, 189, 235)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
NOTICE_BG = (254, 243, 199)  # encryption notice
NOTICE_INK = (84, 101, 111)
CHIP_BG = (220, 232, 247)    # TODAY chip
CHIP_INK = (84, 101, 111)
FIELD_BG = (240, 242, 245)   # message input field
ICON_GREY = (134, 150, 160)
RED = (255, 59, 48)
IOS_BLUE = (0, 122, 255)
POPUP_SUB = (110, 110, 115)
DIVIDER = (200, 200, 205)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i:i + 3] = bytes(c)

    def blend(self, x, y, c, a):
        """Blend colour c with alpha a (0-255) onto pixel (x, y)."""
        if 0 <= x < self.w and 0 <= y < self.h and a:
            i = self._idx(x, y)
            inv = 255 - a
            self.px[i] = (c[0] * a + self.px[i] * inv) >> 8
            self.px[i + 1] = (c[1] * a + self.px[i + 1] * inv) >> 8
            self.px[i + 2] = (c[2] * a + self.px[i + 2] * inv) >> 8

    def rect(self, x0, y0, x1, y1, c):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = self._idx(x0, y)
            self.px[i:i + len(row)] = row

    def rrect(self, x0, y0, x1, y1, r, c):
        """Filled rounded rectangle."""
        r = min(r, (x1 - x0) // 2, (y1 - y0) // 2)
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r - 1, y0 + r),
                       (x0 + r, y1 - r - 1), (x1 - r - 1, y1 - r - 1)):
            self._disc(cx, cy, r, c, quarter=self._quarter(cx, cy, x0, y0, x1, y1))

    def _quarter(self, cx, cy, x0, y0, x1, y1):
        if cx < (x0 + x1) // 2 and cy < (y0 + y1) // 2:
            return "tl"
        if cx >= (x0 + x1) // 2 and cy < (y0 + y1) // 2:
            return "tr"
        if cx < (x0 + x1) // 2:
            return "bl"
        return "br"

    def _disc(self, cx, cy, r, c, quarter=None):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            if quarter == "tl":
                xs = range(cx - half, cx + 1)
            elif quarter == "tr":
                xs = range(cx, cx + half + 1)
            elif quarter == "bl":
                xs = range(cx - half, cx + 1)
            elif quarter == "br":
                xs = range(cx, cx + half + 1)
            else:
                xs = range(cx - half, cx + half + 1)
            for x in xs:
                self.set(x, cy + dy, c)

    def disc(self, cx, cy, r, c):
        self._disc(cx, cy, r, c)

    def ring(self, cx, cy, r, t, c):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                d = (dx * dx + dy * dy) ** 0.5
                if r - t <= d <= r:
                    self.set(cx + dx, cy + dy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            for dy in range(-(t // 2), t // 2 + 1):
                for dx in range(-(t // 2), t // 2 + 1):
                    self.set(x + dx, y + dy, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, c)

    def dim(self, a):
        """Multiply the whole canvas towards black by alpha a (0-255)."""
        inv = 255 - a
        px = self.px
        for i in range(0, len(px), 3):
            px[i] = px[i] * inv >> 8
            px[i + 1] = px[i + 1] * inv >> 8
            px[i + 2] = px[i + 2] * inv >> 8


# ---------------------------------------------------------------- text
def text_width(font, s):
    w = 0
    for ch in s:
        if ch == "\U0001F602":
            w += EMOJI["laugh"]["w"] + 4
        else:
            g = FONTS[font].get(ch)
            if g:
                w += g[0]
    return w


def draw_text(cv, font, x, y_top, s, color):
    """Draw string s with its ascender top at y_top. Returns width drawn."""
    cx = x
    for ch in s:
        if ch == "\U0001F602":
            e = EMOJI["laugh"]
            raw = base64.b64decode(e["data"])
            ew, eh = e["w"], e["h"]
            for yy in range(eh):
                for xx in range(ew):
                    i = (yy * ew + xx) * 4
                    r, g, b, a = raw[i], raw[i + 1], raw[i + 2], raw[i + 3]
                    if a:
                        cv.blend(cx + xx, y_top + 2 + yy, (r, g, b), a)
            cx += ew + 4
            continue
        g = FONTS[font].get(ch)
        if not g:
            cx += 10
            continue
        adv, dx, dy, w, h, b64 = g
        if w and h:
            raw = base64.b64decode(b64)
            for yy in range(h):
                for xx in range(w):
                    a = raw[yy * w + xx]
                    if a:
                        cv.blend(cx + dx + xx, y_top + dy + yy, color, a)
        cx += adv
    return cx - x


def wrap(font, s, max_w):
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(font, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- icons
def draw_battery(cv, x, y, pct, color):
    """iPhone-style battery, 30x14 outline, fill by pct, red when low."""
    w, h = 30, 14
    cv.rrect(x, y, x + w, y + h, 4, color)
    cv.rrect(x + 2, y + 2, x + w - 2, y + h - 2, 2, (7, 94, 84))
    fill_w = max(0, int((w - 5) * pct / 100))
    if fill_w:
        cv.rect(x + 3, y + 3, x + 3 + fill_w, y + h - 3, RED if pct <= 20 else color)
    cv.rect(x + w + 1, y + 4, x + w + 4, y + h - 4, color)


def draw_signal(cv, x, y, color):
    for i, h in enumerate((5, 8, 11, 14)):
        cv.rect(x + i * 5, y + 14 - h, x + i * 5 + 3, y + 14, color)


def draw_wifi(cv, x, y, color):
    import math
    for r in (6, 10, 14):
        for deg in range(315, 405, 3):
            a = math.radians(deg)
            px = round(x + r * math.cos(a))
            py = round(y - r * math.sin(a))
            cv.set(px, py, color)
            cv.set(px + 1, py, color)
    cv.disc(x, y, 2, color)


def draw_check(cv, x, y, color, t=2):
    cv.line(x, y + 4, x + 3, y + 7, color, t)
    cv.line(x + 3, y + 7, x + 8, y, color, t)


def draw_double_tick(cv, x, y, color):
    draw_check(cv, x, y, color)
    draw_check(cv, x + 6, y, color)


def draw_lock(cv, x, y, s, color):
    # padlock s px tall: open shackle arc + body
    import math
    r = s // 3
    cx, cy = x + s // 2, y + s // 3 + 2
    for deg in range(180, 361, 4):
        a = math.radians(deg)
        px = round(cx + r * math.cos(a))
        py = round(cy + r * math.sin(a))
        cv.set(px, py, color)
        cv.set(px, py + 1, color)
    cv.rrect(x + 1, y + s // 2, x + s - 1, y + s, 3, color)


# ---------------------------------------------------------------- chat
BODY = "regular_body"
BODY_B = "bold_body"
SMALL = "regular_small"
SMALL_B = "bold_small"
LINE_H = 32
BUBBLE_PAD_X = 16
BUBBLE_PAD_TOP = 8
BUBBLE_PAD_BOT = 8
MAX_BUBBLE_W = 440
TIME_W = 62  # room for "21:44" + ticks


def bubble(cv, x, y, lines, side, time, ticks=False):
    """Draw one chat bubble; returns its height."""
    inner_w = max(text_width(BODY, ln) for ln in lines)
    last_w = text_width(BODY, lines[-1])
    # timestamp rides on the last line when it fits, else its own row
    need = TIME_W + (14 if ticks else 0)
    inline = last_w + 12 + need <= MAX_BUBBLE_W - 2 * BUBBLE_PAD_X
    if inline:
        bw = min(MAX_BUBBLE_W,
                 max(inner_w, last_w + 12 + need) + 2 * BUBBLE_PAD_X)
    else:
        bw = min(MAX_BUBBLE_W, inner_w + 2 * BUBBLE_PAD_X)
    bh = (len(lines) * LINE_H + BUBBLE_PAD_TOP + BUBBLE_PAD_BOT
          + (0 if inline else 20))
    color = BUBBLE_R if side == "R" else BUBBLE_L
    bx = W - 16 - bw if side == "R" else 16
    cv.rrect(bx, y, bx + bw, y + bh, 14, color)
    # tail
    if side == "L":
        cv.poly([(bx + 2, y + 6), (bx - 7, y + 2), (bx + 10, y + 16)], color)
    else:
        cv.poly([(bx + bw - 2, y + 6), (bx + bw + 7, y + 2),
                 (bx + bw - 10, y + 16)], color)
    ty = y + BUBBLE_PAD_TOP
    for ln in lines:
        draw_text(cv, BODY, bx + BUBBLE_PAD_X, ty, ln, INK)
        ty += LINE_H
    tx = bx + bw - BUBBLE_PAD_X - (14 if ticks else 0) - text_width(SMALL, time)
    if inline:
        draw_text(cv, SMALL, tx, y + bh - BUBBLE_PAD_BOT - 16, time, GREY)
        if ticks:
            draw_double_tick(cv, bx + bw - BUBBLE_PAD_X - 17,
                             y + bh - BUBBLE_PAD_BOT - 14, BLUE_TICK)
    else:
        draw_text(cv, SMALL, tx, y + bh - 26, time, GREY)
        if ticks:
            draw_double_tick(cv, bx + bw - BUBBLE_PAD_X - 17, y + bh - 24,
                             BLUE_TICK)
    return bh


def chip(cv, y, text):
    tw = text_width(SMALL_B, text)
    w = tw + 28
    x = (W - w) // 2
    cv.rrect(x, y, x + w, y + 30, 15, CHIP_BG)
    draw_text(cv, SMALL_B, x + 14, y + 5, text, CHIP_INK)
    return 30


def notice(cv, y, text):
    lines = wrap(SMALL, text, 470)
    h = len(lines) * 24 + 18
    x = (W - 510) // 2
    cv.rrect(x, y, x + 510, y + h, 12, NOTICE_BG)
    draw_lock(cv, x + 14, y + (h - 18) // 2, 18, NOTICE_INK)
    ty = y + 9
    for ln in lines:
        draw_text(cv, SMALL, x + 38, ty, ln, NOTICE_INK)
        ty += 24
    return h


def build():
    cv = Canvas(W, H, CHAT_BG)

    # ---- status bar + WhatsApp header (one green block)
    cv.rect(0, 0, W, 132, GREEN)
    draw_text(cv, BODY_B, 28, 12, "21:47", WHITE)
    draw_signal(cv, 448, 18, WHITE)
    draw_wifi(cv, 492, 30, WHITE)
    draw_text(cv, SMALL_B, 512, 14, "1%", WHITE)
    draw_battery(cv, 546, 16, 1, WHITE)

    # back chevron (points left)
    cv.line(44, 84, 30, 98, WHITE, 4)
    cv.line(30, 98, 44, 112, WHITE, 4)
    # avatar: grey circle + initial
    cv.disc(88, 98, 27, (176, 190, 197))
    draw_text(cv, BODY_B, 79, 82, "D", WHITE)
    draw_text(cv, BODY_B, 128, 66, "Dimas", WHITE)
    draw_text(cv, SMALL, 128, 96, "last seen today at 21:44", HEADER_SUB)
    # video icon (rect + lens triangle, attached)
    cv.rrect(498, 86, 524, 108, 4, WHITE)
    cv.poly([(524, 89), (540, 97), (524, 105)], WHITE)
    for dy in (84, 97, 110):
        cv.disc(566, dy, 3, WHITE)

    # ---- chat
    y = 142
    y += chip(cv, y, "TODAY") + 6
    y += notice(cv, y, "Messages are end-to-end encrypted. No one "
                       "outside of this chat, not even WhatsApp, can read "
                       "or listen to them.") + 8

    msgs = [
        ("L", "bro my phone is at 1%", "21:41", False),
        ("L", "if i stop replying tell my mum i love her", "21:41", False),
        ("R", "lol dramatic \U0001F602", "21:42", True),
        ("R", "just go get your charger", "21:42", True),
        ("L", "it's in the other room", "21:43", False),
        ("L", "i'm too comfortable to move", "21:43", False),
        ("L", "if i die mid-sentence just know i\u2014", "21:44", False),
    ]
    for side, text, time, ticks in msgs:
        lines = wrap(BODY, text, MAX_BUBBLE_W - 2 * BUBBLE_PAD_X)
        y += bubble(cv, 0, y, lines, side, time, ticks) + 5

    # ---- message input bar (under the dim, like the rest of the screen)
    cv.rect(0, 940, W, H, WHITE)
    cv.rect(0, 940, W, 941, (220, 224, 228))
    cv.ring(34, 982, 15, 2, ICON_GREY)
    cv.line(34, 972, 34, 992, ICON_GREY, 2)
    cv.line(24, 982, 44, 982, ICON_GREY, 2)
    cv.rrect(58, 962, 480, 1002, 20, FIELD_BG)
    draw_text(cv, BODY, 76, 970, "Message", ICON_GREY)
    # camera + mic
    cv.rrect(500, 972, 530, 992, 4, ICON_GREY)
    cv.disc(515, 982, 6, WHITE)
    cv.disc(515, 982, 3, ICON_GREY)
    cv.rrect(556, 970, 568, 988, 6, ICON_GREY)
    cv.line(562, 988, 562, 996, ICON_GREY, 2)
    cv.line(554, 996, 570, 996, ICON_GREY, 2)

    # ---- dim everything, then the low-battery alert on top
    cv.dim(100)
    px0, py0, px1, py1 = 70, 728, 530, 928
    # soft shadow: the popup shape, offset and blended dark at low alpha
    for yy in range(py0 + 5, py1 + 5):
        for xx in range(px0 + 5, px1 + 5):
            cv.blend(xx, yy, (0, 0, 0), 26)
    cv.rrect(px0, py0, px1, py1, 22, WHITE)
    # title + message
    t = "Low Battery"
    draw_text(cv, BODY_B, (W - text_width(BODY_B, t)) // 2, py0 + 22, t, BLACK)
    m = "1% battery remaining."
    draw_text(cv, BODY, (W - text_width(BODY, m)) // 2, py0 + 66, m, POPUP_SUB)
    # divider + buttons
    cv.rect(px0, py0 + 118, px1, py0 + 119, DIVIDER)
    cv.line((px0 + px1) // 2, py0 + 118, (px0 + px1) // 2, py1, DIVIDER, 1)
    b1 = "Low Power Mode"
    b2 = "Close"
    draw_text(cv, BODY, px0 + (230 - text_width(BODY, b1)) // 2, py0 + 138,
              b1, IOS_BLUE)
    draw_text(cv, BODY_B, (px0 + px1) // 2 + (230 - text_width(BODY_B, b2)) // 2,
              py0 + 138, b2, IOS_BLUE)
    return cv


# ---------------------------------------------------------------- png
def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    # The grader reads the file as another user: force 0644 regardless
    # of the sandbox umask.
    os.chmod(path, 0o644)
    return len(png)


def main():
    cv = build()
    n = write_png(cv, OUT)
    print(f"wrote {OUT}: {W}x{H}, {n} bytes "
          f"({'OK' if n <= 1048576 else 'OVER 1 MiB GATE'})")


if __name__ == "__main__":
    main()
