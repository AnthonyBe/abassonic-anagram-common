#!/usr/bin/env python3
# Draws the ABassonic logo files in logo/: the name and the A symbol, each for dark and for light backgrounds, as SVG and
# PNG with a transparent background. The rules for using them are in DESIGN.md ("Logo").
#
#   pip install -r requirements-logo.txt
#   python3 tools/make_logo.py            # writes logo/
#   python3 tools/make_logo.py --check    # writes nothing: do the files in logo/ still match this drawing?
#
# The numbers below ARE the logo, approved by Anthony on 23 December 2026. Changing one changes the brand.
#
# SPDX-License-Identifier: ISC
# (the script; the logo it draws is not under the ISC licence, see logo/README.md)

import argparse
import io
import math
import re
import sys
from pathlib import Path

import resvg_py
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "Barlow-Medium.ttf"

# INK: the letters. AMBER: the string; deeper on light backgrounds, where the bright one would be too faint.
PALETTES = {
    "dark":  {"ink": "#F2F4F7", "amber": "#FF9D2E"},
    "light": {"ink": "#15171B", "amber": "#D25F00"},
}

# --- the name ------------------------------------------------------------------------------------------------------
# Units: the capitals are 100 high, y runs down, the baseline is at y = 100.

STRING_Y = 52.0             # the string is the crossbar of the A and of the B
STRING_WIDTH = 9.2
STRING_START = -9.0         # it begins a little to the left of the A
GAP = 4.0                   # clear space cut out of the letters along the string

A_HALF, A_LEG, A_TOP = 40.0, 15.8, 15.5   # half the width at the feet, thickness of a leg, width of the flat top
B_LEFT, B_WEIGHT = 90.0, 14.0             # left edge of the B, thickness of its strokes
B_UPPER_X = 123.0                         # where the curve of the upper half starts
B_LOWER_X = 131.0                         # the same for the lower half, which reaches a touch further out
B_LOWER_RADIUS = 20.5
B_CUT = 130.0               # degrees round the lower curve (0 = top) where the letter takes over from the string

DIP_FROM = 86.0             # degrees round the lower curve where the string leaves it for the dip
DIP = (27.2, 82.5)          # lowest point of the dip: x from B_LOWER_X, y
DIP_HANDLES = (5.5, 5.0)    # how round the dip is: on leaving the B's curve, and at the bottom
RISE_HANDLES = (8.5, 35.0)  # the climb into the a: at the bottom of the dip, and at the top of the a

SMALL_A_X = 10.2            # from the outside of the B's lower curve to the a
TRACKING = -3.0             # added to Barlow's own spacing in "assonic"
A_JOIN = (257.0, 475.5)     # in Barlow's units: where the string becomes the top of the a, and its thickness there
A_JOIN_WIDTH = 83.0
A_TERMINAL = (322.0, 600.0) # in Barlow's units: the part of the a's top that the string replaces, left of A_JOIN
FADE = (3.0, 190.0)         # amber to ink: from just after the lowest point of the dip to this x in the a (Barlow's units)
NAME_MARGIN = 2.0
NAME_PNG_WIDTH = 2400

# --- the symbol ----------------------------------------------------------------------------------------------------
SYMBOL_A = dict(cx=43, top=4, base=96, half=40, leg=13, flat=13)
SYMBOL_STRING_Y, SYMBOL_STRING_WIDTH, SYMBOL_GAP = 64.0, 9.0, 4.0
SYMBOL_RING = dict(start=68, length=76, height=21, cycles=1.5, fade_in=0.35, fade_out=0.225)
SYMBOL_MARGIN = 0.05        # each side, as a share of the symbol's width; the file is square
SYMBOL_PNG_WIDTH = 1024

FINE = 64                   # segments per quarter circle
SIMPLIFY = 0.003            # far below what shows, even on a poster


# --- small geometry helpers ----------------------------------------------------------------------------------------

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def bezier(p0, p1, p2, p3, steps=140):
    """Points along a cubic Bezier curve."""
    points = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        points.append(tuple(u**3 * p0[j] + 3 * t * u * u * p1[j] + 3 * t * t * u * p2[j] + t**3 * p3[j] for j in (0, 1)))
    return points


def arc(cx, cy, radius, start, end, steps=96):
    """Points round a circle, clockwise, in degrees from the top."""
    angles = (math.radians(start + (end - start) * i / steps) for i in range(steps + 1))
    return [(cx + radius * math.sin(a), cy - radius * math.cos(a)) for a in angles]


def stroke(points, width):
    """A stroke with square ends."""
    return LineString(points).buffer(width / 2, cap_style="flat", join_style="mitre")


