# Releasing abassonic-anagram-common

Every change that is delivered is a release. The blocks pin this repo by commit (git submodule), so a release here
changes nothing in a block until that block moves its pin, which is a release of the block.

## Version numbers

Semantic versioning, `MAJOR.MINOR.PATCH`, in the `VERSION` file (the only place).

- **0.x** while the blocks are pre-release.
- **MINOR**: new helpers, tools or design rules, and anything a block has to adapt to (a renamed function or option,
  a moved file, a new DPF pin).
- **PATCH**: fixes and wording that need nothing from the blocks.

## Checklist

1. Make and test the change: `cmake -S . -B build && cmake --build build && (cd build && ctest)` runs the TTL patch
   tests and the block image tests.
2. Check each block against the change with the block's `common/` pointing at the new commit: build the LV2, run
   `common/tools/validate-lv2.sh`, and run `python3 common/tools/make_block_images.py --check`. The output must be unchanged unless the change is meant to alter it.
3. Bump `VERSION`.
4. Add an entry at the top of `CHANGELOG.md`: version, date, what changed, and what a block must do to adopt it.
5. Commit on a branch named `release/vX.Y.Z`, with the version first in the commit message (e.g.
   `v0.2.0: <summary>`). **Never push to `main` directly**: push the branch and open a pull request into `main`,
   titled like the commit and describing what changed and how the blocks were checked.
6. Start CodeRabbit's review by commenting `@coderabbitai review` on the PR: this repo is public, so CodeRabbit
   reviews it line by line, but it doesn't start by itself on a repo with fewer than 10 stars. Comment again after
   pushing fixes for a fresh review. Answer every comment: fix it with more commits on the same branch, or reply
   on the PR why not. After the last fix, repeat the checks from steps 1 and 2 that the fixes could affect (this
   repo's tests, and each block checked against the PR's final commit), before it is merged.
7. Anthony merges the PR with **Create a merge commit**. Not squash or rebase: both rewrite the commits, which
   breaks the tag and the blocks' `common/` pins that point at them.
8. Tag the PR's last commit `vX.Y.Z` (annotated) and push the tag:

   ```powershell
   cd E:\dev\abassonic-anagram-common
   git pull
   git tag -a vX.Y.Z <commit> -m "vX.Y.Z: <summary>"
   git push origin --tags
   ```

   Claude's sessions can push branches and open PRs, but not tags, so Claude hands Anthony this exact command,
   with the real version and the hash of the PR's final commit, once the review is finished. If more fixes are
   pushed after that, Claude gives the command again with the new hash.
9. Adopt it in each block, as a PR and release of the block: `git -C common checkout vX.Y.Z`, commit the new pin.
   The blocks' PRs that move the pin are merged after this repo's PR.
