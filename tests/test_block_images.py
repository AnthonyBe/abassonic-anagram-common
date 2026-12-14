#!/usr/bin/env python3
"""Tests for tools/make_block_images.py (run by ctest as abassonic_block_images, or by hand).

Renders a small sample block into a temporary folder and checks the output against Darkglass's block-image rules.
Needs Pillow. Exit code 0 when everything passes.

SPDX-License-Identifier: ISC
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import make_block_images as mbi  # noqa: E402

from PIL import Image  # noqa: E402

SAMPLE = '''
TITLE = "Sample"
CAPTION = "test block"

def draw(kit, img, on):
    s = kit.s
    kit.display_line(img, [(s(200), s(430)), (s(600), s(430))], 14, on)
'''

checks = failures = 0


def check(ok, msg):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
        print("    FAIL:", msg)


def mean_rgb(img, box):
    c = img.crop(box).convert("RGB")
    px = [c.getpixel((x, y)) for y in range(c.height) for x in range(c.width)]
    n = len(px)
    return tuple(sum(p[i] for p in px) / n for i in range(3))


with tempfile.TemporaryDirectory() as tmp:
    art = os.path.join(tmp, "block_art.py")
    with open(art, "w") as f:
        f.write(SAMPLE)

    # --- happy path
    written = mbi.generate(art, tmp)
    check(len(written) == 3, "three files written")
    on = Image.open(os.path.join(tmp, "images", "anagram-block-on.png"))
    off = Image.open(os.path.join(tmp, "images", "anagram-block-off.png"))
    big = Image.open(os.path.join(tmp, "images", "marketplace", "anagram-block-on-800.png"))
    check(on.size == (200, 200) and off.size == (200, 200), "bundle images are 200 x 200")
    check(big.size == (800, 800), "Marketplace image is 800 x 800")
    check(on.mode == "RGBA" and off.mode == "RGBA", "images have an alpha channel")

    # corners are transparent (outside the block and its shadow), the middle of the face is opaque
    check(on.getpixel((0, 0))[3] == 0, "top-left corner transparent")
    check(on.getpixel((100, 100))[3] == 255, "face opaque")

    # the display line (block y 430 of 800 -> 107.5 of 200) is amber when ON, grey when OFF
    r, g, b = mean_rgb(on, (60, 106, 140, 109))
    check(r > 200 and g > 130 and b < 120, f"ON display is amber ({r:.0f}, {g:.0f}, {b:.0f})")
    r2, g2, b2 = mean_rgb(off, (60, 106, 140, 109))
    check(abs(r2 - b2) < 15 and r2 < 60, f"OFF display is dark grey ({r2:.0f}, {g2:.0f}, {b2:.0f})")

    # OFF is the 69 % darkening: the panel is about 0.31 x its ON colour
    pon = mean_rgb(on, (40, 150, 60, 160))
    poff = mean_rgb(off, (40, 150, 60, 160))
    check(all(abs(b_ - a_ * 0.31) <= 2 for a_, b_ in zip(pon, poff)), f"OFF panel = ON x 0.31 ({pon} -> {poff})")

    # re-running gives identical files
    first = open(os.path.join(tmp, "images", "anagram-block-on.png"), "rb").read()
    mbi.generate(art, tmp)
    check(open(os.path.join(tmp, "images", "anagram-block-on.png"), "rb").read() == first, "output is deterministic")

    # --- edge: an art file missing something it must define
    bad = os.path.join(tmp, "bad_art.py")
    with open(bad, "w") as f:
        f.write('TITLE = "x"\n')
    try:
        mbi.load_art(bad)
        check(False, "art without CAPTION/draw is rejected")
    except SystemExit:
        check(True, "art without CAPTION/draw is rejected")

    # --- edge: art that leaves a see-through hole in the face is rejected
    holey = os.path.join(tmp, "holey_art.py")
    with open(holey, "w") as f:
        f.write('''
from PIL import ImageDraw
TITLE = "x"
CAPTION = "y"
def draw(kit, img, on):
    pass
''')
    kit = mbi.Kit()
    face = kit.render(mbi.load_art(holey), True)
    face.putpixel((400, 400), (0, 0, 0, 0))
    try:
        kit.check_opaque(face)
        check(False, "a transparent pixel inside the face is caught")
    except SystemExit:
        check(True, "a transparent pixel inside the face is caught")

print(f"block image tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
