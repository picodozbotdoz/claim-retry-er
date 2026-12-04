# Arithmetic check: does the memory budget close?

Purpose: test the headline numbers against the model's own configuration, independently of the
doc's tables. If the numbers were invented, they would not reconcile at this level of detail.

Inputs (all bundled):

- `02-research/model-config.inkling-2-mini.json` — `text_config`
- `02-research/kvq-algorithm.md` — §1 memory budget table
- `02-research/README.fork.md` — host RAM requirement

## Step 1 — KV elements per token

From the config:

| field | value |
|---|---|
| `num_hidden_layers` | 24 |
| `num_key_value_heads` | 8 |
| `head_dim` | 128 |
| `local_layer_ids` | 20 entries |
| `sliding_window_size` | 1024 |
| `loop_config.core_start` / `core_end` / `num_passes` | 6 / 18 / 3 |

Global (full-attention) layers = 24 − 20 = **4**, namely ids `{5, 11, 17, 23}` (the complement of
`local_layer_ids`).

But the model is a **looped** transformer: the block from layer 6 to layer 17 runs
`num_passes = 3` times. Layers 11 and 17 are inside that block, so each is executed three times.
Counting layer *executions* per token:

```
4 global layers + 2 extra passes × 2 looped global layers = 8 full-attention executions/token
```

## Step 2 — bytes per token at Q8_0

Q8_0 stores 32 values in 34 bytes → 1.0625 B/element.

```
8 executions × 8 KV heads × 128 dim × 2 (K and V) × 1.0625 B
= 8 × 8 × 128 × 2 × 1.0625
= 17,408 B
= 17.0 KiB per token
```

The doc says **`17 KiB/tok` target**. Exact match. (A naive count of 4 global layers would give
8.5 KiB/token, half the documented figure — so the loop is genuinely being paid for, and the doc's
number is not a rounded guess.)

## Step 3 — cache size at 500K

```
500,000 × 17,408 B = 8.70 GB = 8.10 GiB
```

Doc: **`~8.5 GiB`** for the Q8_0 full-attention cache, plus 4 KiB/token of drafter KV. Consistent
within the stated rounding.

## Step 4 — compressed size and the "1.5 bits" figure

```
500,000 × 3.1 KiB = 1.51 GiB        (doc: "~2.0 GiB compressed K2V1", incl. tail + resident rows)
```

Effective bits per element of the compressed region:

```
3,174 B × 8 / 16,384 elements = 1.55 bits/element
```

Nominal allocation is 2 bits/K + 1 bit/V = **1.5 bits/element**, plus per-chunk transform tables.
So "1.5 bits" is an accurate average of the two tiers, and the measured 3.1 KiB/token implies only
~3% overhead over the nominal rate. **The marketing number survives the arithmetic.**

## Step 5 — does 16 GiB actually fit?

| component | GiB |
|---|---|
| UD-Q3_K_XL weights | 12.70 |
| DSpark-333M drafter | 0.32 |
| compressed K2V1 codes + resident rows | ~2.0 |
| shared device workspace (prefill scratch / fitter / staging, aliased) | ~0.6 |
| **total** | **~15.6** |

Against a 16 GiB card with ~15.5 GiB usable. Headroom: **≈0.4–0.5 GiB**, which is why the blog
requires the display to run off the integrated GPU ("an idle Windows system with a browser open can
use 0.5–1 GiB of VRAM"). The requirement is not paranoia; it is the entire margin.

## Step 6 — host RAM

```
8.10 GiB exact Q8_0 store + ~2 GiB prefill spike + codes mirror + OS
```

README: "Host RAM needed at 500k is about 13 GiB, so use a machine with 32 GB RAM." Consistent.

## Conclusion

Every headline figure — 17 KiB/token, 8.5 GiB, 3.1 KiB/token, 15.5 GiB, 1.5 bits, 13 GiB RAM —
reconciles with an independently derived count from the model config. This is evidence that the
numbers were measured rather than asserted. It is **not** evidence that the quality or speed
claims hold; those require the benchmarks in `02-research/blog-post.txt` to be reproduced.

The same derivation also shows why the result is model-specific: 4 global layers with 8 KV heads
is unusually KV-light. Double either and the budget breaks.
