#!/usr/bin/env python3
"""Tests for tools/make_block_images.py (run by ctest as abassonic_block_images, or by hand).

Renders a small sample block into a temporary folder and checks the output against Darkglass's block-image rules.
Needs Pillow. Exit code 0 when everything passes.

SPDX-License-Identifier: ISC
"""

import contextlib
import io
import os
import shutil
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


# --- pedal frame -------------------------------------------------------------------------------------------------

PEDAL = '''
TITLE = "Pedal"
BODY = (33, 77, 92)
KNOBS = [("ONE", 0.0), ("TWO", 0.5), ("SEL", 2, 4)]

def draw(kit, img, on):
    s = kit.s
    x0, y0, x1, y1 = kit.WINDOW
    kit.display_line(img, [(s(x0 + 40), s(420)), (s(x1 - 40), s(420))], 14, on)
'''

VARIANT_ART = '''
TITLE = "Variants"
BODY = (87, 51, 92)
VARIANTS = ["a", "b", "c"]
STATIC_VARIANT = 1
SPRITE_BOX = (144, 72, 656, 536)

def knobs(variant):
    return [("SEL", variant, 3), ("LVL", 0.5)]

def draw(kit, img, on, variant):
    s = kit.s
    x0, y0, x1, y1 = kit.WINDOW
    y = 340 + 70 * variant
    kit.display_line(img, [(s(x0 + 40), s(y)), (s(x1 - 40), s(y))], 14, on)
'''