def tapered(points, widths):
    """A round-ended stroke whose width changes along the way."""
    return unary_union([
        unary_union([Point(p).buffer(a / 2, 32), Point(q).buffer(b / 2, 32)]).convex_hull
        for p, q, a, b in zip(points, points[1:], widths, widths[1:])
    ])


def round_inside(shape, radius):
    """Rounds the inside corners, where a tight curve would look pinched."""
    return shape.buffer(radius, FINE).buffer(-radius, FINE)


def legs(cx, top, base, half, leg, flat):
    """An A without its crossbar."""
    f = flat / 2
    inner = top + (base - top) * (leg - f) / (half - f)
    return Polygon([(cx - half, base), (cx - f, top), (cx + f, top), (cx + half, base),
                    (cx + half - leg, base), (cx, inner), (cx - half + leg, base)])


def number(value):
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def path_data(shape):
    parts = []
    for polygon in getattr(shape.simplify(SIMPLIFY), "geoms", None) or [shape.simplify(SIMPLIFY)]:
        for ring in (polygon.exterior, *polygon.interiors):
            parts.append("M" + "L".join(f"{number(x)} {number(y)}" for x, y in list(ring.coords)[:-1]) + "Z")
    return " ".join(parts)


def blend(first, second, t):
    pairs = ((int(first[i:i + 2], 16), int(second[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in pairs)


# --- letters from Barlow -------------------------------------------------------------------------------------------

class Barlow:
    def __init__(self):
        font = TTFont(FONT)
        self.glyphs, self.names = font.getGlyphSet(), font.getBestCmap()
        self.scale = 100 / font["OS/2"].sCapHeight      # Barlow's units to ours

    def advance(self, letter):
        return self.glyphs[self.names[ord(letter)]].width * self.scale

    def outline(self, letter):
        """A letter as a shape, in Barlow's units (y up)."""
        pen = DecomposingRecordingPen(self.glyphs)
        self.glyphs[self.names[ord(letter)]].draw(pen)
        contours, here = [], None
        for command, points in pen.value:
            if command == "moveTo":
                contours.append([points[0]])
                here = points[0]
            elif command == "lineTo":
                contours[-1].append(points[0])
                here = points[0]
            elif command == "qCurveTo":
                for control, end in decomposeQuadraticSegment(points):
                    for i in range(1, 33):
                        t = i / 32
                        contours[-1].append(tuple(
                            (1 - t)**2 * here[j] + 2 * t * (1 - t) * control[j] + t * t * end[j] for j in (0, 1)))
                    here = end
        shape = Polygon()
        for contour in contours:
            shape = shape.symmetric_difference(Polygon(contour).buffer(0))
        return shape

    def place(self, shape, x):
        """A shape in Barlow's units, moved to our units with its origin at x on the baseline."""
        def ring(points):
            return [(x + px * self.scale, 100 - py * self.scale) for px, py in points]
        return unary_union([Polygon(ring(p.exterior.coords), [ring(i.coords) for i in p.interiors])
                            for p in getattr(shape, "geoms", [shape])])

    def text(self, letters, x):
        """Path data (with Barlow's own curves) and the shape of a word on the baseline."""
        paths, shapes = [], []
        for letter in letters:
            pen = SVGPathPen(self.glyphs, ntos=number)
            self.glyphs[self.names[ord(letter)]].draw(TransformPen(pen, (self.scale, 0, 0, -self.scale, x, 100)))
            paths.append(pen.getCommands())
            shapes.append(self.place(self.outline(letter), x))
            x += self.advance(letter) + TRACKING
        return " ".join(paths), unary_union(shapes)


# --- the two drawings ----------------------------------------------------------------------------------------------

def draw_name(theme):
    """(svg body, bounds). One string crosses the A and the B, is the shoulder of the B's lower half, dips, and becomes
    the top of the a."""
    colours, barlow = PALETTES[theme], Barlow()
    centre_y = STRING_Y + B_LOWER_RADIUS
    a_x = B_LOWER_X + B_LOWER_RADIUS + B_WEIGHT / 2 + SMALL_A_X

    def in_a(x, y):
        return a_x + x * barlow.scale, 100 - y * barlow.scale

    # the string up to the lowest point of the dip
    shoulder = arc(B_LOWER_X, centre_y, B_LOWER_RADIUS, 0, DIP_FROM, 80)
    leave, angle = shoulder[-1], math.radians(DIP_FROM)
    lowest = (B_LOWER_X + DIP[0], DIP[1])
    first = [(STRING_START, STRING_Y)] + shoulder + bezier(
        leave, (leave[0] + math.cos(angle) * DIP_HANDLES[0], leave[1] + math.sin(angle) * DIP_HANDLES[0]),
        (lowest[0] - DIP_HANDLES[1], lowest[1]), lowest)[1:]
    # then up into the a, growing to the thickness of the letter
    join = in_a(*A_JOIN)
    climb = bezier(lowest, (lowest[0] + RISE_HANDLES[0], lowest[1]), (join[0] - RISE_HANDLES[1], join[1]), join)[1:]
    join_width = A_JOIN_WIDTH * barlow.scale
    widths = [STRING_WIDTH] * len(first) + [
        STRING_WIDTH + (join_width - STRING_WIDTH) * ease(i / len(climb)) for i in range(1, len(climb) + 1)]
    string = round_inside(tapered(first + climb, widths), 1.1).difference(box(join[0], -50, 900, 200))
    clearance = LineString(first).buffer(STRING_WIDTH / 2 + GAP, FINE)

    capital_a = legs(A_HALF, 0, 100, A_HALF, A_LEG, A_TOP).difference(clearance)

    stem, half = B_LEFT + B_WEIGHT / 2, B_WEIGHT / 2
    upper_radius = (STRING_Y - half) / 2
    upper = unary_union([
        stroke([(stem, 0), (stem, 100)], B_WEIGHT),
        stroke([(stem, half)] + arc(B_UPPER_X, half + upper_radius, upper_radius, 0, 180) + [(stem, STRING_Y)], B_WEIGHT),
    ]).difference(clearance)
    lower = stroke(arc(B_LOWER_X, centre_y, B_LOWER_RADIUS, B_CUT, 180, 80) + [(stem, 100 - half)], B_WEIGHT)
    capital_b = unary_union([upper, lower])

    # the a, with the string as its top; they overlap a little, so that no hairline shows between them
    small_a = barlow.place(barlow.outline("a").difference(box(0, A_TERMINAL[0], A_JOIN[0], A_TERMINAL[1])), a_x)
    small_a = small_a.union(string.intersection(box(in_a(200, 0)[0], -50, join[0] + 1, 200)).buffer(0.02))
    rest, rest_shape = barlow.text("ssonic", a_x + barlow.advance("a") + TRACKING)

    fade = f"abassonic-fade-{theme}"        # one id per file: both may be used on the same page
    stops = "".join(f'<stop offset="{t:g}" stop-color="{blend(colours["amber"], colours["ink"], ease(t))}"/>'
                    for t in (0, .2, .4, .6, .8, 1))
    body = (
        f'<defs><linearGradient id="{fade}" gradientUnits="userSpaceOnUse" x1="{number(lowest[0] + FADE[0])}" y1="0" '
        f'x2="{number(in_a(FADE[1], 0)[0])}" y2="0">{stops}</linearGradient></defs>'
        f'<g fill="{colours["ink"]}"><path d="{path_data(capital_a)}"/><path d="{path_data(capital_b)}"/></g>'
        f'<path fill="url(#{fade})" d="{path_data(string)}"/>'
        f'<g fill="{colours["ink"]}"><path fill-rule="evenodd" d="{path_data(small_a)}"/><path d="{rest}"/></g>')
    return body, unary_union([string, capital_a, capital_b, small_a, rest_shape]).bounds


def draw_symbol(theme):
    """(svg body, bounds). The string crosses the A, then rings out on the right."""
    colours, r = PALETTES[theme], SYMBOL_RING
    points = [(0.0, SYMBOL_STRING_Y)]
    for i in range(401):
        t = i / 400
        size = r["height"] * ease(t / r["fade_in"]) * ease((1 - t) / r["fade_out"])
        points.append((r["start"] + r["length"] * t, SYMBOL_STRING_Y - size * math.sin(2 * math.pi * r["cycles"] * t)))
    line = LineString(points)
    string = round_inside(line.buffer(SYMBOL_STRING_WIDTH / 2, FINE), 1.8)
    letter = legs(**SYMBOL_A).difference(line.buffer(SYMBOL_STRING_WIDTH / 2 + SYMBOL_GAP, FINE))
    body = f'<path fill="{colours["ink"]}" d="{path_data(letter)}"/><path fill="{colours["amber"]}" d="{path_data(string)}"/>'
    return body, unary_union([string, letter]).bounds


# --- files ---------------------------------------------------------------------------------------------------------

def svg_file(body, x, y, width, height):
    size = " ".join(number(v) for v in (x, y, width, height))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{size}" width="{number(width)}" height="{number(height)}" '
            f'role="img" aria-label="ABassonic"><title>ABassonic</title>{body}</svg>\n')


def png_file(svg, width):
    # Drawn at a size in whole pixels: from a fractional size, resvg rounds the height and stretches the picture.
    _, _, w, h = (float(v) for v in re.search(r'viewBox="([^"]+)"', svg)[1].split())
    sized = re.sub(r'(<svg [^>]*?)width="[^"]*" height="[^"]*"', rf'\g<1>width="{width}" height="{round(width * h / w)}"',
                   svg, count=1)
    data = resvg_py.svg_to_bytes(svg_string=sized)
    picture, out = Image.open(io.BytesIO(bytes(data))).convert("RGBA"), io.BytesIO()
    picture.save(out, "PNG")
    return out.getvalue()


def make():
    """{file name: contents} of everything in logo/ that this tool makes."""
    files = {}
    for theme in PALETTES:
        body, (x0, y0, x1, y1) = draw_name(theme)
        width, height = x1 - x0 + 2 * NAME_MARGIN, y1 - y0 + 2 * NAME_MARGIN
        height = math.ceil(NAME_PNG_WIDTH * height / width) * width / NAME_PNG_WIDTH        # whole pixels in the PNG
        svg = svg_file(body, (x0 + x1 - width) / 2, (y0 + y1 - height) / 2, width, height)
        files[f"ABassonic-logo-for-{theme}-backgrounds"] = (svg, NAME_PNG_WIDTH)
        body, (x0, y0, x1, y1) = draw_symbol(theme)
        side = (x1 - x0) * (1 + 2 * SYMBOL_MARGIN)
        svg = svg_file(body, (x0 + x1 - side) / 2, (y0 + y1 - side) / 2, side, side)
        files[f"ABassonic-symbol-for-{theme}-backgrounds"] = (svg, SYMBOL_PNG_WIDTH)
    result = {}
    for name, (svg, width) in files.items():
        result[f"{name}.svg"] = svg.encode("utf-8")
        result[f"{name}.png"] = png_file(svg, width)
    return result


def same_picture(first, second, allowed=2):
    """Two PNG files show the same picture, give or take a rounding difference between renderer versions."""
    a, b = (Image.open(io.BytesIO(data)).convert("RGBA") for data in (first, second))
    if a.size != b.size:
        return False
    # As seen on black and on white: together they show every change, in colour or in transparency, that can be seen
    for background in ("black", "white"):
        seen = []
        for picture in (a, b):
            page = Image.new("RGBA", picture.size, background)
            page.alpha_composite(picture)
            seen.append(page.convert("RGB"))
        if max(high for _, high in ImageChops.difference(*seen).getextrema()) > allowed:
            return False
    return True


def svg_size(svg):
    """viewBox, width and height as written in an SVG file, or None if one is missing or not a number."""
    try:
        tag = re.search(r"<svg [^>]*>", svg)[0]
        return [float(v) for key in ("viewBox", "width", "height") for v in re.search(rf' {key}="([^"]*)"', tag)[1].split()]
    except (TypeError, ValueError):
        return None


def same_size(first, second, allowed=0.01):
    """Two SVG files have the same viewBox, width and height, give or take the last decimal."""
    a, b = svg_size(first), svg_size(second)
    return a is not None and b is not None and len(a) == len(b) and all(abs(p - q) <= allowed for p, q in zip(a, b))


def check(files, folder):
    """The names of the files in the folder that are missing or no longer match."""
    wrong = []
    for name, data in files.items():
        path = folder / name
        if not path.is_file():
            wrong.append(f"{name} (missing)")
            continue
        saved = path.read_bytes()
        if name.endswith(".svg"):                       # the picture counts, not the last decimal of a coordinate
            saved, data = saved.decode("utf-8"), data.decode("utf-8")
            if not same_size(saved, data):              # checked first: png_file() sets a size of its own
                wrong.append(name)
                continue
            width = NAME_PNG_WIDTH if "-logo-" in name else SYMBOL_PNG_WIDTH
            saved, data = (png_file(d, width) for d in (saved, data))
        if not same_picture(saved, data):
            wrong.append(name)
    return wrong


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draws the ABassonic logo files in logo/.")
    parser.add_argument("--check", action="store_true", help="write nothing; say whether the files in logo/ still match")
    parser.add_argument("--out", type=Path, default=ROOT / "logo", help="the folder (default: logo/ in this repo)")
    args = parser.parse_args(argv)
    files = make()
    if args.check:
        wrong = check(files, args.out)
        for name in wrong:
            print(f"DIFFERENT: {name}")
        print("The logo files don't match the drawing." if wrong else f"All {len(files)} logo files match the drawing.")
        return 1 if wrong else 0
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (args.out / name).write_bytes(data)
        print(f"wrote {args.out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
