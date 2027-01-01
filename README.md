# abassonic-anagram-common

Shared build scripts, tools, fonts and design rules for **ABassonic**'s Darkglass Anagram blocks:
[Defretter](https://github.com/AnthonyBe/anagram-defretter) and [Monofy](https://github.com/AnthonyBe/anagram-monofy).

Current version: **0.9.0** (see [CHANGELOG.md](CHANGELOG.md))

| Path | What it is |
|---|---|
| [`DESIGN.md`](DESIGN.md) | The ABassonic design language: naming, parameter conventions, block images, desktop UI |
| `cmake/ABassonic.cmake` | What a block's `CMakeLists.txt` includes: DPF pin, Anagram bundle extras, common tests, font embedding |
| `cmake/AddQuickPot.cmake` | Post-build: marks a port as the Anagram Quick Pot (`dg:quickPot`) |
| `cmake/AddAnagramMetadata.cmake` | Post-build: Darkglass block category, `dg:betterSuitedFor`, decimal ranges |
| `cmake/EmbedFile.cmake` | Embeds a file (a font) into a C++ header |
| `cmake/InstrumentArg.cmake` | Checks the optional `INSTRUMENT` (bass or guitar) of `abassonic_anagram_lv2_extras()` |
| `cmake/toolchains/mingw-w64-x86_64.cmake` | Cross-builds the Windows VST3 on Linux |
| `tools/make_block_images.py` | Draws a block's 200×200 ON/OFF images and 800×800 Marketplace image, and the frame strip of a picture that follows a setting; `--check` compares them with the ones in the repo |
| `tools/precision_frame.py` | The Precision frame: the 3D model, light and rendering (Blender) |
| `tools/colour_vision.py` | Checks that a picture's colours stay distinct with every kind of colour blindness |
| [`logo/`](logo/README.md) | The ABassonic logo: the name and the A symbol, for dark and light backgrounds, SVG and PNG. Not under the ISC licence |
| `tools/make_logo.py` | Draws the files in `logo/`; `--check` says whether they still match (needs `requirements-logo.txt`) |
| `requirements-images.txt` | What making Precision images needs (Blender as a Python module); building a block doesn't |
| `tools/check.py` | Runs a block's checks, memory checks included (or this repo's), and prints a summary for the pull request |
| `tools/check_pr.py` | Checks a pull request's title and description against the repo's template |
| `tools/validate-lv2.sh` | Runs Darkglass's `lv2-anagram-validate` with all the extensions it needs |
| `fonts/` | Barlow Medium and SemiBold (SIL Open Font License, `OFL-Barlow.txt`) |
| `templates/` | For a new block: `RELEASING.md`, `CLAUDE.md`, the pull request template, the GitHub checks and Dependabot's settings |
| `tests/` | Tests for the TTL patches and the tools |

## How a block uses it

Each block has this repo as a **git submodule** in `common/`, pinned to one commit, so a change here never reaches
a block by surprise. Because `common/` sits inside the block's folder, the Anagram Docker container sees it with no
extra mounts.

Clone a block with its submodule:

```powershell
git clone --recurse-submodules https://github.com/AnthonyBe/anagram-monofy
```

In an existing clone, after a `git pull` that moved the pin (the block's CHANGELOG says so):

```powershell
git submodule update --init
```

In the block's `CMakeLists.txt`:

```cmake
if(NOT EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/common/cmake/ABassonic.cmake")
    message(FATAL_ERROR "common/ is empty: run  git submodule update --init")
endif()
include(common/cmake/ABassonic.cmake)

abassonic_use_dpf(LOCAL_DIR "${MYBLOCK_DPF_DIR}")    # fetches DPF at the shared pin unless a local checkout is given
dpf_add_plugin(MyBlock TARGETS lv2 vst3 FILES_DSP PluginDSP.cpp)

abassonic_anagram_lv2_extras(MyBlock                  # only when building the lv2 target
    QUICK_POT  mix
    CATEGORY   dg:FilterBlock
    INSTRUMENT bass)                                  # or guitar; leave out for a block suited to all instruments

# with the block's tests:
enable_testing()
abassonic_add_common_tests()
```

Block images, from the block's root:

```sh
pip install -r common/requirements-images.txt      # once: about 430 MB, needs Python 3.13
python3 common/tools/make_block_images.py --draft  # quick and rough, into build-draft/
python3 common/tools/make_block_images.py          # reads tools/block_art.py, writes images/ (a few minutes)
python3 common/tools/make_block_images.py --check  # writes nothing: do the images still match the art?
```

`tools/block_art.py` defines `STYLE = "precision"`, `TITLE`, the body colour `BODY`, the `KNOBS`, the colours that carry
meaning (`SIGNALS`) and `draw(kit, on)` for the picture on the display (see `DESIGN.md`); optionally `VARIANTS` for a
picture that follows a setting. Art files without a `STYLE` still get the pedal or legacy frame, which only need Pillow.
See the docstring at the top of `make_block_images.py` and the blocks' own `block_art.py` for examples. The images are
kept in the block's repo, so building a block never needs Blender.

Validator (Linux or the Anagram container; needs `python3-lilv`, `lv2-dev` and `sordi`). It always fetches the latest
Darkglass validator and extensions, and says which version it ran:

```sh
common/tools/validate-lv2.sh build-anagram/bin/MyBlock.lv2
```

## Moving a block to a new version of this repo

```powershell
cd E:\dev\anagram-<block>\common
git fetch --tags
git checkout vX.Y.Z
cd ..
git add common
```

then rebuild, test and release the block as its `RELEASING.md` says.

## Tests

```sh
cmake -S . -B build && cmake --build build && (cd build && ctest)
```

Runs `tests/test_ttl_patch.cmake` (the post-build patches on a sample TTL, including list ports and the cases that
must fail the build) and `tests/test_block_images.py` (sizes, transparency, ON/OFF colours, the OFF darkening, the LED, variants and their frame strip, art files that must be rejected),
and `tests/test_logo.py` (the logo files and their colours, and drawing them again). Drawing the
logo again needs `pip install -r requirements-logo.txt`; without it, `ctest` reports `abassonic_logo` as skipped, after
checking the files as they are.

## Licence

ISC, with two exceptions: the Barlow fonts are under the SIL Open Font License (`fonts/OFL-Barlow.txt`), and the
**ABassonic name and logo** (`logo/`) are not licensed at all: all rights reserved, see `logo/README.md`.
