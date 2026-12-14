#!/usr/bin/env python3
"""Runs Darkglass's lv2-anagram-validate after making older lilv Python bindings compatible with it.

Usage: run-validator.py <path/to/lv2-anagram-validate> [validator arguments...]   (used by validate-lv2.sh)

Older lilv bindings (e.g. Ubuntu 24.04's python3-lilv) have a lilv.Iter without __iter__, so the validator's
"for x in plugin.get_required_features()" fails. This adds what is missing and leaves newer bindings alone.

SPDX-License-Identifier: ISC
"""

import runpy
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)

try:
    import lilv
except Exception:  # no lilv at all: let the validator report it
    lilv = None

if lilv is not None and hasattr(lilv, "Iter"):
    if not hasattr(lilv.Iter, "__iter__"):
        lilv.Iter.__iter__ = lambda self: self
    if not hasattr(lilv.Iter, "__next__"):
        lilv.Iter.__next__ = lambda self: self.next()

validator = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(validator, run_name="__main__")
