#!/usr/bin/env bash
# run_all.sh — run every check in this package and write a single log.
#
#   cd manina-review-2026-12-04
#   bash 05-reproduction/run_all.sh
#
# Expected outcome: all four checks pass ("clauses not found: 0",
# "RESULT: all claims reproduce exactly", "RESULT: PASS").
# The log is then diffed against expected_output.txt. "MATCH" means your
# machine reproduced this review's arithmetic byte-for-byte.
set -u
cd "$(dirname "$0")/.." || exit 1
OUT=05-reproduction/actual_output.txt
: > "$OUT"

for s in verify_screenspot verify_click_logic verify_calibration check_license; do
  echo "################ $s ################" | tee -a "$OUT"
  python3 "05-reproduction/$s.py" 2>&1 | tee -a "$OUT"
  echo | tee -a "$OUT"
done

echo "################ summary ################"
if diff -q 05-reproduction/expected_output.txt "$OUT" >/dev/null 2>&1; then
  echo "MATCH: output is byte-identical to expected_output.txt"
else
  echo "DIFFERS from expected_output.txt (expected only if you edited the scripts)"
  diff 05-reproduction/expected_output.txt "$OUT" | head -20
fi
