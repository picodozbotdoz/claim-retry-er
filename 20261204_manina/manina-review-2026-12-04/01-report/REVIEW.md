# Independent Review — `manina-ai/Manina-4B-HD-1.0`

|  |  |
|---|---|
| **Subject** | `manina-ai/Manina-4B-HD-1.0` — 4B GUI-grounding model, built on `Qwen/Qwen3.5-4B` |
| **Subject revision** | HF repo `a43fca875af8f911e381962f8e18b44e29d318dd` (last modified 2026-12-03T16:35:47Z) |
| **Companion paper** | arXiv:2612.00985v1, submitted 2026-12-01, single author, "Technical report, 2 tables" |
| **Review date** | 2026-12-04 |
| **Reviewer** | Automated agent operating on a user instruction; no affiliation with Manina AI / Holomix Inc. Model identifier is recorded in the raw session log (`03-raw-session/`). |
| **Method** | Read the model card, paper, licence, repo tree, inference code and released predictions. Re-downloaded every artifact from the pinned revision. Recomputed all reported metrics from the per-item prediction file. Ran four automated checks (`05-reproduction/`). |
| **Not done** | Did not download or run the 9.39 GB of weights (no GPU, and unnecessary — every claim is checkable from the released predictions). Did not re-run the base model. |

---

## Verdict

**The model is real and its arithmetic is honest. The interpretation of that arithmetic is not.**

Every published score reproduces exactly from the released prediction file, the click metric is applied without soft tolerance, and the inference code is a genuine implementation rather than a wrapper. Those are meaningful positives and rarer than they should be.

But the paper's central claims — that a 4B model beats 8B models, and that it cuts icon errors by 36.4% — rest on **one item out of 501** and on **eight items out of 211**, against a baseline whose per-item predictions were never released. Neither margin is statistically distinguishable from noise, and the one test that could settle it (McNemar on paired items) cannot be run from the published materials.

Separately, "open research weights" is contradicted by a non-commercial licence that also restricts the *outputs* and forbids redistributing quantised variants.

> **Recommendation.** Usable as a reference implementation of single-pass spatial readout. Not citable as evidence of a 4B-beats-8B result. Not usable in any commercial product without a paid licence.

---

## Scorecard

| # | Area | Check | Result | Verdict |
|---|---|---|---|---|
| P1 | Reproducibility | Do the 7 headline accuracies recompute from the released file? | All 7 exact, 0.00 pp delta | ✅ pass |
| P2 | Metric integrity | Is `hit` strict point-in-box, or is there hidden tolerance? | 0/1272 disagreements, no padding | ✅ pass |
| P3 | Completeness | Are all 1,272 benchmark items present? | 334/437/501, matches official split | ✅ pass |
| P4 | Single-pass claim | Does the model retry on hard cases? | Hit 654 ms vs miss 652 ms | ✅ pass |
| P5 | Code authenticity | Real model or lookup table? | Real head, real forward pass, no telemetry | ✅ pass |
| F1 | Statistics | Is the 8B win real? | +0.21 pp = **1 item**; CIs overlap | ❌ fail |
| F2 | Statistics | Is the 36.4% icon gain separable? | 8 items; CIs overlap; no paired test possible | ❌ fail |
| F3 | Reproducibility | Can the base-model comparison be checked? | Base predictions not released | ❌ fail |
| F4 | Ablation | Is the gain architecture or decoding? | `argmax` baseline implemented, never reported | ❌ fail |
| F5 | Methodology | Were decode hyperparameters tuned on the test set? | No validation split described | ⚠️ unresolved |
| F6 | Deployment | Does the presence head work? | AUC 0.579; median 0.9999; no negatives tested | ❌ fail |
| F7 | Deployment | Are the boxes accurate? | Mean IoU 0.479; 53% above 0.5 | ⚠️ weak |
| F8 | Downstream | Does iOSWorld show parity with frontier models? | Tie driven by one bucket; 15–22 pp deficit on Single-App | ❌ fail |
| F9 | Governance | Is training data provenance stated? | No training section anywhere | ❌ fail |
| F10 | Honesty | Does the latency headline match the artifact? | 300 ms claimed, 654 ms measured | ❌ fail |
| F11 | Licensing | Is it open source? | Non-commercial; outputs restricted; no quant redistribution | ❌ fail |

