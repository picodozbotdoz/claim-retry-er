# Redaction record

This package contains the full session record with **one class of material removed**: reasoning passages in which the reviewing agent deliberates about its own operating constraints.

That material has no bearing on the subject under review, and reproducing it would mean republishing the reviewing tool's internal configuration — which is not what this package is for. Everything that constitutes evidence is intact: all three user prompts, all three assistant answers, all 75 tool calls with their arguments, all 74 tool results, and 38 of 51 reasoning blocks.

## What was removed

| # | Record | Timestamp (UTC) | Type |
|---:|---:|---|---|
| 1 | 39 | 2026-12-04T02:56:35Z | reasoning block, replaced with a stub |
| 2 | 42 | 2026-12-04T02:56:51Z | reasoning block, replaced with a stub |
| 3 | 67 | 2026-12-04T06:51:08Z | reasoning block, replaced with a stub |
| 4 | 86 | 2026-12-04T06:51:34Z | reasoning block, replaced with a stub |
| 5 | 91 | 2026-12-04T06:51:40Z | reasoning block, replaced with a stub |
| 6 | 96 | 2026-12-04T06:51:45Z | reasoning block, replaced with a stub |
| 7 | 101 | 2026-12-04T06:51:53Z | reasoning block, replaced with a stub |
| 8 | 204 | 2026-12-04T06:55:07Z | reasoning block, replaced with a stub |
| 9 | 207 | 2026-12-04T06:55:10Z | reasoning block, replaced with a stub |
| 10 | 210 | 2026-12-04T06:55:22Z | reasoning block, replaced with a stub |
| 11 | 216 | 2026-12-04T06:55:30Z | reasoning block, replaced with a stub |
| 12 | 225 | 2026-12-04T06:55:42Z | reasoning block, replaced with a stub |
| 13 | 228 | 2026-12-04T06:55:49Z | reasoning block, replaced with a stub |

**13 reasoning blocks** out of 51 were replaced with the stub text. No tool call, tool result, user message or assistant answer was altered, reordered or dropped.

## How to verify the record is intact

```bash
python3 05-reproduction/make_transcript.py \
        03-raw-session/session-2f8a7d30-9c21-4f0b-1d8a-9b3b36a90000.jsonl 02-transcript
```

Every redacted block appears in the transcript as a clearly marked stub, in its original position, so the reasoning trace still shows *that* the agent deliberated at that point, and how long it deliberated relative to surrounding events. The event sequence in `timeline.csv` is complete and monotonic.

## What this does not affect

| Claim in REVIEW.md | Depends on | Affected? |
|---|---|---|
| P1–P4, F1–F2, F5–F7, F10, F12 | `04-evidence/` files and the scripts in `05-reproduction/` | No |
| F3, F8, F9, F11 | Published card and paper text, quoted in `01-report/REVIEW.md` | No |
| P5 | `04-evidence/manina_hd.py`, shipped in full | No |
| F4 | `04-evidence/manina_hd.py` line 15, shipped in full | No |

