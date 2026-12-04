#!/usr/bin/env python3
"""
verify_screenspot.py — recompute every accuracy number claimed in the model card
directly from the released per-item predictions, and compare against the claim.

Claim source: 04-evidence/README.model-card.md and 04-evidence/screenspot_v2.yaml
Data source:  04-evidence/screenspot_v2_predictions.jsonl (1,272 rows, released by the authors)

Exit code 0 = all claims reproduce exactly.
"""
import json
import sys
import math
from collections import Counter

PRED = sys.argv[1] if len(sys.argv) > 1 else "04-evidence/screenspot_v2_predictions.jsonl"

# (label, filter_fn, hit_field, claimed_count, claimed_pct, claimed_where)
CLAIMS = [
    ("mobile total",  lambda r: r["platform"] == "mobile",  "hit", 485, 96.81, "card bullet 1 / yaml task_id=mobile"),
    ("mobile icon",   lambda r: r["platform"] == "mobile" and r["ui_type"] == "icon", "hit", 197, 93.36, "card bullet 1 / yaml mobile_icon"),
    ("mobile text",   lambda r: r["platform"] == "mobile" and r["ui_type"] == "text", "hit", 288, 99.31, "yaml mobile_text"),
    ("desktop",       lambda r: r["platform"] == "desktop", "hit", 317, 94.91, "card table 1"),
    ("web",           lambda r: r["platform"] == "web",     "hit", 396, 90.62, "card table 1"),
    ("all (support_kl)",     lambda r: True, "hit", 1198, 94.18, "card abstract"),
    ("all (support_kl_iou)", lambda r: True, "hit_support_kl_iou", 1200, 94.34, "card abstract / yaml overall"),
]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * (c - h), 100 * (c + h))


def main():
    rows = [json.loads(l) for l in open(PRED, encoding="utf-8") if l.strip()]

    print("=" * 78)
    print("A. DATASET INTEGRITY")
    print("=" * 78)
    print(f"rows                : {len(rows)}   (ScreenSpot-v2 official size = 1272)")
    print(f"platform split      : {dict(Counter(r['platform'] for r in rows))}")
    print(f"ui_type split       : {dict(Counter(r['ui_type'] for r in rows))}")
    print(f"decode variants     : {dict(Counter(r['decode'] for r in rows))}")
    print(f"unique (file,instr) : {len({(r['file'], r['instruction']) for r in rows})}")
    expected = {"desktop": 334, "mobile": 501, "web": 437}
    ok = all(Counter(r["platform"] for r in rows)[k] == v for k, v in expected.items())
    print(f"split matches spec  : {ok}   (expected {expected})")
    if not ok:
        print("!! dataset composition deviates from the official benchmark split")

    print()
    print("=" * 78)
    print("B. CLAIMED ACCURACIES vs RECOMPUTED")
    print("=" * 78)
    print(f"{'claim':<22}{'recomputed':>14}{'claimed':>10}{'delta':>8}   {'95% Wilson CI':<18} verdict")
    allok = True
    for label, fn, field, ck, cp, where in CLAIMS:
        sel = [r for r in rows if fn(r)]
        k = sum(1 for r in sel if r[field])
        n = len(sel)
        pct = 100 * k / n
        d = pct - cp
        lo, hi = wilson(k, n)
        good = (k == ck) and abs(d) < 0.01
        allok &= good
        print(f"{label:<22}{k:>6}/{n:<7}{pct:>6.2f}%{cp:>9.2f}%{d:>+7.2f}   [{lo:.1f}, {hi:.1f}]     {'EXACT' if good else 'MISMATCH'}")
        print(f"{'':22}claim located at: {where}")

    print()
    print("=" * 78)
    print("C. HEADLINE COMPARISONS — is the margin larger than sampling noise?")
    print("=" * 78)
    m = [r for r in rows if r["platform"] == "mobile"]
    k = sum(1 for r in m if r["hit"])
    lo, hi = wilson(k, len(m))
    print(f"this model, mobile      : {k}/{len(m)} = {100*k/len(m):.2f}%   CI [{lo:.1f}, {hi:.1f}]")
    # Competitor item counts are BACK-COMPUTED from the percentages quoted in the
    # model card (501 * pct). They are reconstructions, not published counts.
    for name, kk, nn in [("UI-Venus-1.5-8B (96.6% cited)", 484, 501),
                         ("UI-Venus-1.5-2B (95.4% cited)", 478, 501),
                         ("GUI-Owl-1.5-4B (94.3% cited)", 472, 501)]:
        l2, h2 = wilson(kk, nn)
        overlap = not (l2 > hi or lo > h2)
        print(f"{name:<24}: {kk}/{nn} = {100*kk/nn:.2f}%   CI [{l2:.1f}, {h2:.1f}]   CIs overlap: {overlap}")
    print(f"margin vs UI-Venus-8B   : {100*k/len(m) - 96.6:+.2f} pp = {(k-484)} item(s) out of 501")

    ic = [r for r in rows if r["platform"] == "mobile" and r["ui_type"] == "icon"]
    ki = sum(1 for r in ic if r["hit"])
    li, hi_ = wilson(ki, len(ic))
    # base model figure quoted by the authors (189/211), predictions NOT released
    lb, hb = wilson(189, 211)
    print(f"\nmobile icon, this model : {ki}/{len(ic)} = {100*ki/len(ic):.2f}%   CI [{li:.1f}, {hi_:.1f}]")
    print(f"mobile icon, base (cited): 189/211 = 89.57%   CI [{lb:.1f}, {hb:.1f}]   CIs overlap: {not (hb < li or hi_ < lb)}")
    print(f"items gained            : {ki-189} of 211  -> quoted '36.4% error reduction'")
    print("paired test (McNemar)   : NOT RUNNABLE — base-model per-item predictions were not released.")

    print()
    print("=" * 78)
    print("RESULT:", "all claims reproduce exactly" if allok else "MISMATCH FOUND")
    print("=" * 78)
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
