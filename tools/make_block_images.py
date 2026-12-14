#!/usr/bin/env python3
"""Generates an ABassonic block's Anagram block images, following Darkglass's BLOCK-IMAGES.md guidelines.

Every ABassonic block shares the same frame: the dark panel, border, drop shadow, title and caption in Barlow, and the
amber "display" that is lit when the block is ON. Each block only describes its own picture, in a small Python file
(by convention tools/block_art.py in the block repo):

    TITLE = "Monofy"                      # drawn at the top in Barlow SemiBold
    CAPTION = "STEREO TO MONO"            # drawn at the bottom in Barlow Medium, letter-spaced, upper case

    def draw(kit, img, on):
        '''Draw the block's picture onto img (an RGBA layer at kit.W x kit.W, transparent).
        on: True for the ON image. Use kit.display_line() for the part that lights up when ON.'''

Usage (from the block repo root, with this repo as the common/ submodule):

    python3 common/tools/make_block_images.py --art tools/block_art.py

Outputs (relative to --project, default: the current folder):
  images/anagram-block-on.png                   200 x 200, ON   (goes in the LV2 bundle)
  images/anagram-block-off.png                  200 x 200, OFF  (goes in the LV2 bundle)
  images/marketplace/anagram-block-on-800.png   800 x 800, ON   (for the Anagram Marketplace)

Guidelines applied (Plugin-Dev-Setup BLOCK-IMAGES.md, 2026-11-21):
  - designed at 800 x 800, then scaled down to 200 x 200
  - the block is 600 x 720 centred in 800 x 800 (100 px each side, 40 px top and bottom),
    corner radius 64 (150 x 180, radius 16 at 200 px)
  - drop shadow as for official blocks (Figma: x 8, y 16, blur 16, spread 0, #000000 at 33 %)
  - OFF: display elements switched off, then a darkening layer of #000000 at 69 % in
    "plus darker" / "linear burn" mode, which multiplies the block's colours by 0.31

Requires Pillow:  pip install pillow

SPDX-License-Identifier: ISC
"""

import argparse
import importlib.util
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

COMMON = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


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

    # type
    TITLE_FONT, TITLE_PX, TITLE_Y = "Barlow-SemiBold.ttf", 104, 110
    CAPTION_FONT, CAPTION_PX, CAPTION_Y, CAPTION_SPACING = "Barlow-Medium.ttf", 40, 640, 6

    # glow around a lit display line
    GLOW_EXTRA, GLOW_ALPHA, GLOW_BLUR = 22, 110, 6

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
                                      width=self.s(width + self.GLOW_EXTRA), joint=joint)
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(self.s(self.GLOW_BLUR))))
        ImageDraw.Draw(img).line(pts, fill=(self.AMBER if on else self.DISPLAY_OFF) + (255,),
                                 width=self.s(width), joint=joint)

    def display_color(self, on):
        return (self.AMBER if on else self.DISPLAY_OFF) + (255,)

    # --- the frame -----------------------------------------------------------------------------------------------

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

    def face(self, art, on):
        """The block face (no shadow), opaque inside the block shape."""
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
        # keep everything inside the block shape
        panel.putalpha(Image.composite(panel.getchannel("A"), Image.new("L", (self.W, self.W), 0), self.block_mask()))
        return panel

    def darken(self, face):
        """OFF darkening layer: plus darker / linear burn, black at 69 % -> RGB x 0.31 inside the block."""
        r, g, b, a = face.split()
        scale = lambda c: c.point(lambda v: int(round(v * self.OFF_FACTOR)))
        return Image.merge("RGBA", (scale(r), scale(g), scale(b), a))

    def render(self, art, on):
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


def load_art(path):
    spec = importlib.util.spec_from_file_location("block_art", path)
    if spec is None:
        raise SystemExit("can't load " + path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("TITLE", "CAPTION", "draw"):
        if not hasattr(mod, name):
            raise SystemExit(f"{path} must define {name}")
    return mod


def generate(art_path, project):
    kit = Kit()
    art = load_art(art_path)
    out = os.path.join(project, "images")
    os.makedirs(os.path.join(out, "marketplace"), exist_ok=True)

    on800 = kit.render(art, True)
    off800 = kit.render(art, False)
    for img in (on800, off800):
        kit.check_opaque(img)
    on800.save(os.path.join(out, "marketplace", "anagram-block-on-800.png"))
    on800.resize((200, 200), Image.BOX).save(os.path.join(out, "anagram-block-on.png"))
    off800.resize((200, 200), Image.BOX).save(os.path.join(out, "anagram-block-off.png"))
    return ["marketplace/anagram-block-on-800.png", "anagram-block-on.png", "anagram-block-off.png"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--art", default=os.path.join("tools", "block_art.py"),
                    help="the block's picture (default: tools/block_art.py)")
    ap.add_argument("--project", default=".", help="the block repo root; images/ is written there (default: .)")
    a = ap.parse_args(argv)
    for p in generate(a.art, a.project):
        print("wrote images/" + p)


if __name__ == "__main__":
    sys.exit(main())
