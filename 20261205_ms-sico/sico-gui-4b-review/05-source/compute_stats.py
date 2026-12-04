#!/usr/bin/env python3
"""
compute_stats.py — reproduces every derived number in the Sico-GUI-4B review.

The review does not take the paper's headline deltas at face value. This script
recomputes, from the paper's own tables (transcribed into ../06-data/tables/):

  1. Binomial confidence intervals for a single evaluation run on 116 tasks.
  2. Standard errors for a mean of three runs (run noise only).
  3. z-scores for base -> final at each model size.
  4. z-scores for 4B vs 9B and 0.8B vs 2B.
  5. The "format compliance share of gain" decomposition from Table 8.

Run:  python3 compute_stats.py
Deps: standard library only.

Caveat that the review repeats: averaging three runs reduces *run* variance
(temperature, emulator nondeterminism) but NOT task-sampling variance, because
the 116 AndroidWorld tasks are a fixed set. So the three-run z-scores describe
"is this difference bigger than run noise", not "does this generalise to Android".
"""

import csv
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLES = os.path.normpath(os.path.join(HERE, "..", "06-data", "tables"))
N_TASKS = 116
Z95 = 1.959963984540054


def read_csv(name):
    with open(os.path.join(TABLES, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def se_prop(p, n=N_TASKS):
    """Standard error of a proportion, p in [0,1]."""
    return math.sqrt(p * (1.0 - p) / n)


def ci95_single_run(p):
    return Z95 * se_prop(p)


def se_mean_of_k(p, k=3):
    """SE of a k-run mean when the task set is held fixed."""
    return se_prop(p) / math.sqrt(k)


def se_diff(p1, p2, k=1):
    """SE of the difference of two proportions, each a mean of k runs."""
    return math.sqrt(se_mean_of_k(p1, k) ** 2 + se_mean_of_k(p2, k) ** 2)


def rule(title):
    print()
    print(title)
    print("-" * len(title))


def main():
    main_rows = read_csv("table4_main.csv")
    err_rows = {r["model"]: r for r in read_csv("table8_errors.csv")}

    rule("1. Resolution of the benchmark")
    print(f"  tasks                 : {N_TASKS}")
    for p in (0.29, 0.41, 0.54, 0.62):
        print(
            f"  at p={p:.2f}: single-run 95% CI = +/-{ci95_single_run(p)*100:.1f} pts"
            f" | 3-run mean 95% CI = +/-{Z95*se_mean_of_k(p)*100:.1f} pts"
        )
    print("  -> round-to-round moves of 2-5 pts are inside a single run's noise.")

    rule("2. Base -> final, per size (3-run means, run noise only)")
    print(f"  {'size':>6} {'base':>6} {'sico':>6} {'delta':>7} {'SE_diff':>8} {'z':>6}")
    for r in main_rows:
        b, s = float(r["base"]), float(r["sico"])
        d = s - b
        sd = se_diff(s / 100, b / 100, k=3) * 100
        print(f"  {r['size']:>6} {b:>6.1f} {s:>6.1f} {d:>+7.1f} {sd:>8.2f} {d/sd:>6.1f}")
    print("  -> every base->final delta clears ~2.5 sigma; the claim holds.")

    rule("3. Cross-size comparisons (3-run means)")
    for a, b, la, lb in ((54.3, 61.5, "4B", "9B"), (29.0, 41.1, "0.8B", "2B")):
        d = b - a
        sd = se_diff(b / 100, a / 100, k=3) * 100
        verdict = "significant" if abs(d / sd) >= 1.96 else "NOT significant"
        print(f"  {la} vs {lb}: diff {d:+.1f}, SE {sd:.2f}, z {d/sd:.2f} -> {verdict}")
    print("  -> '9B > 4B' is not established at 116 tasks x 3 runs.")

    rule("4. Format-compliance share of the gain (Table 8, upper bound)")
    print(f"  {'size':>6} {'gain':>6} {'fmt fail':>9} {'as %tasks':>10} {'share':>7}")
    for r in main_rows:
        size = r["size"]
        gain = float(r["sico"]) - float(r["base"])
        fmt = float(err_rows[size]["base_invalid_format"])
        share = (fmt / N_TASKS * 100) / gain * 100
        print(f"  {size:>6} {gain:>+6.1f} {fmt:>9.1f} {fmt/N_TASKS*100:>9.1f}% {share:>6.0f}%")
    print("  -> upper bound: not every format failure would otherwise have succeeded.")
    print("  -> at 4B ~70% of the gain is reachable by output discipline alone;")
    print("     at 9B it is ~2%, which is why only the 9B result supports the thesis.")

    rule("5. Planning failures (Table 8), base -> final")
    for r in main_rows:
        e = err_rows[r["size"]]
        b, s = float(e["base_planning"]), float(e["sico_planning"])
        arrow = "worse" if s > b else "better"
        print(f"  {r['size']:>6}: {b:>5.1f} -> {s:>5.1f}  ({s-b:+5.1f}, {arrow})")
    print("  -> the 0.8B model traded planning for format compliance.")


if __name__ == "__main__":
    main()
