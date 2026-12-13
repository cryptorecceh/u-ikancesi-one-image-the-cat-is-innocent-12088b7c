#!/usr/bin/env python3
"""The Tree Was Already Bare.

One frame, no caption: a cat sits in perfect, saintly composure beside a
Christmas tree that has been stripped of every light -- because the cat is
wearing them, still plugged in and glowing.

Pure Python standard library. Deterministic: same bytes on every run.
Writes a 1024x1024 PNG to /output/entry.png (or argv[1] if given).
"""

import math
import os
import struct
import sys
import zlib

W = 1024
SS = 2                 # supersampling factor for anti-aliased edges
S = W * SS             # internal canvas size


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, size):
        self.n = size
        self.px = bytearray(size * size * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= self.n:
            return
        x0 = max(0, int(x0))
        x1 = min(self.n - 1, int(x1))
        if x1 < x0:
            return
        base = (y * self.n + x0) * 3
        if alpha >= 255:
            self.px[base:base + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            for i in range(base, base + (x1 - x0 + 1) * 3, 3):
                self.px[i] = int(self.px[i] * ia + r * a)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * a)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * a)

    def vgradient(self, y0, y1, top, bottom):
        for y in range(int(y0), int(y1)):
            t = (y - y0) / max(1.0, (y1 - y0))
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, self.n - 1, c)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, cx - dx, cx + dx, color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, nodes[i], nodes[i + 1], color, alpha)

    def disc(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def thick_line(self, x1, y1, x2, y2, width, color, alpha=255):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / (width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                      width / 2.0, color, alpha)

    def polyline(self, pts, width, color, alpha=255):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], width, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def bezier(self, p0, p1, p2, p3, width, color, alpha=255):
        prev = p0
        for i in range(1, 61):
            t = i / 60.0
            u = 1.0 - t
            x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
            y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
            self.thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)

    def downsample(self):
        out = bytearray(W * W * 3)
        for y in range(W):
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * S + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                o = (y * W + x) * 3
                out[o] = acc[0] // (SS * SS)
                out[o + 1] = acc[1] // (SS * SS)
                out[o + 2] = acc[2] // (SS * SS)
        return out


def P(x, y):
    """Design-space point (1024) -> canvas point."""
    return (x * SS, y * SS)


