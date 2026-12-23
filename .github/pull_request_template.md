<!--
Title: "vX.Y.Z: summary", with the version this pull request releases.

The pull request is merged with a merge commit, and this title and description become its message on main.
See RELEASING.md for the whole process.
Keep every heading and list item, and delete the comments. The "PR description" check fails while something is missing.

Lists: tick an item only if you did it. If it doesn't apply, leave it unticked and add "N/A: reason" to the end of it.
Don't reword or delete items. Every list except the last can be replaced as a whole with "N/A: reason".
-->

## Description

<!-- What was wrong or missing, what this does about it, and what someone using it will notice. -->

## Changes made

<!-- One bullet per change: name the file or function, what changed and why. -->

## Shared repo standards

<!-- A change here reaches every block that moves its pin. -->

- [ ] Every block was checked against this commit: its LV2 build, the validator and `make_block_images.py --check`
- [ ] The blocks' TTL and images come out the same, or this change is meant to alter them
- [ ] `CHANGELOG.md` says what a block must do to adopt this
- [ ] Anthony agreed to any new or changed rule in `DESIGN.md`
- [ ] The colour-blindness limits are unchanged
- [ ] `templates/` matches this repo's own process

## Testing

<!-- Paste the real summary from `python3 tools/check.py`, plus anything else you ran. Say what was NOT tested. -->

```text
```

## Breaking changes

<!-- What a block must change to keep working, or "None". -->

## Related issues

<!-- "Closes #123", "Part of #123", or "None". -->

## Checklist

- [ ] The version is bumped, `CHANGELOG.md` has an entry, and `README.md` matches the change
- [ ] I added tests that fail without this change
- [ ] New and existing tests pass, with no new warnings
- [ ] Code that is hard to understand has comments explaining why
- [ ] A new sub-agent that did not write the change reviewed it, and every finding is fixed or answered
- [ ] CodeRabbit reviewed the latest code, and every finding is fixed or answered
- [ ] Changes this depends on are merged
- [ ] No PINs, tokens, passwords or personal data in the code, tests or output above
