# Assessment: `--kvq` two-tier KV cache in the JetBrains `llama.cpp` fork

**Author:** the agent that ran this session (see `01-conversation/transcript.md`)
**Date:** 2026-12-04
**Subject:** `https://github.com/JetBrains-Hardware/llama.cpp`, branch `inkling2-mini-500k`, commit `77ca8d53`
**Question asked:** (1) is the claim credible, (2) does it only work for coding tasks, (3) is it stable on context shift and cache reuse, (4) if not generally applicable, is it stable inside a *specific* use case with clear boundaries.

This document separates three things that are easy to conflate:

| Class | Meaning | Where |
|---|---|---|
| **Verified fact** | read out of the pinned source tree or a bundled artifact | `03-source-evidence/` |
| **Vendor claim** | measured by JetBrains, quoted, *not* reproduced here | `02-research/blog-post.txt` |
| **Judgement** | my inference from the two above | this file, marked as such |

---

## 1. What the artifact is

Not a scam, not a typosquat, but also not upstream `llama.cpp`:

- Fork of `ggml-org/llama.cpp`, owned by the GitHub org `JetBrains-Hardware` (created 2026-03-18, `is_verified: false`, 6 public repos, description "Developer tools, made tangible"). **Verified** — `02-research/api/org.json`.
- Repo created 2026-11-04; default branch `inkling2-mini-500k`; at export time **141 commits ahead, 320 behind** `ggml-org:master`; 245 files changed. **Verified** — `02-research/api/compare-upstream.json`.
- 6 stars, 1 fork, 4 open issues at export time, all issues authored by the team themselves. **Verified** — `02-research/api/repo.json`, `issues.json`.
- A matching post exists on the official JetBrains blog, authored by the same two people who authored the commits. **Verified** — `02-research/blog-post.html`.
- The README states there is no upstream PR yet and that "the code is not ready to be merged upstream". **Verified** — `02-research/README.fork.md`.

So the honest framing is: **an official-adjacent JetBrains research preview distributed as a fork branch**, not a supported release and not community-validated.

## 2. What it actually does

Four mechanisms, in the order they matter:

1. **Prefill streams, decode compresses.** During prefill a 2048-token ubatch takes ~350 ms (~7 ms/layer), enough to hide a per-layer PCIe upload of the exact Q8 KV from pinned host RAM. During decode a layer takes 200–300 µs, which buys ~15 MiB — nowhere near the cache. So the two phases need different solutions. **Vendor claim** (blog), consistent with the code structure.
2. **Metric-weighted low-bit codec ("K2V1").** Per 8K-row chunk and per (layer, KV head), fit a whitening transform that minimizes *attention-weighted* error: `M_K = Σ q qᵀ` for keys (so error in the attention logit is minimized directly) and `M_V = W_oᵀ diag(ḡ²) W_o` for values (so error in the post-`o_proj` residual is minimized). Then allocate bits per transformed coordinate by reverse water-filling, average 2 bits/dim for K and 1 bit/dim for V. **Vendor claim**; the algorithm is documented in `02-research/kvq-algorithm.md` §3.
3. **Attention in the code domain.** Instead of inverse-transforming every compressed row, push `F⁻¹` onto the query and the per-chunk accumulator — `O(n_chunk·D²)` instead of `O(n_coarse·D²)`, quoted as 8,192× cheaper. This is why decode gets *faster* rather than just smaller. **Verified as a claim in the doc** (`kvq-algorithm.md:139`); the speed consequence is a **vendor claim**.
4. **Layer N−2 lookahead + resident LRU.** Predict layer N's attention from the hidden state two layers earlier, prefetch top-1024 rows, dedupe against 4096 exact Q8_0 slots per (layer, KV head) plus 4 pinned sink tokens. **Verified in doc** (`kvq-algorithm.md:102`, `:44`).

## 3. Context shift and cache reuse: structurally impossible

This is the part the marketing does not mention and the part that most constrains deployment.

```
src/llama-memory-hybrid-kvq.cpp:459
    bool llama_memory_hybrid_kvq::get_can_shift() const {
        return false;
    }
```

That one return value cascades through llama.cpp:

| Operation | Behaviour under `--kvq` | Evidence |
|---|---|---|
| `cache_reuse` / context shift in `llama-server` | **silently disabled at startup** with a warning | `server-context.cpp:1534-1542` |
| `seq_rm` of a middle range | `GGML_ABORT` | `llama-memory-hybrid-kvq.cpp:545` |
| `seq_rm` cutting into the coarse region | `GGML_ABORT` | `:577` |
| `seq_add` (position renumbering) | `GGML_ABORT` | `:701` |
| `seq_div` (self-extend) | `GGML_ABORT` | `:709` |
| `seq_cp` of a partial prefix | `GGML_ABORT` (whole sequence only) | `:624` |
| truncate the **end** of a sequence | works | `:515` path |
| whole-sequence copy / prefix sharing | works (page-table share) | `:601` |
| slot save/restore, RAM prompt cache | works | `common/arg.cpp:2458` |

