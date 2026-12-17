#!/bin/sh
# Runs Darkglass's lv2-anagram-validate on a built bundle, always with the latest validator and with the Darkglass and
# KXStudio LV2 extensions in place, so the Darkglass-specific properties (dg:quickPot, dg:UtilityBlock, kx:Reset, ...)
# are checked against their definitions.
#
# Usage:  common/tools/validate-lv2.sh <path/to/Block.lv2> [<workdir>]
#
# Needs: git, python3 with the lilv bindings and the LV2/sord tools (Debian/Ubuntu: python3-lilv liblilv-dev lv2-dev
# sordi). For the validator's binary check (it runs the plugin under valgrind) also build its tiny-host once and put
# it on PATH; without it the validator says so and skips that part. PYTHON: a python3 with lilv (default: python3).
#
# <workdir> (default: ~/.cache/abassonic-validate) is where each run makes its own temporary folder, with fresh copies
# of Plugin-Dev-Setup, Darkglass LV2-Extensions and KXStudio LV2-Extensions and the LV2 folders the validator reads.
# The folder is removed when the run ends.
#
# Inside Darkglass's darkglass-anagram Docker container ($WORKDIR/darkglass-anagram exists) the validator reads the
# extension definitions from the toolchain itself, as Darkglass intends; elsewhere this script lays out the same
# folders from the cloned extensions.
#
# SPDX-License-Identifier: ISC

set -eu

BUNDLE=${1:?usage: validate-lv2.sh <path/to/Block.lv2> [workdir]}
WORK=${2:-"$HOME/.cache/abassonic-validate"}
HERE=$(cd "$(dirname "$0")" && pwd)

[ -d "$BUNDLE" ] || { echo "no such bundle: $BUNDLE" >&2; exit 2; }
BUNDLE=$(cd "$BUNDLE" && pwd)
mkdir -p "$WORK"

for tool in git lv2_validate sord_validate; do
  command -v "$tool" >/dev/null 2>&1 || { echo "validate-lv2.sh: '$tool' not found (see the Needs: line at the top)" >&2; exit 2; }
done

# Each run works in its own temporary folder and fetches its own fresh copy of the validator and the extensions
# (shallow clones, about 2 seconds and 7 MB). So it always uses the latest versions, nothing is shared between runs
# that could get mixed up or locked, and a failed fetch stops the run instead of leaving an old copy in use.
RUN=$(mktemp -d "$WORK/run.XXXXXX")
trap 'rm -rf "$RUN"' EXIT
trap 'exit 129' HUP   # dash runs no EXIT trap for an unhandled signal: exit through it instead
trap 'exit 130' INT
trap 'exit 143' TERM

fetch() { # url dir
  git clone -q --depth 1 "$1" "$RUN/$2"
}
fetch https://github.com/Darkglass-Electronics/Plugin-Dev-Setup plugin-dev-setup
fetch https://github.com/Darkglass-Electronics/LV2-Extensions dg-ext
fetch https://github.com/KXStudio/LV2-Extensions kx-ext

echo "validator: Plugin-Dev-Setup $(git -C "$RUN/plugin-dev-setup" log -1 --format='%h (%cd)' --date=short)," \
     "LV2-Extensions $(git -C "$RUN/dg-ext" log -1 --format='%h (%cd)' --date=short)"

# the bundle under test, with the extensions lilv needs to resolve its properties
LV2DIR="$RUN/lv2"
mkdir -p "$LV2DIR"
cp -r "$RUN"/dg-ext/dg-*.lv2 "$RUN"/kx-ext/kx-*.lv2 "$LV2DIR/"
cp -r "$BUNDLE" "$LV2DIR/"

# The validator takes the extension definitions from $WORKDIR/darkglass-anagram[-debug]/target/usr/lib/lv2 (or
# $WORKDIR/target/usr/lib/lv2 without a ~/.bashrc), i.e. the Docker toolchain, or from /usr/lib/lv2 when there is no
# $WORKDIR. Outside the container, build that layout from the cloned extensions.
if [ -n "${WORKDIR:-}" ] && { [ -d "$WORKDIR/darkglass-anagram" ] || [ -d "$WORKDIR/darkglass-anagram-debug" ]; }; then
  echo "extensions: from the darkglass-anagram toolchain ($WORKDIR)"
