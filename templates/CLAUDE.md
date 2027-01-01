# Notes for Claude

<!-- Template from abassonic-anagram-common/templates/CLAUDE.md: replace <Block> / <block> and add block-specific notes. -->

- Every delivered change is a versioned release. Follow `RELEASING.md` every time: bump `VERSION` in
  `CMakeLists.txt`, add a `CHANGELOG.md` entry, put the version first in the commit message, version the
  download file names, and give Anthony the exact `git tag` / `git push origin --tags` command
  (sessions here cannot push tags).
- Dependabot's pull requests are the exception to the rules here: no version, changelog entry, review or tag. Anthony merges
  them when the checks pass. See "Dependabot" in `RELEASING.md`.
- **Every change goes through a pull request.** Work on a `release/vX.Y.Z` branch, push it, open a PR into `main`,
  and address CodeRabbit's review there (fix on the branch, or reply why not). Never push to `main`. Anthony merges
  with "Create a merge commit" (never squash or rebase) and then tags the PR's last commit.
- Before asking for CodeRabbit's review, have a new sub-agent review the whole diff. Give it the diff and `RELEASING.md`,
  not your own reasoning. Gather all fixes before asking CodeRabbit: it gives about one review an hour.
- Complete the pull request template with real output from `python3 common/tools/check.py`. Tick only what was done, say what wasn't
  tested, and never lower a limit or skip a test to make a check pass.
- Parameter order, LV2 symbols and the order of list items are part of saved presets, scenes and DAW projects.
  Changing them is a breaking change (see `RELEASING.md`). New list items go at the end.
- Shared build scripts, tools, fonts and the design rules live in the `common/` submodule
  (`AnthonyBe/abassonic-anagram-common`). Follow `common/DESIGN.md`. A fix to a shared piece goes into the common
  repo (its own release), then into each block by moving the submodule pin (a release of the block).
- The Anagram LV2 build never includes a plugin UI.
- Anthony works on Windows 11 in `E:\dev\anagram-<block>` and builds for the Anagram in the
  `darkglass-anagram` Docker container, where the project is mounted at `/root/source`.
- **Australian English** in all documentation, code comments and user-facing text (colour, behaviour, licence as the
  noun, centre, -ise endings, analyse, labelled, artefact, grey). Names that aren't ours stay as they are: code
  identifiers and APIs (DPF's `Color`, `doap:license`), file names (`license.ttl`, `LICENSE`), proper names (SIL Open
  Font License) and quoted text.
- Block images: `python3 common/tools/make_block_images.py` (needs `common/requirements-images.txt`). Colours that carry
  meaning must pass its colour-blindness check: change the colours if it fails, never the limits.
