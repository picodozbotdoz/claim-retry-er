# Provenance — every source, pinned

Retrieval window: **2026-12-04, 10:54–14:55 GMT+8** (`2026-12-04T02:54Z`–`06:55Z`).
All sources are public. No credentials were used beyond anonymous reads.

`fetch_sources.sh` re-downloads each artifact **by revision SHA, not by branch name**, and prints checksums. Run it and diff against the table below: if the HF hashes match, the upstream repository has not moved since this review.

---

## 1. Primary subject — the model

| Field | Value |
|---|---|
| Repository | `manina-ai/Manina-4B-HD-1.0` |
| URL | https://huggingface.co/manina-ai/Manina-4B-HD-1.0 |
| **Pinned revision (SHA)** | `a43fca875af8f911e381962f8e18b44e29d318dd` |
| Created | 2026-11-30T05:38:39Z |
| Last modified | 2026-12-03T16:35:47Z |
| At review time | 109 downloads, 9 likes, **0 community discussions** |
| Licence | `other` → Manina Research License 1.0 (non-commercial) |
| Base model | `Qwen/Qwen3.5-4B` |

### Files taken (→ `04-evidence/`)

| File | Bytes | SHA-256 |
|---|---:|---|
| `README.model-card.md` | 7,542 | `4921120c5f5a725ad2302fb489c48d0a3d81196cfa9066c5213d9c461dd57ced` |
| `LICENSE.Manina-Research-1.0.txt` | 8,488 | `ca40ae623c5da91ee91bd7379bd55a26938c49a886d4f5726dd01a757bfa4def` |
| `config.json` | 3,044 | `647564608eafb649c37238d117395c2de4c9caf53b7196245e0a9007b910bcc0` |
| `screenspot_v2.yaml` | 1,690 | `68f60bfa05d19e2be101a696c08cbcd2d9518e38b2ded8ddd61cc44d15374d97` |
| `manina_hd.py` | 10,511 | `e7770d833ed5e37e260ce7a421c0fc021011b51a19c1c8c7a048c184092d5377` |
| `screenspot_v2_predictions.jsonl` | 839,747 | `485d165b17aa4c0ccae77f541931c75120d89890b65f099b8df4162cba42c036` |

### Files deliberately not taken

| Path | Size | Reason |
|---|---:|---|
| `model-0000{1..5}-of-00005.safetensors` | 9.39 GB | Binary weights; no claim in this review depends on them |
| `locator.safetensors` | 48.7 MB | Binary; parameter count inferred arithmetically (48.7 MB / 4 B ≈ 12.2 M, fp32) and corroborated by reading the head definition |
| `tokenizer.json`, `vocab.json`, `merges.txt` | ~22 MB | Model plumbing |

---

## 2. Companion paper

| Field | Value |
|---|---|
| arXiv ID | `2612.00985` (v1) |
| URL | https://arxiv.org/abs/2612.00985 · HTML: https://arxiv.org/html/2612.00985v1 |
| Submitted | 2026-12-01 |
| Title | Manina-4B-HD-1.0: Single-Pass Mobile GUI Grounding at a 1,280-Token Visual Budget |
| Author | Henry Yuan (Manina AI) |
| Note | "Technical report, **2 tables**" · single author · not peer reviewed |
| DOI | 10.48550/arXiv.2612.00985 |

The abstract and both tables were read in full; the numbers in `REVIEW.md` are transcribed from Table 1 (ScreenSpot-v2) and Table 2 (iOSWorld). The paper is not vendored here — it is an arXiv preprint under its own terms; cite the version above.

---

## 3. Base model

| Field | Value |
|---|---|
| Repository | `Qwen/Qwen3.5-4B` |
| URL | https://huggingface.co/Qwen/Qwen3.5-4B |
| **Pinned revision (SHA)** | `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` |
| Licence | Apache-2.0 |
| Last modified | 2026-03-02T00:52:52Z |
| Used for | Confirming the base exists, its licence, and its architecture tag (`Qwen3_5ForConditionalGeneration`) |

**Not obtained:** the base model's ScreenSpot-v2 per-item predictions. This is finding F3 in `REVIEW.md` — the single most important missing artifact.

---

## 4. Companion hardware project (referenced, not vendored)

| Field | Value |
|---|---|
| Repository | `onehumanbeing/esp32-iphone-agent` |
| URL | https://github.com/onehumanbeing/esp32-iphone-agent |
| **Pinned commit** | `abaac922f89c86a0cb2c1da682da623e6990f0ce` |
| Branch / date | `main`, committed 2026-12-04T04:55:47Z |
| Licence | **MIT** (note: the repository and the model licence differ) |
| Size at review | 5,860 stars, 801 forks, created 2026-10-11 |
| Used for | `01-report/BUILD-GUIDE.md` — architecture, hardware, BLE/USB HID path, AirPlay relay |

Per instruction, the source tree is **not** included. To inspect it at the exact revision reviewed:

```bash
git clone https://github.com/onehumanbeing/esp32-iphone-agent
cd esp32-iphone-agent
git checkout abaac922f89c86a0cb2c1da682da623e6990f0ce
```

Only `README.md` and `LICENSE` were read. They are not redistributed here because the MIT licence requires carrying its notice; the canonical copies are at the commit above.

---

## 5. Referenced but not examined

| Item | Why not |
|---|---|
| `OS-Copilot/ScreenSpot-v2` (dataset) | The authors' per-item export already contains `file`, `instruction`, `gt_box_px` and `image_size` for all 1,272 rows, which is sufficient to recompute every metric. The image files themselves were not downloaded. |
| `henryht11111/Manina-4B-HD-1.0-Demo` (HF Space) | Referenced for the "~300 ms" claim; not needed to check the benchmark numbers. |
| `manina.ai/docs` (commercial API docs) | Marketing surface, not evidence. Quoted only as the destination of the card's UTM links. |
| Competitor numbers (UI-Venus, GUI-Owl) | Taken from the card's own table, which cites arXiv:2602.09082 and arXiv:2602.16855. Not re-run; competitor item counts in the scripts are back-computed from the quoted percentages and labelled as such. |

---

## 6. How the session record was captured

| Artifact | Origin |
|---|---|
| `03-raw-session/session-*.jsonl` | Verbatim copy of `~/.codebuddy/projects/workspace/2f8a7d30-….jsonl`, 77 records: 3 user messages, 3 assistant messages, 18 reasoning blocks, 24 tool calls, 23 tool results |
| `03-raw-session/tool-results/` | Verbatim rendered tool outputs referenced by the log |
| `02-transcript/` | Mechanically generated from the above by `05-reproduction/make_transcript.py` — re-runnable and diffable |

Nothing in the transcript was hand-edited. Reasoning blocks are reproduced unedited, including the incorrect first guesses.

**Excluded from the session record:** the agent runtime's trace spans and provider request payloads. These carry internal request context that is outside the scope of a review of the *subject*, and including them would mix the reviewing tool's internals into evidence about Manina's model. The conversation, every tool call, every tool result and all reasoning are complete without them.