---

## 1. What was tested and holds

**1.1 Every number reproduces.** `verify_screenspot.py` recomputes all seven published figures from `screenspot_v2_predictions.jsonl`. All seven match to two decimals with zero delta. There is no rounding inflation.

**1.2 The metric is applied honestly.** `verify_click_logic.py` ignores the authors' `hit` field, recomputes point-in-box from raw pixel coordinates, and compares. **0 disagreements across 1,272 rows.** No pixel padding, no soft tolerance, no "near enough" rule. This is the single strongest signal of good faith in the release.

**1.3 Nothing was dropped.** All 1,272 ScreenSpot-v2 items are present with the exact official platform split (334 desktop / 501 mobile / 437 web). A weaker release would have quietly lost the hard cases.

**1.4 The single-pass claim is corroborated by timing.** Mean latency on correct answers is 654 ms; on incorrect answers, 652 ms. A pipeline that retried on failure would show a large gap. It doesn't.

**1.5 The code is genuine.** `manina_hd.py` (141 lines) implements a real `ManinaLocatorHead`: LayerNorm over query and visual tokens, a cross-attention center score, Fourier positional features, 64-bin soft edge regression, a separate IoU head. It loads `locator.safetensors` (48.7 MB ≈ 12.2 M parameters in fp32), runs a genuine forward pass through the Qwen backbone with KV reuse, and contains no network calls, no lookup table, no obfuscation. The head is ~0.3% of the backbone's parameter count — the "lightweight" description is accurate.

> Note: one duplicated `(image, instruction)` pair exists in the export (`web_182` / `web_186`, both correct). It is almost certainly inherited from the benchmark, and removing it changes the overall score by 0.01 pp. Recorded for completeness, not held against the authors.

---

## 2. Findings

### F1 — The headline win over an 8B model is a single item · **High**

**Claim** (card, first bullet): "outperforming larger 8B GUI models (`UI-Venus-1.5-8B`: `484/501`, `96.6%`)".

**Test.** 485/501 vs 484/501. Wilson 95% intervals: this model **[94.9, 98.0]**, UI-Venus-8B **[94.6, 97.9]**. Complete overlap. The difference is one click.

**Why it matters.** With n=501 the interval is roughly ±1.6 pp. A 0.21 pp margin is an order of magnitude inside the noise floor. The claim is not false — it is *unfalsifiable at this sample size*, which is a different problem: it cannot be wrong, so it carries no information.

The card also cites **UI-Venus-1.5-2B at 95.4%** — half the parameters, 1.4 pp behind — in its own comparison table, and never mentions it in prose. That number is the more interesting result and it undercuts the efficiency narrative.

### F2 — The 36.4% icon improvement is eight items · **High**

**Claim:** "cutting the matched-budget `Qwen/Qwen3.5-4B` mobile icon error rate by 36.4%".

**Test.** 89.57% → 93.36% on 211 icons = 189 → 197 correct = **8 items**. CIs: base **[84.7, 93.0]**, this model **[89.2, 96.0]**. Overlapping. Flipping two items moves the quoted figure from 32% to 41%.

**Why it matters.** This is the paper's actual contribution — the head is supposed to fix unlabeled glyphs specifically. It is the one claim that would justify the architecture. And it is not separable from noise at n=211.

### F3 — The comparison that matters cannot be checked · **High**

They released their own 1,272 per-item predictions and **not the base model's**. The repository contains exactly one prediction file.

**Why it matters.** Two consequences:

1. The correct test for this design is **McNemar's test on paired items** — same items, same images, two systems. That test is far more sensitive than comparing two independent proportions, and it is precisely the test that could rescue F1 and F2. It cannot be run, because half the pairs are missing.
2. Publishing the treatment's predictions while withholding the control's is a reproducibility asymmetry. Either both or neither.

