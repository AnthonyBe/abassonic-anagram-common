#!/usr/bin/env python3
"""Tests for the Precision frame, tools/precision_frame.py (run by ctest as abassonic_precision_frame, or by hand).

Renders sample blocks in draft quality (a couple of minutes in all) and checks them against Darkglass's block-image
rules. Skipped (exit code 77) where Blender's Python module isn't installed: see requirements-images.txt.

SPDX-License-Identifier: ISC
"""

import importlib.util
import os
import sys
import tempfile

if any(importlib.util.find_spec(m) is None for m in ("bpy", "OpenEXR", "numpy", "PIL")):
    print("Precision frame tests: skipped, needs  pip install -r requirements-images.txt")
    sys.exit(77)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import make_block_images as mbi  # noqa: E402

from PIL import Image  # noqa: E402

ART = '''
STYLE = "precision"
TITLE = "Sample"
BODY = (27, 95, 114)
KNOBS = [("ONE", 0.0), ("TWO", 0.5), ("SEL", 2, 4)]
SIGNALS = {"signal": (400, 200), "guide": (400, 320)}

def draw(kit, on):
    kit.line([(200, 200), (600, 200)], 12, kit.AMBER)
    kit.line([(200, 320), (600, 320)], 12, kit.GREY)
    kit.letter(180, 260, "L")
'''

VARIANTS = '''
STYLE = "precision"
TITLE = "Variants"
BODY = (95, 58, 124)
VARIANTS = ["cyan", "red"]
STATIC_VARIANT = 1
SPRITE_BOX = (140, 116, 660, 556)

def knobs(variant):
    return [("SEL", variant, 2), ("A", 0.2), ("B", 0.4), ("C", 1.0)]

def signals(variant):
    return {"line": (400, 260)}

def draw(kit, on, variant):
    kit.line([(200, 260), (600, 260)], 12, (kit.CYAN, kit.RED)[variant])
'''

checks = failures = 0


def check(ok, msg):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
        print("    FAIL:", msg)


