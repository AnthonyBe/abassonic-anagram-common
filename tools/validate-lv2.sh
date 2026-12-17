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
# <workdir> (default: ~/.cache/abassonic-validate) holds up-to-date copies of Plugin-Dev-Setup, Darkglass
# LV2-Extensions and KXStudio LV2-Extensions, and the LV2 folders the validator reads.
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

# Always the latest version of each repo. A shallow clone can't "git pull --ff-only" to a newer commit, so fetch the
# tip and move to it; any failure stops the script instead of silently validating with an old copy.
update() { # url dir
  if [ -d "$WORK/$2/.git" ]; then
    git -C "$WORK/$2" fetch -q --depth 1 origin HEAD
    git -C "$WORK/$2" reset -q --hard FETCH_HEAD
  else
    rm -rf "${WORK:?}/$2"
    git clone -q --depth 1 "$1" "$WORK/$2"
  fi
}
update https://github.com/Darkglass-Electronics/Plugin-Dev-Setup plugin-dev-setup
update https://github.com/Darkglass-Electronics/LV2-Extensions dg-ext
update https://github.com/KXStudio/LV2-Extensions kx-ext

echo "validator: Plugin-Dev-Setup $(git -C "$WORK/plugin-dev-setup" log -1 --format='%h (%cd)' --date=short)," \
     "LV2-Extensions $(git -C "$WORK/dg-ext" log -1 --format='%h (%cd)' --date=short)"

# the bundle under test, with the extensions lilv needs to resolve its properties
LV2DIR="$WORK/lv2"
rm -rf "$LV2DIR" && mkdir -p "$LV2DIR"
cp -r "$WORK"/dg-ext/dg-*.lv2 "$WORK"/kx-ext/kx-*.lv2 "$LV2DIR/"
cp -r "$BUNDLE" "$LV2DIR/"

# The validator takes the extension definitions from $WORKDIR/darkglass-anagram/target/usr/lib/lv2 (or
# $WORKDIR/target/usr/lib/lv2 without a ~/.bashrc), i.e. the Docker toolchain, or from /usr/lib/lv2 when there is no
# $WORKDIR. Outside the container, build that layout from the cloned extensions.
if [ -n "${WORKDIR:-}" ] && [ -d "$WORKDIR/darkglass-anagram" ]; then
  echo "extensions: from the darkglass-anagram toolchain ($WORKDIR)"
else
  SYSROOT="$WORK/sysroot"
  rm -rf "$SYSROOT"
  for t in darkglass-anagram/target target; do
    mkdir -p "$SYSROOT/$t/usr/lib/lv2"
    cp -r "$WORK"/dg-ext/dg-*.lv2 "$WORK"/kx-ext/kx-*.lv2 "$SYSROOT/$t/usr/lib/lv2/"
  done
  WORKDIR="$SYSROOT"
  export WORKDIR
  echo "extensions: from the cloned LV2-Extensions ($SYSROOT)"
fi

# run-validator.py makes older distro lilv bindings (Ubuntu 24.04's python3-lilv) work with the validator.
OUT="$WORK/last-run.txt"
LV2_PATH="$LV2DIR:${LV2_PATH:-/usr/lib/lv2}" \
  "${PYTHON:-python3}" "$HERE/run-validator.py" "$WORK/plugin-dev-setup/lv2-validation/lv2-anagram-validate" \
  --verbose "$LV2DIR/$(basename "$BUNDLE")" 2>&1 | tee "$OUT"

# Known noise from lv2_validate, whatever plugin is being validated (the validator's exit code is always 0, so read
# its output):
#  - KXStudio's own extension files give doap:maintainer/developer as a web address instead of a foaf:Person (6 errors)
#  - a free plugin lists the Anagram device key as  licns:uri <urn:darkglass:pablito>,  exactly as Darkglass's
#    LICENSING.md and DPF do it, but Darkglass's license.ttl declares licns:uri's range as lv2:PluginBase (1 error;
#    Darkglass's own example filter plugin gets it too)
total=$(grep -c '^error:' "$OUT" || true)
known=$(awk '/^error:/ {e=1; next} e && /kxstudio\.sf\.net|kx\.studio|urn:darkglass:pablito/ {n++; e=0} END {print n+0}' "$OUT")
echo
if [ "$total" -gt 0 ] && [ "$total" -eq "$known" ]; then
  echo "note: all $total lv2_validate errors above are known ones in KXStudio's and Darkglass's extension files," \
       "not in $(basename "$BUNDLE")."
elif [ "$total" -gt 0 ]; then
  echo "note: $total lv2_validate errors, $known of them known ones in KXStudio's and Darkglass's extension files;" \
       "the rest need fixing."
fi
