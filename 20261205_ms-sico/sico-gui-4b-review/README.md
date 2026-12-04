# Sico-GUI-4B review — audit package

Everything produced and consulted while reviewing
[`microsoft/Sico-GUI-4B`](https://huggingface.co/microsoft/Sico-GUI-4B), packaged so an
independent party can check the reasoning without access to this machine.

- **Session**: `2f8a7d30-9c21-4f0b-1d8b-4ccfa2eae000`
- **Window (UTC)**: 2026-12-04T15:50:51Z → 2026-12-04T16:05:20Z
- **Tool calls**: 101 · **Tokens**: 7,604,831 in / 76,767 out
- **Subject**: 4B Android GUI agent from Microsoft, released 4 Dec 2026

## Read in this order

| # | Path | Why |
|---|---|---|
| 1 | `05-source/sico-gui-4b-review.html` | The deliverable. Open in a browser. |
| 2 | `01-conversation/transcript.md` | What was asked and answered, in order. |
| 3 | `02-trajectory/tool-calls.tsv` | Every tool call with timing, tokens and status. |
| 4 | `05-source/compute_stats.py` | Recomputes every derived number. Run it. |
| 5 | `07-provenance/sources.json` | Exact commits and revisions used. |
| 6 | `06-data/` | The primary text the claims rest on. |

## What the review concluded

Sico-GUI-4B lifts Qwen3.5-4B from 37.4% to 54.3% on AndroidWorld across seven rounds of
data–model co-evolution, cheaply and without human labels. The review argues that:

1. The paper has **no ablation isolating the loop**, so the causal claim is untested.
2. At 4B, **~70% of the gain is explained by eliminating invalid output format** — the
   model learns to emit a parseable action, not to plan better (planning failures
   34.7 → 34.0).
3. At 0.8B the model gets **worse at planning** (33.3 → 45.7) while gaining overall.
4. Only the **9B** result shows genuine capability gain, and 9B still trails 7–8B peers.
5. Training tasks are synthesised from the benchmark's own 20 apps, so this measures
   in-domain adaptation, not general Android competence.

Each of those is checkable against `06-data/tables/` and `compute_stats.py`.

## Reproducing the numbers

```bash
cd 05-source
python3 compute_stats.py     # prints CIs, z-scores, and the format-share decomposition
```

Output should show, among other things:

```
4B  vs 9B : diff +7.2, SE 3.71, z 1.94 -> NOT significant
4B        +16.9    13.7      11.8%    70%
9B        +16.1     0.3       0.3%     2%
```

## Fidelity notes

- `01-conversation/transcript.jsonl` is the **verbatim** session record, copied unmodified.
  The `.md` render truncates long tool outputs and collapses harness context blocks;
  where they differ, the JSONL wins.
- Reasoning blocks are included. They show the analysis as it was actually formed,
  including the dead ends — for example, two WebFetch calls returned unrelated content
  and were retried with `curl`.
- Logs in `03-logs/` are the application log and sandbox log for the session window.
  **2 lines** of the application log echoed the CLI argv, which carries the
  agent harness system prompt; those lines are replaced with a marker and the count is
  stated here rather than hidden. Everything else is unmodified.

## What is *not* here, and why

| Excluded | Reason |
|---|---|
| PDF, PNG screenshots | binaries, as requested |
| `traces/*/payloads/` | 3 of 31 raw request bodies embed the agent harness system prompt |
| system prompt text | removed from 2 log lines (see fidelity notes); not otherwise redistributed |
| `microsoft/Sico` source tree | URL + commit `e473a7e` is sufficient to fetch it |
| Model weights | out of scope; HF revisions pinned in `07-provenance` |

## Known limitations of this package

- The AndroidWorld figures for non-Sico models come from a **third-party** table (MAI-UI),
  not from each model's own paper. Scaffolds differ, so the comparison is indicative.
- Table 4 and Table 8 were transcribed by hand from the PDF. A transcription error would
  propagate into `compute_stats.py`.
- The review was written on release day. **No independent replication exists.**
- The HTML report is a static document; the bar and line charts are inline SVG generated
  by `build_report.py`, not data-driven at view time.

Generated 2026-12-04T16:05:20Z.
