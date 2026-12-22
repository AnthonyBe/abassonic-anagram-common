#!/usr/bin/env python3
"""Generates an ABassonic block's Anagram block images, following Darkglass's BLOCK-IMAGES.md guidelines.

Every ABassonic block shares the same frame; each block only describes its own picture, in a small Python file (by
convention tools/block_art.py in the block repo). There are three frames:

The Precision frame (the ABassonic standard since common 0.4.0) is chosen with STYLE = "precision". It is modelled and
lit in 3D with Blender (tools/precision_frame.py): an anodised aluminium pedal in the block's own colour, with a dark
glass display, turned knobs, the block name, the ABASSONIC line and an LED. The block draws only what the display shows:

    STYLE = "precision"
    TITLE = "Monofy"                      # the block name
    BODY = (95, 58, 124)                  # the anodising's colour, RGB
    KNOBS = [                             # 1 to 4 knobs, left to right, as the block's default settings
        ("MODE", 3, 6),                   #   a selector: label, position (0-based), number of positions
        ("WIDTH", 1.0),                   #   a knob: label, position from 0.0 (fully left) to 1.0 (fully right)
        ("LEVEL", 0.667),
    ]
    SIGNALS = {                           # a point on each thing the picture tells apart by colour, for the check below,
                                          # at least 12 px clear of other lines
        "left input": (190, 202), "right input": (190, 314), "output": (610, 202),
    }

    def draw(kit, on):
        '''Draw the display's picture with kit.line(), kit.dot() and kit.letter(), inside kit.WINDOW, in pixels of the
        800-px image. The colours are kit.AMBER, kit.CYAN, kit.RED and kit.GREY (DESIGN.md says what each means).
        The kit switches everything off by itself in the OFF image.'''

  VARIANTS, STATIC_VARIANT, SPRITE_BOX and knobs(variant) work as for the pedal frame; draw() is then
  draw(kit, on, variant), and signals(variant) can replace SIGNALS.

  Colour check: colours in SIGNALS must be easy to tell apart, and to see against the glass, for people with normal
  vision and with each kind of colour blindness (tools/colour_vision.py). They are measured on the finished ON images,
  both the 800-px one and the 200-px ones the device shows (every variant included), and the tool stops without
  writing anything if a pair is too close.

  --draft renders quickly and roughly, to try a picture out. It writes to build-draft/ instead of images/, so a rough
  render can't end up in a build.

The pedal frame (common 0.3) is used when BODY is defined without a STYLE. It draws a pedal-style
enclosure in the block's own colour: brushed metal, bevelled edge, corner screws, a row of knobs with their labels,
a recessed window, an LED, the block name and the ABASSONIC line. The block draws only what is in the window:

    TITLE = "Monofy"                      # the block name, near the bottom, in Barlow SemiBold
    BODY = (87, 51, 92)                   # enclosure colour, RGB
    KNOBS = [                             # 1 to 4 knobs, left to right, as the block's default settings
        ("MODE", 1, 6),                   #   a selector: label, position (0-based), number of positions
        ("WIDTH", 1.0),                   #   a knob: label, position from 0.0 (fully left) to 1.0 (fully right)
        ("LEVEL", 0.667),
    ]

    def draw(kit, img, on):
        '''Draw the window's picture onto img (an RGBA layer at kit.W x kit.W, transparent).
        kit.WINDOW is the window (x0, y0, x1, y1) in 800-px design units; kit.s() turns those into pixels.
        on: True for the ON image. Use kit.display_line() for the part that lights up when ON.'''

  Optional, for a picture that follows a setting (see "Variants" below):

    VARIANTS = ["Stereo", "Mono Sum", ...]    # one picture per value of the setting, in the setting's order
    STATIC_VARIANT = 1                        # the one used for the fixed ON/OFF images (default 0)
    SPRITE_BOX = (144, 72, 656, 536)          # the part of the block that changes, in 800-px units, multiples of 4
    def knobs(variant): ...                   # instead of KNOBS, when a knob moves with the variant
    def draw(kit, img, on, variant): ...      # draw() then takes the variant's index

The legacy frame (common 0.1 and 0.2) is used when BODY is not defined, so a block that hasn't moved to the pedal
frame keeps its images pixel for pixel: a flat dark panel with the title at the top and a caption at the bottom.
The pedal frame's names (KNOBS, knobs, VARIANTS, STATIC_VARIANT, SPRITE_BOX) are reserved: a legacy art file that
defines one is stopped with a message, as it most likely forgot BODY. Rename a helper of its own that clashes.

    TITLE = "Monofy"                      # drawn at the top in Barlow SemiBold
    CAPTION = "STEREO TO MONO"            # drawn at the bottom in Barlow Medium, letter-spaced, upper case

    def draw(kit, img, on):
        '''Draw the block's picture onto img (an RGBA layer at kit.W x kit.W, transparent).'''

Usage (from the block repo root, with this repo as the common/ submodule):

    python3 common/tools/make_block_images.py --art tools/block_art.py

With --check it writes nothing and only says whether the images in the repo still match the art and this tool, and pass
the colour check themselves (exit code 1 if not): run it after moving a block's common/ pin.

Outputs (relative to --project, default: the current folder):
  images/anagram-block-on.png                   200 x 200, ON   (goes in the LV2 bundle)
  images/anagram-block-off.png                  200 x 200, OFF  (goes in the LV2 bundle)
  images/marketplace/anagram-block-on-800.png   800 x 800, ON   (for the Anagram Marketplace)
  images/anagram-block-sprite.png               only with VARIANTS and SPRITE_BOX, see below
  images/anagram-block-frames.png               only with VARIANTS and SPRITE_BOX: the fixed ON and OFF images
                                                side by side (400 x 200), the block background the styling needs

Variants: Darkglass's custom-styling extension can lay a strip of frames over part of the block image and show the
frame that matches a control port's value (STYLING.md, "Block Image"). With VARIANTS and SPRITE_BOX the tool writes
that strip: the SPRITE_BOX part of the 200-px block, one frame per variant ON, then one per variant OFF, left to right
(2 x len(VARIANTS) frames, each SPRITE_BOX / 4 in size). The styling also needs a background for the block (its
dgcs:path, frames ON then OFF), so the tool writes the fixed ON and OFF images side by side as well. Which frame the
Anagram picks for which value is still to be confirmed on a device, so the layout may change.

Guidelines applied (Plugin-Dev-Setup BLOCK-IMAGES.md, 2026-11-21):
  - designed at 800 x 800, then scaled down to 200 x 200
  - the block is 600 x 720 centred in 800 x 800 (100 px each side, 40 px top and bottom),
    corner radius 64 (150 x 180, radius 16 at 200 px)
  - drop shadow as for official blocks (Figma: x 8, y 16, blur 16, spread 0, #000000 at 33 %)
  - OFF: display elements (and the LED) switched off, then a darkening layer of #000000 at 69 % in
    "plus darker" / "linear burn" mode, which multiplies the block's colours by 0.31

Requires Pillow:  pip install pillow
The Precision frame also needs Blender's Python module and OpenEXR:  pip install -r common/requirements-images.txt

SPDX-License-Identifier: ISC
"""

