#!/usr/bin/env python3
"""Tests for the logo files in logo/ and for tools/make_logo.py (run by ctest as abassonic_logo, or by hand).

The checks on the SVG files need nothing. Drawing the logo again needs requirements-logo.txt; without it that part is
left out, and the test says so.

SPDX-License-Identifier: ISC
"""

import os
import re
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "logo"
sys.path.insert(0, str(ROOT / "tools"))
import colour_vision as cv  # noqa: E402

checks = failures = 0


def check(ok, msg):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
        print("    FAIL:", msg)


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


# theme: ink, amber, and the backgrounds DESIGN.md allows, from one end to the other
THEMES = {
    "dark": ("#F2F4F7", "#FF9D2E", ("#000000", "#15171B", "#3E424A")),
    "light": ("#15171B", "#D25F00", ("#FFFFFF", "#F2F4F7")),
}
SVG = "{http://www.w3.org/2000/svg}"

# --- the files as they are in the repo
ids = []
for theme, (ink, amber, backgrounds) in THEMES.items():
    for kind, png_size in (("logo", (2400, None)), ("symbol", (1024, 1024))):
        name = f"ABassonic-{kind}-for-{theme}-backgrounds"
        text = (LOGO / f"{name}.svg").read_text(encoding="utf-8")
        root = ET.fromstring(text)
        check(root.get("aria-label") == "ABassonic" and root.find(f"{SVG}title").text == "ABassonic",
              f"{name}: has a name for screen readers")
        box = [float(v) for v in root.get("viewBox").split()]
        check(len(box) == 4 and box[2] > 0 and box[3] > 0, f"{name}: has a viewBox")
        check((abs(box[2] - box[3]) < 1e-6) == (kind == "symbol"), f"{name}: only the symbol is square")
        tags = {element.tag for element in root.iter()}
        check(not tags & {f"{SVG}rect", f"{SVG}text", f"{SVG}image", f"{SVG}style", f"{SVG}script"},
              f"{name}: outlines only, no background, no text that needs a font")
        colours = set(re.findall(r"#[0-9A-Fa-f]{6}", text))
        check({ink, amber} <= colours, f"{name}: ink and amber are the brand's ({sorted(colours)})")
        check(kind == "logo" or colours == {ink, amber}, f"{name}: the symbol has no other colour")
        ids += re.findall(r'id="([^"]+)"', text)
        check(all(f'id="{used}"' in text for used in re.findall(r"url\(#([^)]+)\)", text)), f"{name}: its fade exists")

        png = (LOGO / f"{name}.png").read_bytes()
        width, height, depth, colour_type = struct.unpack(">IIBB", png[16:26])
        check(png[:8] == b"\x89PNG\r\n\x1a\n" and colour_type == 6, f"{name}: a PNG with transparency")
        check(width == png_size[0] and height == (png_size[1] or round(width * box[3] / box[2])),
              f"{name}: size {width} x {height}")
    # Accessibility: the string and the letters stand out from every background allowed, for every kind of vision
    for background in backgrounds:
        found = cv.problems({"ink": rgb(ink), "string": rgb(amber)}, rgb(background))
        check(found == [], f"{theme} files on {background}: {found}")
check(len(ids) == len(set(ids)) == 2, f"the fades have different ids, so two files can share a page ({ids})")

# --- the tool draws the same files again
try:
    import make_logo
except ImportError as error:
    make_logo = None
    print(f"    (not drawn again: {error}; pip install -r requirements-logo.txt)")
if make_logo:
    files = make_logo.make()
    check(sorted(files) == sorted(p.name for p in LOGO.iterdir() if p.suffix in (".svg", ".png")),
          "the tool makes exactly the files in logo/")
    check(make_logo.check(files, LOGO) == [], "the files in logo/ match the drawing")
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        check(make_logo.main(["--check", "--out", str(folder)]) == 1, "--check fails when the files are missing")
        check(os.listdir(folder) == [], "--check writes nothing")
        check(make_logo.main(["--out", str(folder)]) == 0 and make_logo.main(["--check", "--out", str(folder)]) == 0,
              "what the tool writes passes its own check")
        changed = folder / "ABassonic-symbol-for-dark-backgrounds.svg"
        changed.write_text(changed.read_text(encoding="utf-8").replace("#FF9D2E", "#FF8D2E"), encoding="utf-8")
        check(make_logo.check(files, folder) == [changed.name], "a changed colour in one file is caught, and only there")
        (folder / "ABassonic-logo-for-light-backgrounds.png").write_bytes(files["ABassonic-logo-for-dark-backgrounds.png"])
        check(len(make_logo.check(files, folder)) == 2, "a PNG with the wrong picture is caught")

print(f"logo tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
