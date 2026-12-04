#!/usr/bin/env python3
"""
check_license.py — substantiates the licensing findings in 01-report/REVIEW.md
by locating the operative clauses in the shipped license text, with line numbers.

Nothing here is interpretation. It only reports what the text says and where.
Matching is done over the whole document (the licence is hard-wrapped at ~76
columns, so naive line-by-line matching misses clauses that straddle a wrap).
"""
import sys
import re

LIC = sys.argv[1] if len(sys.argv) > 1 else "04-evidence/LICENSE.Manina-Research-1.0.txt"

CHECKS = [
    ("licence identity",                              r"MANINA RESEARCH LICENSE AGREEMENT"),
    ("rights holder",                                 r"Copyright \(c\) 2026 ([^\n]+)"),
    ("grant limited to non-commercial research",      r"solely for Non-Commercial Research Use"),
    ("outputs are inside the licence",                r'"Outputs" means any predictions, coordinates'),
    ("derivatives include quantised variants",        r"quantized\s+variant"),
    ("commercial use requires a paid licence",        r"Commercial use requires a separate written"),
    ("no use of outputs to train competing models",   r"No Commercial Training, Distillation, or Competing Products"),
    ("relicensing under a permissive licence forbidden", r"may not relicense the Model\s+Materials"),
    ("termination is automatic on breach",            r"terminate automatically"),
    ("governing law",                                 r"laws of the\s+State of ([^,]+)"),
    ("apache-2.0 base-model carve-out",               r"THIRD-PARTY BASE MODEL NOTICE"),
]


def main():
    text = open(LIC, encoding="utf-8").read()
    lines = text.splitlines()
    print("=" * 78)
    print("LICENCE CLAUSE CHECK —", LIC)
    print("=" * 78)
    print(f"file length: {len(lines)} lines\n")

    missing = 0
    for label, pat in CHECKS:
        m = re.search(pat, text, re.S)
        if not m:
            missing += 1
            print(f"[MISS ] --   {label}")
            continue
        line_no = text[:m.start()].count("\n") + 1
        snippet = " ".join(text[m.start():m.end()].split())
        extra = ""
        if m.groups() and m.group(1):
            extra = "  -> " + " ".join(m.group(1).split())
        print(f"[FOUND] L{line_no:<4} {label}{extra}")
        print(f"        | {snippet[:120]}")

    print()
    print("=" * 78)
    print("WHAT THIS MEANS FOR REUSE")
    print("=" * 78)
    print("  personal study / academic paper / red-teaming : permitted (S2)")
    print("  product, internal tooling, hosted API         : NOT permitted without a paid licence (S3.1)")
    print("  quantise and redistribute under MIT/Apache    : NOT permitted (S4(c) + 'quantized variant')")
    print("  use its coordinates to train your own model   : restricted (S3.2)")
    print()
    print(f"clauses not found: {missing}")
    return 0 if missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
