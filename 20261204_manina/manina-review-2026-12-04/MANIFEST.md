# Manifest

Every file in this package. Hashes are in `CHECKSUMS.sha256`, which covers all files listed here (the manifest and the checksum file itself are necessarily excluded from it).

**35 files · 2,500,742 bytes uncompressed**

| File | Bytes | Purpose |
|---|---:|---|
| `01-report/BUILD-GUIDE.md` | 7,056 | Separate question: the ESP32 architecture, three build paths, BOM, failure modes. |
| `01-report/REVIEW.md` | 20,421 | The review: verdict, scorecard, 12 findings, licence analysis, falsification criteria, appendices. |
| `01-report/SCORECARD.csv` | 3,775 | One row per claim: test performed, result, verdict, severity, evidence pointer. |
| `02-transcript/REDACTIONS.md` | 2,706 | The 13 removed reasoning blocks, listed by index and timestamp, plus which findings depend on which material. |
| `02-transcript/timeline.csv` | 14,467 | 206 timestamped events for indexing the transcript. |
| `02-transcript/transcript.md` | 315,938 | Generated session record: prompts, reasoning, tool calls, results. |
| `03-raw-session/session-2f8a7d30-9c21-4f0b-1d8a-9b3b36a90000.jsonl` | 1,042,198 | Agent session log, 230 records. Authoritative record; everything else derives from it. |
| `03-raw-session/tool-results/call_00_Cj7VVM6GK64uoxwvySyH9777-render-9e55af58.txt` | 8,785 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_ET_Cb1v5Jzs96mdHadBOG077918-render-4ba0093a.txt` | 10,517 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_ET_ERYpCjs3W51f6Rgblv0Q4293-render-5f721db4.txt` | 20,958 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_Y5UP4dDDwUrKzO3hWjNF5618-render-b81d9ab2.txt` | 11,013 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_YaXKrcwqum2lEmaVYL5X9284-render-f04f5dc9.txt` | 12,903 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_ajVgZep5NI8x55ROkfHg7889-ec6219be.txt` | 0 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_nwoNCWF2ERv9uuKZcUyr1371-50777aea.txt` | 219 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_xwHoMdY5A8e7Zoikq3eG6596-render-58dcfa46.txt` | 14,597 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_xyxfFLeGYEKbWFInhbIi1260-render-875d2671.txt` | 10,947 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_00_y83g7XVzRP9Np8MPp8gq4888-render-372c9783.txt` | 49,813 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_01_Ejqfkou7MFsob73R1Ikk1292-render-281d20ab.txt` | 13,693 | Verbatim rendered tool output referenced by the session log. |
| `03-raw-session/tool-results/call_01_Mvvit0wesLLIce3YT3yA0678-render-7b54a95c.txt` | 21,709 | Verbatim rendered tool output referenced by the session log. |
| `04-evidence/LICENSE.Manina-Research-1.0.txt` | 8,488 | The licence. Non-commercial, output-restricted. |
| `04-evidence/README.model-card.md` | 7,542 | The model card as served. Source of every claim under test. |
| `04-evidence/config.json` | 3,044 | Locator head hyperparameters (topk, iou_weight, decode default). |
| `04-evidence/manina_hd.py` | 10,511 | Inference code, 141 lines. Read to confirm the head is real. |
| `04-evidence/screenspot_v2.yaml` | 1,690 | Authors' self-reported eval results, as displayed by the HF widget. |
| `04-evidence/screenspot_v2_predictions.jsonl` | 839,747 | 1,272 per-item predictions. All accuracies recomputed from this. |
| `05-reproduction/check_license.py` | 2,948 | Locates operative licence clauses by line number. |
| `05-reproduction/expected_output.txt` | 9,413 | What a correct run prints, byte for byte. |
| `05-reproduction/make_transcript.py` | 5,854 | Regenerates 02-transcript/ from the raw log; diffable. |
| `05-reproduction/run_all.sh` | 1,086 | Runs the four checks, diffs against expected_output.txt. |
| `05-reproduction/verify_calibration.py` | 3,707 | AUC, reliability deciles, presence-head distribution, error breakdown. |
| `05-reproduction/verify_click_logic.py` | 4,044 | Independent point-in-box audit, box IoU distribution, hit/miss latency. |
| `05-reproduction/verify_screenspot.py` | 5,227 | Recomputes 7 accuracies, dataset integrity, Wilson CIs, competitor comparison. |
| `06-provenance/SOURCES.md` | 6,199 | Every URL, pinned revision SHA, retrieval timestamp, checksum. |
| `06-provenance/fetch_sources.sh` | 1,806 | Re-downloads each artifact by revision SHA and prints checksums. |
| `README.md` | 7,721 | Entry point: what this is, how to verify in 60s, scope, redactions, limits. |

## Reading order

1. `01-report/REVIEW.md` — the argument.
2. `05-reproduction/run_all.sh` — the proof.
3. `02-transcript/transcript.md` — the process, if you want to audit the reviewer.
4. `06-provenance/SOURCES.md` — the sources, if you want to audit the inputs.

## Not included, by design

| Excluded | Reason |
|---|---|
| Model weights (9.39 GB) | Binary; every claim is checkable from the prediction file |
| `tokenizer.json` / `vocab.json` / `merges.txt` | Model plumbing, no evidentiary value |
| Third-party repo source tree | URL + commit hash in `06-provenance/SOURCES.md` |
| arXiv PDF | Cite the version recorded in `SOURCES.md` |
| Agent runtime trace spans | Provider-level request context, outside the review's scope |
| 13 reasoning blocks | See `02-transcript/REDACTIONS.md` — reviewer-internal passages, no bearing on findings |

