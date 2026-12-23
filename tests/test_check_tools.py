#!/usr/bin/env python3
"""Tests for tools/check.py and tools/check_pr.py (run by ctest as abassonic_check_tools, or by hand). No dependencies.

SPDX-License-Identifier: ISC
"""

import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check as tool  # noqa: E402
from check_pr import find_problems, parse  # noqa: E402

checks = failures = 0


def check(ok, msg):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
        print("    FAIL:", msg)


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


OUTPUT = "```text\n## not a heading\nPASS  Tests\n```"
TITLE = "v1.2.3: summary"

for path in (("templates", "pull_request_template.md"), (".github", "pull_request_template.md")):
    template = read(*path)
    sections = parse(template)
    standards = next(name for name in sections if name.endswith("standards"))
    ticked = {name: s.text.replace("[ ]", "[x]") for name, s in sections.items() if s.boxes}
    last = ticked["Checklist"].split("\n")[-1]
    unticked = last.replace("[x]", "[ ]")
    good = "\n\n".join(f"## {name}\n\n" + ticked.get(name, OUTPUT if name == "Testing" else "Text")
                       for name in sections if name)

    def problems(old="", new="", title=TITLE):
        assert old in good
        return find_problems(title, good.replace(old, new, 1), template, "1.2.3")

    # --- what must pass
    check(problems() == [], f"a complete description passes ({problems()})")
    check(find_problems(TITLE, good.replace("\n", "\r\n"), template, "1.2.3") == [], "Windows line endings pass")
    for old, new, what in (
            (last, unticked + ". N/A: nothing private", "an item with a reason"),
            (last, last + " (checked twice)", "an item with extra detail"),
            (ticked[standards], "N/A: documentation only", "a whole standards list with a reason"),
            (OUTPUT, "~~~\nPASS\n~~~", "a ~~~ block"),
            (OUTPUT, "- Tests:\n  ```\n  PASS\n  ```", "an indented block"),
            (OUTPUT, "````\n```\nPASS\n```\n````", "a block in a block"),
            (OUTPUT, "```\n<!-- log\n```\n<!-- note -->", "a comment mark in the output"),
            ("Text", "```x``` is code. Text", "inline code at the start of a line"),
            ("Text", "Fixed `<!--` in descriptions. Text", "a comment mark in inline code"),
            ("Text", "Fixed ``a `<!--` b`` here. Text", "a comment mark in double backticks"),
            ("Text", "`a` <!-- hidden --> `b` Text", "a comment between inline code"),
            (OUTPUT, "1. ```\n   PASS\n   ```", "a block in a numbered list"),
            (last, unticked + ".\n  N/A: nothing\n  private", "a reason on the next line"),
            (OUTPUT, "Output:\n\n    PASS  Tests\n\n    PASS  Versions", "indented code"),
            (OUTPUT, "Output:\n\n    <!-- from the log -->", "a comment mark in indented code"),
            (OUTPUT, "Output:\n\n    <!-- from the log\n\nText", "an open comment mark in indented code"),
            ("Text", "Text\n\n<!--\n\n    hidden\n-->", "an indented line inside a comment"),
            (last, last + "\n\n    More about this item", "a paragraph inside an item")):
        check(problems(old, new) == [], f"{what} passes ({problems(old, new)})")

    # --- what must fail
    for old, new, expected in (
            ("## Testing", "## Tests", "'Testing' is missing"),
            ("Text", "<!-- hidden -->", "missing or empty"),
            (OUTPUT, "All passed", "real output"),
            (last, unticked, "needs a tick"),
            (last, unticked + ". N/A:", "needs a tick"),
            (last, unticked + ". N/A: reason", "needs a tick"),
            (last, "", "missing this item"),
            (last, "- [x] something else", "missing this item")):
        found = problems(old, new)
        check(len(found) == 1 and expected in found[0], f"{new!r} gives one problem with {expected!r} ({found})")
    for old, new, what in (
            (ticked["Checklist"], "N/A: small change", "the last list can't be skipped"),
            (ticked["Checklist"], "```\n" + ticked["Checklist"] + "\n```", "a list hidden in a code block"),
            (ticked["Checklist"], "\n".join("    " + line for line in ticked["Checklist"].split("\n")), "a list shown as code"),
            (OUTPUT, "- Tests\n\n    All passed", "a paragraph inside an item isn't output"),
            (OUTPUT, "<!--\n\n    PASS\n-->\nAll passed", "indented text inside a comment isn't output"),
            (ticked[standards], "N/A: reason", "the placeholder isn't a reason"),
            ("Text", "`code` <!-- never closed\nText", "a comment that is never closed")):
        check(problems(old, new) != [], what)
    for title in ("v1.2.4: summary", "1.2.3: summary", "v1.2.3 summary", "v1.2.3: ", "docs: summary", ""):
        check(len(problems(title=title)) == 1, f"the title {title!r} fails")
    check(len(find_problems(TITLE, "", template, "1.2.3")) == len(sections) - 1, "an empty description fails")
    check(find_problems(TITLE, template, template, "1.2.3") != [], "the untouched template fails")