This is the single highest-value item to request from the authors. The file is one JSONL and they already generated it.

### F4 — The decisive ablation is implemented and unreported · **High**

`manina_hd.py` line 15: `DECODE_MODES = {"bm_kl": "support_kl", "bm_kl_iou": "support_kl_iou", "stock": "argmax"}`.

The `argmax` path exists and runs. §2.2 of the paper argues at length that naive argmax "systematically penalizes wide list rows and banners" — which is a testable claim about their own head.

**Why it matters.** Without `head + argmax`, a reader cannot tell whether the improvement comes from the **architecture** (a spatial readout head) or from the **decoding heuristic** (top-16 reranking by KL divergence). Those are very different contributions with very different generality. The ablation is one CLI flag in code they shipped, and it is absent from a two-table paper.

### F5 — No validation split; decode constants are unexplained · **Medium**

`topk_candidates=16`, `iou_weight=0.25`, and the choice between two decode variants are fixed constants in `config.json`. The paper describes no train/validation/test partition and no procedure by which these values were chosen.

**Why it matters.** If they were selected by looking at ScreenSpot-v2 results — the only benchmark reported — then 94.18 and 94.34 are both optimistically biased, and reporting them side by side with the HF widget publishing the higher one is best-of-two selection. The magnitude is small (+0.16 pp), but the pattern is consistent across the whole release: every fork takes the favourable branch.

Related: "zero test-time ensembles" is a slight overstatement. Top-16 candidate reranking *is* test-time selection; it is not an ensemble of models, but the phrase is doing rhetorical work.

### F6 — The presence head learned nothing, and was never tested on absence · **High for deployment**

**Test** (`verify_calibration.py`): `present_prob` AUC = **0.579** — barely above chance. Median 0.9999; 89.5% of rows above 0.99; it is ~1.0 even on the rows the model got wrong.

**Why it matters.** Two separate problems:

1. **Statistically useless.** A presence score that cannot rank correct above incorrect is not a confidence signal.
2. **Never trained on the real question.** ScreenSpot-v2 contains no absent-target cases, so "the button is not on screen" was never evaluated. For a phone agent this is the *primary* failure mode — tapping a plausible-looking pixel when the target does not exist. The architecture advertises a presence head; nothing in the release demonstrates it works.

The joint `confidence` is better but still weak: AUC 0.755, mean 0.674 against 94.2% accuracy. The lowest decile is still 79.5% correct. A "low confidence → hand back to a human" rule would almost never fire — which is exactly the mechanism the commercial Lite product is sold on ("calibrated `op_prob` handback").

### F7 — The boxes are mediocre; the card reports the forgiving metric · **Medium**

**Test.** Mean predicted-box IoU against ground truth: **0.479**. Median 0.526. Only **53.1%** exceed IoU 0.5; 17.0% exceed 0.75.

**Why it matters.** Point-in-box is the most lenient grounding metric available — a point inside a large ground-truth rectangle is much easier than reproducing the rectangle. The card markets `[x1, y1, x2, y2]` as a first-class output and the title says "GUI Grounding", but on box quality the model is roughly half-overlapping. Any use needing element extent — highlighting, toggle-state verification, drag targets, accessibility overlays — will perform far below the headline.

### F8 — The iOSWorld result is framed backwards · **High**

**Claim:** "matching Claude Opus 4.6 (26.3%) and surpassing GPT-5.4 (20.3%)".

**Test.** The arithmetic checks out — the weighted total is genuinely 26.3%. But read the components:

| System | Single-App (27) | Multi-App (60) | Memory (46) | Full (133) |
|---|---|---|---|---|
| Claude Sonnet 4.6 | **77.8** | 18.3 | 13.0 | 28.6 |
| Claude Opus 4.6 | 70.4 | 20.0 | 8.7 | 26.3 |
| **Manina + GPT-4o** | 55.6 | 20.0 | **17.4** | 26.3 |
| GPT-5.4 | 63.0 | 11.7 | 6.5 | 20.3 |

