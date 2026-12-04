#!/usr/bin/env python3
"""
verify_calibration.py — tests the two confidence outputs the card advertises:
`present_prob` (target presence) and `confidence` (joint localisation quality).

The card sells these as usable signals ("localization quality", "calibrated
handback"). This script measures whether they actually separate correct from
incorrect predictions, using AUC and reliability deciles.
"""
import json
import sys
import statistics

PRED = sys.argv[1] if len(sys.argv) > 1 else "04-evidence/screenspot_v2_predictions.jsonl"


def auc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return float("nan")
    c = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                c += 1
            elif p == n:
                c += 0.5
    return c / (len(pos) * len(neg))


def main():
    rows = [json.loads(l) for l in open(PRED, encoding="utf-8") if l.strip()]
    y = [r["hit"] for r in rows]
    acc = sum(y) / len(y)

    print("=" * 78)
    print("A. DISCRIMINATION (can the score tell right from wrong?)")
    print("=" * 78)
    print(f"overall accuracy           : {100*acc:.2f}%")
    print(f"AUC confidence             : {auc([r['confidence'] for r in rows], y):.3f}")
    print(f"AUC iou_prob               : {auc([r['iou_prob'] for r in rows], y):.3f}")
    print(f"AUC present_prob           : {auc([r['present_prob'] for r in rows], y):.3f}")
    print("reading                    : 0.5 = no information, 1.0 = perfect ranking.")

    print()
    print("=" * 78)
    print("B. PRESENCE HEAD — was it ever trained on an absent target?")
    print("=" * 78)
    pp = [r["present_prob"] for r in rows]
    print(f"median present_prob        : {statistics.median(pp):.4f}")
    print(f"share of rows > 0.99       : {100*sum(1 for v in pp if v > 0.99)/len(pp):.1f}%")
    print(f"min present_prob           : {min(pp):.4f}")
    print("reading                    : the head outputs ~1.0 almost everywhere, including on the")
    print("                             rows it got wrong. ScreenSpot-v2 contains no absent-target")
    print("                             cases, so 'target not on screen' was never evaluated.")

    print()
    print("=" * 78)
    print("C. RELIABILITY — is `confidence` usable as a gate?")
    print("=" * 78)
    s = sorted(rows, key=lambda r: r["confidence"])
    n = len(s) // 10
    print(f"{'decile':<8}{'mean conf':>11}{'actual acc':>12}")
    for i in range(10):
        chunk = s[i * n:(i + 1) * n]
        print(f"{i+1:<8}{statistics.mean(r['confidence'] for r in chunk):>11.3f}"
              f"{100*statistics.mean([r['hit'] for r in chunk]):>11.1f}%")
    print(f"\nmean confidence {statistics.mean(r['confidence'] for r in rows):.3f} "
          f"vs actual accuracy {acc:.3f} -> systematically under-confident, with a high floor")
    print("reading                    : even the lowest-confidence decile is right ~80% of the time,")
    print("                             so a 'low confidence -> hand back to human' rule barely fires.")

    print()
    print("=" * 78)
    print("D. WHERE THE ERRORS ARE")
    print("=" * 78)
    from collections import Counter
    tot = Counter((r["platform"], r["ui_type"]) for r in rows)
    miss = Counter((r["platform"], r["ui_type"]) for r in rows if not r["hit"])
    for k in sorted(tot):
        print(f"{k[0]:<9}{k[1]:<7}{miss.get(k,0):>4} miss / {tot[k]:>4}  = {100*miss.get(k,0)/tot[k]:5.1f}% error")
    print("\nreading                    : errors concentrate on icons, not text; web icons worst.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
