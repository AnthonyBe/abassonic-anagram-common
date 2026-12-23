# ABassonic design language

How ABassonic's Darkglass Anagram blocks look, read and behave, so that every block feels like part of one family.
The current blocks are **Defretter** (DEF) and **Monofy** (MFY).

On the Anagram a block can't draw its own settings screen freely: the Anagram builds it from the plugin's metadata
(names, ranges, units, lists, toggles), in a fixed six-slot grid under the six physical knobs. So most of the brand
on the device is **consistent wording and behaviour**. The visual brand lives in the **block images** (on the device
and in the Marketplace), the **desktop UI** (for DAW testing), and later, if we want it, Darkglass's custom styling
of the settings screen (`dg-custom-styling`, KosmOS 1.14 and later).

Status of each rule: **Rule** = applies to every block; **Open** = still to be decided.

---

## 1. Identity

| Item | Rule |
|---|---|
| Maker / vendor | `ABassonic` (`getMaker()` in `PluginDSP.cpp`; LV2 `doap:maintainer`, DAW vendor list, Marketplace) |
| Block name | One word, Title Case, says what it does or makes: Defretter, Monofy |
| Abbreviation | Three upper-case letters (`dg:abbreviation`), unique among our blocks: DEF, MFY |
| LV2 URI | `urn:<block>:anagram`, lower case (e.g. `urn:monofy:anagram`). Never changes after the first release |
| VST3 IDs | `DISTRHO_PLUGIN_BRAND_ID` / `UNIQUE_ID`: four characters each, unique per block. Never change after the first release |
| CLAP ID | New blocks: `com.abassonic.<block>`. Existing blocks keep `com.example.<block>` (changing it breaks saved CLAP projects) |
| Category | A Darkglass category (`dg:<Name>Block`, see Darkglass's `CATEGORIES.md`) **together with** the closest LV2 class; the Darkglass validator warns without the first. Defretter: `dg:FilterBlock` + `lv2:FilterPlugin` (*EQs, Filters & Dynamics › Filter* from KosmOS 1.21); Monofy: `dg:UtilityBlock` + `lv2:UtilityPlugin` (*Loaders & Utilities › Utility*) |
| Instrument | `dg:betterSuitedFor dg:bass` for a block made for bass (Defretter). **Left out** for a block that is just as useful on any instrument (Monofy), so the Anagram's instrument filter shows it for everyone (Darkglass's `CATEGORIES.md`: no value = suited to all instruments). One value at most; `dg:guitar` is the other |
| Free or paid | Decided per block. **Paid**: `DISTRHO_PLUGIN_IS_COMMERCIAL 1`, runs only with a licence for that block (without one it runs as a trial); licence: proprietary, all rights reserved. **Free**: `DISTRHO_PLUGIN_IS_COMMERCIAL 0`, runs on any Anagram; licence: ISC. Defretter is paid, Monofy is free |
| Copy protection | Darkglass's libnickel for every block, free ones included, as Darkglass asks (`LICENSING.md`). DPF links it and writes the `licns:` metadata by itself in the Anagram build (the Docker toolchain's `-D_DARKGLASS_DEVICE_PABLITO`); nothing to add per block |

### Logo (Rule since common 0.5.0)

Chosen by Anthony on 23 December 2026. A string, drawn as the crossbar of the A, is what makes it ours.

| Element | Standard |
|---|---|
| Name | "ABassonic". One amber string crosses the A and the B, bends into the lower curve of the B, dips, and climbs to become the top of the "a", fading into the colour of the letters. The other letters are Barlow Medium |
| Symbol | A single **A** with the string as its crossbar, ringing out to the right. For square and small places: icons, profile pictures, favicons |
| Files | In [`logo/`](logo/), as SVG and PNG, transparent. Drawn by `tools/make_logo.py`, never by hand; the SVG is the first choice |
| For dark backgrounds | Letters `#F2F4F7`, string `#FF9D2E`. On any dark colour from black up to `#3E424A` |
| For light backgrounds | Letters `#15171B`, string `#D25F00` (the bright amber is too faint on white). On white and near-white, down to `#F2F4F7` |
| Other backgrounds | Mid-tones, strong colours and busy photos: put the logo on a plain dark or white panel |
| Clear space | At least half the height of the A, on every side |
| Smallest size | Name: 140 px wide on screen, 30 mm in print. Symbol: 32 px, 8 mm. Below 140 px, use the symbol |
| Never | Redraw, recolour, stretch, tilt, outline or add effects to it; use one theme's file on the other's background; set the name in another font as if it were the logo |