def write(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w") as f:
        f.write(text)
    return path


def rgb(img, x, y):
    return mbi._sample(img, x, y, 1)


with tempfile.TemporaryDirectory() as tmp:
    art = write(tmp, "art.py", ART)
    written = mbi.generate(art, tmp, draft=True)
    check(len(written) == 3, f"three files written ({written})")
    check(not os.path.exists(os.path.join(tmp, "images")), "a draft never touches images/")
    on = Image.open(os.path.join(tmp, "build-draft", "anagram-block-on.png"))
    off = Image.open(os.path.join(tmp, "build-draft", "anagram-block-off.png"))
    big = Image.open(os.path.join(tmp, "build-draft", "marketplace", "anagram-block-on-800.png"))
    check(on.size == off.size == (200, 200) and big.size == (800, 800), "image sizes")
    check(big.getpixel((2, 2))[3] == 0, "the corner is transparent")
    check(big.getpixel((102, 400))[3] == 255 and big.getpixel((97, 400))[3] < 255, "the block is exactly 600 px wide")
    check(big.getpixel((400, 42))[3] == 255 and big.getpixel((400, 37))[3] < 255, "and starts 40 px from the top")
    mbi.Kit().check_opaque(big)

    r, g, b = rgb(big, 400, 200)
    check(r > 220 and 120 < g < 215 and b < 160 and r > g > b, f"the ON signal is amber ({r}, {g}, {b})")
    r, g, b = rgb(big, 400, 320)
    check(max(r, g, b) - min(r, g, b) < 60 and g > 90, f"a guide is grey ({r}, {g}, {b})")
    r, g, b = rgb(off, 100, 50)
    check(max(r, g, b) - min(r, g, b) < 12 and 20 < g < 80, f"the OFF signal is unlit but visible ({r}, {g}, {b})")
    r, g, b = rgb(big, 628, 678)
    check(r > 220 and r > g > b, f"the LED is lit when ON ({r}, {g}, {b})")
    check(max(rgb(off, 157, 169)) < 60, f"and not when OFF ({rgb(off, 157, 169)})")
    r, g, b = rgb(big, 400, 600)
    check(b > r and g > r, f"the enclosure has the BODY colour's hue ({r}, {g}, {b})")
    a, z = rgb(on, 100, 158), rgb(off, 100, 158)
    check(all(abs(q - p * 0.31) <= 3 for p, q in zip(a, z)), f"the OFF enclosure is the ON one x 0.31 ({a} -> {z})")

    # --- the same art gives the same image, to within what --check allows; other art doesn't
    first = open(os.path.join(tmp, "build-draft", "anagram-block-on.png"), "rb").read()
    found = mbi.compare(art, tmp, draft=True)
    check(found == [], f"--check accepts the images it has just made ({found})")
    found = mbi.compare(write(tmp, "moved.py", ART.replace('("ONE", 0.0)', '("ONE", 0.1)')), tmp, draft=True)
    check(len(found) == 3, f"--check notices a knob that moved ({found})")

    # --- colours that are too close stop the tool before anything is written
    close = ART.replace("12, kit.GREY)", "12, kit.AMBER, 0.9)")
    try:
        mbi.generate(write(tmp, "close.py", close), tmp, draft=True)
        check(False, "two signals of the same colour are rejected")
    except SystemExit as e:
        check("signal / guide" in str(e), f"two signals of the same colour are rejected ({e})")
    check(open(os.path.join(tmp, "build-draft", "anagram-block-on.png"), "rb").read() == first, "and the images are untouched")

    # --- a line that is clear at 800 px but too thin at the device's 200 px is caught too
    try:
        mbi.generate(write(tmp, "thin.py", ART.replace("12, kit.GREY)", "5.5, kit.GREY, 0.45)")), tmp, draft=True)
        check(False, "a line too thin for 200 px is rejected")
    except SystemExit as e:
        check("anagram-block-on.png: guide / background" in str(e) and "800" not in str(e),
              f"a line too thin for 200 px is rejected, for that size ({e})")

    # --- variants, four knobs
    written = mbi.generate(write(tmp, "variants.py", VARIANTS), tmp, draft=True)
    check("anagram-block-sprite.png" in written and "anagram-block-frames.png" in written, "both strips written")
    sprite = Image.open(os.path.join(tmp, "build-draft", "anagram-block-sprite.png"))
    check(sprite.size == (130 * 4, 110), f"the strip is 2 x 2 frames of 130 x 110 ({sprite.size})")
    frames = [sprite.crop((i * 130, 0, (i + 1) * 130, 110)) for i in range(4)]
    on = Image.open(os.path.join(tmp, "build-draft", "anagram-block-on.png"))
    check(frames[1].tobytes() == on.crop((35, 29, 165, 139)).tobytes(), "the static variant's frame is the fixed image")
    (r0, _, b0), (r1, _, b1) = rgb(frames[0], 65, 36), rgb(frames[1], 65, 36)
    check(b0 > r0 and r1 > b1, "the first variant is cyan, the second red")

    # Around SPRITE_BOX nothing may change from variant to variant, or a seam shows where the strip is laid over
    kit = __import__("precision_frame").make_kit(mbi.Kit, mbi.DISPLAY, True)
    other = kit.render(mbi.load_art(os.path.join(tmp, "variants.py")), True, 0).resize((200, 200), Image.BOX)
    edge = [(x, y) for x in range(26, 174) for y in (27, 28, 139, 140)] + [(x, y) for y in range(27, 141) for x in (33, 34, 165, 166)]
    worst = max(max(abs(p - q) for p, q in zip(on.getpixel(at)[:3], other.getpixel(at)[:3])) for at in edge)
    check(worst <= 10, f"the block around SPRITE_BOX is the same for every variant (largest difference {worst})")

print(f"Precision frame tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