**Why it matters.** Three problems:

1. **Category error.** They compare a two-model pipeline (grounder + planner) against end-to-end VLMs. Different system class, different failure surface.
2. **The tie is manufactured by one bucket.** On Single-App — the largest behavioural category and the one that most directly exercises grounding — they are **15 pp behind Opus and 22 pp behind Sonnet**. The overall tie comes entirely from Memory, where Opus collapses to 8.7%. With n=46, one task is 2.17 pp; that bucket's 8.7 pp swing is four tasks.
3. **The result argues against them.** A strong planner *plus* a dedicated grounder should beat end-to-end. It merely tied — with a **2024 planner** (gpt-4o-2024-11-20) against 2026 frontier models. The natural reading is that the grounder added little over what the planner's own vision would have done.

And there is **no error attribution**: no split of failures into grounding vs. planning. Without that, the experiment cannot isolate the model's contribution at all.

### F9 — No training section, and contradictory data provenance · **High (governance)**

Neither the card nor the paper states training data source, size, annotation method, loss weighting, compute, or the head's training objective. There is no train script in the repo — only inference and evaluation.

Meanwhile the card asserts **"strictly zero end-user screenshots, logs, or interaction traces"** while also claiming **">93% single-pass grounding on held-out native Retina smartphone screens"** in English (92.6%) and Simplified Chinese (93.9%) — an unnamed, unreleased dataset of real phone screenshots.

**Why it matters.** Those two statements cannot both be verified, and they are in tension. For a model marketed at commercial phone automation, the provenance of training screenshots is a compliance question, not a documentation nicety. The English/Chinese numbers are also unverifiable in principle — no dataset, no size, no predictions.

### F10 — The latency headline is 2.2× its own artifact · **Medium**

Card: "**~300 ms** live browser verification"; fine print: "~650 ms stock `transformers`". The released prediction file — the artifact that actually produced the published accuracy — has **median 654 ms**, p95 669 ms, max 1,623 ms.

**Why it matters.** The 300 ms figure is ZeroGPU-specific and did not generate the benchmark. Presenting it as the headline, with the real number in parentheses, is a consistent pattern rather than a one-off.

Separately: "faster than human visual reaction time (~250 ms)" for an 84 ms server call is a category error. Server inference time is not a perceptual-motor loop.

### F11 — Unfalsifiable superlatives · **Low**

- "only two 72B models on the public leaderboard score higher" — there is no canonical ScreenSpot-v2 leaderboard. Numbers are scattered across papers with different harnesses, prompt formats and image preprocessing.
- "~300 ms warm" and "84 ms P50" are measured on different stacks (ZeroGPU vs. "dedicated A100 CUDA-Graph") and are not comparable to each other, let alone to a 650 ms stock run.
- Competitor numbers are quoted from other papers, not re-run. That is normal, but it means the comparison inherits every difference in harness.

---

## 3. Licensing

`license: other` → **Manina Research License 1.0**, © 2026 Holomix Inc. (d/b/a Manina AI). Clause locations verified by `check_license.py`:

| Clause | Line | Effect |
|---|---|---|
| S1.2 | 37 | "Derivative Works" explicitly includes a **"quantized variant"** |
| S1.4 | 51 | "Outputs" = predictions, coordinates, boxes, confidence scores, **synthetic labels** |
| S2 | 63 | Grant is **"solely for Non-Commercial Research Use"** |
| S3.1 | 70 | Commercial use requires a separate paid licence or the official API |
| S3.2 | 74 | Outputs may not be used to train, fine-tune, distill or improve anything competing |
| S4(c) | 104 | May **not** be relicensed under Apache-2.0, MIT, CC-BY "or any other license that permits Commercial Use" |
| S8 | 141 | Apache-2.0 notice retained for the Qwen base |