**Why (judgement, supported by the doc):** each 8K chunk carries its own fitted K/V transform tables, and chunks are addressed through a page table to allow zero-copy prefix sharing. Deleting a middle range or renumbering positions invalidates the chunk boundaries and the fitted statistics computed from exactly those rows. There is no incremental repair — you would refit everything downstream.

**Consequence, stated plainly:** the cache is **append-only, one sequence at a time**. When you reach the context cap you re-prefill; you do not slide a window. For an agent loop that appends a turn at a time this is invisible. For a sliding-window agent, or anything that edits history in place, this build cannot be used at all — not "slower", not "buggy", but excluded.

## 4. The quality boundary is attention shape, not "coding"

*(Judgement, derived from the mechanism plus the vendor's eval design.)*

Only one class of rows is degraded: **distant, cold rows**, scored at 2-bit K / 1-bit V. Everything else is exact Q8_0 — the unfitted recent tail (up to 8K tokens), 4096 LRU rows per (layer, KV head), and 4 sinks. And a row that misses the prefetch set is not *dropped*; it still contributes a blurred sum. That distinguishes this from Quest/SparQ-style top-k pruning, which deletes the tail outright.

So the envelope is three properties, and coding satisfies all three:

1. **Concentrated attention** — the true top-64 weights carry most of the mass (system prompt, current file, recent tool output).
2. **Query locality** — consecutive decode steps hit the same rows, so the LRU hits and prefetch stays ~300 KiB/layer.
3. **Tolerance for blurred deep detail** — the task needs "the right function is in scope", not "reproduce byte 412,000 exactly".

The sharp failure case: a query whose answer sits 300K tokens back and bears no relation to the current hidden state. The N−2 predictor has nothing to rank it by, so that row is never prefetched and its logit comes from a 2-bit key. On a gist task this is invisible; on an exact-recall task it can flip the argmax.

| Holds (judgement) | Does not hold (judgement) |
|---|---|
| Agentic tool loops, multi-turn coding | Multi-needle retrieval over a uniform corpus |
| Codebase Q&A with a stable system prompt | Summarizing a 400K-token book where every chapter matters equally |
| Log/trace analysis focused on recent + a few hotspots | Exact-span citation (legal, medical, audit) |
| Long chat with a persistent prefix/persona | Anything needing in-place history editing |

## 5. The memory arithmetic reconciles

See `04-analysis/arithmetic-check.md` for the derivation. Short version: with 24 layers, 8 KV heads, head_dim 128 and only 4 global-attention layers — two of which sit inside a 3-pass loop — the model executes **8 full-attention layers per token**, giving exactly 17 KiB/token at Q8_0, which is the number in the doc. 500K × 17 KiB ≈ 8.3 GiB, and 500K × 3.1 KiB ≈ 1.5 GiB compressed. Both headline numbers are internally consistent, and the "1.5 bits" figure checks out as a true average (3.1 KiB / 16,384 elements = 1.55 bits/element).

**This also bounds the claim.** The result depends heavily on the architecture: 4 global layers and 8 KV heads is a very KV-friendly model. On a dense 32-layer / 32-KV-head model the same technique would not deliver 500K on 16 GB.

## 6. How strong is the evidence, honestly

The strongest number is not a benchmark, it is this: **KLD 0.005 at 32K → 0.008 at 384K, top-1 98.2% → 97.9%**. Error stays flat as context grows 12×, i.e. it does not compound. For a stability question that is the property that matters. *Vendor claim.*

The weakest number is Terminal-Bench: 44/88 vs 40/88. With n=88 the standard error on the difference is roughly 6.6 tasks, so a 4-task gap is indistinguishable from zero. That is evidence of **no detectable degradation**, not proof of none. Same for the 100-task private benchmark, reported qualitatively.

## 7. Verdict

**Within a describable envelope it is stable, and the engineering is better than the tweet suggests.** The envelope: one sequence, append-only context, concentrated attention, tolerance for blurred deep detail, ~13 GiB of pinned host RAM, and acceptance that the cache cannot be shifted or partially reused.

Outside the envelope the failures are of two different kinds, and a reviewer should keep them apart:

- **Structurally impossible** — context shift, cache reuse, partial prefix copy. `can_shift` is false; the chunk fits cannot be re-derived. This is a hard boundary, verifiable in five lines of source.
- **Unvalidated** — diffuse-attention retrieval. No evidence either way; the vendor's suite (coding trajectories, KL/top-1 on coding prompts, SWE-bench, Terminal-Bench) does not probe it.

## 8. What a reviewer should chase

1. Reproduce the KLD/top-1 numbers on a non-coding corpus (multi-needle, long-document QA) at 256K–384K. This is the single experiment that would settle the quality question.
2. Check whether `kvq: the fit failed` / `drops` counters appear under sustained load — the quality cliff is observable at runtime and nobody has published a soak test.
3. Confirm the upstream PR status; the fork is 141 commits deep and self-described as unmergeable, so the maintenance risk is real.
4. Verify the 16 GB claim on hardware other than an RTX 5070 Ti / 4090; the budget has roughly 0.5 GiB of headroom, so driver and display overhead can decide whether it fits at all.
