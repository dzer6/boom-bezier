#!/bin/bash
# Rules for src/ that no compiler checks (docs/STYLE.md): libm:: instead of the machine's float maths, vector maths with the operators
# of V3 (source-maths.py), folders that use each other one way only (source-layers.py).
# usage: tests/source.sh [SRC_DIR]   (exit 0 = clean; prints every place)
here=$(cd "$(dirname "$0")/.." && pwd); src=${1:-$here/src}; bad=0
[ -f "$src/main.rt" ] || { echo "no sources in $src"; exit 2; }
# (sqrt is exact, so it is the same on every machine)
grep -rnE '\.(powf|powi|sin|cos|sin_cos|tan|asin|acos|atan|atan2|exp|exp_m1|ln|ln_1p|log|log2|log10|hypot|cbrt|sinh|cosh|tanh)\(' \
  "$src" --include='*.rt' | grep -v '^[^:]*/libm.rt:' && bad=1
"$here/tests/source-maths.py" "$src" || bad=1
"$here/tests/source-layers.py" "$src" || bad=1
[ $bad = 0 ] && echo "source: clean"
exit $bad
