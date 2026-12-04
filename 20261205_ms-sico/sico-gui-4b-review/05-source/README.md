# Source code

| File | What it is |
|---|---|
| `build_report.py` | Generator for the HTML review. Contains the chart geometry, all copy, and the data tables used for the bar and line charts. |
| `sico-gui-4b-review.html` | The deliverable. Self-contained: three inline SVGs, no external assets, no network calls. |
| `compute_stats.py` | Recomputes every derived figure in the review from `../06-data/tables/`. Standard library only. |
| `build_package.py` | The script that assembled this archive. Included so the selection and redaction rules are auditable rather than described second-hand. It expects the original machine's paths and is not meant to be re-run elsewhere. |
| `revisions/` | Editor snapshots captured during the session (`build_report.py@v2`…`@v12`, `compute_stats.py@v2`…`@v5`), showing how the layout was corrected after visual inspection. |

## Reproduce

```bash
cd 05-source
python3 compute_stats.py          # derived statistics
python3 build_report.py           # regenerates the HTML (writes to /workspace)
```

`build_report.py` hard-codes the output path as `/workspace/sico-gui-4b-review.html`.
Edit that line to run it elsewhere.

## Note on the HTML

The review is a static document. It makes no network requests and embeds no tracking.
The only JavaScript-free interactivity is `<details>` in the transcript renderer, which
is not used in the report itself.