- In running text the brand is written **ABassonic**.
- The vendor line on the block images stays as it is (`ABASSONIC` in spaced capitals, see section 3): at that size the
  string would be lost.
- **Accessibility**: the string and the letters pass the same check as the block images (at least 3:1 against every
  background allowed above, and 15 apart, for every kind of colour vision). `tests/test_logo.py` measures it.
- The logo is **not** under this repo's ISC licence: all rights reserved, see [`logo/README.md`](logo/README.md).

## 2. Parameters (what the Anagram shows)

### Order
1. The block's main control(s), the reason the block exists.
2. Shaping controls.
3. Tone controls.
4. Mix (if the block has one).
5. **Level, always last.**

Bypass and Reset come first in the port list (DPF puts them there) but are handled by the Anagram, not shown as knobs.

Use the six-slot pages deliberately: a page should hold one idea (Defretter: page 1 the "mwah", page 2 tone and output).
A block that fits on one page (Monofy) should.

### Names
- Full words, Title Case, no abbreviations where the word fits: **Sensitivity**, not Sens. Exceptions only for a
  well-known short form (**Freq**, **L/R**).
- The same word for the same idea in every block: **Mix** (never Blend, Wet), **Level** (never Volume, Output, Gain),
  **Width**, **Attack**.
- A linked pair shares its first word: **Hi-Shelf** / **Hi-Shelf Freq**.
- A toggle is named for what happens when it's **on**: **Swap L/R**, **Invert R**, **Track Sweep**.
- At most **16 characters**: the Anagram's limit for a parameter name (longer names need an `lv2:shortName`, which
  DPF doesn't write; so keep the name itself short). List labels have no such limit, but keep them short too.

### Units and display
| Kind | Unit | Precision | Notes |
|---|---|---|---|
| Level, gains | dB | one decimal (`0.0`) | non-integer port, so the TTL range is written with decimals |
| Amounts | % | whole numbers | `lv2:integer` |
| Frequency | Hz | whole numbers | logarithmic (`pprops:logarithmic`); the Anagram switches to kHz above 1000 |
| On/off | (none) | | `lv2:toggled` |
| Choice of modes | (none) | | `lv2:enumeration` list (below) |

### Standard ranges and defaults
| Parameter | Range | Default |
|---|---|---|
| Mix | 0–100 % | 100 % |
| Level | −24 to +12 dB | 0.0 dB |

Why −24 to +12 dB for Level: it is a trim on the block's output, not a gain stage. +12 dB matches the Anagram's
own Input Gain range, and more boost mostly eats headroom (0 dBFS on the Anagram is 12.1 dBu); cutting is needed
more often than boosting (taming a resonant setting, matching levels across scenes). For bigger gain changes the
Anagram has its own Gain block (−40 to +20 dB). If −24 dB turns out to make the knob too coarse on the device,
the fallback is −18 to +12 dB.

Defaults are the setting that sounds right on a typical bass with no tweaking; "off" positions (Mix 0 %, Depth 0 %)
are never the default unless the block is a utility whose neutral setting is the point (Monofy: Stereo, unchanged).

### Lists (`lv2:enumeration`)
- Short Title Case labels: **Mono Sum**, **Left Only**.
- **→** for routing ("Mono Sum → L"). To confirm on the device that the Anagram's font has the arrow; if not, "to".
- Values are 0, 1, 2… in list order. The order is saved in presets and scenes: **new items only at the end**.

### Quick Pot
The control you'd most want to change live, without opening the block: Defretter **Mix**, Monofy **Mode**.
(Whether a list can be the Quick Pot is still to be confirmed on the device.)

### Behaviour
- Every change is smooth: no zipper noise, no clicks. Gains and mixes are smoothed; a switch (list, toggle, bypass)
  crossfades over about 20 ms.
- The block snaps to its saved settings when loaded (no fade-in from the defaults).
- Bypass (`lv2:enabled`) crossfades and is exactly the input once finished. Reset (`kx:Reset`) clears all state.
- No latency unless the effect needs it.
- Mono blocks must behave identically as the two copies the Anagram runs on a stereo signal.

