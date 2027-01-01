# Changelog

All notable changes to abassonic-anagram-common. Versions follow [semantic versioning](https://semver.org/).

## 0.9.0 - 2027-01-01

Dependabot keeps the GitHub Actions and the logo tool's packages up to date, so that nobody has to remember to.

### Added
- `.github/dependabot.yml`: once a month, a pull request for the GitHub Actions, here and in `templates/`, and one for the
  packages in `requirements-logo.txt`. A new version has to be 7 days old. `requirements-images.txt` (Blender) is left out.
- `templates/dependabot.yml`: the same for the actions of a block.

### Changed
- "PR description" skips Dependabot's pull requests, here and in `templates/`.
- `RELEASING.md` and `CLAUDE.md`, here and in `templates/`: how to merge Dependabot's pull requests. They aren't releases.

### For the blocks
- To adopt it: move `common/` to v0.9.0, copy `templates/dependabot.yml` to `.github/` and `templates/pr-description.yml` to
  `.github/workflows/`, and add what `templates/RELEASING.md` and `templates/CLAUDE.md` say about Dependabot to the block's own
  files. A release of the block. Builds and images don't change.

## 0.8.0 - 2027-01-01

GitHub checks the workflows for security mistakes, here and in every block.

### Added
- "Workflow security" in `checks.yml`, here and in `templates/`: runs [zizmor](https://docs.zizmor.sh/) on the workflows. Here
  it also checks the ones in `templates/`.

### Changed
- No checkout keeps its Git credentials for the steps after it, which don't need them.

### For the blocks
- To adopt it: move `common/` to v0.8.0, copy the two `templates/*.yml` files to `.github/workflows/` again, and update
  step 1 of the block's `RELEASING.md` from the template. Then add "Workflow security" to the required checks of the
  block's `main` ruleset, if it has one. A release of the block. Builds and images don't change.

## 0.7.0 - 2026-12-29

Memory checks for every block, and pinned actions and packages, from a security review of the three Anagram repos.

### Added
- `tools/check.py` also runs a block's tests with AddressSanitizer and UBSan, which stop at the first memory mistake or
  undefined behaviour they find. A compiler without them (Visual Studio, for example) shows `SKIP` in the summary; on GitHub the
  check has to run, or it fails.

### Changed
- The GitHub Actions, here and in `templates/`, are pinned to an exact commit instead of a tag that can be moved.
- `requirements-logo.txt` and `requirements-images.txt` name exact versions. Neither is used to build a block.

### For the blocks
- To adopt it: move `common/` to v0.7.0, and copy the two `templates/*.yml` files to `.github/workflows/` again, and update
  step 1 of the block's `RELEASING.md` from the template. A release of the block. Builds and images don't change.

## 0.6.0 - 2026-12-23

One standard for every pull request, with the parts a machine can check run by GitHub.

### Added
- `tools/check.py`: one command that builds and tests a block (also with `-ffast-math`), builds its LV2 bundle, and checks
  that the version is the same everywhere. It ends with a summary to paste into the pull request. In this repo it runs the
  tests and the version check.
- `tools/check_pr.py`: checks that a pull request's title has the right version, and that every section and checklist item
  of its template is completed.
- Templates for a block: `templates/pull_request_template.md`, and the GitHub workflows that run the two tools,
  `templates/checks.yml` and `templates/pr-description.yml`. This repo now uses its own versions of them.
- Test `abassonic_check_tools`.

### Changed
- `RELEASING.md` and `CLAUDE.md`, here and in `templates/`: the steps use the new tools, and a new sub-agent reviews every
  change before CodeRabbit does.
- The merge commit's message is the pull request's title and description (a setting on GitHub, see `RELEASING.md`).

### For the blocks
- To adopt it: move `common/` to v0.6.0, copy `templates/pull_request_template.md` to `.github/` and the two `templates/*.yml` files
  to `.github/workflows/`, and update `RELEASING.md` and `CLAUDE.md` from the templates. A release of the block. Builds and
  images don't change.

## 0.5.0 - 2026-12-23

The ABassonic logo, chosen by Anthony.

### Added
- `logo/`: the name and the A symbol, each for dark and for light backgrounds, as SVG and PNG with a transparent
  background. The name and logo are **not** under this repo's ISC licence (`logo/README.md`).
- `tools/make_logo.py` draws those files from Barlow and a handful of numbers; `--check` says whether the ones in the
  repo still match. It needs `requirements-logo.txt`; using the logo or building a block doesn't.
- `DESIGN.md`: how to use the logo (which file on which background, clear space, smallest size, what never to do).
- Test `abassonic_logo`: the files themselves (outlines only, transparent, the brand's colours), the colour check on every
  background allowed, and the tool drawing the same files again. Without `requirements-logo.txt` that last part is left
  out and `ctest` reports the test as skipped.

### For the blocks
- Nothing to do: no build script, image or rule for the blocks has changed. A block can stay on v0.4.0 and pick this up
  the next time it moves its pin.

## 0.4.0 - 2026-12-22

New block-image style: the Precision frame, chosen by Anthony from five 3D-rendered directions. Accessibility becomes a
design rule that the image tool enforces. The edge cases held over from 0.3.0 are fixed.

### Added
- The **Precision frame** (`STYLE = "precision"` in a block's art file, `tools/precision_frame.py`): an anodised aluminium
  pedal with a dark glass display, modelled and lit in 3D with Blender. The block draws what the display shows with
  `kit.line()`, `kit.dot()` and `kit.letter()`, in amber, cyan, red and grey, each with one meaning.
- **Colour check** (`tools/colour_vision.py`): the colours that carry meaning (`SIGNALS` in the art file) are measured on
  the finished images, at 800 px and at the device's 200 px (every variant included), with normal vision and with
  protanopia, deuteranopia and tritanopia. The tool stops without writing
  anything if two are too close or one is hard to see against the glass.
- `--check`: draws the images again and says whether the ones in the repo still match, without writing. For rendered
  images it allows a few levels of difference, because Blender's denoiser never gives the very same bytes twice, and it
  runs the colour check on the saved images as well.
- `--draft`: a quick, rough render to try a picture out, written to `build-draft/` so that it can't end up in a build.
- `requirements-images.txt`: Blender's Python module (pinned), OpenEXR and Pillow. Only for making Precision images.
- `DESIGN.md`: the Precision frame's standards, and the accessibility rule.
- Tests: `abassonic_colour_vision` and `abassonic_precision_frame` (skipped where Blender isn't installed).

### Fixed
Edge cases when a run of the image tool is interrupted ([#5](https://github.com/AnthonyBe/abassonic-anagram-common/issues/5)):
- An image is never missing from its place while it is replaced: its previous version is copied aside, not moved.
- Ctrl-C right after a previous version is put aside no longer leaves a file behind.
- Ctrl-C while a rollback warning is written no longer stops the rollback.

### Unchanged
- Art files without a `STYLE` get the pedal or legacy frame, pixel for pixel, and still only need Pillow.

### For the blocks
- To adopt the Precision frame: move `common/` to v0.4.0, rewrite `tools/block_art.py` with `STYLE`, `SIGNALS` and
  `draw(kit, on)`, regenerate the images. A release of the block.

## 0.3.0 - 2026-12-18

New block-image style: the pedal frame, chosen by Anthony after looking at the Darkglass, Dirty Boys Audio and Box of
Rules blocks on the Anagram Marketplace.

### Added
- `tools/make_block_images.py`: the **pedal frame**, used when the block's art file defines `BODY`. It draws a
  pedal-style enclosure in the block's colour (shaded, brushed metal, bevel, corner screws), a row of 1 to 4 knobs or
  selectors with their labels (`KNOBS`), a recessed window for the block's picture (`kit.WINDOW`), an amber LED that is
  lit when ON, the block name and the ABASSONIC line. Pillow only, as before.
- Variants, for a picture that follows a setting: `VARIANTS`, `STATIC_VARIANT` (the variant used for the fixed
  images), `knobs(variant)` and `draw(kit, img, on, variant)`. With `SPRITE_BOX` as well, the tool writes
  `images/anagram-block-sprite.png`, the strip of frames that Darkglass's block-image styling lays over the block
  (each variant ON, then each variant OFF), and `images/anagram-block-frames.png`, the fixed ON and OFF images side by
  side, which the styling needs as the block's background. Their layout is still to be confirmed on a device.
- `kit.text()`: letter-spaced, engraved text for a block's picture.
- The tool draws and checks every image first and only then writes them, all together (each to a temporary file,
  then put in place), so a failure part-way leaves the previous images as they were. This matters most for the
  background and sprite strips, which must match each other. If putting one file in place fails, the ones already
  replaced are put back; one that can't be put back keeps its previous version beside it (`.previous`), with a
  warning saying where. Warnings can never stop a rollback or hide the error that caused it. A previous
  version is only deleted once every image is in place, so a failure or Ctrl-C at any point can't lose an image.
- The pedal frame's names (`KNOBS`, `knobs`, `VARIANTS`, `STATIC_VARIANT`, `SPRITE_BOX`) are reserved in art files:
  a legacy art file (no `BODY`) that defines one is stopped with a message. Neither block's art uses them. The images keep their permissions (new ones get the usual ones), and failing to delete a
  strip left over from art that no longer has variants only warns (from CodeRabbit's reviews).
- The art file is compiled from its source every time, never from Python's bytecode cache, which could load a
  stale version of a file edited twice within a second (from CodeRabbit's review).
- The art file is checked before drawing: body colour, knobs and selectors, variants and `SPRITE_BOX` must make sense,
  or the tool stops with a message saying what is wrong.
- Australian English for documentation, code comments and user-facing text: a rule in `CLAUDE.md`,
  `templates/CLAUDE.md` and `DESIGN.md` (engineering conventions).
- `DESIGN.md`: the pedal frame's standards (enclosure, knobs, window, picture, display, LED, name, vendor, variants),
  and an open decision on pictures that follow a setting.

### Changed
- `kit.display_line()` takes widths that aren't whole numbers.
- `README.md`: current version 0.3.0.

### Unchanged
- Art files without `BODY` get the legacy frame, pixel for pixel: Defretter's and Monofy's current images come out
  identical.

### For the blocks
- To adopt the pedal frame: move `common/` to v0.3.0, rewrite `tools/block_art.py` with `BODY`, `KNOBS` and a `draw()`
  that draws inside `kit.WINDOW` (`CAPTION` is no longer used), regenerate the images. A release of the block.

## 0.2.0 - 2026-12-18

The instrument becomes optional, following Darkglass's `CATEGORIES.md` of 17 December 2026: a plugin without
`dg:betterSuitedFor` is treated as suited to all instruments.

### Changed
- `abassonic_anagram_lv2_extras()` and `cmake/AddAnagramMetadata.cmake`: `INSTRUMENT` is optional. Left out, no
  `dg:betterSuitedFor` is written. When given it must be `bass` or `guitar` (the only values Darkglass allows); anything
  else fails the build, including CMake's false-like values (`OFF`, `FALSE`, `0`, `NOTFOUND`, empty), which could
  otherwise be mistaken for "no instrument" (from CodeRabbit's review). Only leaving `INSTRUMENT` out means all
  instruments. Blocks that pass `INSTRUMENT bass` build exactly as before.
- New `cmake/InstrumentArg.cmake`: the build function's `INSTRUMENT` check, kept separate so it can be tested. It reads
  the raw arguments, so `INSTRUMENT` with no value fails on CMake 3.14 too, which has no `KEYWORDS_MISSING_VALUES`,
  and `INSTRUMENT` given twice fails instead of one of the values being picked silently (from CodeRabbit's reviews).
- `DESIGN.md`: `dg:bass` for blocks made for bass (Defretter); no instrument for blocks just as useful on any
  instrument (Monofy).

### Fixed
- `AddAnagramMetadata.cmake` kept an existing `dg:betterSuitedFor` line, so an incremental build where DPF didn't
  regenerate the TTL could keep an old instrument after `INSTRUMENT` changed. It now replaces or removes the line.

### Tests
- `tests/test_ttl_patch.cmake`: 49 checks (18 new): no instrument, guitar, switching instrument and dropping it on an
  already patched file, and `drums`, `Bass`, `OFF`, `FALSE`, `0`, `NOTFOUND` and an empty value failing without
  touching the file. The build function's own check was tested by configuring Monofy with `INSTRUMENT OFF`, `0`,
  `drums`, a missing value (all fail with a message), `guitar` and no instrument (both configure).
- New `tests/test_instrument_arg.cmake` (14 checks), also run by the blocks' ctest: bass, guitar, left out; `OFF`,
  `FALSE`, `0`, `NOTFOUND`, `drums`, `Bass`, no value, an empty value, a keyword in place of the value and a repeated
  `INSTRUMENT` all fail. Its scratch files go in a temporary folder that is removed afterwards.
  Both test files also pass under CMake 3.14.4, the oldest version the blocks support.

## 0.1.3 - 2026-12-17

Catches up with Darkglass's Plugin-Dev-Setup documentation of 15–16 December 2026 (validation requirement,
`VALIDATING.md`, KosmOS 1.21 categories) and records the free/paid decision per block.

### Fixed
- `tools/validate-lv2.sh` silently kept using an old validator: `git pull --ff-only` can't move a shallow clone to a
  newer commit, and the failure was ignored. It now fetches the latest commit of each repo every run, stops on
  failure, and prints the validator version it ran.
- `tools/validate-lv2.sh` now sets up the folders the validator's new `lv2_validate` syntax check reads the extension
  definitions from (`$WORKDIR/darkglass-anagram/target/usr/lib/lv2`, as in the Docker toolchain); inside the
  container it uses the toolchain's own. Without this every Darkglass property showed up as an error.

### Added
- `tools/validate-lv2.sh` checks for `lv2_validate` and `sord_validate`, and ends with a note on whether the syntax
  errors are only known ones or include real ones. Known: six in KXStudio's extension files (any plugin), and one for
  free plugins, whose `licns:uri <urn:darkglass:pablito>` (as Darkglass's LICENSING.md and DPF write it) doesn't fit
  the range Darkglass's own `license.ttl` gives `licns:uri` (Darkglass's example plugin gets it too). An error only
  counts as known when its reason, subject, predicate and object all match one of these exactly.
- `tools/validate-lv2.sh` (from CodeRabbit's reviews): passes on the validator's own exit status (e.g. 127 when
  `PYTHON` doesn't exist) instead of always succeeding; each run works in its own temporary folder with its own fresh
  copy of the validator and extensions (about 2 seconds), so runs can't mix up results or clash while updating, and
  there is no shared copy or lock to go stale; Ctrl-C and other signals still clean up; covers the
  darkglass-anagram-debug toolchain.

### Changed
- `DESIGN.md`:
  - Category: a Darkglass category together with an LV2 class, with the KosmOS 1.21 names (Defretter: *EQs, Filters
    & Dynamics › Filter*; Monofy: *Loaders & Utilities › Utility*).
  - Free or paid, per block: paid blocks use `DISTRHO_PLUGIN_IS_COMMERCIAL 1` and a proprietary licence, free blocks
    `0` and ISC. **Defretter is paid, Monofy is free.**
  - Copy protection: Darkglass's libnickel for every block, which DPF adds by itself in the Anagram build.
  - Parameter names: at most 16 characters (Anagram limit).
  - Engineering: passing Darkglass's validator without errors is a Darkglass requirement.
  - Open decisions: greying out controls that do nothing in the current mode, pending DPF support for Darkglass's
    `control-port-state-update` extension.
- `README.md`: validator needs.

## 0.1.2 - 2026-12-14

Process only: every change to ABassonic's repos now goes through a pull request. No build or tool changes.

### Changed
- `RELEASING.md`, `templates/RELEASING.md`, `CLAUDE.md`, `templates/CLAUDE.md`: work on a `release/vX.Y.Z` branch,
  open a PR into `main`, answer CodeRabbit's review, merge with **Create a merge commit** (squash and rebase rewrite
  commits, which would break tags and the blocks' `common/` pins), then tag the PR's last commit. A common-repo PR
  is merged before the block PRs that move their pin to it.
- `DESIGN.md`: the engineering conventions include the PR rule.
- `RELEASING.md`, `CLAUDE.md`: CodeRabbit's review of this repo is started with an `@coderabbitai review` comment
  on the PR (it doesn't start by itself on a repo with fewer than 10 stars).
- `RELEASING.md`, `templates/RELEASING.md` (from CodeRabbit's review): the checks are repeated on the PR's final
  commit after review fixes; the template mentions the `@coderabbitai review` trigger; the tag command is given with
  the final commit's hash once the review is finished, and again if more fixes follow.

## 0.1.1 - 2026-12-14

### Changed
- `DESIGN.md`: the standard Level range is decided: **−24 to +12 dB, default 0.0 dB**, for every block (was an open
  decision). Monofy already uses it; Defretter moves to it in 0.8.0. The reasoning is in the guide.

## 0.1.0 - 2026-12-14

First version, gathered from Defretter 0.7.3 and Monofy 0.1.1.

### Added
- `cmake/ABassonic.cmake`: `abassonic_use_dpf()` (one DPF pin for every block, the commit both blocks already used),
  `abassonic_anagram_lv2_extras()` (block images into the bundle, Quick Pot, Darkglass category and instrument,
  decimal ranges), `abassonic_add_common_tests()`, and `embed_file()` for desktop UI fonts.
- `cmake/AddQuickPot.cmake`, `cmake/AddAnagramMetadata.cmake` (Monofy's version, which accepts the scale points of
  list parameters), `cmake/EmbedFile.cmake`, `cmake/toolchains/mingw-w64-x86_64.cmake` (Windows VST3 from Linux).
- `tools/make_block_images.py`: the shared block-image frame; each block describes only its picture in
  `tools/block_art.py`. Gives pixel-identical images to the blocks' previous generators.
- `tools/validate-lv2.sh` and `tools/run-validator.py`: run Darkglass's `lv2-anagram-validate` with the Darkglass
  and KXStudio extensions, including on older lilv Python bindings.
- `fonts/`: Barlow Medium and SemiBold, SIL Open Font License.
- `DESIGN.md`: the ABassonic design language. `templates/RELEASING.md`, `templates/CLAUDE.md` for new blocks.

### Tests
- `tests/test_ttl_patch.cmake` (31 checks) and `tests/test_block_images.py` (12 checks), run by ctest.
