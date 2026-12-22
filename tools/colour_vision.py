#!/usr/bin/env python3
"""Checks that the colours a block's picture relies on can be told apart by everyone, colour-blind people included.

About 1 man in 12 and 1 woman in 200 has some form of colour blindness, nearly always red-green. This module shows a
colour as they see it, measures how different two colours look, and measures contrast against the background:

  - simulate(rgb, kind)       the colour as seen with a kind of colour blindness (Machado, Oliveira and Fernandes
                              2009, full severity, applied to linear RGB)
  - difference(a, b)          how different two colours look: CIEDE2000 (about 1 is just noticeable, 100 is black
                              against white)
  - contrast(a, b)            WCAG contrast ratio, 1 to 21
  - problems(signals, ...)    the check that make_block_images.py runs on a rendered image (see DESIGN.md)

Colours are sRGB, 0 to 255. No dependencies.

SPDX-License-Identifier: ISC
"""

import itertools
import math

NORMAL = "normal vision"
KINDS = {
    "protanopia (no red cones)": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
                                  (-0.003882, -0.048116, 1.051998)),
    "deuteranopia (no green cones)": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
                                      (-0.011820, 0.042940, 0.968881)),
    "tritanopia (no blue cones)": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602),
                                   (0.004733, 0.691367, 0.303900)),
}

MIN_DIFFERENCE = 15.0    # CIEDE2000 between any two signals, for every kind of vision
MIN_CONTRAST = 3.0       # against the background: WCAG 2.1, success criterion 1.4.11 (graphical objects)


def _linear(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _srgb(v):
    v = min(1.0, max(0.0, v))
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def simulate(rgb, kind):
    if kind == NORMAL:
        return tuple(float(v) for v in rgb)
    lin = [_linear(v) for v in rgb]
    return tuple(_srgb(sum(m * v for m, v in zip(row, lin))) for row in KINDS[kind])


def luminance(rgb):
    r, g, b = (_linear(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def lab(rgb):
    """CIE L*a*b*, D65"""
    r, g, b = (_linear(v) for v in rgb)
    xyz = ((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047, 0.2126729 * r + 0.7151522 * g + 0.0721750 * b,
           (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883)
    x, y, z = (t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116 for t in xyz)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def difference_lab(p, q):
    """CIEDE2000 (Sharma, Wu and Dalal 2005)"""
    (l1, a1, b1), (l2, a2, b2) = p, q
    cm = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1 = math.degrees(math.atan2(b1, a1)) % 360 if c1 else 0.0
    h2 = math.degrees(math.atan2(b2, a2)) % 360 if c2 else 0.0
    dh = 0.0
    if c1 * c2:
        dh = h2 - h1
        dh += -360 if dh > 180 else 360 if dh < -180 else 0
    d_h = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    lm, cm = (l1 + l2) / 2, (c1 + c2) / 2
    if not c1 * c2:
        hm = h1 + h2
    elif abs(h1 - h2) <= 180:
        hm = (h1 + h2) / 2
    else:
        hm = (h1 + h2 + (360 if h1 + h2 < 360 else -360)) / 2
    t = (1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm))
         + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63)))
    sl = 1 + 0.015 * (lm - 50) ** 2 / math.sqrt(20 + (lm - 50) ** 2)
    sc, sh = 1 + 0.045 * cm, 1 + 0.015 * cm * t
    rt = (-2 * math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7))
          * math.sin(math.radians(60 * math.exp(-((hm - 275) / 25) ** 2))))
    dl, dc, dhh = (l2 - l1) / sl, (c2 - c1) / sc, d_h / sh
    return math.sqrt(max(0.0, dl * dl + dc * dc + dhh * dhh + rt * dc * dhh))


def difference(a, b):
    return difference_lab(lab(a), lab(b))


def report(signals, background):
    """[(what, kind of vision, value, minimum)] for every pair of signals and every signal against the background"""
    rows = []
    for kind in (NORMAL, *KINDS):
        seen = {name: simulate(c, kind) for name, c in signals.items()}
        for a, b in itertools.combinations(seen, 2):
            rows.append((f"{a} / {b}", kind, difference(seen[a], seen[b]), MIN_DIFFERENCE))
        bg = simulate(background, kind)
        for name, c in seen.items():
            rows.append((f"{name} / background", kind, contrast(c, bg), MIN_CONTRAST))
    return rows


def problems(signals, background):
    return [f"{what} with {kind}: {value:.1f}, needs {least:g}"
            for what, kind, value, least in report(signals, background) if value < least]
