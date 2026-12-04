#!/usr/bin/env python3
"""
make_transcript.py — regenerate a human-readable transcript from the raw
agent session log, and emit a flat event index (timeline.csv).

Usage:
    python3 make_transcript.py <session.jsonl> <out_dir>

Deterministic: same input file -> byte-identical output (no timestamps of
generation are embedded). Any reviewer can re-run this and diff against the
shipped transcript.md to confirm it was not edited.
"""
import json
import sys
import csv
import os
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
TRUNC = 4000  # chars kept per tool result in the transcript


def ts(ms):
    d = datetime.fromtimestamp(ms / 1000.0, tz=CST)
    return d.strftime("%Y-%m-%d %H:%M:%S GMT+8"), d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blocks(rec):
    out = []
    for c in rec.get("content") or []:
        if isinstance(c, dict) and c.get("type") in ("input_text", "text", "output_text"):
            out.append(c.get("text", ""))
    return "\n\n".join(out)


def main():
    src, outdir = sys.argv[1], sys.argv[2]
    rows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
    rows.sort(key=lambda r: r.get("timestamp", 0))

    md = []
    events = []
    turn = 0
    skipped = {"session-meta": 0, "file-history-snapshot": 0}

    for r in rows:
        t = r.get("type")
        local, utc = ts(r["timestamp"]) if r.get("timestamp") else ("", "")

        if t in skipped:
            skipped[t] += 1
            continue

        if t == "message":
            role = r.get("role")
            body = blocks(r)
            if role == "user":
                turn += 1
                md.append(f"\n---\n\n## Turn {turn} — User\n\n`{local}` · `{utc}`\n")
                if "<system-reminder" in body:
                    i = body.find("<system-reminder")
                    j = body.find("</system-reminder>")
                    pre = body[:i].strip()
                    rem = body[i:j + len("</system-reminder>")] if j != -1 else body[i:]
                    post = body[j + len("</system-reminder>"):].strip() if j != -1 else ""
                    if pre:
                        md.append(pre + "\n")
                    md.append(f"<details><summary>system-reminder block (session context, not user-authored)</summary>\n\n```\n{rem}\n```\n\n</details>\n")
                    if post:
                        md.append("**User request:**\n\n" + post + "\n")
                else:
                    md.append(body + "\n")
                events.append([turn, utc, "user_message", "", f"{len(body)} chars"])
            else:
                md.append(f"\n## Turn {turn} — Assistant\n\n`{local}` · `{utc}`\n")
                md.append(body + "\n")
                events.append([turn, utc, "assistant_message", "", f"{len(body)} chars"])

        elif t == "reasoning":
            txt = "\n".join(b.get("text", "") for b in (r.get("rawContent") or []) if isinstance(b, dict))
            if not txt.strip():
                continue
            model = (r.get("providerData") or {}).get("requestModelName", "?")
            md.append(f"<details><summary>reasoning · {model}</summary>\n\n{txt}\n\n</details>\n")
            events.append([turn, utc, "reasoning", model, f"{len(txt)} chars"])

        elif t == "function_call":
            name = r.get("name", "?")
            try:
                args = json.loads(r.get("arguments") or "{}")
                argtxt = json.dumps(args, indent=2, ensure_ascii=False)
            except Exception:
                argtxt = str(r.get("arguments"))
            if len(argtxt) > TRUNC:
                argtxt = argtxt[:TRUNC] + f"\n... [truncated {len(argtxt) - TRUNC} chars]"
            md.append(f"<details><summary>→ tool call · <code>{name}</code></summary>\n\n```json\n{argtxt}\n```\n\n</details>\n")
            events.append([turn, utc, "tool_call", name, f"callId={r.get('callId')}"])

        elif t == "function_call_result":
            name = r.get("name", "?")
            status = r.get("status", "?")
            out = r.get("output") or {}
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            n = len(text)
            shown = text[:TRUNC]
            note = f"\n\n... [truncated {n - TRUNC} of {n} chars — full text in 03-raw-session/]" if n > TRUNC else ""
            md.append(f"<details><summary>← result · <code>{name}</code> · {status} · {n} chars</summary>\n\n```\n{shown}{note}\n```\n\n</details>\n")
            events.append([turn, utc, "tool_result", name, f"{n} chars · {status}"])

    header = f"""# Session Transcript

**Session ID:** `2f8a7d30-9c21-4f0b-1d8a-9b3b36a90000`
**Channel:** interactive CLI agent
**Subject:** critical review of `manina-ai/Manina-4B-HD-1.0` and the ESP32 iPhone-agent build path
**Turns:** {turn}

> This file is generated mechanically from `03-raw-session/session-2f8a7d30-9c21-4f0b-1d8a-9b3b36a90000.jsonl`
> by `05-reproduction/make_transcript.py`. Do not trust this file on its own — re-run the
> generator against the raw log and diff. Tool outputs are truncated to {TRUNC} characters here;
> the raw log holds the complete text.
>
> Reasoning blocks are the agent's own intermediate notes, reproduced verbatim and unedited.
> They are included because the point of this package is auditability, not presentation.

"""
    with open(os.path.join(outdir, "transcript.md"), "w", encoding="utf-8") as f:
        f.write(header + "\n".join(md) + "\n")

    with open(os.path.join(outdir, "timeline.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["turn", "utc", "event", "actor_or_tool", "detail"])
        w.writerows(events)

    print(f"turns={turn} events={len(events)} skipped={skipped}")


if __name__ == "__main__":
    main()
