# Review package — `manina-ai/Manina-4B-HD-1.0`

A self-contained, independently checkable record of a critical review performed on **2026-12-04**.

It contains four things: the **review itself**, the **full session record** (including the agent's reasoning and every tool call), the **primary evidence** exactly as downloaded, and **runnable scripts** that recompute every number in the review from that evidence. Nothing in the report needs to be taken on trust — all of it can be re-derived offline in about five seconds.

---

## Start here

| If you want to… | Read |
|---|---|
| Know the conclusion | [`01-report/REVIEW.md`](01-report/REVIEW.md) — verdict, 12 findings, severity, what would change the answer |
| Check a specific claim | [`01-report/SCORECARD.csv`](01-report/SCORECARD.csv) — one row per claim, with the test that produced it |
| Verify the numbers yourself | `bash 05-reproduction/run_all.sh` |
| See how the review was actually conducted | [`02-transcript/transcript.md`](02-transcript/transcript.md) |
| Build the hardware side | [`01-report/BUILD-GUIDE.md`](01-report/BUILD-GUIDE.md) |
| Trace a source | [`06-provenance/SOURCES.md`](06-provenance/SOURCES.md) — URLs, commit hashes, checksums |

---

## Verify in 60 seconds

```bash
unzip manina-review-2026-12-04.zip
cd manina-review-2026-12-04

# 1. integrity of every file
sha256sum -c CHECKSUMS.sha256

# 2. recompute all 7 published accuracies, the click-logic audit,
#    the calibration analysis and the licence clause check (offline, ~5 s)
bash 05-reproduction/run_all.sh

# 3. optional: confirm the upstream sources have not moved
bash 06-provenance/fetch_sources.sh
```

Step 2 writes `05-reproduction/actual_output.txt` and diffs it against `expected_output.txt`. If the diff is empty, your machine reproduced the review's arithmetic exactly.

---

## What the review found

**The numbers are honest. The interpretation of them is not.**

Every published score reproduces to two decimals from the authors' own prediction file, the click metric is applied with no hidden tolerance, and the inference code is a genuine implementation. Those are real positives.

But the paper's two headline claims rest on **one item out of 501** and **eight items out of 211**, measured against a baseline whose per-item predictions were never released — which makes the one test that could settle it (McNemar on paired items) impossible to run. Separately, "open research weights" is contradicted by a non-commercial licence that also restricts the *outputs* and forbids redistributing quantised variants.

Full reasoning: [`01-report/REVIEW.md`](01-report/REVIEW.md).

---

## Contents

```
manina-review-2026-12-04/
├── README.md                  ← you are here
├── MANIFEST.md                file inventory with purpose
├── CHECKSUMS.sha256           SHA-256 of every file in this package
│
├── 01-report/
│   ├── REVIEW.md              the review: verdict, 12 findings, licensing, falsification criteria
│   ├── SCORECARD.csv          machine-readable claim → test → result
│   └── BUILD-GUIDE.md         ESP32 architecture and build paths (separate question)
│
├── 02-transcript/
│   ├── transcript.md          full session: prompts, reasoning, every tool call and result
│   ├── timeline.csv           206 events, timestamped (UTC), for indexing
│   └── REDACTIONS.md          what was removed and how to verify the record is intact
│
├── 03-raw-session/
│   ├── session-*.jsonl        agent session log, 230 records, verbatim except 13 documented
│   │                          reasoning-block removals (see 02-transcript/REDACTIONS.md)
│   └── tool-results/          verbatim tool outputs
│
├── 04-evidence/               primary sources, unmodified
│   ├── README.model-card.md   the claim source
│   ├── LICENSE.Manina-Research-1.0.txt
│   ├── config.json            locator head hyperparameters
│   ├── screenspot_v2.yaml     the authors' self-reported eval results
│   ├── manina_hd.py           inference code (141 lines)
│   └── screenspot_v2_predictions.jsonl   1,272 per-item predictions
│
├── 05-reproduction/
│   ├── run_all.sh             runs everything, diffs against expected output
│   ├── verify_screenspot.py   recomputes all accuracies + Wilson CIs
│   ├── verify_click_logic.py  independent point-in-box audit + box IoU + latency
│   ├── verify_calibration.py  AUC, reliability deciles, presence-head analysis
│   ├── check_license.py       locates operative clauses with line numbers
│   ├── make_transcript.py     regenerates 02-transcript/ from the raw log
│   └── expected_output.txt    what a correct run prints
│
└── 06-provenance/
    ├── SOURCES.md             every URL, pinned SHA, retrieval time, checksum
    └── fetch_sources.sh       re-download by revision SHA
```

---

## Scope and limits

**What this package can establish.** That the reported numbers are arithmetically correct; that the click metric is applied honestly; that the code is real; that the statistical margins are smaller than the sampling noise; that the licence forbids commercial use.

**Redactions.** 13 of 51 reasoning blocks were replaced with stubs. They discuss the reviewing agent's own operating constraints, which is not evidence about the subject and is not something this package should republish. Every user prompt, every assistant answer, all 75 tool calls and all 74 tool results are intact and unmodified. `02-transcript/REDACTIONS.md` lists each removal by record index and timestamp, and shows which findings depend on which material — none of them depend on the removed blocks.

**What it cannot establish.** Whether the model is *good* in deployment. The weights were never run — 9.39 GB and no GPU, and more importantly every published claim is checkable from the prediction file without them. The reviewer did not test the model on new screenshots, did not evaluate the commercial API, and did not re-run any competitor.

**Known gap in the subject, not in this package.** The base model's per-item predictions do not exist publicly. Finding F3 stands until they do.

---

## Notes on reading the session record

`02-transcript/transcript.md` includes the agent's **reasoning blocks verbatim** — including wrong first guesses and dead ends — except for the 13 blocks documented in `02-transcript/REDACTIONS.md`. That is deliberate: a review package that only shows clean reasoning is not auditable. Tool outputs are truncated to 4,000 characters in the transcript; the complete text is in `03-raw-session/`.

The transcript is generated, not written. Re-run `make_transcript.py` against the raw log and diff — if the shipped transcript had been edited, the diff would show it.

---

## Attribution and third-party material

| Material | Rights |
|---|---|
| `04-evidence/*` (model card, licence, config, eval YAML, `manina_hd.py`, predictions) | © Holomix Inc. / Manina AI. Reproduced unmodified for review and criticism. |
| Model weights | **Not included.** Non-commercial licence; see `01-report/REVIEW.md` §3. |
| arXiv:2612.00985 | Not vendored; cite the version recorded in `06-provenance/SOURCES.md`. |
| `onehumanbeing/esp32-iphone-agent` | MIT, © Henry Yuan. Source tree **not** included — URL and commit hash only, per instruction. |
| Review text, scripts, transcript generator | Produced for this review; use freely. |

The reviewer has no affiliation with Manina AI, Holomix Inc., or the authors of the subject model.
