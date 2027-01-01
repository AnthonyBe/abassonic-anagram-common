# Releasing <Block>

<!-- Template from abassonic-anagram-common/templates/RELEASING.md: replace <Block> / <block> and the test list. -->

Every change that is delivered (a new download, or a change pushed for Anthony to pull) is a release,
except Dependabot's pull requests (see the end). No unversioned builds go out.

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

1. Make and test the change: `python3 common/tools/check.py` runs the unit tests in `tests/test_<block>_dsp.cpp` (also
   with plain `-ffast-math`, and with AddressSanitizer and UBSan to catch memory mistakes), builds the LV2 bundle and checks the version numbers.
   If the summary says SKIP for the memory checks, this compiler can't run them: GitHub's run must pass them. By hand: the tests on arm64 with
   Darkglass's flags,
   plus the Anagram LV2 build and Darkglass's `lv2-anagram-validate` when parameters or metadata change.
   Run the validator with `--verbose`, and with Darkglass's `LV2-Extensions` (the `dg-*` bundles) and KXStudio's
   `kx-properties.lv2` installed in the LV2 path, so the Darkglass-specific lines are checked against their
   definitions. `ctest` also runs the common repo's tests (`abassonic_ttl_patch`). `common/tools/validate-lv2.sh` sets up and
   runs the validator.
   Do one clean build from `git ls-files` plus the `common/` submodule (no local DPF) to catch files that were never added to git.
   DPF is pinned in the common repo (`cmake/ABassonic.cmake`). Moving the `common/` submodule to a newer common
   version is its own change, tested like any other. The pin must point at a commit on the common repo's `main`:
   the common PR is merged (with a merge commit) before the block's PR.
   GitHub also runs "Workflow security" (zizmor) on the block's workflows.
   It fails on an action that isn't pinned, text from a pull request in a script, or a checkout that leaves out
   `persist-credentials`. It uses the workflow and settings from the pull request itself, so look closely at any change
   to a workflow, a `zizmor.yml` or `.github/.gitignore`, at any `zizmor: ignore` comment, and at any checkout that says
   `persist-credentials: true`.
2. Bump `VERSION` in `CMakeLists.txt`.
3. Add an entry at the top of `CHANGELOG.md`: version, date, and what changed. Mark anything that breaks
   saved settings as **Breaking** and say what the user has to do.
4. Update the "Current version" line in `README.md` for every release, and the rest of it if behaviour, parameters or
   build steps changed.
5. Commit on a branch named `release/vX.Y.Z`, with the version first in the commit message (e.g.
   `v0.5.0: <summary>`). **Never push to `main` directly**: push the branch and open a pull request into `main`,
   titled like the commit. Complete every section of the template, with the
   real summary from `python3 common/tools/check.py` under Testing. GitHub checks the description and runs the same command.
6. Wait for CodeRabbit's review. On a public repo with fewer than 10 stars it doesn't start by itself: comment
   `@coderabbitai review` on the PR after opening it and after pushing fixes. Answer every comment: fix it with more
   commits on the same branch, or reply on the PR why not. (CodeRabbit's free plan gives line-by-line reviews on
   public repos only; on private repos it writes a summary. Review those PRs as carefully yourself.) After the last
   fix, repeat the checks from step 1 that the fixes could affect, on the PR's final commit, before it is merged.
   Before that, have a new sub-agent that didn't write the change review the whole diff, and fix or answer what it
   finds. Finish your own checks and fixes first: CodeRabbit gives about one review an hour, and every later push needs
   another. Tick the review items in the description only when they are true. The "PR description" check sees a tick,
   not whether the review happened, so confirm that before merging. It also uses the workflows, tools and template
   from the pull request itself (and `common/` at the commit it pins), so look closely at any change to those. While the repo is private, leave the CodeRabbit item
   unticked with "N/A: private repo, summary only".
7. Anthony merges the PR with **Create a merge commit**. Not squash or rebase: both rewrite the commits, which breaks
   the tag below and any `common/` submodule pin that points at them.
   The merge commit's message is the pull request's title and description. After the last edit to them, wait for the "PR
   description" check to pass again, and read the message GitHub shows before confirming the merge.
   The message needs one setting per repo on GitHub:
   Settings, General, Pull Requests, "Allow merge commits", default message "Pull request title and description".
8. Tag the PR's last commit `vX.Y.Z` (annotated) and push the tag:

   ```powershell
   cd E:\dev\anagram-<block>
   git pull
   git tag -a vX.Y.Z <commit> -m "vX.Y.Z: <summary>"
   git push origin --tags
   ```

   Claude's sessions can push branches and open PRs, but not tags, so Claude hands Anthony this exact command,
   with the real version and the hash of the PR's final commit, once the review is finished. If more fixes are
   pushed after that, Claude gives the command again with the new hash.
9. Name every download with the version: `<Block>-vX.Y.Z-VST3-windows-x64.zip`, and so on.

## Dependabot

Once a month Dependabot opens a pull request with new versions of the GitHub Actions. This is the only change that isn't a
release, because nothing in the block changes:

- Merge it with **Create a merge commit** once all the checks pass. "PR description" is skipped, as Dependabot writes its
  own. No version number, changelog entry, CodeRabbit review or tag is needed.
- If a check fails, leave the pull request open and make the change that the new version needs as a release. The workflows
  are copies of `common/templates/`, so a change to one is made in the common repo first.
