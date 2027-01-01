# Releasing abassonic-anagram-common

Every change that is delivered is a release, except Dependabot's pull requests (see the end). The blocks pin this repo by commit (git submodule), so a release here
changes nothing in a block until that block moves its pin, which is a release of the block.

## Version numbers

Semantic versioning, `MAJOR.MINOR.PATCH`, in the `VERSION` file (the only place).

- **0.x** while the blocks are pre-release.
- **MINOR**: new helpers, tools or design rules, and anything a block has to adapt to (a renamed function or option,
  a moved file, a new DPF pin).
- **PATCH**: fixes and wording that need nothing from the blocks.

## Checklist

1. Make and test the change: `python3 tools/check.py` runs all the tests and checks the version numbers.
   It needs Pillow, and for the whole logo test `pip install -r requirements-logo.txt`. The Precision frame test also needs
   Blender (`requirements-images.txt`). The summary names any test that was skipped, and still says PASS. Run that one
   before releasing a change to `tools/precision_frame.py` or `tools/make_block_images.py`.
   The GitHub Actions (here and in `templates/`) are pinned to a commit, with the version in a comment, and the Python
   packages to a version. Dependabot keeps them up to date (see below), except `requirements-images.txt`: another version
   of Blender can change the block images, so move those on purpose, and run the Precision frame test.
   GitHub also runs "Workflow security" (zizmor) on the workflows here and in `templates/`.
   It fails on an action that isn't pinned, text from a pull request in a script, or a checkout that leaves out
   `persist-credentials`. It uses the workflow and settings from the pull request itself, so look closely at any change
   to a workflow, a `zizmor.yml` or `.github/.gitignore`, at any `zizmor: ignore` comment, and at any checkout that says
   `persist-credentials: true`.
2. Check each block against the change with the block's `common/` pointing at the new commit: build the LV2, run
   `common/tools/validate-lv2.sh`, and run `python3 common/tools/make_block_images.py --check`. The output must be unchanged unless the change is meant to alter it.
3. Bump `VERSION`, and the "Current version" line in `README.md`.
4. Add an entry at the top of `CHANGELOG.md`: version, date, what changed, and what a block must do to adopt it.
5. Commit on a branch named `release/vX.Y.Z`, with the version first in the commit message (e.g.
   `v0.2.0: <summary>`). **Never push to `main` directly**: push the branch and open a pull request into `main`,
   titled like the commit. Complete every section of the template, with the
   real summary from `python3 tools/check.py` under Testing. GitHub checks the description and runs the same command.
6. Start CodeRabbit's review by commenting `@coderabbitai review` on the PR: this repo is public, so CodeRabbit
   reviews it line by line, but it doesn't start by itself on a repo with fewer than 10 stars. Comment again after
   pushing fixes for a fresh review. Answer every comment: fix it with more commits on the same branch, or reply
   on the PR why not. After the last fix, repeat the checks from steps 1 and 2 that the fixes could affect (this
   repo's tests, and each block checked against the PR's final commit), before it is merged.
   Before that, have a new sub-agent that didn't write the change review the whole diff, and fix or answer what it
   finds. Finish your own checks and fixes first: CodeRabbit gives about one review an hour, and every later push needs
   another. Tick the review items in the description only when they are true. The "PR description" check sees a tick,
   not whether the review happened, so confirm that before merging. It also uses the workflows, tools and template
   from the pull request itself, so look closely at any change to those.
7. Anthony merges the PR with **Create a merge commit**. Not squash or rebase: both rewrite the commits, which
   breaks the tag and the blocks' `common/` pins that point at them.
   The merge commit's message is the pull request's title and description. After the last edit to them, wait for the "PR
   description" check to pass again, and read the message GitHub shows before confirming the merge.
   The message needs one setting per repo on GitHub:
   Settings, General, Pull Requests, "Allow merge commits", default message "Pull request title and description".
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

## Dependabot

Once a month Dependabot opens a pull request with new versions of the GitHub Actions, and one with new versions of the
Python packages in `requirements-logo.txt`. These are the only changes that aren't a release:

- Merge one with **Create a merge commit** once all the checks pass. "PR description" is skipped, as Dependabot writes its
  own. No version number, changelog entry, CodeRabbit review or tag is needed.
- If a check fails, the new version needs a change here: leave the pull request open and make that change as a release.
- A block isn't affected. It gets the same actions from its own Dependabot, and the next release here includes them in
  `templates/`. When a block copies a workflow from there, keep the block's version of an action if it is newer.

Security updates for the packages can come at any time, in a pull request of their own. They need one setting on GitHub:
Settings, Advanced Security, "Dependabot security updates".
