#!/usr/bin/env python3
"""Render a CodeBuddy session .jsonl into a human-readable Markdown transcript.

Usage: render_transcript.py <session.jsonl> <out.md> [--tool-results DIR]
"""

import json
import re
import sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
MAX_OUT = 12000


def ts(ms):
    try:
        return datetime.fromtimestamp(int(ms) / 1000, TZ).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "?"


def fence(text):
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}\n{text}\n{ticks}"


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if isinstance(block, dict):
            parts.append(block.get("text", ""))
    return "\n".join(p for p in parts if p)


def pretty_args(raw):
    try:
        obj = json.loads(raw)
        return json.dumps(obj, indent=2, ensure_ascii=False)
    except Exception:
        return raw


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = [json.loads(line) for line in open(src, encoding="utf-8") if line.strip()]

    calls = {}
    for row in rows:
        if row.get("type") == "function_call":
            calls[row.get("callId")] = row

    counts = {"turns": 0, "tool_calls": 0, "reasoning": 0}
    for row in rows:
        if row.get("type") == "message" and row.get("role") == "user":
            t = text_of(row.get("content"))
            if "<task-notification>" not in t:
                counts["turns"] += 1
        elif row.get("type") == "function_call":
            counts["tool_calls"] += 1
        elif row.get("type") == "reasoning":
            counts["reasoning"] += 1

    model = next(
        (r.get("providerData", {}).get("model") for r in rows
         if r.get("type") == "function_call" and r.get("providerData", {}).get("model")),
        "?",
    )
    first = ts(rows[0].get("timestamp")) if rows else "?"
    last = ts(rows[-1].get("timestamp")) if rows else "?"

    out_lines = []
    w = out_lines.append
    w("# Session transcript\n")
    w(f"- Session: `{rows[0].get('sessionId', '?') if rows else '?'}`")
    w(f"- Working directory: `{rows[0].get('cwd', '?') if rows else '?'}`")
    w(f"- Model recorded on tool calls: `{model}`")
    w(f"- First record: {first} (UTC+8) · Last record: {last} (UTC+8)")
    w(f"- User turns: {counts['turns']} · Tool calls: {counts['tool_calls']} · "
      f"Reasoning blocks: {counts['reasoning']}")
    w("")
    w("Tool outputs are truncated at "
      f"{MAX_OUT} characters; the untruncated session JSONL sits beside this file. "
      "Reasoning blocks are the model's own working notes, included for auditability.\n")
    w("---\n")

    for row in rows:
        kind = row.get("type")
        when = ts(row.get("timestamp"))

        if kind == "message":
            role = row.get("role")
            body = text_of(row.get("content")).strip()
            if not body:
                continue
            if "<task-notification>" in body:
                w(f"### [{when}] Background task event\n")
                w("<details><summary>task notification</summary>\n")
                w(fence(body))
                w("\n</details>\n")
                continue
            if role == "user":
                # The per-turn context envelope is harness noise, not the request.
                body = re.sub(
                    r"<system-reminder data-role=\"user-context\">.*?</system-reminder>",
                    "",
                    body,
                    flags=re.S,
                ).strip()
                if not body:
                    continue
                w(f"## [{when}] User\n")
                if "<user_query>" in body:
                    head, _, rest = body.partition("<user_query>")
                    query, _, tail = rest.partition("</user_query>")
                    if head.strip():
                        w("<details><summary>message envelope</summary>\n")
                        w(fence(head.strip()))
                        w("\n</details>\n")
                    w(query.strip() + "\n")
                    if tail.strip():
                        w("<details><summary>trailing envelope</summary>\n")
                        w(fence(tail.strip()))
                        w("\n</details>\n")
                else:
                    w(body + "\n")
            else:
                w(f"## [{when}] Assistant\n")
                w(body + "\n")

        elif kind == "reasoning":
            text = text_of(row.get("content")) or ""
            if not text:
                raw = row.get("rawContent") or []
                text = "\n".join(b.get("text", "") for b in raw if isinstance(b, dict))
            text = text.strip()
            if text:
                w(f"<details><summary>reasoning · {when}</summary>\n")
                w(fence(text))
                w("\n</details>\n")

        elif kind == "function_call":
            name = row.get("name")
            args = pretty_args(row.get("arguments", ""))
            w(f"### [{when}] Tool call · `{name}` · `{row.get('callId')}`\n")
            w(fence(args) + "\n")

        elif kind == "function_call_result":
            status = row.get("status")
            output = row.get("output") or {}
            text = output.get("text", "") if isinstance(output, dict) else str(output)
            text = text.rstrip()
            truncated = len(text) > MAX_OUT
            if truncated:
                text = text[:MAX_OUT] + f"\n\n… truncated ({len(text)} chars total)"
            w(f"**Result** · {status}\n")
            w(fence(text) + "\n")

        elif kind == "file-history-snapshot":
            snap = row.get("snapshot") or {}
            files = list((snap.get("trackedFileBackups") or {}).keys())
            if files:
                w(f"*File-history snapshot at {when}: {', '.join(f'`{f}`' for f in files)}*\n")

    open(out, "w", encoding="utf-8").write("\n".join(out_lines))


if __name__ == "__main__":
    main()
