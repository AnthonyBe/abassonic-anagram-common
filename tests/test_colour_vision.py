#!/usr/bin/env python3
"""Tests for tools/colour_vision.py (run by ctest as abassonic_colour_vision, or by hand). No dependencies.

SPDX-License-Identifier: ISC
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import colour_vision as cv  # noqa: E402

checks = failures = 0


def check(ok, msg):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
        print("    FAIL:", msg)


# --- CIEDE2000 against published test data (Sharma, Wu and Dalal 2005, table 1), including its awkward hue cases
for p, q, expected in (
        ((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425),
        ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0000),
        ((50, 2.4900, -0.0010), (50, -2.4900, 0.0009), 7.1792),
        ((50, 2.4900, -0.0010), (50, -2.4900, 0.0011), 7.2195),
        ((50, 2.5, 0), (50, 0, -2.5), 4.3065),
        ((50, 2.5, 0), (73, 25, -18), 27.1492),
        ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
        ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
        ((6.7747, -0.2908, -2.4247), (5.8714, -0.0985, -2.2286), 0.6377),
        ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082)):
    for a, b in ((p, q), (q, p)):
        got = cv.difference_lab(a, b)
        check(abs(got - expected) < 1e-4, f"CIEDE2000 of {a} and {b}: {got:.4f}, expected {expected}")
check(cv.difference((10, 200, 30), (10, 200, 30)) == 0, "a colour doesn't differ from itself")
check(cv.difference((0, 0, 0), (0, 0, 0)) == 0, "black against black, with no hue at all")
check(abs(cv.difference((0, 0, 0), (255, 255, 255)) - 100) < 0.01, "black against white is 100")

# --- contrast
check(abs(cv.contrast((0, 0, 0), (255, 255, 255)) - 21) < 1e-9, "black against white is 21:1")
check(cv.contrast((255, 255, 255), (0, 0, 0)) == cv.contrast((0, 0, 0), (255, 255, 255)), "contrast works both ways")
check(abs(cv.contrast((119, 119, 119), (255, 255, 255)) - 4.48) < 0.01, "#777777 on white is 4.48:1")

# --- colour blindness
for kind in cv.KINDS:
    for v in (0, 90, 255):
        seen = cv.simulate((v, v, v), kind)
        check(max(abs(c - v) for c in seen) < 0.6, f"grey {v} stays grey with {kind}: {seen}")
    check(all(0 <= c <= 255 for c in cv.simulate((255, 0, 0), kind)), f"red stays within range with {kind}")
check(cv.simulate((12, 34, 56), cv.NORMAL) == (12, 34, 56), "normal vision changes nothing")
protan, deutan, tritan = cv.KINDS
red, green = (200, 60, 40), (110, 130, 40)
check(cv.difference(red, green) > 40, "a red and an olive green differ a lot normally")
check(cv.difference(cv.simulate(red, deutan), cv.simulate(green, deutan)) < 15, "and little with deuteranopia")
check(cv.luminance(cv.simulate((255, 0, 0), protan)) < cv.luminance((255, 0, 0)), "red looks darker with protanopia")

# --- the check itself
black = (2, 3, 4)
check(cv.problems({"a": (78, 217, 250), "b": (253, 189, 127)}, black) == [], "cyan and amber pass")
found = cv.problems({"red": red, "green": green}, black)
check(any("deuteranopia" in f and "red / green" in f for f in found), f"red and olive green are caught ({found})")
check(not any("normal vision" in f and "/ green" in f for f in found), "and not blamed on normal vision")
found = cv.problems({"yellow": (250, 225, 70), "amber": (253, 189, 127)}, black)
check(any("tritanopia" in f for f in found) or any("normal" in f for f in found), "yellow against amber is caught")
found = cv.problems({"dim": (40, 40, 60)}, black)
check(len(found) == 1 + len(cv.KINDS) and all("background" in f for f in found), f"a dim line is caught ({found})")
check(cv.problems({"only": (253, 189, 127)}, black) == [], "one signal only needs contrast")

print(f"colour vision tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
