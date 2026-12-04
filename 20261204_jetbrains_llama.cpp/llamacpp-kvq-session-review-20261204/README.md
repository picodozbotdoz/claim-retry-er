# Review bundle — assessment of `--kvq` (two-tier KV cache) in `JetBrains-Hardware/llama.cpp`

**Exported:** 2026-12-04 15:14 +08:00
**Session:** `2f8a7d30-9c21-4f0b-1d8a-7af7ee693000`
**Pinned subject:**

| | |
|---|---|
| repo | `https://github.com/JetBrains-Hardware/llama.cpp` |
| branch | `inkling2-mini-500k` |
| commit | `77ca8d537bdba8ef3216596e7c84bdebed858b76` |
| commit date | 2026-12-03T17:34:59Z |
| commit subject | "Add link to blog post" |
| upstream | fork of `ggml-org/llama.cpp`, 141 ahead / 320 behind at export |

Everything in this bundle refers to that commit. It is immutable, so every check below will keep
working even after the branch moves.

---

## What this is

A frozen record of one research session that assessed a specific claim: that a two-tier KV cache
lets a 26B MoE model run with 500K tokens of context on a 16 GB GPU, with "zero performance loss",
and that it is faster and more accurate than naive Q4 KV.

The bundle is built so that **a reviewer who trusts nothing can re-derive every factual statement**
without re-running the session, without the model, and without a GPU.

## What it is not

Read this before drawing conclusions:

1. **No benchmarks were run.** No GPU was used, no model weights were downloaded, no inference was
   performed. Every quality number (KL divergence, top-1 agreement, SWE-bench, Terminal-Bench) and
   every speed number is a **vendor measurement quoted from JetBrains' blog**, marked
   `vendor-claim` in `03-source-evidence/claims.csv`. Treat them as unverified.
2. **No source tree and no binaries.** By request: the repo URL and commit hash are here instead,
   plus short verbatim excerpts for the specific lines the analysis relies on. `verify.sh` fetches
   and hashes the real blobs on demand.
3. **No internal model reasoning.** The session record here contains every user message, every
   visible reply, every tool call with its arguments, and every tool result — the full evidential
   trail. Model-internal deliberation records are excluded (they are not evidence about the
   subject). The transcript therefore shows *what was done and what came back*, not *how the
   conclusion was arrived at*.
4. **Opinions are labelled.** Sections 3–4 of `04-analysis/assessment.md` are judgement, not
   measurement. `claims.csv` keeps the two classes separate on purpose.

## Contents

```
.
├── README.md                     this file
├── MANIFEST.json                 every file, size, sha256; provenance block
├── 01-conversation/
│   ├── transcript.md             human-readable: all 3 turns, every tool call + result
│   ├── session-record.jsonl      machine record (reasoning records removed)
│   └── turn-index.json           turn/tool timeline
├── 02-research/
│   ├── retrieval-log.json        every URL fetched, with timestamp + sha256 + http status
│   ├── blog-post.html            raw capture of the JetBrains post
│   ├── blog-post.txt             extracted text (all vendor numbers come from here)
│   ├── README.fork.md            the fork's README at the pinned commit
│   ├── kvq-algorithm.md          the fork's own algorithm reference (196 lines)
│   ├── model-config.inkling-2-mini.json
│   └── api/                      GitHub + HuggingFace API snapshots (repo, org, branch,
│                                 commits, issues, compare, HF model cards)
├── 03-source-evidence/
│   ├── claims.csv                22 claims: id, class, source, file:line, verbatim, how to check
│   ├── blob-verification.txt     git blob hashes, local vs remote, at the pinned commit
│   └── excerpts/                 16 numbered excerpts with file:line headers
├── 04-analysis/
│   ├── assessment.md             the analysis, with evidence classes marked
│   └── arithmetic-check.md       independent derivation of the memory budget
├── 05-verification/
│   ├── verify.sh                 run this
│   ├── fetch-source.sh           clone the pinned commit if you want the full tree
│   └── expected-checks.tsv       the check table, machine-readable
└── 06-runtime/
    ├── app-log-full.log          application log for the session window (noisy, 46k lines)
    ├── app-log-extract.log       filtered: shell / tool lines only
    └── sandbox-center.log        sandbox lifecycle log
```

## Verify it

```bash
cd 05-verification
./verify.sh              # integrity + fetch pinned blobs + hash them + 18 literal claim checks
./verify.sh --offline    # integrity + checks against bundled copies only
```

Expected output ends with `result: N passed, 0 failed`. If any blob hash differs from the API,
the bundle has been altered — that check is byte-exact and does not depend on my code.

To get the full source tree at the pinned commit:

```bash
./05-verification/fetch-source.sh /tmp/llamacpp
```

## Reading order for a reviewer

1. `03-source-evidence/claims.csv` — what is being asserted, and where each assertion comes from.
2. `03-source-evidence/excerpts/01`, `02`, `04`, `05` — the five-line reason context shift and
   cache reuse are impossible here. This is the sharpest, most checkable finding in the bundle.
3. `04-analysis/arithmetic-check.md` — whether the memory numbers reconcile with the model config.
4. `02-research/blog-post.txt` — the vendor claims, unedited.
5. `04-analysis/assessment.md` — the argument built on 1–4.
6. `01-conversation/transcript.md` — the full trail, if you want to audit how the research was done.

## Known gaps a reviewer should push on

- No reproduction of any quality or speed number. The KLD/top-1 table is the one to reproduce first.
- No test on a non-coding corpus. The "attention concentration" argument is inferred from the
  mechanism, not measured.
- No soak test: the `kvq: fit failed` / `drops` counters are documented but never exercised under
  load in this session.
- Single hardware datapoint in the vendor material (RTX 5070 Ti, RTX 4090, RTX PRO 6000, DGX Spark).