### Description (`getDescription()`)
One to four sentences, in this order: **what it does**, **where it goes** in the chain (if it matters), **caveats**.
Plain words, no marketing. Example (Monofy): "Decides what happens to a stereo signal at the end of the chain: … Place
it last, before the Output. Summing can thin out or cancel wide stereo effects …"

## 3. Block images

Generated, never hand-drawn: `python3 common/tools/make_block_images.py` draws the shared frame and calls the block's
`tools/block_art.py` for its picture. The frame follows Darkglass's `BLOCK-IMAGES.md` (geometry, drop shadow, OFF
darkening by 69 %).

**The Precision frame** (Rule since common 0.4.0, chosen by Anthony on 22 December 2026 from five directions): each
block looks like a precisely machined, anodised aluminium pedal with a dark glass display. It is modelled and lit in 3D
with Blender (`tools/precision_frame.py`), so light, shadow and glow are real rather than drawn. Only the body colour,
the knobs and the picture on the display change from block to block.

| Element | Standard |
|---|---|
| Enclosure | Anodised aluminium in the block's own **body colour** (`BODY`), finely blasted, lit from the top left, with a bare-metal chamfer all round. A colour that no other ABassonic block uses: Defretter deep teal (27, 95, 114), Monofy violet (95, 58, 124) |
| Display | Dark glass with a polished bezel, across the top. It holds the block's picture |
| Picture | One simple motif that explains the block at a glance (Defretter: one string rings, straight over the solid frets and swelling as they fade away; Monofy: the routing from the L/R inputs to the L/R outputs). Line work, no photos, no text other than single letters (L, R). Few lines: it has to read at 200 px |
| Colours of the picture | Each has one meaning. **Amber** (`kit.AMBER`): the block at work, or a signal it has made. **Cyan** (`kit.CYAN`): the left channel. **Red** (`kit.RED`): the right channel, as on audio leads. **Grey** (`kit.GREY`): guides, anything that isn't a signal (still strings, frets, letters). OFF: everything unlit, in greys that stay just visible |
| Knobs | 1 to 4 (3 is the norm), under the display: black knurled skirt, turned aluminium cap, black pointer, scale dots all round (300°). A list parameter is a **selector** with one dot per position, 24° apart, centred at the top (six run from 10 to 2 o'clock). They show the parameters the block is known by, at their **default** settings (Monofy's Mode at the pictured mode), labelled in upper case in **Barlow Medium**, 31 px at 800. Defretter: SENS, DEPTH, MIX; Monofy: MODE, WIDTH, LEVEL |
| Name | The block name, **Barlow Medium** 80 px at 800, bottom left |
| LED | Amber, bottom right: lit when ON, unlit when OFF |
| Vendor | `ABASSONIC`, **Barlow Medium** 20 px, widely spaced, above the display |
| Variants | A picture can follow a setting (Monofy's Mode): one variant per value (`VARIANTS`), the fixed images use the variant that best stands for the block (`STATIC_VARIANT`; Monofy: Mono Sum). Showing the variants on the device needs Darkglass's block-image styling, which so far drives pictures from meters (output ports) only; see the Open decisions |

### Accessibility (Rule since common 0.4.0)

About 1 man in 12 and 1 woman in 200 is colour-blind, so a block image has to work without relying on hue alone.

- **Colours that carry meaning must stay distinct for everyone**: normal vision, protanopia, deuteranopia and
  tritanopia. Any two signals in a picture differ by at least **15** (CIEDE2000), and each has at least **3:1** contrast
  against the glass (WCAG 2.1, 1.4.11). The art file lists them (`SIGNALS`), and `make_block_images.py` measures them on
  the finished images, at 800 px **and at the 200 px the Anagram shows**, where thin lines come out dimmer. It stops if
  a pair fails (`tools/colour_vision.py`), and `--check` measures the saved images the same way.
- **Colour is never the only clue**: position, a letter (L, R) or brightness says the same thing.
- **ON and OFF differ in brightness**, not only in colour.
- The 15 is our own choice, there being no standard for it: on these thin glowing lines it is where two colours stop
  looking like shades of each other. Don't lower it to get a picture through; change the colours. That is why red is as
  deep as it is: a lighter one scored 14.6 against amber with deuteranopia.

**The pedal frame** (common 0.3): the drawn pedal with corner screws that came before, used when an art file defines
`BODY` without a `STYLE`. Kept so that a block's images don't change until it moves to Precision; no new block uses it.

**The legacy frame** (common 0.1 and 0.2): a flat dark panel (`#1E2025`, border `#3E424A`), the name at the top in
Barlow SemiBold 104 px and a caption at the bottom. Still drawn for an art file without `BODY`, so a block's images
don't change until it moves to Precision; no new block uses it.

## 4. Desktop UI (VST3/CLAP testing only)

Optional: a block may ship a desktop UI for DAW testing (Defretter does; Monofy uses the DAW's generic controls).
The Anagram build never includes it. When a block has one, it follows Defretter's `PluginUI.cpp`:

| Role | Colour |
|---|---|
| Background | `#1E2025` (30, 32, 37) |
| Panel | `#26292F` (38, 41, 47) |
| Border | `#3E424A` (62, 66, 74) |
| Text | `#ECEEF2` (236, 238, 242); dim `#969CA8` (150, 156, 168); hint `#AAAFBA` (170, 175, 186) |
| Knob track | `#464A54` (70, 74, 84) |
| Accent / "on" | amber `#FFB02E` (255, 176, 46); dim `#786446` (120, 100, 70) |
| Error | `#FF7864` (255, 120, 100) |

Barlow Medium for body text, SemiBold for headings, embedded in the binary (`embed_file()` from `cmake/ABassonic.cmake`);
desktop downloads include `OFL-Barlow.txt`. Knobs: drag or scroll, Shift for fine, double-click for default; tooltips;
window scaling 75–200 %.

## 5. Engineering conventions

- DPF, pinned in `cmake/ABassonic.cmake` (one pin for every block).
- DSP in a framework-free header (`src/<Block>DSP.hpp`) with dependency-free unit tests: happy path and edge cases
  (NaN/Inf, extreme settings, 8–192 kHz, block sizes, reset, bypass, in-place buffers), also built with `-ffast-math`
  and on arm64. NaN/Inf checks use bit tests that survive `-ffast-math` (see Defretter's `FloatChecks.hpp`).
- Post-build TTL patches and the Darkglass validator on every release that touches parameters or metadata. Darkglass
  requires plugins to pass it without errors (`REQUIREMENTS.md`, `VALIDATING.md`). `tools/validate-lv2.sh` runs the
  latest validator with the extensions in place; it points out the known `lv2_validate` errors that aren't ours to
  fix: six in KXStudio's extension files (any plugin), and one for free blocks, whose `licns:uri
  <urn:darkglass:pablito>` (as Darkglass's docs and DPF write it) doesn't fit the range Darkglass's own `license.ttl`
  declares (Darkglass's example plugin gets it too). The authoritative run is inside the
  darkglass-anagram Docker container, on the Anagram build.
- Releases: semantic versioning, 0.x until the block ships, version in one place (`CMakeLists.txt`), a CHANGELOG
  entry, the version first in the commit message, versioned download names, an annotated tag. See
  `templates/RELEASING.md`.
- Every change goes through a pull request reviewed by CodeRabbit, merged with a merge commit. Nothing is pushed
  straight to `main`.
- Australian English in documentation, code comments and user-facing text (colour, behaviour, licence, centre,
  -ise). Code identifiers, APIs, file names, proper names and quoted text keep their own spelling.

## Open decisions

- **A block image that follows a setting** (Monofy's Mode): Darkglass's `STYLING.md` (KosmOS 1.14) can only drive a
  picture on the block image from a meter (an output port) so far, not from a setting. Being tried on Monofy with an
  output port that mirrors Mode, to be confirmed on a device. Asking Darkglass whether settings will be
  supported.

- **Custom settings-screen styling** (`dg-custom-styling`): whether to give our blocks a branded settings background
  and controls, or keep the Anagram's standard look.
- **Greying out controls that do nothing in the current mode** (Darkglass's `control-port-state-update` extension,
  "inactive" state; e.g. Monofy's Width and Swap L/R outside Stereo). Wanted, but DPF doesn't support the extension
  yet (checked on DPF `develop`, 2026-12-05): needs DPF support first.
