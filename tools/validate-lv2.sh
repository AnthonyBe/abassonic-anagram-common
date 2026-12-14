#!/bin/sh
# Runs Darkglass's lv2-anagram-validate on a built bundle, with the Darkglass and KXStudio LV2 extensions loaded so the
# Darkglass-specific properties (dg:quickPot, dg:UtilityBlock, kx:Reset, ...) are checked against their definitions.
#
# Usage:  common/tools/validate-lv2.sh <path/to/Block.lv2> [<workdir>]
#
# Needs: git, python3 with the lilv bindings (Debian/Ubuntu: python3-lilv liblilv-dev). For the validator's binary
# check (it runs the plugin under valgrind) also build its tiny-host once and put it on PATH; without it the validator
# says so and skips that part.
#
# <workdir> (default: ~/.cache/abassonic-validate) holds clones of Plugin-Dev-Setup, Darkglass LV2-Extensions and
# KXStudio LV2-Extensions, and an LV2 folder with those extensions plus the bundle under test.
#
# SPDX-License-Identifier: ISC

set -eu

BUNDLE=${1:?usage: validate-lv2.sh <path/to/Block.lv2> [workdir]}
WORK=${2:-"$HOME/.cache/abassonic-validate"}
HERE=$(cd "$(dirname "$0")" && pwd)

[ -d "$BUNDLE" ] || { echo "no such bundle: $BUNDLE" >&2; exit 2; }
BUNDLE=$(cd "$BUNDLE" && pwd)
mkdir -p "$WORK"

fetch() { # url dir
  if [ -d "$WORK/$2/.git" ]; then git -C "$WORK/$2" pull -q --ff-only || true
  else git clone -q --depth 1 "$1" "$WORK/$2"; fi
}
fetch https://github.com/Darkglass-Electronics/Plugin-Dev-Setup plugin-dev-setup
fetch https://github.com/Darkglass-Electronics/LV2-Extensions dg-ext
fetch https://github.com/KXStudio/LV2-Extensions kx-ext

LV2DIR="$WORK/lv2"
rm -rf "$LV2DIR" && mkdir -p "$LV2DIR"
cp -r "$WORK"/dg-ext/dg-*.lv2 "$WORK/kx-ext/kx-properties.lv2" "$LV2DIR/"
cp -r "$BUNDLE" "$LV2DIR/"

# run-validator.py makes older distro lilv bindings (Ubuntu 24.04's python3-lilv) work with the validator.
# PYTHON: a python3 that has the lilv bindings (default: python3)
LV2_PATH="$LV2DIR:${LV2_PATH:-/usr/lib/lv2}" \
  "${PYTHON:-python3}" "$HERE/run-validator.py" "$WORK/plugin-dev-setup/lv2-validation/lv2-anagram-validate" \
  --verbose "$LV2DIR/$(basename "$BUNDLE")"
