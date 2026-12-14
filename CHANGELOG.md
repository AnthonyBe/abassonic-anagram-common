# Changelog

All notable changes to abassonic-anagram-common. Versions follow [semantic versioning](https://semver.org/).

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
