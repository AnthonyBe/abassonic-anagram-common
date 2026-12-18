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

**The pedal frame** (Rule since common 0.3.0, chosen by Anthony on 18 December 2026): each block looks like a clean,
refined guitar pedal, in the spirit of the Darkglass, Dirty Boys Audio and Box of Rules blocks on the Marketplace.
Every block has the same enclosure, knobs, window, LED and type; only the body colour, the knobs and the picture in
the window change from block to block.

| Element | Standard |
|---|---|
| Enclosure | The block's own **body colour** (`BODY`), with a top-to-bottom shade, a soft sheen from the top left, brushed-metal lines, a bevelled edge and four corner screws. A colour that no other ABassonic block uses: Defretter deep teal (33, 77, 92), Monofy plum (87, 51, 92) |
| Knobs | 1 to 4 (3 is the norm), along the top: black knurled skirt, aluminium cap, white pointer, scale dots. A list parameter is a **selector** with a tick for each position. They show the parameters the block is known by, at their **default** settings, labelled in upper case, **Barlow SemiBold** 26 px at 800, letter-spaced 3, `#E1E4EB` (225, 228, 235). Defretter: SENS, DEPTH, MIX; Monofy: MODE, WIDTH, LEVEL |
| Window | A recessed panel in a darker shade of the body colour, holding the block's picture |
| Picture | One simple motif in the window that explains the block at a glance (Defretter: frets fading into a fretless board, with the "mwah" wave; Monofy: the current Mode's routing from the L/R inputs to the L/R outputs). Line work, no photos, no text other than single letters (L, R). Main lines `#BEC4CE` (190, 196, 206); secondary `#787E8A` (120, 126, 138) |
| Display | The part of the picture that shows the effect "working": **amber `#FFB02E` (255, 176, 46) with a soft glow when ON**, grey `#707278` (112, 114, 120) when OFF. Draw it with `kit.display_line()` |
| LED | Amber, under the window: lit when ON, unlit when OFF |
| Name | The block name, **Barlow SemiBold** 96 px at 800, `#ECEEF2` (236, 238, 242), centred under the LED, engraved |
| Vendor | `ABASSONIC`, **Barlow Medium** 26 px, letter-spaced 9, `#969CA8` (150, 156, 168), under the name |
| Variants | A picture can follow a setting (Monofy's Mode): one variant per value (`VARIANTS`), the fixed images use the variant that best stands for the block (`STATIC_VARIANT`; Monofy: Mono Sum). Showing the variants on the device needs Darkglass's block-image styling, which so far drives pictures from meters (output ports) only; see the Open decisions |

**The legacy frame** (common 0.1 and 0.2): a flat dark panel (`#1E2025`, border `#3E424A`), the name at the top in
Barlow SemiBold 104 px and a caption at the bottom. Still drawn for an art file without `BODY`, so a block's images
don't change until it moves to the pedal frame; no new block uses it.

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