import argparse
import inspect
import math
import os
import random
import shutil
import stat
import sys
import tempfile
import types

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colour_vision  # noqa: E402  (this folder's own module)

COMMON = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def _scale(c, k):
    """an RGB colour scaled by k (k > 1 lighter), clamped"""
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


class Kit:
    """Everything a block's draw() needs: geometry, palette, fonts and helpers. Values are the ABassonic standard
    (see DESIGN.md); changing one changes every block's images."""

    MASTER = 800             # design size
    SS = 2                   # extra supersampling while drawing
    W = MASTER * SS

    # block geometry at 800 px
    BLOCK_X, BLOCK_Y, BLOCK_W, BLOCK_H, RADIUS = 100, 40, 600, 720, 64

    # official shadow (Figma values, for the 800 px image)
    SHADOW_DX, SHADOW_DY, SHADOW_BLUR, SHADOW_ALPHA = 8, 16, 16, 0.33

    # OFF darkening: black at 69 % in plus-darker / linear-burn mode = colours x (1 - 0.69)
    OFF_FACTOR = 1.0 - 0.69

    # palette
    PANEL = (30, 32, 37)
    BORDER = (62, 66, 74)
    TITLE = (236, 238, 242)
    CAPTION = (150, 156, 168)
    STRING = (190, 196, 206)      # main line work
    FRET = (120, 126, 138)        # secondary line work
    AMBER = (255, 176, 46)        # the display, lit (ON)
    DISPLAY_OFF = (112, 114, 120) # the display, unlit (OFF)

    # type (legacy frame)
    TITLE_FONT, TITLE_PX, TITLE_Y = "Barlow-SemiBold.ttf", 104, 110
    CAPTION_FONT, CAPTION_PX, CAPTION_Y, CAPTION_SPACING = "Barlow-Medium.ttf", 40, 640, 6

    # glow around a lit display line
    GLOW_EXTRA, GLOW_ALPHA, GLOW_BLUR = 22, 110, 6

    # --- pedal frame, all in 800-px design units -----------------------------------------------------------------
    VENDOR = "ABASSONIC"
    SCREW_INSET, SCREW_R = 34, 9
    KNOB_Y, KNOB_LABEL_Y = 190, 104
    KNOB_R, KNOB_SPACING = 50, 170              # 1 to 3 knobs
    KNOB_R4, KNOB_SPACING4 = 40, 128            # 4 knobs
    KNOB_SWEEP, SELECTOR_SWEEP = 300, 150       # degrees, centred on straight up
    KNOB_CAP = (219, 222, 230)                  # aluminium cap
    LABEL = (225, 228, 235)
    LABEL_PX, LABEL_SPACING = 26, 3
    WINDOW = (146, 302, 654, 532)               # the block's picture goes here
    WINDOW_RADIUS = 26
    LED_X, LED_Y, LED_R = 400, 570, 15
    PEDAL_TITLE_PX, PEDAL_TITLE_Y, PEDAL_TITLE_SPACING = 96, 646, 1
    VENDOR_PX, VENDOR_Y, VENDOR_SPACING = 26, 712, 9

    def s(self, v):
        """800-px design units -> supersampled pixels"""
        return v * self.SS

    def font(self, name, px):
        path = os.path.join(COMMON, "fonts", name)
        try:
            return ImageFont.truetype(path, int(px * self.SS))
        except OSError:
            return ImageFont.load_default()

    def draw_centered(self, d, text, y, fnt, fill, spacing=0.0):
        widths = [d.textlength(ch, font=fnt) for ch in text]
        total = sum(widths) + self.s(spacing) * (len(text) - 1)
        x = (self.W - total) / 2
        for ch, w in zip(text, widths):
            d.text((x, y), ch, font=fnt, fill=fill)
            x += w + self.s(spacing)

    def display_line(self, img, pts, width, on, joint=None):
        """A line that is part of the block's display: amber with a soft glow when ON, grey when OFF.
        width is in 800-px design units."""
        if on:
            glow = Image.new("RGBA", (self.W, self.W), (0, 0, 0, 0))
            ImageDraw.Draw(glow).line(pts, fill=self.AMBER + (self.GLOW_ALPHA,),
                                      width=round(self.s(width + self.GLOW_EXTRA)), joint=joint)
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(self.s(self.GLOW_BLUR))))
        ImageDraw.Draw(img).line(pts, fill=(self.AMBER if on else self.DISPLAY_OFF) + (255,),
                                 width=max(1, round(self.s(width))), joint=joint)

    def display_color(self, on):
        return (self.AMBER if on else self.DISPLAY_OFF) + (255,)

    # --- shared by both frames ------------------------------------------------------------------------------------

    def block_rect(self, inset=0):
        return [self.s(self.BLOCK_X) + inset, self.s(self.BLOCK_Y) + inset,
                self.s(self.BLOCK_X + self.BLOCK_W) - 1 - inset, self.s(self.BLOCK_Y + self.BLOCK_H) - 1 - inset]

    def block_mask(self):
        m = Image.new("L", (self.W, self.W), 0)
        ImageDraw.Draw(m).rounded_rectangle(self.block_rect(), radius=self.s(self.RADIUS), fill=255)
        return m

    def shadow(self):
        a = Image.new("L", (self.W, self.W), 0)
        ImageDraw.Draw(a).rounded_rectangle(
            [self.s(self.BLOCK_X + self.SHADOW_DX), self.s(self.BLOCK_Y + self.SHADOW_DY),
             self.s(self.BLOCK_X + self.BLOCK_W + self.SHADOW_DX) - 1,
             self.s(self.BLOCK_Y + self.BLOCK_H + self.SHADOW_DY) - 1],
            radius=self.s(self.RADIUS), fill=int(255 * self.SHADOW_ALPHA))
        # Figma's blur value is about twice the Gaussian standard deviation
        a = a.filter(ImageFilter.GaussianBlur(self.s(self.SHADOW_BLUR) / 2))
        img = Image.new("RGBA", (self.W, self.W), (0, 0, 0, 0))
        img.putalpha(a)
        return img

    def _clip_to_block(self, img):
        img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (self.W, self.W), 0), self.block_mask()))
        return img

    # --- legacy frame ---------------------------------------------------------------------------------------------

    def face(self, art, on):
        """The legacy block face (no shadow), opaque inside the block shape."""
        panel = Image.new("RGBA", (self.W, self.W), (0, 0, 0, 0))
        ImageDraw.Draw(panel).rounded_rectangle(
            self.block_rect(), radius=self.s(self.RADIUS),
            fill=self.PANEL + (255,), outline=self.BORDER + (255,), width=self.s(4))

        # Everything else goes on its own transparent layer, composited over the panel at the end. ImageDraw
        # replaces pixels rather than blending, so drawing something faded straight onto the panel would punch a
        # see-through hole in the block.
        img = Image.new("RGBA", (self.W, self.W), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        self.draw_centered(d, art.TITLE, self.s(self.TITLE_Y), self.font(self.TITLE_FONT, self.TITLE_PX), self.TITLE)
        self.draw_centered(d, art.CAPTION.upper(), self.s(self.CAPTION_Y),
                           self.font(self.CAPTION_FONT, self.CAPTION_PX), self.CAPTION, spacing=self.CAPTION_SPACING)

        art.draw(self, img, on)

        panel.alpha_composite(img)
        return self._clip_to_block(panel)

    # --- pedal frame: drawing helpers -----------------------------------------------------------------------------

    def _layer(self):
        return Image.new("RGBA", (self.W, self.W), (0, 0, 0, 0))

    def _vgrad(self, y0, y1, stops):
        """A full-size RGBA image whose colour changes from top (y0) to bottom (y1), in 800-px units.
        stops: [(t, (r, g, b, a)), ...] with t from 0 to 1, sorted."""
        a, b = self.s(y0), self.s(y1)
        col = []
        for y in range(self.W):
            t = 0.0 if b <= a else min(1.0, max(0.0, (y + 0.5 - a) / (b - a)))
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t <= t1:
                    col.append(_mix(c0, c1, 0.0 if t1 == t0 else (t - t0) / (t1 - t0)))
                    break
            else:
                col.append(tuple(stops[-1][1]))
        strip = Image.new("RGBA", (1, self.W))
        strip.putdata(col)
        return strip.resize((self.W, self.W), Image.NEAREST)

    def _rr_mask(self, box, radius, width=None):
        """a rounded rectangle (800-px units) as an L mask, filled or (width) outlined"""
        m = Image.new("L", (self.W, self.W), 0)
        rect = [self.s(box[0]), self.s(box[1]), self.s(box[2]) - 1, self.s(box[3]) - 1]
        if width is None:
            ImageDraw.Draw(m).rounded_rectangle(rect, radius=self.s(radius), fill=255)
        else:
            ImageDraw.Draw(m).rounded_rectangle(rect, radius=self.s(radius), outline=255, width=self.s(width))
        return m

    def _paint(self, base, colour_img, mask):
        """composite colour_img over base through mask (its own alpha times the mask)"""
        layer = colour_img.copy()
        layer.putalpha(ImageChops.multiply(colour_img.getchannel("A"), mask))
        base.alpha_composite(layer)

    def _soft_disc(self, base, cx, cy, r, colour, alpha, blur):
        """a blurred disc (shadows, glows), drawn on a patch around it to keep it quick"""
        pad = int(self.s(r + blur * 3)) + 2
        size = 2 * pad
        patch = Image.new("L", (size, size), 0)
        ImageDraw.Draw(patch).ellipse([pad - self.s(r), pad - self.s(r), pad + self.s(r), pad + self.s(r)],
                                      fill=int(255 * alpha))
        patch = patch.filter(ImageFilter.GaussianBlur(self.s(blur)))
        layer = Image.new("RGBA", (size, size), colour + (0,))
        layer.putalpha(patch)
        base.alpha_composite(layer, (int(self.s(cx)) - pad, int(self.s(cy)) - pad))

    def _shaded_disc(self, d, cx, cy, r, light, dark, shift=(-0.3, -0.4), steps=40):
        """a disc lit from the top left: concentric discs from dark (outside) to light, moving toward the light"""
        for i in range(steps + 1):
            t = i / steps
            rr = r * (1 - t * 0.97)
            ox, oy = cx + shift[0] * r * t, cy + shift[1] * r * t
            d.ellipse([self.s(ox - rr), self.s(oy - rr), self.s(ox + rr), self.s(oy + rr)],
                      fill=_mix(dark, light, t ** 1.4) + (255,))

    def _round_line(self, d, p0, p1, colour, width):
        d.line([(self.s(p0[0]), self.s(p0[1])), (self.s(p1[0]), self.s(p1[1]))], fill=colour, width=max(1, round(self.s(width))))
        h = width / 2
        for x, y in (p0, p1):
            d.ellipse([self.s(x - h), self.s(y - h), self.s(x + h), self.s(y + h)], fill=colour)

    def text(self, img, cx, cy, text, font, px, fill, spacing=0.0, engrave=True):
        """Letter-spaced text centred on (cx, cy) in 800-px units, with an engraved shadow. font is a file in
        common/fonts (e.g. "Barlow-Medium.ttf"), px its size at 800 px, fill an RGBA colour."""
        # on a layer of its own: ImageDraw replaces pixels, so translucent text drawn straight onto the block
        # would punch see-through holes in it
        layer = self._layer()
        d = ImageDraw.Draw(layer)
        fnt = self.font(font, px)
        widths = [d.textlength(ch, font=fnt) for ch in text]
        x = self.s(cx) - (sum(widths) + self.s(spacing) * (len(text) - 1)) / 2
        for ch, w in zip(text, widths):
            if engrave:
                d.text((x, self.s(cy + 2)), ch, font=fnt, fill=(0, 0, 0, 120), anchor="lm")
            d.text((x, self.s(cy)), ch, font=fnt, fill=fill, anchor="lm")
            x += w + self.s(spacing)
        img.alpha_composite(layer)

    # --- pedal frame: parts ---------------------------------------------------------------------------------------

    def _enclosure(self, base):
        x0, y0 = self.BLOCK_X, self.BLOCK_Y
        x1, y1 = x0 + self.BLOCK_W, y0 + self.BLOCK_H
        img = self._vgrad(y0, y1, [(0.0, _scale(base, 1.30) + (255,)), (0.45, tuple(base) + (255,)),
                                   (1.0, _scale(base, 0.70) + (255,))])
        img.putalpha(self.block_mask())

        # soft sheen from the top left
        r = 520
        sheen = Image.radial_gradient("L").resize((self.s(2 * r), self.s(2 * r)), Image.BILINEAR)
        sheen = ImageChops.invert(sheen).point(lambda v: int(v * 0.16))
        layer = self._layer()
        white = Image.new("RGBA", sheen.size, (255, 255, 255, 0))
        white.putalpha(sheen)
        layer.alpha_composite(white, (self.s(x0 + 170 - r), self.s(y0 + 120 - r)))
        img.alpha_composite(layer)

        # brushed metal: faint light and dark lines, the same every time
        rnd = random.Random(7)
        layer = self._layer()
        d = ImageDraw.Draw(layer)
        for y in range(y0, y1, 2):
            a = int(255 * rnd.uniform(0.0, 0.045))
            col = (255, 255, 255, a) if rnd.random() < 0.5 else (0, 0, 0, a)
            d.rectangle([self.s(x0), self.s(y), self.s(x1) - 1, self.s(y + 1) - 1], fill=col)
        img.alpha_composite(layer)

        # bevel: a light top edge and a dark bottom edge
        ring = self._rr_mask((x0 + 4, y0 + 4, x1 - 4, y1 - 4), self.RADIUS - 4, width=8)
        self._paint(img, self._vgrad(y0, y1, [(0.0, (255, 255, 255, 140)), (0.12, (255, 255, 255, 20)),
                                              (0.5, (255, 255, 255, 0)), (1.0, (255, 255, 255, 0))]), ring)
        self._paint(img, self._vgrad(y0, y1, [(0.0, (0, 0, 0, 0)), (0.5, (0, 0, 0, 0)), (0.85, (0, 0, 0, 25)),
                                              (1.0, (0, 0, 0, 140))]), ring)
        edge = self._rr_mask((x0 + 1, y0 + 1, x1 - 1, y1 - 1), self.RADIUS - 1, width=2)
        self._paint(img, Image.new("RGBA", (self.W, self.W), (0, 0, 0, 166)), edge)
        return img

    def _screw(self, img, x, y):
        d = ImageDraw.Draw(img)
        self._shaded_disc(d, x, y, self.SCREW_R, (235, 235, 240), (115, 117, 128), shift=(-0.33, -0.33), steps=16)
        layer = self._layer()
        k = self.SCREW_R * 0.55
        self._round_line(ImageDraw.Draw(layer), (x - k, y - k), (x + k, y + k), (0, 0, 0, 153), 2.2)
        img.alpha_composite(layer)

    def _knob_angle(self, spec):
        """degrees clockwise from straight up"""
        if len(spec) == 3:
            _, pos, steps = spec
            return -self.SELECTOR_SWEEP / 2 + self.SELECTOR_SWEEP * pos / (steps - 1)
        return -self.KNOB_SWEEP / 2 + self.KNOB_SWEEP * spec[1]

    def _knob(self, img, x, y, r, spec):
        if len(spec) == 3:          # selector: a tick per position
            steps = spec[2]
            for i in range(steps):
                a = math.radians(-self.SELECTOR_SWEEP / 2 + self.SELECTOR_SWEEP * i / (steps - 1) - 90)
                p0 = (x + math.cos(a) * (r + 9), y + math.sin(a) * (r + 9))
                p1 = (x + math.cos(a) * (r + 19), y + math.sin(a) * (r + 19))
                layer = self._layer()
                self._round_line(ImageDraw.Draw(layer), p0, p1, (255, 255, 255, 153), 3)
                img.alpha_composite(layer)
        else:                       # knob: 11 scale dots, the end ones larger
            layer = self._layer()
            dl = ImageDraw.Draw(layer)
            for i in range(11):
                a = math.radians(-self.KNOB_SWEEP / 2 + self.KNOB_SWEEP * i / 10 - 90)
                px, py = x + math.cos(a) * (r + 14), y + math.sin(a) * (r + 14)
                rad = 2.6 if i in (0, 10) else 1.8
                dl.ellipse([self.s(px - rad), self.s(py - rad), self.s(px + rad), self.s(py + rad)],
                           fill=(255, 255, 255, 140))
            img.alpha_composite(layer)

        # drop shadow, knurled skirt
        self._soft_disc(img, x + 3, y + 7, r + 4, (0, 0, 0), 0.45, 6)
        d = ImageDraw.Draw(img)
        self._shaded_disc(d, x, y, r, (71, 71, 77), (15, 15, 18))
        layer = self._layer()
        dl = ImageDraw.Draw(layer)
        for i in range(48):
            a = 2 * math.pi * i / 48
            lit = 0.5 + 0.5 * math.cos(a + math.pi * 0.75)
            dl.line([(self.s(x + math.cos(a) * r * 0.80), self.s(y + math.sin(a) * r * 0.80)),
                     (self.s(x + math.cos(a) * r * 0.98), self.s(y + math.sin(a) * r * 0.98))],
                    fill=(255, 255, 255, int(255 * (0.05 + 0.18 * lit))), width=max(1, round(self.s(1.6))))
        img.alpha_composite(layer)

        # aluminium cap, lit from the top left
        cr = r * 0.62
        size = int(self.s(2 * cr)) + 2
        grad = Image.linear_gradient("L").rotate(45, resample=Image.BILINEAR, expand=True)
        cw = grad.width
        grad = grad.crop((cw // 2 - 90, cw // 2 - 90, cw // 2 + 90, cw // 2 + 90)).resize((size, size), Image.BILINEAR)
        light, dark = _scale(self.KNOB_CAP, 1.12), _scale(self.KNOB_CAP, 0.62)
        cap = Image.composite(Image.new("RGBA", (size, size), dark + (255,)),
                              Image.new("RGBA", (size, size), light + (255,)), grad)
        disc = Image.new("L", (size, size), 0)
        ImageDraw.Draw(disc).ellipse([1, 1, size - 2, size - 2], fill=255)
        cap.putalpha(disc)
        img.alpha_composite(cap, (int(round(self.s(x - cr))) - 1, int(round(self.s(y - cr))) - 1))
        layer = self._layer()
        dl = ImageDraw.Draw(layer)
        dl.ellipse([self.s(x - cr), self.s(y - cr), self.s(x + cr), self.s(y + cr)], outline=(0, 0, 0, 90),
                   width=max(1, round(self.s(1.5))))
        for k in range(3, int(cr), 4):
            dl.ellipse([self.s(x - k), self.s(y - k), self.s(x + k), self.s(y + k)], outline=(255, 255, 255, 13),
                       width=max(1, round(self.s(1))))
        img.alpha_composite(layer)

        # pointer: a dark line across the cap, a white line on the skirt
        a = math.radians(self._knob_angle(spec) - 90)
        ca, sa = math.cos(a), math.sin(a)
        d = ImageDraw.Draw(img)
        self._round_line(d, (x + ca * cr * 0.25, y + sa * cr * 0.25), (x + ca * cr * 0.92, y + sa * cr * 0.92),
                         (31, 31, 33, 255), 5)
        self._round_line(d, (x + ca * r * 0.70, y + sa * r * 0.70), (x + ca * r * 0.97, y + sa * r * 0.97),
                         (250, 250, 250, 255), 3.5)

    def _window(self, img, base):
        x0, y0, x1, y1 = self.WINDOW
        self._paint(img, self._vgrad(y0, y1, [(0.0, _scale(base, 0.55) + (255,)), (1.0, _scale(base, 0.72) + (255,))]),
                    self._rr_mask(self.WINDOW, self.WINDOW_RADIUS))
        self._paint(img, self._vgrad(y0, y1, [(0.0, (0, 0, 0, 153)), (0.5, (0, 0, 0, 0)), (0.5, (255, 255, 255, 0)),
                                              (1.0, (255, 255, 255, 90))]),
                    self._rr_mask(self.WINDOW, self.WINDOW_RADIUS, width=3))

    def _led(self, img, on):
        x, y, r = self.LED_X, self.LED_Y, self.LED_R
        d = ImageDraw.Draw(img)
        # bezel, lit from above
        for i in range(r * 2 + 1):
            t = i / (2 * r)
            half = math.sqrt(max(0.0, r * r - (r - i) ** 2))
            c = _mix((242, 242, 247), (89, 92, 102), t)
            d.line([(self.s(x - half), self.s(y - r + i)), (self.s(x + half), self.s(y - r + i))], fill=c + (255,),
                   width=self.SS)
        if on:
            self._soft_disc(img, x, y, 22, self.AMBER, 0.55, 10)
            self._shaded_disc(ImageDraw.Draw(img), x, y, 10.5, (255, 247, 217), self.AMBER, shift=(-0.25, -0.25),
                              steps=20)
        else:
            self._shaded_disc(ImageDraw.Draw(img), x, y, 10.5, (115, 82, 46), (51, 33, 15), shift=(-0.25, -0.25),
                              steps=20)

    def knob_positions(self, n):
        r, gap = (self.KNOB_R, self.KNOB_SPACING) if n <= 3 else (self.KNOB_R4, self.KNOB_SPACING4)
        return r, [self.MASTER / 2 + (i - (n - 1) / 2) * gap for i in range(n)]

    def pedal_face(self, art, on, variant=None):
        """The pedal block face (no shadow), opaque inside the block shape."""
        base = tuple(art.BODY)
        img = self._enclosure(base)
        i = self.SCREW_INSET
        for sx in (self.BLOCK_X + i, self.BLOCK_X + self.BLOCK_W - i):
            for sy in (self.BLOCK_Y + i, self.BLOCK_Y + self.BLOCK_H - i):
                self._screw(img, sx, sy)

        knobs = art_knobs(art, variant)
        r, xs = self.knob_positions(len(knobs))
        for spec, x in zip(knobs, xs):
            self._knob(img, x, self.KNOB_Y, r, spec)

        self._window(img, base)
        layer = self._layer()
        if variant is None:
            art.draw(self, layer, on)
        else:
            art.draw(self, layer, on, variant)
        img.alpha_composite(layer)
        self._led(img, on)

        for spec, x in zip(knobs, xs):
            self.text(img, x, self.KNOB_LABEL_Y, spec[0], "Barlow-SemiBold.ttf", self.LABEL_PX, self.LABEL + (255,),
                       spacing=self.LABEL_SPACING)
        self.text(img, self.MASTER / 2, self.PEDAL_TITLE_Y, art.TITLE, "Barlow-SemiBold.ttf", self.PEDAL_TITLE_PX,
                   self.TITLE + (255,), spacing=self.PEDAL_TITLE_SPACING)
        self.text(img, self.MASTER / 2, self.VENDOR_Y, self.VENDOR, "Barlow-Medium.ttf", self.VENDOR_PX,
                   self.CAPTION + (255,), spacing=self.VENDOR_SPACING)
        return self._clip_to_block(img)

    # --- output ---------------------------------------------------------------------------------------------------

    def darken(self, face):
        """OFF darkening layer: plus darker / linear burn, black at 69 % -> RGB x 0.31 inside the block."""
        r, g, b, a = face.split()
        scale = lambda c: c.point(lambda v: int(round(v * self.OFF_FACTOR)))
        return Image.merge("RGBA", (scale(r), scale(g), scale(b), a))

    def render(self, art, on, variant=None):
        if is_pedal(art):
            face = self.pedal_face(art, on, variant)
        else:
            face = self.face(art, on)
        if not on:
            face = self.darken(face)
        img = self.shadow()
        img.alpha_composite(face)
        # box (area-average) filtering keeps the block's straight edges exact; Lanczos would soften them
        return img.resize((self.MASTER, self.MASTER), Image.BOX)

    def check_opaque(self, img):
        """The block face must be fully opaque; only its anti-aliased rim and the shadow may be translucent."""
        inner = Image.new("L", img.size, 0)
        ImageDraw.Draw(inner).rounded_rectangle(
            [self.BLOCK_X + 2, self.BLOCK_Y + 2, self.BLOCK_X + self.BLOCK_W - 3, self.BLOCK_Y + self.BLOCK_H - 3],
            radius=self.RADIUS - 2, fill=255)
        holes = Image.composite(img.getchannel("A").point(lambda v: 255 if v < 255 else 0),
                                Image.new("L", img.size, 0), inner)
        if holes.getbbox() is not None:
            raise SystemExit("block face has see-through pixels at " + str(holes.getbbox()))


# --- the block's art file -----------------------------------------------------------------------------------------

def is_pedal(art):
    return hasattr(art, "BODY")


DISPLAY = (150, 127, 650, 389)     # the Precision frame's glass (x0, y0, x1, y1), in pixels of the 800-px image


def is_precision(art):
    return getattr(art, "STYLE", None) == "precision"


def has_variants(art):
    return hasattr(art, "VARIANTS")


def art_knobs(art, variant):
    if hasattr(art, "knobs"):
        return art.knobs(art.STATIC_VARIANT if variant is None and has_variants(art) else variant)
    return art.KNOBS


def _check_knobs(path, knobs, where):
    def fail(msg):
        raise SystemExit(f"{path}: {where}: {msg}")
    if not isinstance(knobs, (list, tuple)) or not 1 <= len(knobs) <= 4:
        fail("must be a list of 1 to 4 knobs")
    for k in knobs:
        if not isinstance(k, (list, tuple)) or len(k) not in (2, 3) or not isinstance(k[0], str) or not k[0]:
            fail(f"{k!r}: a knob is (label, position) or (label, position, positions)")
        if len(k) == 2:
            if isinstance(k[1], bool) or not isinstance(k[1], (int, float)) or not 0.0 <= k[1] <= 1.0:
                fail(f"{k!r}: a knob's position goes from 0.0 to 1.0")
        else:
            if (isinstance(k[2], bool) or not isinstance(k[2], int) or not 2 <= k[2] <= 12
                    or isinstance(k[1], bool) or not isinstance(k[1], int) or not 0 <= k[1] < k[2]):
                fail(f"{k!r}: a selector has 2 to 12 positions and its position is one of them, counted from 0")


def load_art(path):
    # Compiled from the source every time, never from Python's bytecode cache: the cache is keyed on the file's
    # modification time (whole seconds) and size, so an art file edited twice within a second could load stale.
    try:
        with open(path, "rb") as f:
            source = f.read()
    except OSError as e:
        raise SystemExit(f"can't load {path}: {e.strerror}")
    mod = types.ModuleType("block_art")
    mod.__file__ = os.path.abspath(path)
    exec(compile(source, path, "exec"), mod.__dict__)
    validate_art(mod, path)
    return mod


def _check_signals(path, signals, where):
    k = Kit()
    if not isinstance(signals, dict) or not signals:
        raise SystemExit(f"{path}: {where} must be a dict of name: (x, y), with at least one entry")
    for name, p in signals.items():
        if (not isinstance(name, str) or not name or not isinstance(p, (list, tuple)) or len(p) != 2
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in p)
                or not (k.BLOCK_X <= p[0] <= k.BLOCK_X + k.BLOCK_W and k.BLOCK_Y <= p[1] <= k.BLOCK_Y + k.BLOCK_H)):
            raise SystemExit(f"{path}: {where}: {name!r}: {p!r} must be a point (x, y) on the block")


def art_signals(art, variant):
    return art.signals(variant) if hasattr(art, "signals") else art.SIGNALS


def validate_art(mod, path):
    if hasattr(mod, "STYLE") and not is_precision(mod):
        raise SystemExit(f"{path}: STYLE {mod.STYLE!r} isn't known; it is \"precision\", or left out")
    if is_precision(mod):       # without a STYLE, SIGNALS and signals are the art file's own names, and are left alone
        if not is_pedal(mod):
            raise SystemExit(f"{path} must define BODY")
        if hasattr(mod, "SIGNALS") == hasattr(mod, "signals"):
            raise SystemExit(f"{path} must define either SIGNALS or signals(variant), not both or neither")
    if not is_pedal(mod):
        for name in ("TITLE", "CAPTION", "draw"):
            if not hasattr(mod, name):
                raise SystemExit(f"{path} must define {name}")
        for name in ("VARIANTS", "STATIC_VARIANT", "SPRITE_BOX", "KNOBS", "knobs"):
            if hasattr(mod, name):
                raise SystemExit(f"{path}: {name} needs the pedal frame (define BODY)")
        return

    for name in ("TITLE", "draw"):
        if not hasattr(mod, name):
            raise SystemExit(f"{path} must define {name}")
    body = mod.BODY
    if (not isinstance(body, (list, tuple)) or len(body) != 3
            or not all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 255 for v in body)):
        raise SystemExit(f"{path}: BODY must be an RGB colour, three whole numbers from 0 to 255")
    if hasattr(mod, "KNOBS") == hasattr(mod, "knobs"):
        raise SystemExit(f"{path} must define either KNOBS or knobs(variant), not both or neither")

    n_params = len(inspect.signature(mod.draw).parameters)
    args = "kit, on" if is_precision(mod) else "kit, img, on"
    n_args = args.count(",") + 1
    if has_variants(mod):
        v = mod.VARIANTS
        if not isinstance(v, (list, tuple)) or not 2 <= len(v) <= 32:
            raise SystemExit(f"{path}: VARIANTS must list 2 to 32 variants")
        st = getattr(mod, "STATIC_VARIANT", 0)
        if isinstance(st, bool) or not isinstance(st, int) or not 0 <= st < len(v):
            raise SystemExit(f"{path}: STATIC_VARIANT must be the index of one of the VARIANTS")
        mod.STATIC_VARIANT = st
        if n_params != n_args + 1:
            raise SystemExit(f"{path}: with VARIANTS, draw() takes ({args}, variant)")
        for i in range(len(v)):
            _check_knobs(path, art_knobs(mod, i), f"knobs for variant {i}")
            if is_precision(mod):
                _check_signals(path, art_signals(mod, i), f"signals for variant {i}")
        if hasattr(mod, "SPRITE_BOX"):
            b = mod.SPRITE_BOX
            k = Kit()
            if (not isinstance(b, (list, tuple)) or len(b) != 4
                    or not all(isinstance(c, int) and not isinstance(c, bool) and c % 4 == 0 for c in b)
                    or not (k.BLOCK_X <= b[0] < b[2] <= k.BLOCK_X + k.BLOCK_W)
                    or not (k.BLOCK_Y <= b[1] < b[3] <= k.BLOCK_Y + k.BLOCK_H)):
                raise SystemExit(f"{path}: SPRITE_BOX must be (x0, y0, x1, y1) inside the block, in multiples of 4")
    else:
        for name in ("STATIC_VARIANT", "SPRITE_BOX"):
            if hasattr(mod, name):
                raise SystemExit(f"{path}: {name} needs VARIANTS")
        if hasattr(mod, "knobs"):
            raise SystemExit(f"{path}: knobs(variant) needs VARIANTS; use KNOBS")
        if is_precision(mod) and hasattr(mod, "signals"):
            raise SystemExit(f"{path}: signals(variant) needs VARIANTS; use SIGNALS")
        if n_params != n_args:
            raise SystemExit(f"{path}: draw() takes ({args})")
        _check_knobs(path, mod.KNOBS, "KNOBS")
        if is_precision(mod):
            _check_signals(path, mod.SIGNALS, "SIGNALS")


def _sample(img, x, y, reach=2):
    """the middle value of each channel in a small square around a point, so that one odd pixel doesn't decide"""
    img = img.convert("RGB")
    px = [img.getpixel((int(x) + dx, int(y) + dy)) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)]
    return tuple(sorted(c)[len(c) // 2] for c in zip(*px))


def _sample_small(img, x, y, background):
    """The colour a thin line shows at 200 px: of the pixels around the point, the one that stands out most from the
    background. The line is only two or so pixels wide there, and its edges are mixed with the background. It looks up to
    8 px (at 800 px) away from the point, so a signal's point has to be clear of other lines by more than that."""
    img = img.convert("RGB")
    px = [img.getpixel((int(x) + dx, int(y) + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    return max(px, key=lambda c: colour_vision.difference(c, background))


ON_800, ON_200, OFF_200 = "marketplace/anagram-block-on-800.png", "anagram-block-on.png", "anagram-block-off.png"
FRAMES, SPRITE = "anagram-block-frames.png", "anagram-block-sprite.png"


def colour_problems(art, files):
    """Measures the colours at the signals' points on the images as people get them: the 800-px Marketplace image, the
    200-px one on the device and, with a sprite, each variant's frame laid over the background strip as the device does.
    Returns [(image, problem)] where two are hard to tell apart, or one is hard to see against the display, for any kind
    of vision. files: {name: image} as draw_images() returns them."""
    static = art.STATIC_VARIANT if has_variants(art) else None
    views = [(ON_800, files[ON_800], 1, static), (ON_200, files[ON_200], 4, static)]
    if SPRITE in files:
        x0, y0, x1, y1 = (c // 4 for c in art.SPRITE_BOX)
        for i in range(len(art.VARIANTS)):
            view = files[FRAMES].crop((0, 0, 200, 200))      # its ON half
            view.paste(files[SPRITE].crop((i * (x1 - x0), 0, (i + 1) * (x1 - x0), y1 - y0)), (x0, y0))
            views.append((f"{SPRITE}, variant {i}", view, 4, i))
    found = []
    for name, img, shrink, variant in views:
        gx, gy = (DISPLAY[0] + 14) / shrink, (DISPLAY[1] + 14) / shrink
        background = _sample(img, gx, gy, 1)
        colours = {signal: _sample(img, x, y) if shrink == 1 else _sample_small(img, x / shrink, y / shrink, background)
                   for signal, (x, y) in art_signals(art, variant).items()}
        found += [(name, problem) for problem in colour_vision.problems(colours, background)]
    return found


def _warn(message):
    """A warning on stderr that can never fail: a warning must not stop a rollback or hide the real error."""
    try:
        print("warning: " + message, file=sys.stderr)
    except Exception:
        pass


def _save_all(files):
    """Writes {path: image} so that either every file is replaced or none is.

    Each image is written to a temporary file next to its target first, with the target's current permissions (or
    the usual ones for a new file, rather than the owner-only ones of a temporary file). Only then are the targets
    replaced, after a copy of each one's previous version has been put aside (<temporary file>.previous). Replacing is
    a single step, so an image is never missing from its place, not even for a moment.

    If anything fails or is interrupted (Ctrl-C included), every file already replaced is put back; the rollback
    carries on past a file it can't put back and passes an interruption on once it has finished. A previous file is
    only ever deleted once every target is in place or its target is untouched: on any failure, whatever wasn't put
    back stays on disk beside its target (a warning says where), so an image can't be lost."""
    mask = os.umask(0)
    os.umask(mask)
    staged = []    # (temporary file, target)
    done = []      # (target, the copy of its previous version, or None if it is new), noted before it is replaced
    try:
        for path, img in files.items():
            fd, tmp = tempfile.mkstemp(suffix=".png", dir=os.path.dirname(path))
            os.close(fd)
            staged.append((tmp, path))
            img.save(tmp, format="PNG")
            mode = stat.S_IMODE(os.stat(path).st_mode) if os.path.exists(path) else 0o666 & ~mask
            os.chmod(tmp, mode)
        try:
            for tmp, path in staged:
                previous = None
                if os.path.exists(path):
                    previous = tmp + ".previous"
                    shutil.copy2(path, previous)
                done.append((path, previous))
                os.replace(tmp, path)
        except BaseException:
            interrupted = None
            for path, previous in reversed(done):
                try:
                    if previous is not None:
                        if os.path.exists(previous):
                            os.replace(previous, path)
                    elif os.path.exists(path):
                        os.remove(path)
                except BaseException as e:   # an OSError, or Ctrl-C: carry on with the others either way
                    if not isinstance(e, Exception):
                        interrupted = interrupted or e
                    try:
                        if previous is not None:
                            _warn(f"couldn't put back {path}; its previous version is kept as {previous}")
                        else:
                            _warn(f"couldn't remove the new {path}")
                    except BaseException as again:   # Ctrl-C while the warning is written
                        interrupted = interrupted or again
            if interrupted is not None:
                raise interrupted
            raise
        for _, previous in done:
            if previous is not None:
                try:
                    os.remove(previous)
                except OSError as e:
                    _warn(f"couldn't delete {previous} ({e.strerror})")
    finally:
        # Temporary files, and a copy whose target was never replaced (interrupted while copying). Any other previous
        # file still here after a failure is the only copy of that image.
        noted = {previous for _, previous in done}
        for tmp, _ in staged:
            for leftover in (tmp, tmp + ".previous"):
                if leftover not in noted and os.path.exists(leftover):
                    try:
                        os.remove(leftover)
                    except OSError:
                        pass


def draw_images(art_path, draft=False):
    """Draws and checks all of a block's images: ({path under images/: image}, whether they include the two strips)"""
    art = load_art(art_path)
    if is_precision(art):
        import precision_frame
        kit = precision_frame.make_kit(Kit, DISPLAY, draft)
    else:
        kit = Kit()

    static = art.STATIC_VARIANT if has_variants(art) else None
    on800 = kit.render(art, True, static)
    off800 = kit.render(art, False, static)
    for img in (on800, off800):
        kit.check_opaque(img)
    on200, off200 = on800.resize((200, 200), Image.BOX), off800.resize((200, 200), Image.BOX)
    files = {
        ON_800: on800,
        ON_200: on200,
        OFF_200: off200,
    }

    with_strips = has_variants(art) and hasattr(art, "SPRITE_BOX")
    if with_strips:
        frames = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
        frames.paste(on200, (0, 0))
        frames.paste(off200, (200, 0))
        box = tuple(c // 4 for c in art.SPRITE_BOX)
        fw, fh = box[2] - box[0], box[3] - box[1]
        n = len(art.VARIANTS)
        sprite = Image.new("RGBA", (fw * 2 * n, fh), (0, 0, 0, 0))
        for state, on in enumerate((True, False)):
            for i in range(n):
                if i == static:
                    small = on200 if on else off200
                else:
                    frame = kit.render(art, on, i)
                    kit.check_opaque(frame)
                    small = frame.resize((200, 200), Image.BOX)
                sprite.paste(small.crop(box), ((state * n + i) * fw, 0))
        files[FRAMES] = frames
        files[SPRITE] = sprite
    if is_precision(art):
        found = colour_problems(art, files)
        if found:
            raise SystemExit("colours too close together (see DESIGN.md, Accessibility):\n  "
                             + "\n  ".join(f"{name}: {problem}" for name, problem in found))
    return files, with_strips


def image_folder(project, draft):
    """images/, or for a draft build-draft/, so that a rough render can never end up in a build or a release"""
    return os.path.join(project, "build-draft" if draft else "images")


def generate(art_path, project, draft=False):
    """Draws and checks every image first, then writes them all together, so a failure leaves the previous images
    as they were (in particular the background and sprite strips, which must match each other).

    Run one at a time for a given block: the tool is run by hand in the block's repo, and two runs writing the same
    images/ folder at once aren't guarded against."""
    files, with_strips = draw_images(art_path, draft)
    out = image_folder(project, draft)
    os.makedirs(os.path.join(out, "marketplace"), exist_ok=True)
    _save_all({os.path.join(out, *name.split("/")): img for name, img in files.items()})
    if not with_strips:
        # Strips left over from a version of the art that had variants. They are not part of the bundle unless a
        # block's styling uses them, and the new images are already in place, so failing to delete one only warns.
        for name in (SPRITE, FRAMES):
            path = os.path.join(out, name)
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError as e:
                _warn(f"couldn't delete the old {name}: {e.strerror}")
    return list(files)


TOLERANCE = 6      # levels out of 255: what --check allows for a rendered image


def compare(art_path, project, draft=False):
    """Draws the images again and compares them with the ones in the project: [(name, what is wrong)], empty if they
    match and, for the Precision frame, the saved images themselves pass the colour check. Drawn frames must match exactly. The Precision frame's denoiser never gives the very same bytes twice, so
    there a difference of up to TOLERANCE levels in any pixel, far too small to see, counts as a match."""
    files, with_strips = draw_images(art_path, draft)
    art, folder = load_art(art_path), image_folder(project, draft)
    allowed = TOLERANCE if is_precision(art) else 0
    found, saved = [], {}
    for name, img in files.items():
        path = os.path.join(folder, *name.split("/"))
        if not os.path.exists(path):
            found.append((name, "is missing"))
            continue
        with Image.open(path) as old:
            old = old.convert("RGBA")
        if old.size != img.size:
            found.append((name, f"is {old.size[0]} x {old.size[1]}, should be {img.size[0]} x {img.size[1]}"))
            continue
        saved[name] = old
        worst = max(high for _, high in ImageChops.difference(old, img.convert("RGBA")).getextrema())
        if worst > allowed:
            found.append((name, f"differs by up to {worst} levels (allowed: {allowed})"))
    if not with_strips:
        found += [(name, "is left over: the art has no variants") for name in (SPRITE, FRAMES)
                  if os.path.exists(os.path.join(folder, name))]
    if is_precision(art) and len(saved) == len(files):
        found += [(name, f"has colours too close together: {problem}") for name, problem in colour_problems(art, saved)]
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--art", default=os.path.join("tools", "block_art.py"),
                    help="the block's picture (default: tools/block_art.py)")
    ap.add_argument("--project", default=".", help="the block repo root; images/ is written there (default: .)")
    ap.add_argument("--draft", action="store_true",
                    help="Precision frame: render quickly and roughly into build-draft/, to try a picture out")
    ap.add_argument("--check", action="store_true",
                    help="write nothing: draw the images again and fail if the ones in images/ don't match")
    a = ap.parse_args(argv)
    if a.check:
        found = compare(a.art, a.project, a.draft)
        for name, what in found:
            print(f"{name} {what}")
        print("the images don't match the art" if found else "the images match the art")
        return 1 if found else 0
    for p in generate(a.art, a.project, a.draft):
        print(f"wrote {os.path.basename(image_folder(a.project, a.draft))}/{p}")


if __name__ == "__main__":
    sys.exit(main())
