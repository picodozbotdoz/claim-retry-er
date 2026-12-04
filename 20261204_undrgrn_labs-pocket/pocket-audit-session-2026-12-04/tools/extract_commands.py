#!/usr/bin/env python3
"""Extract every shell command from a session .jsonl, in order, with its exit code."""

import json
import re
import sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))


def ts(ms):
    return datetime.fromtimestamp(int(ms) / 1000, TZ).strftime("%H:%M:%S")


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = [json.loads(line) for line in open(src, encoding="utf-8") if line.strip()]

    results = {r.get("callId"): r for r in rows if r.get("type") == "function_call_result"}
    tools = {}
    lines = [
        "# Shell commands, in order\n",
        "Every `Bash` call in the session, with its exit code. Working directory is "
        "given per command where it changed.\n",
    ]
    index = 0
    for row in rows:
        if row.get("type") != "function_call":
            continue
        name = row.get("name")
        tools[name] = tools.get(name, 0) + 1
        if name != "Bash":
            continue
        try:
            args = json.loads(row.get("arguments") or "{}")
        except Exception:
            args = {}
        command = args.get("command", "")
        timeout = args.get("timeout")
        res = results.get(row.get("callId")) or {}
        text = ((res.get("output") or {}).get("text") or "")
        match = re.search(r"Exit Code:\s*(-?\d+)", text)
        code = match.group(1) if match else "?"
        index += 1
        lines.append(f"## {index}. [{ts(row.get('timestamp'))}] exit {code}\n")
        if timeout:
            lines.append(f"*timeout: {timeout} ms*\n")
        ticks = "```"
        while ticks in command:
            ticks += "`"
        lines.append(f"{ticks}sh\n{command.rstrip()}\n{ticks}\n")

    lines.insert(
        3,
        "Tool call counts: "
        + ", ".join(f"`{k}` × {v}" for k, v in sorted(tools.items(), key=lambda kv: -kv[1]))
        + f".\n",
    )
    open(out, "w", encoding="utf-8").write("\n".join(lines))


if __name__ == "__main__":
    main()
