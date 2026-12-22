"""The Precision frame: ABassonic's block images since common 0.4.0, modelled and lit in 3D with Blender.

make_block_images.py uses this module for an art file with STYLE = "precision"; its docstring says how to write one.
The block is a machined, anodised aluminium pedal seen straight from above: a bare-metal chamfer, a dark glass display
with a polished bezel, turned knobs, printed lettering and an LED. It is really modelled (one Blender unit is 100 px
of the 800-px image) and rendered with Cycles, so highlights, shadows and glow come from light rather than drawing.

Needs Blender as a Python module, plus OpenEXR for the glow (see requirements-images.txt). They are only needed to
make the images, which are kept in the block's repo, never to build a block.

SPDX-License-Identifier: ISC
"""

import math
import os
import tempfile

import numpy as np
from PIL import Image

try:
    import bpy
    import bmesh
    import OpenEXR
    from mathutils import Vector
except ImportError as e:
    raise SystemExit(f"the Precision frame needs Blender's Python module and OpenEXR ({e}).\n"
                     "Install them with:  pip install -r common/requirements-images.txt")

FACE = 1.0               # height of the front face
SWEEP = 300              # degrees a knob turns, centred on straight up
SELECTOR_STEP = 24       # degrees between a selector's positions: six run from 10 to 2 o'clock


def _linear(rgb):
    """an sRGB colour (0 to 255) as Blender's linear RGBA"""
    f = lambda v: v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return (*(f(v) for v in rgb), 1.0)


