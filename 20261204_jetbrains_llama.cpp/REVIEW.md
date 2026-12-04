It's real — but it's a **preview fork**, not the official `llama.cpp`, and the quote oversells it in a couple of specific ways. Here's what I found after digging into the repo, the JetBrains blog post, the algorithm doc, and the model config.

## What it actually is

`JetBrains-Hardware` is a separate (unverified) GitHub org whose members ship `junie-local`; the repo is a fork of `ggml-org/llama.cpp` on branch `inkling2-mini-500k`, with commits from Stanislav Erokhin and Vladimir Sotnikov, and a matching post on [blog.jetbrains.com/junie](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/). The model files it references all exist on HuggingFace. So: not a scam, not a typosquat — a JetBrains research preview with **6 stars and no upstream PR**, self-described as "not ready to be merged."

The mechanism, stripped of hype:

| Step | Trick |
|---|---|
| Prefill | Stream exact Q8 KV **one full-attention layer at a time** from pinned RAM over PCIe; a 2048-token ubatch takes ~350 ms, ~7 ms/layer, enough to hide a 500 MiB transfer |
| Decode | Can't stream — 200–300 µs/layer buys you ~15 MiB. So keep a 4× smaller compressed cache resident |
| Compression | Per-8K-chunk whitening transform fit to minimize **attention-weighted** error (query Gram matrix for K, `o_proj` Gram for V), then reverse water-filling bit allocation → ~2 bits/K, ~1 bit/V |
| Prefetch | Predict layer N's attention from layer N−2's hidden state, pull top-1024 rows, dedupe against a 4096-slot LRU of exact Q8 rows |

## What's genuinely clever

- **Computing attention in the code domain.** Instead of inverse-transforming every compressed key, they push `F⁻¹` onto the query and the per-chunk accumulator — `O(n_chunk·D²)` instead of `O(n_coarse·D²)`, ~8192× cheaper. That's why it's *faster*, not just smaller, and why decode improves +12–36% even on a 96 GB card where the full cache fits.
- **Bit allocation that follows the metric.** Allocating bits by `log₂(σ²)` after whitening in the *attention* metric (not plain MSE) is the right objective, and it's why 1.5 bits/dim doesn't collapse.
- **1 bit for V is defensible here.** Inkling-2-Mini sets `use_value_norm_no_gamma: true`, so V rows are unit-norm — you're quantizing direction on a sphere, and they drop the per-row gain word entirely. Model-specific, but correct.
- **N−2 lookahead + LRU.** Cross-layer residual similarity to prefetch two layers early, then exploit the fact that consecutive tokens hit the same system prompt/files. This is what turns "wait for PCIe" into "zero stall."

## Where the quote is wrong

> "1.5 bits" — it's 2 bits K + 1 bit V, and the doc says effective cost is **~2 bits** once per-chunk transform tables are counted. 1.5 is the honest average of the two, not the storage rate.

> "zero performance loss" — their own numbers: **KL divergence 0.0082, 97.8% top-1 agreement** against a BF16-KV reference. That's excellent, and it beats naive Q4 KV (0.0101 / 97.2%), but it isn't zero. The fair claim is "the KV compression costs about as much as the Q3 weight quantization you were already doing," which is what the SWE-bench/Terminal-Bench parity results actually show.

> "500K on 16 GB" — the architecture does half the work. Inkling-2-Mini has **only 4 full-attention layers out of 24**, 8 KV heads, head_dim 128, and a 1024-token sliding window on the rest. Q8 KV at 500K is only ~8.5 GiB to begin with. On a dense 32-layer/32-KV-head model the same trick would not produce 500K on 16 GB. They did test Qwen3.8-27B and SenseNova-Loop-9B, but "500K" is not a general number.

Also worth noting: they're upfront that the 2.1× prefill gain comes from the `posmask` optimization (deriving the causal mask instead of materializing a 16 KiB/token `kq_mask` — 6.7 GiB at 384K), *not* from KV offloading. That kind of honesty is a good sign.

## What I'd worry about

- **The sparsity assumption is the whole bet.** "Keep the top 64 attention weights and it still works" holds for coding trajectories, where attention concentrates on the system prompt and a few files. It's exactly the workload where needle-in-a-haystack or diffuse multi-document reasoning would break — and their eval suite (KL/top-1 on 25 coding prompts, SWE-bench, Terminal-Bench) doesn't test that.
- **Preview-grade ergonomics.** One slot only, no context shift, no cache reuse, CUDA only, 13 GiB of pinned host RAM (use a 32 GB machine), and you must run the display off the iGPU because an idle browser eats the 1 GiB of headroom you don't have.
- **Per-model tuning.** Chunk-fitted codebooks and thresholds mean each new architecture needs re-validation; `--kvq` currently special-cases `qwen35` and `inkling2`.
- **No independent replication.** 6 stars, issues are almost all their own PRs. Treat the benchmarks as vendor numbers until someone reproduces them.

**Bottom line:** the systems engineering is real and better than the tweet implies — the code-domain attention and the metric-weighted bit allocation are the parts worth stealing, and the two-tier split (stream during prefill, compress during decode) is a clean framing of why the two phases need opposite solutions. The marketing isn't wrong so much as load-bearing on one unusually KV-friendly model. Watch for the upstream PR and for anyone running long-context retrieval evals on it; that's where this either holds up or quietly falls apart.