# --- versions
with tempfile.TemporaryDirectory() as root:
    def write(name, text):
        with open(os.path.join(root, name), "w", encoding="utf-8") as f:
            f.write(text)

    write("CMakeLists.txt", "cmake_minimum_required(VERSION 3.14.0)\nproject(Block\n    VERSION 0.4.1\n    LANGUAGES CXX)\n")
    write("CHANGELOG.md", "# Changelog\n\n## 0.4.1 - 2026-12-23\n\n## 0.4.0 - 2026-12-22\n")
    write("README.md", "# Block\n\nCurrent version: **0.4.1** (see the changelog)\n")
    check(tool.check_versions(root) == (True, "0.4.1 everywhere"), f"a block's versions agree ({tool.check_versions(root)})")
    write("README.md", "Current version: **0.4.0**\n")
    check(not tool.check_versions(root)[0], "an old version in README.md is caught")
    write("README.md", "Current version: **0.4.1**\n")
    write("CHANGELOG.md", "## Unreleased\n\n## 0.4.1 - 2026-12-23\n")
    check(tool.check_versions(root)[0], "an Unreleased section is skipped")
    write("CHANGELOG.md", "## 0.4.1-beta - 2026-12-24\n\n## 0.4.1 - 2026-12-23\n")
    check(not tool.check_versions(root)[0], "0.4.1-beta isn't 0.4.1")
    write("README.md", "No version here\n")
    check(not tool.check_versions(root)[0], "a missing version is caught")
    write("README.md", "Current version: 0.5.0\n")
    write("VERSION", "0.5.0\n")
    write("CHANGELOG.md", "## 0.5.0 - 2026-12-23\n")
    check(tool.check_versions(root) == (True, "0.5.0 everywhere"), "a VERSION file comes first")

# --- compiler warnings
for text, count in (("/src/a.hpp:12:3: warning: unused variable 'x'", 1),
                    ("/my src/a.hpp:12:3: warning: a folder with a space", 1),
                    ("C:\\src\\a.hpp(12,3): warning C4244: conversion", 1),
                    ("cl : command line warning D9002: ignoring unknown option", 1),
                    ("C:\\b\\_deps\\dpf-src\\x.cpp(1,2): warning C4005: theirs, not ours", 0),
                    ("/tmp/b/_deps/dpf-src/x.cpp:1:2: warning: theirs, not ours", 0),
                    ("-- Built with no warnings: fine", 0)):
    check(len(tool.WARNING.findall(text)) == count, f"{count} warning(s) in {text!r}")

print(f"check tools tests: {checks} checks, {failures} failed")
sys.exit(1 if failures else 0)
