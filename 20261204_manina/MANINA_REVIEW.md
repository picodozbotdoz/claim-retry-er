I pulled the model card, the paper, the repo file tree, the license, the inference code, and the released prediction file — then recomputed the benchmark from scratch.

## Verdict

Not a fake. It's a real 4B checkpoint with a real 12.2M-parameter spatial head, and every headline number reproduces exactly. But the **framing is oversold at every step**, the **one comparison that matters is unreproducible**, and "open research weights" is contradicted by the license.

| Check | Result |
|---|---|
| Released predictions reproduce claimed scores | ✅ exact (485/501, 197/211, 1198/1272) |
| Click metric is honest point-in-box | ✅ 0/1272 mismatches vs. independent recompute |
| Single-pass claim (no zoom-in retries) | ✅ hit vs. miss latency identical (654 vs 652 ms) |
| Code is real, no lookup table / telemetry | ✅ genuine forward pass, `locator.safetensors` = 48.7 MB ≈ 12.2M params |
| Beat UI-Venus-1.5-8B | ⚠️ by 1 sample out of 501 |
| Base-model control reproducible | ❌ predictions not released |
| "Open" weights | ❌ non-commercial license, output restrictions |
| Independent validation | ❌ 9 likes, 0 discussions, 3 days old, single-author preprint |

## What genuinely holds up

The engineering is legitimate and the eval file is unusually clean. All 1,272 ScreenSpot-v2 items are present with the correct platform split (334/437/501) — nothing was dropped. The `hit` field is strict point-in-box with no soft tolerance, and I confirmed the arithmetic matches the card to two decimals. The latency parity between hits and misses is real evidence that no retry-on-failure happened. That's more than most model cards offer.

## Where it falls apart

**1. The headline win is one click.** 96.81% vs UI-Venus-1.5-8B's 96.6% = **1 item out of 501**. Wilson 95% CI on 485/501 is roughly [95.1, 98.2]; the 8B baseline sits comfortably inside it. Calling this "outperforming larger 8B GUI models" is noise dressed as a result.

Worse for the narrative: **UI-Venus-1.5-2B scores 95.4%** — half the parameters, 1.4pp behind. The card cites that number in its own table and never mentions it in the text.

**2. The real claim (the icon gain) isn't statistically separable either.** 89.57% → 93.36% on 211 icons is 8 items. CIs: [85.1, 93.4] vs [89.6, 96.4] — overlapping. The correct test is McNemar on paired items, which is **impossible to run because the base model's per-item predictions were never released.** They published their own predictions and withheld the control's. That is the single biggest gap in the release.

**3. The decisive ablation is implemented and unreported.** `manina_hd.py` defines `DECODE_MODES = {"stock": "argmax", ...}`. The paper's §2.2 argues at length that naive argmax is systematically broken for wide rows. If that's true, the obvious table is *head+argmax vs. head+support_kl vs. base* — isolating architecture from decoding trick. It's a one-line run in code they already shipped, and it's absent. That omission is doing a lot of work.

**4. Hyperparameters were likely tuned on the test set.** `iou_weight=0.25`, `topk_candidates=16`, and the choice between two decode variants are fixed constants with no documented selection process and **no validation split anywhere in the paper**. Reporting 94.18 *and* 94.34 side by side, with the HF widget publishing the better one as "overall," is best-of-two selection. The effect is small (+0.16pp) but it's the same pattern throughout: every fork takes the favorable branch.

**5. The presence head learned nothing, and was never tested on negatives.** `present_prob` has **AUC 0.579** — barely above chance — with median 0.9999 and 89.5% of samples above 0.99. ScreenSpot-v2 contains no absent-target cases, so the model has never been evaluated on "the button isn't there." For a phone agent that's the #1 failure mode, and the product pitch leans on "calibrated handback." Confidence overall has AUC 0.755 and mean 0.674 against 94.2% accuracy — the bottom decile still scores 79.5%. It's underconfident with a high floor; not a usable gate.

**6. The boxes are mediocre; the metric hides it.** Mean box IoU vs. ground truth is **0.479** (median 0.526), and only **53%** of predicted boxes exceed IoU 0.5. Point-in-box is the most forgiving grounding metric available. The card markets `[x1,y1,x2,y2]` as a first-class output, but the "high-definition" boxes are roughly half-overlapping. Any use case needing the element extent — highlighting, toggle-state checks, drag targets — will underperform the headline badly.

**7. The iOSWorld table is spun backwards.** They pair their grounder with a **2024 planner** (gpt-4o-2024-11-20) and compare against end-to-end 2026 frontier VLMs. The tie at 26.3% is real arithmetic, but their own breakdown shows **Single-App 55.6 vs. Opus 70.4 and Sonnet 77.8** — a 15–22pp deficit on the largest behavioral category. The tie comes entirely from the Memory bucket (17.4 vs. 8.7, n=46, a 4-task swing). And the honest reading is the opposite of theirs: a strong planner *plus* a dedicated grounder should beat end-to-end, and it merely tied. There's also zero error attribution — no split of grounding failures vs. planning failures — so the experiment doesn't isolate their contribution at all.

**8. Latency is quoted at 2.2× its own artifact.** Card says "~300 ms warm on ZeroGPU"; the released eval file has **median 654 ms**. The 300 ms is stack-specific and didn't produce the published numbers. "Faster than human visual reaction time (~250 ms)" for an 84 ms server call is a category error, not a measurement.

**9. No training section at all.** No data source, size, annotation method, loss, compute, or epochs — in the card or the paper. Yet the card claims ">93% on held-out native Retina smartphone screens" in English and Chinese: an unnamed, unreleased dataset of real phone screenshots. That sits awkwardly beside "strictly zero end-user screenshots." Provenance is unspecified, which is a compliance question for anything touching real device screens.

**10. Minor but telling:** "32×32 px per merged visual token × 1,280" = 1.31 Mpx, but a 1170×2532 screen is 2.96 Mpx and the file contains 2560×1440 images. The figure only holds in resized coordinates; effective phone resolution is ~48×48 px/token, roughly 1/2.3 of native. Also, "only two 72B models on the public leaderboard score higher" — there is no canonical ScreenSpot-v2 leaderboard; numbers are scattered across papers with different harnesses.

## The license is the real story

`license: other` → **Manina Research License 1.0**, non-commercial only, held by Holomix Inc.

- §3.1: no commercial use of materials, derivatives, **or outputs**; commercial use requires the paid API.
- §3.2: outputs (coordinates, boxes, confidence scores, "synthetic labels") may not be used to train, distill, or improve anything competing.
- §4(c): recipients may not be relicensed under Apache-2.0/MIT/CC-BY; "Derivative Works" explicitly includes **quantized variants**.

The base (Qwen3.5-4B, Apache-2.0) makes this probably legal, but the practical effect is that this is a **read-only research artifact with a funnel to a paid API** — not open weights. Roughly 40% of the model card is a pricing and latency comparison table for `Manina-4B-Lite-1.0`, complete with UTM-tagged links (`utm_campaign=manina_hd_1_0`), an npm package, and a "coming soon" CLI.

## Bottom line

Useful as a **reference implementation** of single-pass spatial readout — the head is clean, the eval file is honest, and the code runs. Do not cite it as evidence that a 4B model beats 8B GUI grounders: that claim rests on one sample, an unreleased control, and a decode variant selected without a validation set. And read the license before you build anything on it, because "open research weights" is doing work the terms don't support.

If you want to settle the icon question yourself: the only thing needed is the base model's 1,272 predictions. Ask the author for them — the refusal or the file will tell you which way this cuts.
