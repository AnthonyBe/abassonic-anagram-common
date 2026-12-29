#!/usr/bin/env python3
"""Runs the checks for a block, or for this repo, and prints a summary to paste into the pull request.

    python3 common/tools/check.py       # in a block
    python3 tools/check.py              # in abassonic-anagram-common

Run it from the repo's root. It builds in a temporary folder with this computer's own compiler, and checks:

- the build gives no compiler warnings (blocks: with -Wall -Wextra; Visual Studio: its default ones), and all tests pass,
  for a block also with -ffast-math (Visual Studio: /fp:fast);
- AddressSanitizer and UBSan find no memory mistake or undefined behaviour while the tests run (blocks only). A
  compiler that doesn't have both skips this, and the summary says so. On GitHub it must run;
- the Anagram LV2 bundle builds (blocks only);
- the version is the same in CMakeLists.txt (or VERSION), CHANGELOG.md and README.md.

It can't run Darkglass's validator, an arm64 build or a real Anagram. RELEASING.md says when those are needed.

SPDX-License-Identifier: ISC
"""

import os
import re
import subprocess
import sys
import tempfile

# A file and line first, as GCC, Clang and Visual Studio write it. DPF (in _deps) isn't ours to fix.
WARNING = re.compile(r"^(?!.*[/\\]_deps[/\\]).+?(?::\d+(?::\d+)?|\(\d+(?:,\d+)?\)) ?: warning\b|^cl\b.*\bwarning D\d+",
                     re.MULTILINE)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def find(pattern, text):
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1) if match else "not found"


def read_versions(root):
    """Finds the version everywhere it is written. The first one is where it is set."""
    version_file = os.path.join(root, "VERSION")
    if os.path.exists(version_file):
        versions = {"VERSION": read(version_file).strip()}
    else:
        cmake = read(os.path.join(root, "CMakeLists.txt"))
        versions = {"CMakeLists.txt": find(r"^project\([^)]*?\bVERSION\s+(\d+\.\d+\.\d+)", cmake)}
    versions["CHANGELOG.md"] = find(r"^## (\d\S*)", read(os.path.join(root, "CHANGELOG.md")))
    versions["README.md"] = find(r"^Current version: \**([^\s*]+)", read(os.path.join(root, "README.md")))
    return versions


def check_versions(root):
    versions = read_versions(root)
    if len(set(versions.values())) == 1 and "not found" not in versions.values():
        return True, next(iter(versions.values())) + " everywhere"
    return False, ", ".join(f"{name}: {version}" for name, version in versions.items())


def run(command, cwd=None):
    """Runs a command and shows its output. Returns whether it worked, and the output."""
    print("\n$ " + " ".join(command), flush=True)
    result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace")
    print(result.stdout, flush=True)
    return result.returncode == 0, result.stdout


def build(folder, options, test):
    """Builds in a new folder and runs the tests. Returns whether it all worked, and a line about it."""
    output = ""
    for command in (["cmake", "-S", ".", "-B", folder, "-DCMAKE_BUILD_TYPE=Release", *options],
                    ["cmake", "--build", folder, "--config", "Release"]):
        ok, text = run(command)
        output += text
        if not ok:
            return False, "'" + " ".join(command[:2]) + "' failed"
    warnings = len(WARNING.findall(output))
    if warnings:
        return False, f"{warnings} compiler warning(s)"
    if not test:
        return True, "built, no warnings"
    ok, text = run(["ctest", "-C", "Release", "--output-on-failure"], cwd=folder)
    if "No tests were found" in text or not re.search(r"^\d+% tests passed", text, re.MULTILINE):
        return False, "no tests ran"
    detail = find(r"^(\d+% tests passed.*)$", text)
    skipped = re.findall(r"^\s*\d+ - (\S+) \(Skipped\)", text, re.MULTILINE)
    return ok, detail + (f"; skipped: {', '.join(skipped)}" if skipped else "")


