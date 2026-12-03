#!/bin/bash
# Prove a test bites: break the code on purpose in a copy of the repo and
# watch a test fail.
#
#   tools/bite.sh "what is broken" test_curve.py "PYTHON"
#
# PYTHON is run in the copy with r(path, old, new) defined, which replaces
# the first `old` in `path` with `new` (and fails if `old` is not there):
#
#   tools/bite.sh "pencil skips its last point" test_curve.py \
#     "r('effects/ed_curve.jsfx-inc', 'while (i <= b) (\n    t = abs', 'while (i < b) (\n    t = abs')"
#
# Prints BIT (and the first failures), MISSED, or DID NOT APPLY. A MISSED
# is either a gap in the tests or a sabotage that changed nothing - check
# which before trusting it.

set -u
here=$(cd "$(dirname "$0")/.." && pwd)
copy=$(mktemp -d)
trap 'rm -rf "$copy"' EXIT
cp -r "$here/effects" "$here/tests" "$copy"
cd "$copy" || exit 1
python3 - <<PY || { echo "DID NOT APPLY: $1"; exit 0; }
def r(p, a, b):
    s = open(p).read()
    assert a in s, (p, a)
    open(p, "w").write(s.replace(a, b, 1))
$3
PY
out=$(timeout 900 python3 "tests/$2" 2>&1)
code=$?
if [ $code -eq 124 ]; then
  # a sabotage that makes a test run forever is caught too - but say so
  echo "BIT (timed out): $1"
elif echo "$out" | grep -q "^FAIL"; then
  echo "BIT: $1 -> $(echo "$out" | grep "^FAIL" | head -2 | cut -c1-150 | tr '\n' ' ')"
elif echo "$out" | grep -q "Traceback"; then
  # a sabotage that crashes the suite is caught too - but say so: a crash
  # may mean the sabotage, not the test, did the work
  echo "BIT (crashed): $1 -> $(echo "$out" | grep -E "Error|error" | tail -1 | cut -c1-150)"
else
  echo "MISSED: $1"
fi