**Assessment.** The base model is Apache-2.0, which permits derivative works under other terms for the author's own contributions, so this is probably lawful. But the practical effect is that this is a **read-only research artifact**, not open weights:

- A personal GGUF quant for local experimentation is arguably already encumbered, and redistributing one under a permissive licence is forbidden.
- Using its coordinates as pseudo-labels for your own model is restricted.
- Any product, internal business tool, or hosted service needs a commercial licence.

The model card's phrase **"Open research weights"** is literally true and practically misleading. Combined with the fact that ~40% of the card is a pricing and latency table for the paid `Manina-4B-Lite-1.0` API — complete with UTM-tagged links (`utm_campaign=manina_hd_1_0`), an npm package and a "coming soon" CLI — the release functions as a **funnel**, not a contribution.

---

## 4. What would change this conclusion

In rough order of impact:

1. **Release the base model's 1,272 predictions.** Enables McNemar on paired items. If the icon gain is significant on a paired test, F1 and F2 largely dissolve — this is the single most likely thing to vindicate the paper.
2. **Report `head + argmax`.** If most of the gain survives without the KL reranking, F4 dissolves and the architectural claim strengthens considerably.
3. **Report a negative/absent split.** Any evaluation where the target is not present. This is the difference between a benchmark artifact and a deployable component.
4. **State the training data.** Source, size, annotation, and how "zero end-user screenshots" coexists with the Retina test set.
5. **Re-run iOSWorld with a current planner and per-step error attribution.** That would make F8 a real result instead of a confounded one.

None of these require new modelling. All are analysis of data the authors already have.

---

## 5. Reproducing this review

```bash
cd manina-review-2026-12-04
bash 05-reproduction/run_all.sh          # four checks, ~5 s, no network, no GPU
bash 06-provenance/fetch_sources.sh      # re-download every source at the pinned revision
python3 05-reproduction/make_transcript.py \
        03-raw-session/session-2f8a7d30-9c21-4f0b-1d8a-9b3b36a90000.jsonl 02-transcript
```

`run_all.sh` writes `05-reproduction/actual_output.txt` and diffs it against `expected_output.txt`. Everything except `fetch_sources.sh` runs offline against the files in `04-evidence/`.

---

## Appendix A — all recomputed numbers

| Slice | n | Correct | % | 95% Wilson CI |
|---|---|---|---|---|
| Mobile total | 501 | 485 | 96.81 | [94.9, 98.0] |
| Mobile icon | 211 | 197 | 93.36 | [89.2, 96.0] |
| Mobile text | 290 | 288 | 99.31 | [97.5, 99.8] |
| Desktop | 334 | 317 | 94.91 | [92.0, 96.8] |
| Web | 437 | 396 | 90.62 | [87.5, 93.0] |
| All (`support_kl`) | 1,272 | 1,198 | 94.18 | [92.8, 95.3] |
| All (`support_kl_iou`) | 1,272 | 1,200 | 94.34 | [92.9, 95.5] |

Error concentration: web icon 15.3%, desktop icon 11.4%, mobile icon 6.6%, web text 4.3%, mobile text 0.7%, desktop text 0.5%. Errors are a glyph problem, exactly as the paper says — which makes F2's statistical weakness more frustrating, not less.

## Appendix B — materials deliberately excluded from this package

| Excluded | Reason |
|---|---|
| Model weights (9.39 GB, 5 shards + `locator.safetensors`) | Binary; not needed — all claims are checkable from the prediction file |
| `tokenizer.json`, `vocab.json`, `merges.txt` (~22 MB) | Model plumbing, no evidentiary value |
| Agent runtime trace spans (`~/.codebuddy/traces/`) | Contain provider-level request context outside the scope of this review |
| Host application logs (6.7 MB) | Unrelated application noise; the session log is the authoritative record |
| Third-party repo source tree | By instruction: URL + commit hash recorded in `06-provenance/SOURCES.md` |

No task list was created during this session, so there are no task files; the session log is the complete record of work performed.