else
  SYSROOT="$RUN/sysroot"
  for t in darkglass-anagram/target darkglass-anagram-debug/target target; do
    mkdir -p "$SYSROOT/$t/usr/lib/lv2"
    cp -r "$RUN"/dg-ext/dg-*.lv2 "$RUN"/kx-ext/kx-*.lv2 "$SYSROOT/$t/usr/lib/lv2/"
  done
  WORKDIR="$SYSROOT"
  export WORKDIR
  echo "extensions: from the cloned LV2-Extensions ($SYSROOT)"
fi

# run-validator.py makes older distro lilv bindings (Ubuntu 24.04's python3-lilv) work with the validator.
# Not piped through tee: the validator's own exit status must reach the caller (e.g. 127 if PYTHON doesn't exist).
OUT="$RUN/validator-output.txt"
rc=0
LV2_PATH="$LV2DIR:${LV2_PATH:-/usr/lib/lv2}" \
  "${PYTHON:-python3}" "$HERE/run-validator.py" "$RUN/plugin-dev-setup/lv2-validation/lv2-anagram-validate" \
  --verbose "$LV2DIR/$(basename "$BUNDLE")" >"$OUT" 2>&1 || rc=$?
cat "$OUT"
if [ "$rc" -ne 0 ]; then
  echo "validate-lv2.sh: the validator did not run to completion (exit status $rc)" >&2
  exit "$rc"
fi

# Known noise from lv2_validate, whatever plugin is being validated. The validator always exits 0, so its output is
# read. Each lv2_validate error is "error: <reason>" followed by subject, predicate and object lines; an error counts as
# known only if all of these match exactly:
#  - KXStudio's own extension files give doap:maintainer/developer as a web address instead of a foaf:Person
#    (6 errors): reason "Object not in range <foaf:Person>", subject one of KXStudio's three extensions.
#  - A free plugin lists the Anagram device key as  licns:uri <urn:darkglass:pablito>,  exactly as Darkglass's
#    LICENSING.md and DPF do it, but Darkglass's license.ttl gives licns:uri the range lv2:PluginBase (1 error;
#    Darkglass's own example filter plugin gets it too): reason "Object not in range <lv2:PluginBase>", predicate
#    licns:uri, object exactly urn:darkglass:pablito.
total=$(grep -c '^error:' "$OUT" || true)
known=$(awk '
  function trim(x) { sub(/^[ \t]+/, "", x); sub(/[ \t]+$/, "", x); return x }
  function classify() {
    if (reason == "Object not in range <http://xmlns.com/foaf/0.1/Person>" &&
        (subj == "http://kxstudio.sf.net/ns/lv2ext/props" || subj == "http://kxstudio.sf.net/ns/lv2ext/programs" ||
         subj == "http://kx.studio/ns/lv2ext/control-input-port-change-request") &&
        (pred == "http://usefulinc.com/ns/doap#maintainer" || pred == "http://usefulinc.com/ns/doap#developer"))
      n++
    else if (reason == "Object not in range <http://lv2plug.in/ns/lv2core#PluginBase>" &&
             pred == "http://www.darkglass.com/lv2/ns/lv2ext/license#uri" && obj == "urn:darkglass:pablito")
      n++
  }
  /^error:/ { reason = trim(substr($0, 7)); got = 0; inblock = 1; next }
  inblock && trim($0) != "" {
    got++
    if (got == 1) subj = trim($0); else if (got == 2) pred = trim($0); else { obj = trim($0); classify(); inblock = 0 }
  }
  END { print n + 0 }' "$OUT")
echo
if [ "$total" -gt 0 ] && [ "$total" -eq "$known" ]; then
  echo "note: all $total lv2_validate errors above are known ones in KXStudio's and Darkglass's extension files," \
       "not in $(basename "$BUNDLE")."
elif [ "$total" -gt 0 ]; then
  echo "note: $total lv2_validate errors, $known of them known ones in KXStudio's and Darkglass's extension files;" \
       "the rest need fixing."
fi
