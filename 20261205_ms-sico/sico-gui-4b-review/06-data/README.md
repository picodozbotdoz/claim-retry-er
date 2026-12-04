# Source data

| File | Provenance |
|---|---|
| `sico-gui-paper.txt` | `pdftotext -layout` of the Sico-GUI technical report at commit `e473a7e`. 20 pages. |
| `model-card-extract.md` | Verbatim text returned by the first WebFetch of the Hugging Face model card. |
| `mai-ui-arxiv-2512.22047.txt` | Text extraction of the MAI-UI HTML (arXiv v1), the source of all non-Sico AndroidWorld figures. |
| `tables/*.csv` | The paper's Tables 4 and 8, plus MAI-UI Table 6, transcribed for `compute_stats.py`. |

Tables 4 and 8 were transcribed by hand from the PDF. If a transcription error is found,
`compute_stats.py` will reproduce a wrong number — check it against `sico-gui-paper.txt`
before trusting the derived statistics.
