# Notes for Claude

- This repo is shared by all of ABassonic's Anagram blocks (Defretter: `AnthonyBe/anagram-defretter`, Monofy:
  `AnthonyBe/anagram-monofy`), which include it as a git submodule in `common/`. A change here reaches a block only
  when that block moves its submodule pin, as a release of the block.
- Every delivered change is a versioned release: bump `VERSION`, add a `CHANGELOG.md` entry, put the version first in
  the commit message, and give Anthony the exact `git tag` / `git push origin --tags` command (sessions here cannot
  push tags). See `RELEASING.md`.
- Dependabot's pull requests are the exception to the rules here: no version, changelog entry, review or tag. Anthony merges
  them when the checks pass. See "Dependabot" in `RELEASING.md`.
- **Every change goes through a pull request.** Work on a `release/vX.Y.Z` branch, push it, open a PR into `main`,
  and address CodeRabbit's review there (fix on the branch, or reply why not). Never push to `main`. Anthony merges
  with "Create a merge commit" (never squash or rebase) and then tags the PR's last commit.
- Before asking for CodeRabbit's review, have a new sub-agent review the whole diff. Give it the diff and `RELEASING.md`,
  not your own reasoning. Gather all fixes before asking CodeRabbit: it gives about one review an hour.
- Complete the pull request template with real output from `python3 tools/check.py`. Tick only what was done, say what wasn't
  tested, and never lower a limit or skip a test to make a check pass.
- CodeRabbit doesn't review this repo by itself (fewer than 10 stars): after opening a PR, and after pushing fixes,
  comment `@coderabbitai review` on it (Anthony has agreed to this).
- Before releasing, check every block still builds the same: the TTL patches give the same TTL, and
  `python3 common/tools/make_block_images.py --check` passes in each block, unless the change is meant to alter them.
- Accessibility is a design rule: colours that carry meaning in a block image must pass the tool's colour-blindness
  check. Change the colours if it fails, never the limits.
- `DESIGN.md` is the brand guide. Changing a rule there is a decision for Anthony, not a tidy-up.
- **Australian English** in all documentation, code comments and user-facing text (colour, behaviour, licence as the
  noun, centre, -ise endings, analyse, labelled, artefact, grey). Names that aren't ours stay as they are: code
  identifiers and APIs (DPF's `Color`, `doap:license`), file names (`license.ttl`, `LICENSE`), proper names (SIL Open
  Font License) and quoted text.
