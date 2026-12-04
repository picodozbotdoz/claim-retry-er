# Provenance

Every external claim in the review traces to one of these.

## model card

- URL: https://huggingface.co/microsoft/Sico-GUI-4B
- revision: `4761338ce00b93ed396868a563c3034d8c4949e4`
- revision_date: 2026-12-04T11:47:49Z
- retrieved_utc: 2026-12-04T15:50:51Z
- note: Read via WebFetch; extracted text preserved in 06-data/model-card-extract.md

## technical report (PDF)

- URL: https://github.com/microsoft/Sico/blob/main/docs/papers/sico-gui.pdf
- repo: https://github.com/microsoft/Sico
- commit: `e473a7e42cd48bac5ae2cf9bed92edc8da9a4121`
- commit_date: 2026-12-04T13:35:16Z
- commit_subject: docs(papers): update the Sico-GUI technical report to four model sizes (#183)
- retrieved_utc: 2026-12-04T15:51:30Z
- bytes: 2195683
- sha256_prefix: `dcaa588196d145e4b9a7987f9db39a49`
- note: PDF excluded from the package as a binary; text extraction included.

## project repository (README, system prompt template)

- URL: https://github.com/microsoft/Sico
- commit: `e473a7e42cd48bac5ae2cf9bed92edc8da9a4121`
- commit_date: 2026-12-04T13:35:16Z
- retrieved_utc: 2026-12-04T15:53:10Z
- note: Source not vendored per request; pin the commit above to reproduce.

## base model

- URL: https://huggingface.co/Qwen/Qwen3.5-4B
- revision: `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`
- revision_date: 2026-03-02T00:52:52Z
- retrieved_utc: 2026-12-04T15:53:30Z
- note: Existence and identifier checked via the HF API; not downloaded.

## independent AndroidWorld comparison figures

- URL: https://arxiv.org/abs/2512.22047
- version: v1 (html: https://arxiv.org/html/2512.22047v1)
- retrieved_utc: 2026-12-04T15:54:00Z
- note: MAI-UI technical report, Table 6. Text extraction included.

## Deliberate exclusions

- **PDF and PNG binaries** — requested: no binaries
- **traces/1336/payloads/** — raw model request bodies; 3 of 31 embed the agent harness system prompt. Excluded to avoid redistributing vendor prompt text. Span-level traces are included and contain the same call structure.
- **/root/.codebuddy/system-prompt.md** — harness configuration, not session data
- **GitHub source tree of microsoft/Sico** — requested: URL + commit only
- **Model weights** — out of scope; see HF revision hashes above