def write(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w") as f:
        f.write(text)
    return path


_rejects = 0


def rejected(folder, text, why):
    global _rejects
    _rejects += 1
    path = write(folder, f"reject_art_{_rejects}.py", text)  # a file of its own for each case
    try:
        mbi.load_art(path)
        check(False, why)
    except SystemExit:
        check(True, why)


with tempfile.TemporaryDirectory() as tmp:
    art = write(tmp, "block_art.py", PEDAL)
    written = mbi.generate(art, tmp)
    check(len(written) == 3, "pedal: three files written")
    on = Image.open(os.path.join(tmp, "images", "anagram-block-on.png"))
    off = Image.open(os.path.join(tmp, "images", "anagram-block-off.png"))
    big = Image.open(os.path.join(tmp, "images", "marketplace", "anagram-block-on-800.png"))
    check(on.size == (200, 200) and off.size == (200, 200) and big.size == (800, 800), "pedal: image sizes")
    check(on.getpixel((0, 0))[3] == 0 and on.getpixel((100, 100))[3] == 255, "pedal: transparent corner, opaque face")
    kit = mbi.Kit()
    kit.check_opaque(big)
    check(True, "pedal: face has no see-through pixels")

    # display line at 420 of 800 -> 105 of 200: amber when ON, grey when OFF
    r, g, b = mean_rgb(on, (70, 104, 130, 106))
    check(r > 200 and g > 130 and b < 120, f"pedal: ON display is amber ({r:.0f}, {g:.0f}, {b:.0f})")
    r2, g2, b2 = mean_rgb(off, (70, 104, 130, 106))
    check(abs(r2 - b2) < 15 and r2 < 60, f"pedal: OFF display is dark grey ({r2:.0f}, {g2:.0f}, {b2:.0f})")

    # the LED (400, 570 at 800 -> 100, 142.5): lit amber when ON, unlit when OFF
    r, g, b = mean_rgb(on, (99, 141, 101, 144))
    check(r > 220 and g > 160 and b < 170, f"pedal: ON LED is lit ({r:.0f}, {g:.0f}, {b:.0f})")
    r2, g2, b2 = mean_rgb(off, (99, 141, 101, 144))
    check(r2 < 40, f"pedal: OFF LED is unlit ({r2:.0f}, {g2:.0f}, {b2:.0f})")

    # the enclosure (body colour, left of the window) is darkened to 0.31 x when OFF
    pon = mean_rgb(on, (30, 100, 34, 110))
    poff = mean_rgb(off, (30, 100, 34, 110))
    check(all(abs(b_ - a_ * 0.31) <= 2 for a_, b_ in zip(pon, poff)), f"pedal: OFF body = ON x 0.31 ({pon} -> {poff})")
    check(pon[2] > pon[0], f"pedal: body has the BODY colour's hue ({pon})")

    first = open(os.path.join(tmp, "images", "anagram-block-on.png"), "rb").read()
    mbi.generate(art, tmp)
    check(open(os.path.join(tmp, "images", "anagram-block-on.png"), "rb").read() == first, "pedal: deterministic")

    # --- variants and the sprite strip
    vart = write(tmp, "variant_art.py", VARIANT_ART)
    written = mbi.generate(vart, tmp)
    check("anagram-block-sprite.png" in written, "variants: sprite written")
    sprite = Image.open(os.path.join(tmp, "images", "anagram-block-sprite.png"))
    fw, fh = (656 - 144) // 4, (536 - 72) // 4
    check(sprite.size == (fw * 6, fh), f"variants: sprite is 2 x 3 frames of {fw} x {fh} ({sprite.size})")
    frames = [sprite.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(6)]
    on = Image.open(os.path.join(tmp, "images", "anagram-block-on.png"))
    off = Image.open(os.path.join(tmp, "images", "anagram-block-off.png"))
    box = (144 // 4, 72 // 4, 656 // 4, 536 // 4)
    check(frames[1].tobytes() == on.crop(box).tobytes(), "variants: ON frame of STATIC_VARIANT = fixed ON image")
    check(frames[4].tobytes() == off.crop(box).tobytes(), "variants: OFF frame of STATIC_VARIANT = fixed OFF image")
    check(len({f.tobytes() for f in frames}) == 6, "variants: every frame differs")
    check(all(f.getchannel("A").getextrema() == (255, 255) for f in frames), "variants: frames are opaque")
    check("anagram-block-frames.png" in written, "variants: block background strip written")
    bg = Image.open(os.path.join(tmp, "images", "anagram-block-frames.png"))
    check(bg.size == (400, 200), f"variants: background strip is 400 x 200 ({bg.size})")
    check(bg.crop((0, 0, 200, 200)).tobytes() == on.tobytes() and bg.crop((200, 0, 400, 200)).tobytes() == off.tobytes(),
          "variants: background strip is the fixed ON image, then the fixed OFF image")

    # the sprite goes away when the art no longer has variants
    mbi.generate(write(tmp, "variant_art.py", PEDAL), tmp)
    check(not os.path.exists(os.path.join(tmp, "images", "anagram-block-sprite.png"))
          and not os.path.exists(os.path.join(tmp, "images", "anagram-block-frames.png")), "variants: stale strips removed")

    # --- an art file rewritten within the same second, at the same size, loads its new content
    same = write(tmp, "same_art.py", PEDAL.replace('"Pedal"', '"AAAAA"'))
    st = os.stat(same)
    first_title = mbi.load_art(same).TITLE
    write(tmp, "same_art.py", PEDAL.replace('"Pedal"', '"BBBBB"'))
    os.utime(same, ns=(st.st_atime_ns, st.st_mtime_ns))
    check(first_title == "AAAAA" and mbi.load_art(same).TITLE == "BBBBB", "an edited art file is never loaded stale")

    # --- a failure part-way leaves the previous images as they were
    vart2 = write(tmp, "variant_art2.py", VARIANT_ART)
    out2 = os.path.join(tmp, "p2")
    mbi.generate(vart2, out2)
    names = ["anagram-block-on.png", "anagram-block-off.png", "anagram-block-frames.png", "anagram-block-sprite.png",
             os.path.join("marketplace", "anagram-block-on-800.png")]
    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    write(tmp, "variant_art2.py", VARIANT_ART.replace('BODY = (87, 51, 92)', 'BODY = (200, 40, 40)').replace(
        "    y = 340 + 70 * variant",
        "    if variant == 2:\n        raise RuntimeError('drawing failed')\n    y = 340 + 70 * variant"))
    try:
        mbi.generate(vart2, out2)
        check(False, "a failing variant stops the tool")
    except RuntimeError:
        check(True, "a failing variant stops the tool")
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    check(before == after, "after a failure every image is unchanged (no new background beside an old sprite)")
    check(not [f for f in os.listdir(os.path.join(out2, "images")) if f.startswith("tmp")], "no temporary files left")

    # --- the images keep the usual permissions (or the ones they had), not a temporary file's owner-only ones
    if os.name == "posix":
        import stat
        mask = os.umask(0)
        os.umask(mask)
        on_path = os.path.join(out2, "images", "anagram-block-on.png")
        check(stat.S_IMODE(os.stat(on_path).st_mode) == 0o666 & ~mask, "a new image gets the usual permissions")
        os.chmod(on_path, 0o640)
        write(tmp, "variant_art2.py", VARIANT_ART)
        mbi.generate(vart2, out2)
        check(stat.S_IMODE(os.stat(on_path).st_mode) == 0o640, "a replaced image keeps its permissions")

    # --- a failure while putting the files in place puts back the ones already replaced
    write(tmp, "variant_art2.py", VARIANT_ART)
    mbi.generate(vart2, out2)
    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    write(tmp, "variant_art2.py", VARIANT_ART.replace('BODY = (87, 51, 92)', 'BODY = (200, 40, 40)'))
    real_replace = os.replace

    def failing_replace(src, dst):
        if str(dst).endswith("anagram-block-sprite.png") and not str(src).endswith(".previous"):
            raise OSError("simulated failure")
        return real_replace(src, dst)

    os.replace = failing_replace
    try:
        mbi.generate(vart2, out2)
        check(False, "a failure while replacing the sprite stops the tool")
    except OSError:
        check(True, "a failure while replacing the sprite stops the tool")
    finally:
        os.replace = real_replace
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    check(before == after, "after a failed replacement every image is back as it was")
    leftovers = [f for d in ("", "marketplace") for f in os.listdir(os.path.join(out2, "images", d))
                 if f.startswith("tmp")]
    check(not leftovers, f"no temporary or set-aside files left ({leftovers})")

    # --- if putting a previous file back fails too, the others are still put back and that one is kept
    write(tmp, "variant_art2.py", VARIANT_ART)
    mbi.generate(vart2, out2)
    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    write(tmp, "variant_art2.py", VARIANT_ART.replace('BODY = (87, 51, 92)', 'BODY = (200, 40, 40)'))

    def failing_replace_and_restore(src, dst):
        if str(dst).endswith("anagram-block-sprite.png") and not str(src).endswith(".previous"):
            raise OSError("simulated failure")
        if str(dst).endswith("anagram-block-frames.png") and str(src).endswith(".previous"):
            raise PermissionError(13, "Permission denied")
        return real_replace(src, dst)

    os.replace = failing_replace_and_restore
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            mbi.generate(vart2, out2)
        check(False, "a failed replacement with a failed restore stops the tool")
    except OSError:
        check(True, "a failed replacement with a failed restore stops the tool")
    finally:
        os.replace = real_replace
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    others = [n for n in names if n != "anagram-block-frames.png"]
    check(all(before[n] == after[n] for n in others), "every other image is put back")
    kept = [f for f in os.listdir(os.path.join(out2, "images")) if f.endswith(".previous")]
    check(len(kept) == 1 and open(os.path.join(out2, "images", kept[0]), "rb").read()
          == before["anagram-block-frames.png"], f"the one that couldn't be put back is kept ({kept})")
    check("previous version is kept" in err.getvalue(), "it warns where the kept file is")
    for f in kept:
        real_replace(os.path.join(out2, "images", f), os.path.join(out2, "images", "anagram-block-frames.png"))

    # --- the same, with a stderr that can't be written to: the warnings don't stop the rollback or hide the error
    class BrokenStderr:
        def write(self, _):
            raise OSError("stderr is gone")

        def flush(self):
            raise OSError("stderr is gone")

    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    os.replace = failing_replace_and_restore
    try:
        with contextlib.redirect_stderr(BrokenStderr()):
            mbi.generate(vart2, out2)
        check(False, "broken stderr: the tool still stops")
    except OSError as e:
        check("simulated failure" in str(e), f"broken stderr: the original error comes through ({e})")
    finally:
        os.replace = real_replace
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    check(all(before[n] == after[n] for n in others), "broken stderr: every other image is still put back")
    kept = [f for f in os.listdir(os.path.join(out2, "images")) if f.endswith(".previous")]
    check(len(kept) == 1, f"broken stderr: the one that couldn't be put back is still kept ({kept})")
    for f in kept:
        real_replace(os.path.join(out2, "images", f), os.path.join(out2, "images", "anagram-block-frames.png"))

    # --- Ctrl-C while putting a file back: the rollback carries on, then passes the interruption on, and nothing
    #     that wasn't put back is deleted
    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}

    def interrupted_restore(src, dst):
        if str(dst).endswith("anagram-block-sprite.png") and not str(src).endswith(".previous"):
            raise OSError("simulated failure")
        if str(dst).endswith("anagram-block-frames.png") and str(src).endswith(".previous"):
            raise KeyboardInterrupt
        return real_replace(src, dst)

    os.replace = interrupted_restore
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            mbi.generate(vart2, out2)
        check(False, "Ctrl-C in the rollback: the tool stops")
    except KeyboardInterrupt:
        check(True, "Ctrl-C in the rollback: the interruption is passed on")
    except OSError:
        check(False, "Ctrl-C in the rollback: the interruption is passed on")
    finally:
        os.replace = real_replace
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    check(all(before[n] == after[n] for n in others), "Ctrl-C in the rollback: every other image is still put back")
    kept = [f for f in os.listdir(os.path.join(out2, "images")) if f.endswith(".previous")]
    check(len(kept) == 1 and open(os.path.join(out2, "images", kept[0]), "rb").read()
          == before["anagram-block-frames.png"], f"Ctrl-C in the rollback: that image's previous version is kept ({kept})")
    for f in kept:
        real_replace(os.path.join(out2, "images", f), os.path.join(out2, "images", "anagram-block-frames.png"))

    # --- Ctrl-C while a rollback warning is written: the rollback still carries on, then passes the interruption on
    before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}

    class InterruptedStderr:
        def write(self, _):
            raise KeyboardInterrupt

        def flush(self):
            pass

    os.replace = failing_replace_and_restore
    try:
        with contextlib.redirect_stderr(InterruptedStderr()):
            mbi.generate(vart2, out2)
        check(False, "Ctrl-C in a warning: the tool stops")
    except KeyboardInterrupt:
        check(True, "Ctrl-C in a warning: the interruption is passed on")
    except OSError:
        check(False, "Ctrl-C in a warning: the interruption is passed on")
    finally:
        os.replace = real_replace
    after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
    check(all(before[n] == after[n] for n in others), "Ctrl-C in a warning: every other image is still put back")
    kept = [f for f in os.listdir(os.path.join(out2, "images")) if f.endswith(".previous")]
    check(len(kept) == 1, f"Ctrl-C in a warning: the one that couldn't be put back is still kept ({kept})")
    for f in kept:
        real_replace(os.path.join(out2, "images", f), os.path.join(out2, "images", "anagram-block-frames.png"))

    # --- Ctrl-C while a previous version is being copied aside, half-way or just after: nothing changes or is left
    real_copy = shutil.copy2
    for half in (True, False):
        before = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}

        def interrupted_copy(src, dst, half=half):
            if str(src).endswith("anagram-block-frames.png"):
                with open(src, "rb") as f, open(dst, "wb") as g:
                    g.write(f.read(100) if half else f.read())
                raise KeyboardInterrupt
            return real_copy(src, dst)

        shutil.copy2 = interrupted_copy
        when = "Ctrl-C half-way through a copy" if half else "Ctrl-C right after a copy"
        try:
            mbi.generate(vart2, out2)
            check(False, f"{when}: the tool stops")
        except KeyboardInterrupt:
            check(True, f"{when}: the tool stops")
        finally:
            shutil.copy2 = real_copy
        after = {n: open(os.path.join(out2, "images", n), "rb").read() for n in names}
        check(before == after, f"{when}: every image is as it was")
        left = [f for d in ("", "marketplace") for f in os.listdir(os.path.join(out2, "images", d)) if f.startswith("tmp")]
        check(not left, f"{when}: no temporary files left ({left})")

    # --- an image is never missing from its place while it is replaced (a build may be copying it)
    missing = []

    def watching(real):
        def call(src, dst):
            result = real(src, dst)
            missing.extend(n for n in names if not os.path.exists(os.path.join(out2, "images", n)))
            return result
        return call

    os.replace, shutil.copy2 = watching(real_replace), watching(real_copy)
    try:
        mbi.generate(vart2, out2)
    finally:
        os.replace, shutil.copy2 = real_replace, real_copy
    check(not missing, f"no image is ever missing while the images are replaced ({missing})")

    # --- failing to delete a stale strip only warns: the new images are already in place
    write(tmp, "variant_art2.py", VARIANT_ART)
    mbi.generate(vart2, out2)
    write(tmp, "variant_art2.py", PEDAL)
    real_remove = os.remove

    def failing_remove(path):
        if str(path).endswith("anagram-block-sprite.png"):
            raise PermissionError(13, "Permission denied")
        return real_remove(path)

    os.remove = failing_remove
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            mbi.generate(vart2, out2)
        check(True, "a stale strip that can't be deleted doesn't fail the run")
    except OSError:
        check(False, "a stale strip that can't be deleted doesn't fail the run")
    finally:
        os.remove = real_remove
    check("warning" in err.getvalue() and "anagram-block-sprite.png" in err.getvalue(), "it warns about the strip")
    check(not os.path.exists(os.path.join(out2, "images", "anagram-block-frames.png")), "the other stale strip goes")

    # --- art files that must be rejected
    base = 'TITLE = "x"\nBODY = (1, 2, 3)\n'
    knobs_ok = 'KNOBS = [("A", 0.5)]\n'
    draw3 = 'def draw(kit, img, on):\n    pass\n'
    draw4 = 'def draw(kit, img, on, variant):\n    pass\n'
    rejected(tmp, 'TITLE = "x"\nBODY = (1, 2)\n' + knobs_ok + draw3, "BODY with two values")
    rejected(tmp, 'TITLE = "x"\nBODY = (1, 2, 300)\n' + knobs_ok + draw3, "BODY value over 255")
    rejected(tmp, base + draw3, "pedal art without knobs")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a", "b"]\ndef knobs(v):\n    return [("A", 0.5)]\n' + draw4,
             "both KNOBS and knobs()")
    rejected(tmp, base + 'KNOBS = [("A", 1.5)]\n' + draw3, "knob position over 1.0")
    rejected(tmp, base + 'KNOBS = [("A", True)]\n' + draw3, "knob position given as True")
    rejected(tmp, base + 'KNOBS = [("A", 4, 4)]\n' + draw3, "selector position out of range")
    rejected(tmp, base + 'KNOBS = [("A", 0, 1)]\n' + draw3, "selector with one position")
    rejected(tmp, base + 'KNOBS = [("", 0.5)]\n' + draw3, "knob without a label")
    rejected(tmp, base + 'KNOBS = [("A", 0.5)] * 5\n' + draw3, "five knobs")
    rejected(tmp, base + knobs_ok + draw4, "draw() with a variant but no VARIANTS")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a", "b"]\n' + draw3, "VARIANTS with a three-argument draw()")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a"]\n' + draw4, "only one variant")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a", "b"]\nSTATIC_VARIANT = 2\n' + draw4, "STATIC_VARIANT out of range")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a", "b"]\nSPRITE_BOX = (144, 72, 655, 536)\n' + draw4,
             "SPRITE_BOX not in multiples of 4")
    rejected(tmp, base + knobs_ok + 'VARIANTS = ["a", "b"]\nSPRITE_BOX = (96, 72, 656, 536)\n' + draw4,
             "SPRITE_BOX outside the block")
    rejected(tmp, base + knobs_ok + 'SPRITE_BOX = (144, 72, 656, 536)\n' + draw3, "SPRITE_BOX without VARIANTS")
    rejected(tmp, base + 'def knobs(v):\n    return [("A", 0.5)]\n' + draw3, "knobs() without VARIANTS")
    rejected(tmp, base + 'VARIANTS = ["a", "b"]\ndef knobs(v):\n    return [("A", v, 1)]\n' + draw4,
             "knobs() giving a bad knob for one variant")
    rejected(tmp, 'TITLE = "x"\nCAPTION = "y"\nKNOBS = [("A", 0.5)]\n' + draw3, "KNOBS on the legacy frame")

    # --- --check: compares without writing
    out3 = os.path.join(tmp, "p3")
    vart3 = write(tmp, "variant_art3.py", VARIANT_ART)
    check(len(mbi.compare(vart3, out3)) == 5 and not os.path.exists(out3), "--check: missing images are reported, none written")
    mbi.generate(vart3, out3)
    check(mbi.compare(vart3, out3) == [], "--check: freshly drawn images match")
    one = os.path.join(out3, "images", "anagram-block-off.png")
    with Image.open(one) as im:
        touched = im.convert("RGBA")
    r, g, b, a = touched.getpixel((100, 100))
    touched.putpixel((100, 100), (r + 1, g, b, a))
    touched.save(one)
    check([n for n, _ in mbi.compare(vart3, out3)] == ["anagram-block-off.png"], "--check: one level in one pixel is noticed")
    with contextlib.redirect_stdout(io.StringIO()):
        check(mbi.main(["--check", "--art", vart3, "--project", out3]) == 1, "--check: exit code 1 when they differ")
        mbi.generate(vart3, out3)
        check(not mbi.main(["--check", "--art", vart3, "--project", out3]), "--check: exit code 0 when they match")
    found = mbi.compare(write(tmp, "variant_art3.py", PEDAL), out3)
    check(sum("left over" in what for _, what in found) == 2, f"--check: left-over strips are reported ({found})")

    # --- Precision art files that must be rejected (checked before Blender is needed)
    base = 'STYLE = "precision"\nTITLE = "x"\nBODY = (1, 2, 3)\n'
    signals_ok = 'SIGNALS = {"a": (300, 300)}\n'
    draw2 = 'def draw(kit, on):\n    pass\n'
    draw3v = 'def draw(kit, on, variant):\n    pass\n'
    good = write(tmp, "precision_ok.py", base + knobs_ok + signals_ok + draw2)
    check(mbi.is_precision(mbi.load_art(good)), "a good Precision art file loads")
    good = write(tmp, "precision_ok2.py", base + 'VARIANTS = ["a", "b"]\ndef knobs(v):\n    return [("A", v, 2)]\n'
                 'def signals(v):\n    return {"a": (300 + v, 300)}\n' + draw3v)
    check(mbi.art_signals(mbi.load_art(good), 1) == {"a": (301, 300)}, "signals(variant) is used")
    rejected(tmp, base.replace("precision", "shiny") + knobs_ok + signals_ok + draw2, "an unknown STYLE")
    rejected(tmp, base + knobs_ok + draw2, "Precision art without SIGNALS")
    rejected(tmp, base + knobs_ok + "SIGNALS = {}\n" + draw2, "empty SIGNALS")
    rejected(tmp, base + knobs_ok + 'SIGNALS = {"a": (20, 300)}\n' + draw2, "a signal's point outside the block")
    rejected(tmp, base + knobs_ok + 'SIGNALS = {"a": 300}\n' + draw2, "a signal that isn't a point")
    rejected(tmp, base + knobs_ok + signals_ok + 'def signals(v):\n    return SIGNALS\n' + draw2,
             "both SIGNALS and signals()")
    rejected(tmp, base + knobs_ok + 'def signals(v):\n    return {"a": (300, 300)}\n' + draw2,
             "signals() without VARIANTS")
    rejected(tmp, base + knobs_ok + signals_ok + draw3, "Precision art with a pedal frame's draw()")
    rejected(tmp, 'STYLE = "precision"\nTITLE = "x"\n' + knobs_ok + signals_ok + draw2, "Precision art without BODY")
    own = write(tmp, "own_names.py", 'TITLE = "x"\nBODY = (1, 2, 3)\nSIGNALS = 5\n' + knobs_ok + 'def signals():\n    pass\n' + draw3)
    check(not mbi.is_precision(mbi.load_art(own)), "without a STYLE, SIGNALS and signals() are the art's own names")

    # --- the colour check on made-up images: each size and each variant is measured on its own
    from types import SimpleNamespace
    from PIL import ImageDraw

    def display(size, left, right):
        k = size / 800
        im = Image.new("RGBA", (size, size), (2, 3, 4, 255))
        for y, colour in ((200, left), (320, right)):
            ImageDraw.Draw(im).rectangle([200 * k, (y - 6) * k, 600 * k, (y + 6) * k], fill=colour + (255,))
        return im

    cyan, red, amber, yellow = (81, 219, 250), (244, 51, 64), (254, 190, 126), (250, 225, 70)
    points = {"left": (300, 200), "right": (300, 320)}
    art = SimpleNamespace(SIGNALS=points)
    good = {mbi.ON_800: display(800, cyan, red), mbi.ON_200: display(200, cyan, red)}
    check(mbi.colour_problems(art, good) == [], "clear colours pass at both sizes")
    bad = dict(good, **{mbi.ON_200: display(200, amber, yellow)})
    found = mbi.colour_problems(art, bad)
    check(found and all(name == mbi.ON_200 for name, _ in found), f"close colours at 200 px only are found there ({found})")
    found = mbi.colour_problems(art, dict(good, **{mbi.ON_800: display(800, cyan, (30, 5, 8))}))
    check(found and all(name == mbi.ON_800 and "right / background" in what for name, what in found),
          f"a line too dark at 800 px only is found there ({found})")

    art = SimpleNamespace(signals=lambda v: points, VARIANTS=["a", "b"], STATIC_VARIANT=0, SPRITE_BOX=(140, 116, 660, 556))
    strip = Image.new("RGBA", (130 * 4, 110))
    for i, pair in enumerate(((cyan, red), (amber, yellow))):
        strip.paste(display(200, *pair).crop((35, 29, 165, 139)), (i * 130, 0))
    def background(img):
        both = Image.new("RGBA", (400, 200))
        both.paste(img, (0, 0))
        return both

    found = mbi.colour_problems(art, dict(good, **{mbi.SPRITE: strip, mbi.FRAMES: background(good[mbi.ON_200])}))
    check(found and all(name.endswith("variant 1") for name, _ in found), f"close colours in one variant are found there ({found})")

    # a signal outside SPRITE_BOX is measured on the background strip, which is what the device shows there
    art = SimpleNamespace(signals=lambda v: points, VARIANTS=["a", "b"], STATIC_VARIANT=0, SPRITE_BOX=(140, 116, 660, 260))
    strip = Image.new("RGBA", (130 * 4, 36))
    for i in range(2):
        strip.paste(display(200, cyan, red).crop((35, 29, 165, 65)), (i * 130, 0))
    fine = dict(good, **{mbi.SPRITE: strip, mbi.FRAMES: background(good[mbi.ON_200])})
    check(mbi.colour_problems(art, fine) == [], "a clear background strip passes")
    found = mbi.colour_problems(art, dict(fine, **{mbi.FRAMES: background(display(200, cyan, (30, 5, 8)))}))
    check(found and all("variant" in name and "right" in what for name, what in found),
          f"a line too dark in the background strip only is found ({found})")

print(f"block image tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