def _between(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def selector_sweep(positions):
    return min(SWEEP, max(2 * SELECTOR_STEP, SELECTOR_STEP * (positions - 1)))


class Light:
    """A colour the display can light up in: linear RGB and how strongly it shines"""

    def __init__(self, rgb, level):
        self.rgb, self.level = rgb, level


# ------------------------------------------------------------------------------------------------------- materials

class _Material:
    def __init__(self, name, **inputs):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nodes, self.links = self.m.node_tree.nodes, self.m.node_tree.links
        self.bsdf = next(n for n in self.nodes if n.type == "BSDF_PRINCIPLED")
        for k, v in inputs.items():
            self.bsdf.inputs[k.replace("_", " ")].default_value = v

    def node(self, kind, **props):
        n = self.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def pillow(self, amount):
        """bends the normals as if the face were very slightly domed, so that metal shows a sweep of light"""
        geo, scale = self.node("NewGeometry"), self.node("VectorMath", operation="MULTIPLY")
        scale.inputs[1].default_value = (amount / 3, amount / 3.6, 0)
        self.links.new(geo.outputs["Position"], scale.inputs[0])
        add, norm = self.node("VectorMath", operation="ADD"), self.node("VectorMath", operation="NORMALIZE")
        self.links.new(scale.outputs[0], add.inputs[0])
        self.links.new(geo.outputs["Normal"], add.inputs[1])
        self.links.new(add.outputs[0], norm.inputs[0])
        return norm.outputs[0]

    def grain(self, strength, scale, normal=None):
        """a fine blasted texture"""
        coord, noise, bump = self.node("TexCoord"), self.node("TexNoise"), self.node("Bump")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 2
        noise.inputs["Roughness"].default_value = 0.6
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, 0.01
        self.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        self.links.new(noise.outputs[0], bump.inputs["Height"])
        if normal is not None:
            self.links.new(normal, bump.inputs["Normal"])
        self.links.new(bump.outputs[0], self.bsdf.inputs["Normal"])

    def turned(self, amount):
        """the fan-shaped highlight of metal turned on a lathe"""
        self.bsdf.inputs["Anisotropic"].default_value = amount
        t = self.node("Tangent", direction_type="RADIAL", axis="Z")
        self.links.new(t.outputs[0], self.bsdf.inputs["Tangent"])


def _metal(name, rgb, rough):
    return _Material(name, Base_Color=_linear(rgb), Metallic=1.0, Roughness=rough)


def _ink(name, rgb):
    """printed lettering: very slightly self-lit, so it stays white wherever the light falls"""
    return _Material(name, Base_Color=_linear(rgb), Roughness=0.55, Emission_Color=_linear(rgb),
                     Emission_Strength=0.14).m


# -------------------------------------------------------------------------------------------------------- geometry

def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def _rounded_rect(w, h, r, n=20):
    r = max(1e-4, min(r, w / 2, h / 2))
    pts = []
    for cx, cy, a0 in ((w/2 - r, h/2 - r, 0), (-w/2 + r, h/2 - r, 90), (-w/2 + r, -h/2 + r, 180), (w/2 - r, -h/2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _loft(name, loops, materials, strip_materials, cap=0, bottom=None, at=(0, 0, 0)):
    """A surface through a list of loops (outside or bottom first), closed with a cap. strip_materials gives each
    strip's index in materials; its last value is repeated."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in loop] for loop in loops]
    n = len(loops[0])
    for j in range(len(rows) - 1):
        for i in range(n):
            f = bm.faces.new((rows[j][i], rows[j][(i+1) % n], rows[j+1][(i+1) % n], rows[j+1][i]))
            f.smooth, f.material_index = True, strip_materials[min(j, len(strip_materials) - 1)]
    if cap is not None:
        bm.faces.new(rows[-1]).material_index = cap
    if bottom is not None:
        bm.faces.new(rows[0][::-1]).material_index = bottom
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28):
            e.smooth = False
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    o = _link(bpy.data.objects.new(name, mesh))
    o.location = at
    return o


def _slab(name, w, h, r, profile, materials, strip_materials=(0,), cap=0, bottom=0, at=(0, 0, 0)):
    """a rounded rectangle with a profile of (inset, height) pairs, from the outside bottom to the top"""
    loops = [[(x, y, z) for x, y in _rounded_rect(w - 2*i, h - 2*i, r - i)] for i, z in profile]
    return _loft(name, loops, materials, strip_materials, cap, bottom, at)


def _lathe(name, profile, materials, strip_materials, x, y, segments=192, cap=0, knurl=None):
    """a turned part: (radius, height, knurl depth 0 to 1) from the bottom up; knurl: (count, depth, sharpness)"""
    loops = []
    for r, z, k in profile:
        loop = []
        for i in range(segments):
            a, rr = 2 * math.pi * i / segments, r
            if knurl and k:
                rr = r * (1 - k * knurl[1] * abs(math.sin(knurl[0] * a / 2)) ** knurl[2])
            loop.append((rr * math.cos(a), rr * math.sin(a), z))
        loops.append(loop)
    return _loft(name, loops, materials, strip_materials, cap, None, (x, y, 0))


def _tube(pts, radius, material):
    cu = bpy.data.curves.new("line", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 6, True
    s = cu.splines.new("POLY")
    s.points.add(len(pts) - 1)
    s.use_smooth = True
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    cu.materials.append(material)
    return _link(bpy.data.objects.new("line", cu))


def _ball(x, y, z, radius, material, squash=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=(x, y, z))
    o = bpy.context.object
    o.scale.z = squash
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()


def _text(body, x, y, z, size, material, font, track=1.0, left=False, max_width=None):
    cu = bpy.data.curves.new(body, "FONT")
    cu.body, cu.size, cu.space_character, cu.extrude, cu.resolution_u = body, size, track, 0.004, 16
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.align_x, cu.align_y = "LEFT" if left else "CENTER", "BOTTOM_BASELINE"
    cu.materials.append(material)
    o = _link(bpy.data.objects.new(body, cu))
    o.location = (x, y, z)
    bpy.context.view_layer.update()
    if max_width and o.dimensions.x > max_width:
        cu.size *= max_width / o.dimensions.x
        bpy.context.view_layer.update()
    if not left:         # centre on the ink, not on the last letter's spacing
        xs = [c[0] for c in o.bound_box]
        o.location.x = x - (min(xs) + max(xs)) / 2


def _blur(a, sigma):
    """Gaussian blur of an (h, w, channels) array, edges treated as black"""
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    n = a.shape[0] + 2 * r
    f = np.fft.rfft(np.pad(k, (0, n - len(k))))
    for axis in (0, 1):
        spec = np.fft.rfft(a, n, axis=axis) * f.reshape([-1 if i == axis else 1 for i in range(3)])
        a = np.fft.irfft(spec, n, axis=axis).take(range(r, r + a.shape[axis]), axis=axis)
    return a


# ------------------------------------------------------------------------------------------------------------- kit

def make_kit(base_kit, display, draft=False):
    """The kit for the Precision frame, built on make_block_images.py's Kit (block geometry, shadow, OFF darkening).
    display: the glass, (x0, y0, x1, y1) in pixels of the 800-px image"""

    class PrecisionKit(base_kit):
        """What a block's draw(kit, on) needs. Positions and widths are in pixels of the 800-px image, y down."""

        # the display's glass; keep the picture about 25 px inside it
        WINDOW = display

        # the display's colours. DESIGN.md says what each one means.
        AMBER = Light((1.0, 0.30, 0.018), 2.6)       # the block at work; a signal it has made
        CYAN = Light((0.012, 0.62, 0.95), 1.5)       # the left channel
        RED = Light((1.0, 0.010, 0.030), 1.0)        # the right channel; deep, to stay apart from amber when red-green blind
        GREY = Light((0.62, 0.70, 0.78), 0.55)       # guides: strings, frets, letters, anything that isn't a signal

        FONT_MEDIUM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Barlow-Medium.ttf")
        FONT_SEMIBOLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Barlow-SemiBold.ttf")

        SAMPLES = 12 if draft else 40

        # --- for draw() --------------------------------------------------------------------------------------------

        def line(self, points, width, light, level=1.0, above=0):
            """A line through (x, y) points. level scales its brightness (1 is the colour's normal strength); above
            lifts it over other lines (whole numbers, 0 is the glass). Unlit, whatever its colour, when OFF."""
            z = self._glass + 0.03 + 0.02 * above
            _tube([(*self._at(x, y), z) for x, y in points], width / 200, self._light(light, level))

        def dot(self, x, y, radius, light, level=1.0, above=0):
            _ball(*self._at(x, y), self._glass + 0.03 + 0.02 * above, radius / 100, self._light(light, level))

        def letter(self, x, y, text, size=27):
            """a letter or two centred on (x, y)"""
            px, py = self._at(x, y)
            _text(text, px, py - size * 0.0035, self._glass + 0.01, size / 100, self._light(self.GREY, 1.0),
                  self.FONT_SEMIBOLD)

        # --- the frame --------------------------------------------------------------------------------------------

        def _at(self, x, y):
            return (x - self.MASTER / 2) / 100, (self.MASTER / 2 - y) / 100

        def _light(self, light, level):
            if self._on:
                return _Material("lit", Base_Color=(0, 0, 0, 1), Emission_Color=(*light.rgb, 1), Roughness=0.4,
                                 Emission_Strength=light.level * level).m
            grey = (0.19 if light is self.GREY else 0.36) * (0.45 + 0.55 * min(1.0, level))
            return _Material("unlit", Base_Color=(grey, grey * 1.02, grey * 1.08, 1), Roughness=0.25, Coat_Weight=0.6).m

        def _studio(self):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            s = bpy.context.scene
            s.render.engine = "CYCLES"
            c = s.cycles
            c.device, c.samples, c.seed = "CPU", self.SAMPLES, 0
            c.use_adaptive_sampling, c.adaptive_threshold = True, 0.015
            c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
            c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 3, 4, 4
            c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
            s.render.resolution_x = s.render.resolution_y = self.MASTER if draft else self.W
            s.render.film_transparent = True
            s.view_settings.view_transform = "Khronos PBR Neutral"
            s.view_layers[0].use_pass_emit = True
            cam = bpy.data.cameras.new("camera")
            cam.type, cam.ortho_scale = "ORTHO", self.MASTER / 100
            s.camera = _link(bpy.data.objects.new("camera", cam))
            s.camera.location = (0, 0, 20)

            for at, size, size_y, power, rgb in (((-4.5, 6.0, 7.5), 4.5, None, 430, (1, 0.95, 0.88)),     # key
                                                 ((6.5, 1.0, 6.0), 3.0, 8.0, 200, (0.86, 0.93, 1)),       # fill
                                                 ((0, -8.0, 5.0), 7.0, 1.6, 170, (0.86, 0.93, 1))):       # rim
                lamp = bpy.data.lights.new("lamp", "AREA")
                lamp.energy, lamp.color, lamp.size, lamp.shape = power, rgb, size, "ELLIPSE" if size_y else "DISK"
                if size_y:
                    lamp.size_y = size_y
                o = _link(bpy.data.objects.new("lamp", lamp))
                o.location = at
                o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()

            # the room: brighter toward the top left, for the metal to reflect
            w = bpy.data.worlds.new("room")
            s.world = w
            w.use_nodes = True
            t = w.node_tree
            bg = next(n for n in t.nodes if n.type == "BACKGROUND")
            coord, dot, ramp = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange"))
            dot.operation, ramp.interpolation_type = "DOT_PRODUCT", "SMOOTHERSTEP"
            dot.inputs[1].default_value = Vector((-0.45, 0.6, 0.66)).normalized()
            for k, v in (("From Min", 0.30), ("From Max", 1.0), ("To Min", 0.16), ("To Max", 0.95)):
                ramp.inputs[k].default_value = v
            t.links.new(coord.outputs["Generated"], dot.inputs[0])
            t.links.new(dot.outputs["Value"], ramp.inputs["Value"])
            t.links.new(ramp.outputs[0], bg.inputs["Strength"])
            bg.inputs["Color"].default_value = (1, 1, 1, 1)

        def _pedal(self, art, knobs):
            w, h, r = self.BLOCK_W / 100, self.BLOCK_H / 100, self.RADIUS / 100
            anodised = _metal("anodised", art.BODY, 0.36)
            anodised.grain(0.10, 150, anodised.pillow(0.16))
            bare = _metal("bare aluminium", (223, 228, 234), 0.16).m
            glass = _Material("glass", Base_Color=_linear((6, 9, 11)), Roughness=0.22, Specular_IOR_Level=0.12).m
            ink = _ink("ink", (244, 246, 248))

            # enclosure with a bare-metal chamfer, the display cut into it, and the display's bezel
            body = _slab("body", w, h, r, [(0, 0), (0, 0.93), (0.03, 0.965), (0.075, 0.985), (0.085, FACE)],
                         [anodised.m, bare, glass], (1,))
            x0, y0, x1, y1 = self.WINDOW
            (cx, cy), ww, wh = self._at((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0) / 100, (y1 - y0) / 100
            cutter = _slab("cutter", ww, wh, 0.26, [(0.03, FACE - 0.20), (0, FACE - 0.17), (0, FACE + 1)], [glass],
                           at=(cx, cy, 0))
            cutter.hide_render = True
            cut = body.modifiers.new("display", "BOOLEAN")
            cut.operation, cut.solver, cut.object, cut.material_mode = "DIFFERENCE", "EXACT", cutter, "TRANSFER"
            _slab("bezel", ww + 0.10, wh + 0.10, 0.31, [(0, FACE - 0.02), (0, FACE + 0.012), (0.02, FACE + 0.022),
                                                        (0.05, FACE + 0.012), (0.06, FACE - 0.05)],
                  [bare], cap=None, bottom=None, at=(cx, cy, 0))
            self._glass = FACE - 0.20

            black, cap = _metal("knob", (23, 25, 28), 0.34).m, _metal("knob cap", (207, 213, 219), 0.24)
            cap.turned(0.8)
            mark = _Material("mark", Base_Color=_linear((17, 19, 21)), Roughness=0.5).m
            radius, gap = (0.56, 1.75) if len(knobs) <= 3 else (0.42, 1.28)
            for i, spec in enumerate(knobs):
                self._knob(spec, (i - (len(knobs) - 1) / 2) * gap, -0.95, radius, black, cap.m, mark, ink)

            _text(art.TITLE, -2.46, -3.05, FACE, 0.80, ink, self.FONT_MEDIUM, left=True, max_width=4.35)
            _text(self.VENDOR, 0, 2.98, FACE, 0.205, ink, self.FONT_MEDIUM, 1.9)

            x, y = 2.28, -2.78
            _lathe("LED bezel", [(0.155, FACE, 0), (0.15, FACE + 0.05, 0), (0.12, FACE + 0.07, 0),
                                 (0.11, FACE + 0.03, 0)], [bare], (0,), x, y, 64)
            led = (_Material("LED", Base_Color=(0, 0, 0, 1), Emission_Color=(1, 0.27, 0.012, 1), Emission_Strength=1.5)
                   if self._on else _Material("LED", Base_Color=(0.16, 0.06, 0.015, 1), Roughness=0.25, Coat_Weight=0.6))
            _ball(x, y, FACE + 0.02, 0.108, led.m, 0.6)

        def _knob(self, spec, x, y, r, black, cap, mark, ink):
            top = FACE + 0.62
            _lathe("knob", [(r, FACE + 0.03, 1), (r, top - 0.10, 1), (r * 0.955, top - 0.05, 0.5), (r * 0.93, top, 0),
                            (r * 0.80, top, 0), (r * 0.785, top - 0.025, 0), (r * 0.74, top - 0.025, 0)],
                   [black, cap], (0, 0, 0, 0, 1, 1), x, y, 384, cap=1, knurl=(64, 0.055, 0.8))
            if len(spec) == 3:       # a list: its positions sit together across the top of the knob
                n, sweep, position = spec[2], selector_sweep(spec[2]), spec[1] / (spec[2] - 1)
            else:
                n, sweep, position = 11, SWEEP, spec[1]
            turn = sweep / 2 - sweep * position
            a = math.radians(turn + 90)
            pointer = _slab("pointer", 0.062, r * 0.67, 0.031, [(0, top), (0, top + 0.004), (0.008, top + 0.012)],
                            [mark], bottom=None, at=(x + r * 0.595 * math.cos(a), y + r * 0.595 * math.sin(a), 0))
            pointer.rotation_euler.z = math.radians(turn)
            for i in range(n):
                a = math.radians(sweep / 2 - sweep * i / (n - 1) + 90)
                size = 0.030 if len(spec) == 3 else 0.027 if i in (0, n - 1) else 0.018
                _lathe("scale", [(size, FACE, 0), (size, FACE + 0.004, 0)], [ink], (0,),
                       x + (r + 0.20) * math.cos(a), y + (r + 0.20) * math.sin(a), 20)
            _text(spec[0], x, -2.05, FACE, 0.31 if r > 0.5 else 0.27, ink, self.FONT_MEDIUM, 1.12)

        def _shoot(self):
            """renders the scene; returns the picture and, if anything is lit, the light on its own for the glow"""
            s = bpy.context.scene
            bpy.ops.render.render()
            result, fmt = bpy.data.images["Render Result"], s.render.image_settings
            with tempfile.TemporaryDirectory() as tmp:
                png, exr = os.path.join(tmp, "picture.png"), os.path.join(tmp, "passes.exr")
                fmt.media_type = "IMAGE"
                fmt.file_format, fmt.color_mode, fmt.color_depth = "PNG", "RGBA", "8"
                result.save_render(png, scene=s)
                picture = np.asarray(Image.open(png).convert("RGBA")).astype(np.float32)[..., :3] / 255
                if not self._on:
                    return picture, None
                fmt.media_type = "MULTI_LAYER_IMAGE"
                fmt.file_format = "OPEN_EXR_MULTILAYER"
                result.save_render(exr, scene=s)
                with OpenEXR.File(exr) as f:
                    light = [ch.pixels for part in f.parts for name, ch in part.channels.items() if "Emission" in name]
                    if len(light) != 1 or light[0].ndim != 3:
                        raise SystemExit("Blender's emission pass isn't where it is expected: check the bpy version "
                                         "against requirements-images.txt")
                    return picture, np.minimum(light[0][..., :3], 3.0).astype(np.float32)

        def render(self, art, on, variant=None):
            knobs = art.knobs(variant) if hasattr(art, "knobs") else art.KNOBS
            self._on = on
            self._studio()
            self._pedal(art, knobs)
            art.draw(self, on) if variant is None else art.draw(self, on, variant)
            picture, light = self._shoot()
            if light is not None:
                k = picture.shape[0] / self.MASTER
                glow = sum(w * _blur(light, sigma * k) for sigma, w in ((4, 0.30), (12, 0.26), (34, 0.22)))
                picture = 1 - (1 - picture) * np.exp(-0.9 * glow)
            face = Image.fromarray((np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA")
            if face.width != self.W:
                face = face.resize((self.W, self.W), Image.BICUBIC)
            face = self._clip_to_block(face)
            if not on:
                face = self.darken(face)
            img = self.shadow()
            img.alpha_composite(face)
            return img.resize((self.MASTER, self.MASTER), Image.BOX)

    return PrecisionKit()