def draw():
    c = Canvas(S)
    # ---- room: deep teal wall, warm floor -------------------------------
    c.vgradient(0, 760 * SS, rgb("#173a44"), rgb("#0f2b33"))
    c.vgradient(760 * SS, S, rgb("#6b4630"), rgb("#4a2e1e"))
    # (no backdrop glow: the bulbs themselves carry the warmth)
    # rug
    c.ellipse(560 * SS, 905 * SS, 470 * SS, 92 * SS, rgb("#8e2f35"))
    c.ellipse(560 * SS, 905 * SS, 415 * SS, 76 * SS, rgb("#a63a40"))
    c.ellipse(560 * SS, 905 * SS, 340 * SS, 58 * SS, rgb("#8e2f35"))

    # ---- the bare tree (left), leaning very slightly --------------------
    tx = 235
    # shadow + stand + trunk
    c.ellipse(tx * SS, 892 * SS, 150 * SS, 26 * SS, rgb("#2c1a10"), 150)
    c.polygon([P(tx - 62, 884), P(tx + 62, 884), P(tx + 40, 848),
               P(tx - 40, 848)], rgb("#7a4a26"))
    c.polygon([P(tx - 20, 852), P(tx + 20, 852), P(tx + 14, 760),
               P(tx - 14, 760)], rgb("#5d3a1f"))
    # layered branches, no ornaments, no lights, no star: stripped bare
    layers = [
        (105, 118, 320), (285, 162, 465), (430, 202, 605), (560, 238, 738),
    ]
    greens = ["#226845", "#1e5c3a", "#1a5234", "#164a2e"]
    for (top, half, bottom), g in zip(layers, greens):
        pts = [P(tx + 16, top)]                     # slight lean to the right
        steps = 12
        for i in range(steps + 1):                  # right edge, drooping
            t = i / steps
            x = tx + 16 + half * (t ** 0.82) - (7 if i % 2 else 0)
            y = top + (bottom - top) * t
            pts.append(P(x, y))
        # scalloped bottom edge, branch tips hanging down
        for i in range(6, -1, -1):
            t = i / 6.0
            x = tx + 16 - half + 2 * half * t
            y = bottom - 20 + (22 if i % 2 else 0)
            pts.append(P(x, y))
        for i in range(steps, -1, -1):              # left edge back up
            t = i / steps
            x = tx + 16 - half * (t ** 0.82) + (7 if i % 2 else 0)
            y = top + (bottom - top) * t
            pts.append(P(x, y))
        c.polygon(pts, rgb(g))
    # a few fallen needles under the tree
    for nx, ny, ang in ((150, 878, 0.4), (300, 886, -0.3), (205, 896, 0.9),
                        (345, 872, 0.2), (120, 862, -0.7)):
        c.thick_line(nx * SS, ny * SS, (nx + 34 * math.cos(ang)) * SS,
                     (ny + 10 * math.sin(ang)) * SS, 5 * SS, rgb("#1e5c3a"))

    # ---- the cat: large, upright, saintly -------------------------------
    cx = 655                                    # cat centre x
    fur = rgb("#e8893a")
    fur_dark = rgb("#c96a24")
    cream = rgb("#fbe8cf")
    # shadow
    c.ellipse(cx * SS, 898 * SS, 255 * SS, 40 * SS, rgb("#2c1a10"), 160)
    # tail curled around the right side, tip raised
    c.bezier(P(cx + 185, 845), P(cx + 330, 850), P(cx + 345, 700),
             P(cx + 300, 640), 54 * SS, fur)
    c.bezier(P(cx + 300, 640), P(cx + 285, 600), P(cx + 300, 575),
             P(cx + 325, 565), 46 * SS, fur)
    for txp, typ in ((cx + 318, 760), (cx + 322, 700), (cx + 308, 600)):
        c.ellipse(txp * SS, typ * SS, 30 * SS, 13 * SS, fur_dark, 200)
    # body: a calm pear
    body = []
    for i in range(49):
        a = math.pi * i / 48.0                  # bottom half widening
        body.append(P(cx + 225 * math.cos(a), 640 + 245 * math.sin(a)))
    for i in range(49):
        a = math.pi + math.pi * i / 48.0        # top half narrowing to neck
        body.append(P(cx + 168 * math.cos(a), 640 + 235 * math.sin(a)))
    c.polygon(body, fur)
    # (plain orange chest: the lights are the decoration now)
    # haunches + hind paws
    c.ellipse((cx - 190) * SS, 825 * SS, 82 * SS, 62 * SS, fur)
    c.ellipse((cx + 190) * SS, 825 * SS, 82 * SS, 62 * SS, fur)
    c.ellipse((cx - 168) * SS, 878 * SS, 78 * SS, 30 * SS, cream)
    c.ellipse((cx + 168) * SS, 878 * SS, 78 * SS, 30 * SS, cream)
    for sx in (-1, 1):                          # toe lines
        for k in (-26, 0, 26):
            c.thick_line((cx + sx * 168 + k) * SS, 862 * SS,
                         (cx + sx * 168 + k) * SS, 884 * SS, 5 * SS, fur_dark)
    # front legs together, paws folded neatly side by side
    c.ellipse((cx - 42) * SS, 740 * SS, 40 * SS, 130 * SS, fur)
    c.ellipse((cx + 42) * SS, 740 * SS, 40 * SS, 130 * SS, fur)
    c.ellipse((cx - 42) * SS, 862 * SS, 44 * SS, 26 * SS, cream)
    c.ellipse((cx + 42) * SS, 862 * SS, 44 * SS, 26 * SS, cream)
    # front legs stay plain fur; only the folded cream paws show
    # ears (behind head)
    for sx in (-1, 1):
        c.polygon([P(cx + sx * 78, 300), P(cx + sx * 168, 128),
                   P(cx + sx * 196, 318)], fur)
        c.polygon([P(cx + sx * 104, 288), P(cx + sx * 158, 178),
                   P(cx + sx * 176, 300)], rgb("#f2a7a0"))
    # head: big, round, chin up
    c.ellipse(cx * SS, 368 * SS, 196 * SS, 172 * SS, fur)
    # forehead stripes
    for k, dx in enumerate((-58, 0, 58)):
        c.thick_line((cx + dx) * SS, 212 * SS, (cx + dx) * SS, 262 * SS,
                     13 * SS, fur_dark, 190)
    # muzzle
    c.ellipse((cx - 52) * SS, 452 * SS, 66 * SS, 48 * SS, cream)
    c.ellipse((cx + 52) * SS, 452 * SS, 66 * SS, 48 * SS, cream)
    # closed, serene eyes: gentle downward arcs, a little too calm
    for sx in (-1, 1):
        c.arc((cx + sx * 82) * SS, 372 * SS, 44 * SS, 34 * SS,
              math.pi * 0.12, math.pi * 0.88, 13 * SS, rgb("#3a2413"))
    # nose + tiny contented mouth
    c.polygon([P(cx - 24, 428), P(cx + 24, 428), P(cx, 458)], rgb("#d96a72"))
    c.arc(cx * SS, 452 * SS, 34 * SS, 26 * SS, math.pi * 0.15,
          math.pi * 0.85, 8 * SS, rgb("#3a2413"))
    # whiskers, perfectly tidy
    for sx in (-1, 1):
        for k, dy in enumerate((-16, 4, 24)):
            c.thick_line((cx + sx * 105) * SS, (438 + dy) * SS,
                         (cx + sx * 238) * SS, (428 + dy * 2) * SS,
                         5 * SS, rgb("#fff4e0"), 220)
    # cheek blush
    for sx in (-1, 1):
        c.ellipse((cx + sx * 138) * SS, 448 * SS, 34 * SS, 20 * SS,
                  rgb("#f0a35e"), 160)

    # ---- THE CLUE: the tree's lights, worn by the cat -------------------
    cord = rgb("#14532d")
    bulb_cols = ["#ff4545", "#ffc93c", "#35c4ff", "#ff5fd2", "#5be36b",
                 "#ff8a3c"]
    # cord spiralling around the body, three proud loops
    loops = [
        (505, 196, 52),     # around the neck like a garland
        (618, 222, 64),
        (738, 238, 70),
    ]
    bulb_pts = []
    for li, (ly, lrx, lry) in enumerate(loops):
        tilt = 26 if li % 2 == 0 else -22       # spiral, not stacked rings
        pts = []
        for i in range(73):
            a = math.pi * i / 72.0              # front half only
            pts.append(P(cx + lrx * math.cos(a),
                         ly + lry * math.sin(a) + tilt * math.cos(a)))
        c.polyline(pts, 9 * SS, cord)
        n = 7
        for k in range(n):
            a = math.pi * (k + 0.5) / n
            bulb_pts.append((cx + lrx * math.cos(a),
                             ly + lry * math.sin(a) + tilt * math.cos(a) + 16,
                             bulb_cols[(k + li * 2) % len(bulb_cols)]))
    # one strand snagged over the left ear, two bulbs dangling by the cheek:
    # the cat has not noticed, or is pretending very hard not to
    c.bezier(P(cx - 196, 318), P(cx - 240, 350), P(cx - 228, 440),
             P(cx - 205, 520), 9 * SS, cord)
    bulb_pts.append((cx - 232, 368, "#ff4545"))
    bulb_pts.append((cx - 216, 478, "#35c4ff"))
    # one bulb dangling at the chest like a pendant
    c.thick_line(cx * SS, 552 * SS, cx * SS, 592 * SS, 8 * SS, cord)
    bulb_pts.append((cx, 618, "#ffc93c"))
    # cord trailing across the floor toward the tree, plug in plain sight
    c.bezier(P(cx - 215, 800), P(430, 905), P(360, 830), P(300, 905),
             9 * SS, cord)
    c.polygon([P(268, 892), P(306, 892), P(300, 922), P(274, 922)],
              rgb("#222222"))
    for px_ in (278, 294):                      # plug prongs
        c.thick_line(px_ * SS, 892 * SS, px_ * SS, 868 * SS, 7 * SS,
                     rgb("#c9c9c9"))
    # bulbs: glow halo, glass, bright core, little socket
    for bx, by, col in bulb_pts:
        cc = rgb(col)
        for r, a in ((52, 40), (38, 60), (27, 90)):
            c.disc(bx * SS, by * SS, r * SS, cc, a)
        c.ellipse(bx * SS, (by - 24) * SS, 10 * SS, 12 * SS, rgb("#1d3a24"))
        c.ellipse(bx * SS, by * SS, 19 * SS, 24 * SS, cc)
        c.ellipse((bx - 6) * SS, (by - 8) * SS, 7 * SS, 10 * SS,
                  rgb("#ffffff"), 230)
    return c


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    size = write_png(out, draw().downsample())
    print(f"wrote {out}: {W}x{W}, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
