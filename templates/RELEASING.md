# Releasing <Block>

<!-- Template from abassonic-anagram-common/templates/RELEASING.md: replace <Block> / <block> and the test list. -->

Every change that is delivered (a new download, or a change pushed for Anthony to pull) is a release.
No unversioned builds go out.

## Version numbers

Semantic versioning, `MAJOR.MINOR.PATCH`:

- **0.x** while the block is pre-release. **1.0.0** when it first ships to the Anagram.
- Before 1.0.0:
  - **MINOR** (0.4.0 -> 0.5.0): new features, and anything that breaks saved settings
    (parameters added, removed, renamed by symbol or reordered, and items removed from or reordered
    in the Mode or Sum Gain lists; adding a list item at the end is fine).
  - **PATCH** (0.4.0 -> 0.4.1): fixes, wording, tuning tweaks, docs.
- From 1.0.0 on: MAJOR for anything that breaks saved settings, MINOR for features, PATCH for fixes.

The version lives in **one place**: `project(<Block> ... VERSION x.y.z)` in `CMakeLists.txt`.
It flows into the plugin (DAWs and the Anagram report it) and the release file names.

## Checklist

1. Make and test the change: unit tests in `tests/test_<block>_dsp.cpp` (also built with plain
   `-ffast-math`, and on arm64 with Darkglass's flags),
   plus the Anagram LV2 build and Darkglass's `lv2-anagram-validate` when parameters or metadata change.
   Run the validator with `--verbose`, and with Darkglass's `LV2-Extensions` (the `dg-*` bundles) and KXStudio's
   `kx-properties.lv2` installed in the LV2 path, so the Darkglass-specific lines are checked against their
   definitions. `ctest` also runs the common repo's tests (`abassonic_ttl_patch`). `common/tools/validate-lv2.sh` sets up and
   runs the validator.
   Do one clean build from `git ls-files` plus the `common/` submodule (no local DPF) to catch files that were never added to git.
   DPF is pinned in the common repo (`cmake/ABassonic.cmake`). Moving the `common/` submodule to a newer common
   version is its own change, tested like any other.
2. Bump `VERSION` in `CMakeLists.txt`.
3. Add an entry at the top of `CHANGELOG.md`: version, date, and what changed. Mark anything that breaks
   saved settings as **Breaking** and say what the user has to do.
4. Update `README.md` if behaviour, parameters or build steps changed (including the "Current version" line).
5. Commit with the version first in the message, e.g. `v0.5.0: <summary>`, and push to `main`.
6. Tag the commit `vX.Y.Z` (annotated) and push the tag:

   ```powershell
   cd E:\dev\anagram-<block>
   git pull
   git tag -a vX.Y.Z <commit> -m "vX.Y.Z: <summary>"
   git push origin --tags
   ```

   Claude's sessions can push commits but not tags, so Claude hands Anthony this exact command
   (with the real version and commit hash) with every release.
7. Name every download with the version: `<Block>-vX.Y.Z-VST3-windows-x64.zip`, and so on.