def uses_visual_studio(folder):
    """Asks CMake which compiler it picks on this computer, with an empty project."""
    os.makedirs(folder)
    with open(os.path.join(folder, "CMakeLists.txt"), "w", encoding="utf-8") as f:
        f.write("cmake_minimum_required(VERSION 3.14...3.31)\nproject(compiler CXX)\n")
    return "CXX compiler identification is MSVC" in run(["cmake", "-S", folder, "-B", os.path.join(folder, "build")])[1]


# The first mistake found stops the test, so ctest reports it as failed. "undefined" leaves out a float too big for an
# int, so that is named. The last flag also checks the index of a std::vector or std::array (GCC's library only).
SANITISERS = ("-fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -fno-omit-frame-pointer "
              "-D_GLIBCXX_ASSERTIONS")
NO_SANITISERS = "this compiler has no AddressSanitizer and UBSan"


def has_sanitisers(folder):
    """Builds and runs an empty program with the sanitisers: some compilers accept the flags but lack the libraries."""
    os.makedirs(folder)
    with open(os.path.join(folder, "CMakeLists.txt"), "w", encoding="utf-8") as f:
        f.write("cmake_minimum_required(VERSION 3.14...3.31)\nproject(sanitisers CXX)\nadd_executable(empty empty.cpp)\n"
                "add_custom_command(TARGET empty POST_BUILD COMMAND empty)\n")
    with open(os.path.join(folder, "empty.cpp"), "w", encoding="utf-8") as f:
        f.write("int main() { return 0; }\n")
    built = os.path.join(folder, "build")
    return (run(["cmake", "-S", folder, "-B", built, f"-DCMAKE_CXX_FLAGS={SANITISERS}"])[0]
            and run(["cmake", "--build", built])[0])


def check_memory(folder, options, visual_studio):
    """Runs a block's tests with the sanitisers. Without them it is skipped (None), but on GitHub that is a failure."""
    if visual_studio or not has_sanitisers(os.path.join(folder, "compiler")):
        return (False if os.environ.get("GITHUB_ACTIONS") == "true" else None), NO_SANITISERS
    return build(os.path.join(folder, "tests"), [*options, f"-DCMAKE_CXX_FLAGS=-Wall -Wextra {SANITISERS}"], test=True)


def summarise(results):
    """Prints the summary. Returns the exit status: a skipped check (None) is shown, but isn't a failure."""
    print("\n--- Paste into the pull request's Testing section ---")
    for name, (ok, detail) in results.items():
        print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return 1 if any(ok is False for ok, _ in results.values()) else 0


def main():
    results = {}
    with tempfile.TemporaryDirectory() as temp:
        if os.path.exists("VERSION"):
            results["Tests"] = build(os.path.join(temp, "tests"), [], test=True)
        else:
            block = find(r"^project\(\s*(\w+)", read("CMakeLists.txt")).upper()
            tests = [f"-D{block}_BUILD_LV2=OFF", f"-D{block}_BUILD_TESTS=ON"]
            # These replace CMake's own default flags, which for Visual Studio include /EHsc.
            visual_studio = uses_visual_studio(os.path.join(temp, "compiler"))
            if visual_studio:
                normal, fast, name = "/EHsc", "/EHsc /fp:fast", "/fp:fast"
            else:
                normal, fast, name = "-Wall -Wextra", "-Wall -Wextra -ffast-math", "-ffast-math"
            results["Tests"] = build(os.path.join(temp, "tests"), [*tests, f"-DCMAKE_CXX_FLAGS={normal}"], test=True)
            results[f"Tests with {name}"] = build(os.path.join(temp, "fast"), [*tests, f"-DCMAKE_CXX_FLAGS={fast}"],
                                                  test=True)
            results["Tests with memory checks"] = check_memory(os.path.join(temp, "memory"), tests, visual_studio)
            results["Anagram LV2 build (native)"] = build(os.path.join(temp, "lv2"),
                                                         [f"-DCMAKE_CXX_FLAGS={normal}"], test=False)
    results["Versions"] = check_versions(".")

    return summarise(results)


if __name__ == "__main__":
    sys.exit(main())
