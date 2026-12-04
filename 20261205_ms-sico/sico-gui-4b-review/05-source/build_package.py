#!/usr/bin/env python3
"""Assemble the reviewable session package for the Sico-GUI-4B analysis."""
import ast
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile

ROOT = "/root/.codebuddy"
SID = "2f8a7d30-9c21-4f0b-1d8b-4ccfa2eae000"
ART = f"{ROOT}/artifact/{SID}"
ASSETS = f"{ART}/pkg_assets"
PKG = f"{ART}/pkg/sico-gui-4b-review"
OUT_ZIP = "/workspace/sico-gui-4b-review-package.zip"

TRANSCRIPT = f"{ROOT}/projects/workspace/{SID}.jsonl"


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lit(v):
    """Transcript stores nested structures as Python-repr strings."""
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return ast.literal_eval(v)
        except Exception:
            return v
    return v


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


# ------------------------------------------------------------------ load
records = [json.loads(line) for line in open(TRANSCRIPT, encoding="utf-8")]

calls, results = {}, {}
for r in records:
    if r.get("type") == "function_call":
        calls[r["callId"]] = r
    elif r.get("type") == "function_call_result":
        results[r["callId"]] = r

msgs = [r for r in records if r.get("type") == "message"]
start_ms = records[0]["timestamp"]
end_ms = records[-1]["timestamp"]

# ------------------------------------------------------------------ tree
if os.path.exists(f"{ART}/pkg"):
    shutil.rmtree(f"{ART}/pkg")
for d in ["01-conversation", "02-trajectory/traces", "03-logs", "04-tasks",
          "05-source/revisions", "06-data/tables", "07-provenance"]:
    os.makedirs(f"{PKG}/{d}", exist_ok=True)

# --------------------------------------------------------- 01 conversation
copy(TRANSCRIPT, f"{PKG}/01-conversation/transcript.jsonl")


def esc(text):
    """Neutralise literal HTML tags in prose so the render's own <details> stay balanced."""
    return text.replace("<details", "&lt;details").replace("</details", "&lt;/details")


def render_content(rec):
    parts = lit(rec.get("content"))
    out = []
    if isinstance(parts, list):
        for p in parts:
            if isinstance(p, dict) and p.get("type") in ("input_text", "text", "output_text"):
                out.append(p.get("text", ""))
    elif isinstance(parts, str):
        out.append(parts)
    return "\n".join(out)


def clip(text, n):
    text = text.strip()
    if len(text) <= n:
        return text
    return text[:n] + f"\n\n… [{len(text)-n:,} more characters in transcript.jsonl]"


md = [
    "# Sico-GUI-4B review — session transcript",
    "",
    f"- **Session id**: `{SID}`",
    f"- **Working directory**: `/workspace`",
    f"- **Started (UTC)**: {iso(start_ms)}",
    f"- **Last record (UTC)**: {iso(end_ms)}",
    f"- **Records**: {len(records)} ({len(msgs)} messages, {len(calls)} tool calls, "
    f"{sum(1 for r in records if r.get('type')=='reasoning')} reasoning blocks)",
    "",
    "> Rendered from `transcript.jsonl`, which is the authoritative record and is included",
    "> verbatim alongside this file. Long tool outputs are truncated here only; the full",
    "> text is in the JSONL. Harness-injected `<system-reminder>` blocks are collapsed.",
    "",
    "---",
    "",
]

seq = 0
for r in records:
    t = r.get("type")
    ts = iso(r["timestamp"])

    if t == "message":
        text = render_content(r)
        if r.get("role") == "user":
            reminder = "\n".join(re.findall(r"<system-reminder[^>]*>.*?</system-reminder>", text, re.S))
            body = re.sub(r"<system-reminder[^>]*>.*?</system-reminder>", "", text, flags=re.S)
            m = re.search(r"<user_query>\s*(.*?)\s*</user_query>", body, re.S)
            if m:
                body = m.group(1)
            body = body.strip()
            md.append(f"## User · {ts}\n")
            md.append(esc(body) + "\n")
            if reminder.strip():
                md.append("<details><summary>harness context block</summary>\n")
                md.append("````\n" + reminder.strip() + "\n````\n")
                md.append("</details>\n")
        else:
            if text.strip():
                md.append(f"## Assistant · {ts}\n")
                md.append(esc(text.strip()) + "\n")

    elif t == "reasoning":
        raw = lit(r.get("rawContent"))
        text = ""
        if isinstance(raw, list):
            text = "\n".join(p.get("text", "") for p in raw if isinstance(p, dict))
        elif isinstance(raw, str):
            text = raw
        if text.strip():
            md.append(f"<details><summary>reasoning · {ts}</summary>\n")
            md.append(esc(text.strip()) + "\n")
            md.append("</details>\n")

    elif t == "function_call":
        seq += 1
        args = lit(r.get("arguments"))
        if isinstance(args, dict):
            args = json.dumps(args, indent=2, ensure_ascii=False)
        md.append(f"### {seq:02d}. `{r.get('name')}` · {ts}\n")
        md.append("````json\n" + clip(str(args), 1600) + "\n````\n")

    elif t == "function_call_result":
        res = results.get(r["callId"], {})
        out = lit(r.get("output"))
        text = ""
        if isinstance(out, dict):
            text = out.get("text", "") or json.dumps(out, ensure_ascii=False)
        elif isinstance(out, list):
            text = "\n".join(p.get("text", "") for p in out if isinstance(p, dict))
        else:
            text = str(out)
        md.append(f"<details><summary>result · {r.get('status')} · {len(text):,} chars</summary>\n")
        md.append("````\n" + clip(text, 2500) + "\n````\n")
        md.append("</details>\n")

write(f"{PKG}/01-conversation/transcript.md", "\n".join(md))

# ----------------------------------------------------------- 02 trajectory
rows = []
seq = 0
for r in records:
    if r.get("type") != "function_call":
        continue
    seq += 1
    pd = lit(r.get("providerData")) or {}
    res = results.get(r["callId"], {})
    dur = (res.get("timestamp", r["timestamp"]) - r["timestamp"]) / 1000
    args = lit(r.get("arguments")) or {}
    summ = ""
    if isinstance(args, dict):
        for k in ("url", "file_path", "path", "command", "pattern", "query"):
            if k in args:
                summ = str(args[k]).replace("\n", " ")[:150]
                break
        if not summ:
            summ = json.dumps(args, ensure_ascii=False)[:150]
    usage = pd.get("rawUsage") or {}
    rows.append({
        "seq": seq,
        "utc": iso(r["timestamp"]),
        "tool": r.get("name"),
        "model": pd.get("requestModelName", ""),
        "prompt_tokens": usage.get("prompt_tokens", ""),
        "completion_tokens": usage.get("completion_tokens", ""),
        "status": res.get("status", "no-result"),
        "duration_s": f"{dur:.1f}",
        "target": summ,
    })

with open(f"{PKG}/02-trajectory/tool-calls.tsv", "w", encoding="utf-8", newline="\n") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter="\t")
    w.writeheader()
    w.writerows(rows)

# timeline
tot_p = sum(int(x["prompt_tokens"] or 0) for x in rows)
tot_c = sum(int(x["completion_tokens"] or 0) for x in rows)
tool_counts = {}
for x in rows:
    tool_counts[x["tool"]] = tool_counts.get(x["tool"], 0) + 1

tl = [
    "# Trajectory timeline",
    "",
    f"Wall clock: **{iso(start_ms)} → {iso(end_ms)}** "
    f"({(end_ms-start_ms)/60000:.0f} min).",
    "",
    f"- Tool calls: **{len(rows)}**",
    f"- Tokens: **{tot_p:,}** prompt / **{tot_c:,}** completion "
    f"(cumulative; the context is re-sent on every model call, so prompt tokens are not a "
    f"measure of unique content)",
    "",
    "| Tool | Calls |",
    "|---|---|",
]
for k, v in sorted(tool_counts.items(), key=lambda kv: -kv[1]):
    tl.append(f"| `{k}` | {v} |")
tl.append("")

starts = [r["timestamp"] for r in records if r.get("type") == "message" and r.get("role") == "user"]
starts.append(end_ms + 1)
for i in range(len(starts) - 1):
    t0, t1 = starts[i], starts[i + 1]
    calls_in = [r for r in records if r.get("type") == "function_call" and t0 <= r["timestamp"] < t1]
    per_tool = {}
    for r in calls_in:
        per_tool[r.get("name")] = per_tool.get(r.get("name"), 0) + 1
    q = ""
    for r in records:
        if r.get("type") == "message" and r.get("role") == "user" and r["timestamp"] == t0:
            txt = render_content(r)
            txt = re.sub(r"<system-reminder[^>]*>.*?</system-reminder>", "", txt, flags=re.S)
            m = re.search(r"<user_query>\s*(.*?)\s*</user_query>", txt, re.S)
            q = (m.group(1) if m else txt).strip().replace("\n", " ")
            break
    tl += [
        f"## Turn {i+1} · {iso(t0)}",
        "",
        f"> {q[:420]}",
        "",
        f"- wall clock: ~{(t1 - t0) / 60000:.0f} min",
        f"- tool calls: {len(calls_in)} — " + ", ".join(f"`{k}` ×{v}" for k, v in sorted(per_tool.items(), key=lambda kv: -kv[1])),
        "",
    ]

write(f"{PKG}/02-trajectory/timeline.md", "\n".join(tl))

# traces
trace_map = {
    "trace_1bdb84db93eb4f42a16538262deb4845.jsonl": "turn1-main-agent.jsonl",
    "trace_d3b0b672e2fb40c991395e4e51460c0c.jsonl": "turn2-main-agent.jsonl",
    "trace_cb3168075e7b43f8977173ef82777cd7.jsonl": "aux-conversation-topic-1.jsonl",
    "trace_ba84f21d9efe4a55b0ddc6ff9b558662.jsonl": "aux-conversation-topic-2.jsonl",
}
for src, dst in trace_map.items():
    p = f"{ROOT}/traces/1336/{src}"
    if os.path.exists(p):
        copy(p, f"{PKG}/02-trajectory/traces/{dst}")

# ---------------------------------------------------------------- 03 logs
def redact_prompt_lines(path):
    """The CLI argv carries the harness system prompt; two log lines echo it.

    Replace any line containing a sampled window of the prompt with a marker,
    preserving the timestamp/level prefix so the log stays readable.
    """
    sp_path = f"{ROOT}/system-prompt.md"
    if not os.path.exists(sp_path):
        return 0, 0
    sp = open(sp_path, encoding="utf-8", errors="replace").read()
    windows = [sp[i:i + 48] for i in range(0, max(1, len(sp) - 48), 900) if len(sp[i:i + 48]) == 48]
    raw = open(path, encoding="utf-8", errors="replace").read()
    lines = raw.split("\n")
    hit = 0
    out = []
    for line in lines:
        if any(w in line for w in windows):
            hit += 1
            m = re.match(r"^(\[[^\]]+\]\s*\[[^\]]+\]\s*\[pid=\d+\]\s*\[[^\]]+\])", line)
            prefix = m.group(1) if m else ""
            out.append(prefix + "  [REDACTED: line echoed the CLI argv, which carries the "
                       f"agent harness system prompt ({len(line):,} chars)]")
        else:
            out.append(line)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    return hit, len(lines)


app_log = f"{ROOT}/logs/2026-12-04/workspace__eab0d61a99b6696edb3d2aff87b585e8.log"
redactions = 0
if os.path.exists(app_log):
    dst = f"{PKG}/03-logs/app-2026-12-04.log"
    copy(app_log, dst)
    redactions, total_lines = redact_prompt_lines(dst)
for f in os.listdir(f"{ROOT}/logs/sandbox/20261204"):
    if f.endswith(".log"):
        copy(f"{ROOT}/logs/sandbox/20261204/{f}", f"{PKG}/03-logs/{f}")
        redact_prompt_lines(f"{PKG}/03-logs/{f}")

# --------------------------------------------------------------- 04 tasks
write(f"{PKG}/04-tasks/README.md", """# Task objects

**None were created.** This session ran as a linear sequence of tool calls and did not
use the task-tracking tools (`TaskCreate` / `TaskUpdate`), so `/root/.codebuddy/tasks`
does not exist and there is no plan file (`/root/.codebuddy/plan` is absent too).

The work plan lived in the assistant's reasoning blocks, which are preserved verbatim in
`../01-conversation/transcript.jsonl` (record type `reasoning`) and rendered as collapsible
sections in `../01-conversation/transcript.md`.

For auditing purposes the effective plan was:

1. Fetch the model card.
2. Fetch the technical report (PDF) and extract text; fetch the repo README.
3. Find an independent AndroidWorld comparison table (MAI-UI report).
4. Check statistical significance of the claimed deltas.
5. Decompose the gain using the paper's own error table.
6. Build the HTML report; render and visually inspect it; fix layout defects.
""")

# -------------------------------------------------------------- 05 source
copy(f"{ART}/build_report.py", f"{PKG}/05-source/build_report.py")
copy("/workspace/sico-gui-4b-review.html", f"{PKG}/05-source/sico-gui-4b-review.html")
copy(f"{ASSETS}/compute_stats.py", f"{PKG}/05-source/compute_stats.py")
copy(f"{ART}/build_package.py", f"{PKG}/05-source/build_package.py")

hist = f"{ROOT}/file-history/{SID}"


def classify_revision(path):
    """Identify which source file a snapshot belongs to, by content not by hash."""
    head = open(path, encoding="utf-8", errors="replace").read(600)
    if "Generates a self-contained HTML review" in head:
        return "build_report.py"
    if "compute_stats.py" in head:
        return "compute_stats.py"
    if "Assemble the reviewable session package" in head:
        return "build_package.py"
    return None


kept_rev = 0
if os.path.isdir(hist):
    for f in sorted(os.listdir(hist), key=lambda s: int(s.split("@v")[-1])):
        src = os.path.join(hist, f)
        kind = classify_revision(src)
        if kind is None or kind == "build_package.py":
            continue  # packaging machinery, not part of the analysis
        ver = f.split("@v")[-1]
        copy(src, f"{PKG}/05-source/revisions/{kind}@v{ver}")
        kept_rev += 1

write(f"{PKG}/05-source/README.md", """# Source code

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
""")

# ---------------------------------------------------------------- 06 data
copy(f"{ART}/sico-gui.txt", f"{PKG}/06-data/sico-gui-paper.txt")
copy(f"{ART}/mai.txt", f"{PKG}/06-data/mai-ui-arxiv-2512.22047.txt")

# model card extract from the first WebFetch result
card = ""
for r in records:
    if r.get("type") == "function_call_result" and r.get("name") == "WebFetch":
        out = lit(r.get("output"))
        t = out.get("text", "") if isinstance(out, dict) else str(out)
        if "Sico-GUI" in t and len(t) > 2000:
            card = t
            break
if card:
    write(f"{PKG}/06-data/model-card-extract.md",
          "# Model card as retrieved\n\n> Captured by the first WebFetch call in the session.\n"
          "> Verbatim text returned by the tool, not a re-typing.\n\n---\n\n" + card)

# tables
write(f"{PKG}/06-data/tables/table4_main.csv",
      "size,base,sico\n0.8B,12.4,29.0\n2B,12.1,41.1\n4B,37.4,54.3\n9B,45.4,61.5\n")

write(f"{PKG}/06-data/tables/table8_errors.csv", """model,base_invalid_format,sico_invalid_format,base_grounding,sico_grounding,base_ui,sico_ui,base_planning,sico_planning,base_total,sico_total,base_false_completion,sico_false_completion
0.8B,22.7,0.0,6.3,5.7,35.3,29.0,33.3,45.7,97.7,80.3,74.1,55.4
2B,23.0,0.0,4.7,3.3,24.3,18.0,48.3,44.3,100.3,65.7,80.1,41.6
4B,13.7,0.0,4.0,2.3,18.3,11.7,34.7,34.0,70.7,48.0,42.5,32.6
9B,0.3,0.0,4.3,2.3,16.3,11.0,41.7,29.7,62.7,43.0,30.5,26.4
""")

write(f"{PKG}/06-data/tables/external_androidworld.csv",
      """model,params,success,source
ScaleCUA-3B,3B,23.7,MAI-UI Table 6
Ferret-UI Lite-3B,3B,28.0,MAI-UI Table 6
UI-TARS-1.5-7B,7B,30.0,MAI-UI Table 6
UI-TARS-7B,7B,33.0,MAI-UI Table 6
Qwen3-VL-2B,2B,36.4,MAI-UI Table 6
UI-TARS-SFT-72B,72B,46.6,MAI-UI Table 6
Qwen3-VL-8B,8B,47.6,MAI-UI Table 6
UI-Venus-7B,7B,49.1,MAI-UI Table 6
MAI-UI-2B,2B,49.1,MAI-UI Table 6
Qwen3-VL-32B,32B,57.3,MAI-UI Table 6
Seed1.5-VL,-,62.1,MAI-UI Table 6
Qwen3-VL-235B-A22B,235B,63.7,MAI-UI Table 6
UI-TARS-1.5,-,64.2,MAI-UI Table 6
UI-Venus-72B,72B,65.9,MAI-UI Table 6
GUI-Owl-7B,7B,66.4,MAI-UI Table 6
Step-GUI-8B,8B,67.7,MAI-UI Table 6
Gemini-2.5-Pro,-,69.7,MAI-UI Table 6
Seed1.8,-,70.7,MAI-UI Table 6
MAI-UI-8B,8B,70.7,MAI-UI Table 6
UI-TARS-2,230B,73.3,MAI-UI Table 6
MAI-UI-32B,32B,73.3,MAI-UI Table 6
MAI-UI-235B-A22B,235B,76.7,MAI-UI Table 6
""")

write(f"{PKG}/06-data/README.md", """# Source data

| File | Provenance |
|---|---|
| `sico-gui-paper.txt` | `pdftotext -layout` of the Sico-GUI technical report at commit `e473a7e`. 20 pages. |
| `model-card-extract.md` | Verbatim text returned by the first WebFetch of the Hugging Face model card. |
| `mai-ui-arxiv-2512.22047.txt` | Text extraction of the MAI-UI HTML (arXiv v1), the source of all non-Sico AndroidWorld figures. |
| `tables/*.csv` | The paper's Tables 4 and 8, plus MAI-UI Table 6, transcribed for `compute_stats.py`. |

Tables 4 and 8 were transcribed by hand from the PDF. If a transcription error is found,
`compute_stats.py` will reproduce a wrong number — check it against `sico-gui-paper.txt`
before trusting the derived statistics.
""")

# ---------------------------------------------------------- 07 provenance
sources = {
    "generated_utc": iso(int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)),
    "subject": "microsoft/Sico-GUI-4B model review",
    "sources": [
        {
            "role": "model card",
            "url": "https://huggingface.co/microsoft/Sico-GUI-4B",
            "type": "huggingface_model",
            "revision": "4761338ce00b93ed396868a563c3034d8c4949e4",
            "revision_date": "2026-12-04T11:47:49Z",
            "retrieved_utc": "2026-12-04T15:50:51Z",
            "note": "Read via WebFetch; extracted text preserved in 06-data/model-card-extract.md",
        },
        {
            "role": "technical report (PDF)",
            "url": "https://github.com/microsoft/Sico/blob/main/docs/papers/sico-gui.pdf",
            "type": "github_file",
            "repo": "https://github.com/microsoft/Sico",
            "commit": "e473a7e42cd48bac5ae2cf9bed92edc8da9a4121",
            "commit_date": "2026-12-04T13:35:16Z",
            "commit_subject": "docs(papers): update the Sico-GUI technical report to four model sizes (#183)",
            "retrieved_utc": "2026-12-04T15:51:30Z",
            "raw_url": "https://raw.githubusercontent.com/microsoft/Sico/e473a7e42cd48bac5ae2cf9bed92edc8da9a4121/docs/papers/sico-gui.pdf",
            "bytes": 2195683,
            "sha256_prefix": "dcaa588196d145e4b9a7987f9db39a49",
            "note": "PDF excluded from the package as a binary; text extraction included.",
        },
        {
            "role": "project repository (README, system prompt template)",
            "url": "https://github.com/microsoft/Sico",
            "type": "github_repo",
            "commit": "e473a7e42cd48bac5ae2cf9bed92edc8da9a4121",
            "commit_date": "2026-12-04T13:35:16Z",
            "retrieved_utc": "2026-12-04T15:53:10Z",
            "note": "Source not vendored per request; pin the commit above to reproduce.",
        },
        {
            "role": "base model",
            "url": "https://huggingface.co/Qwen/Qwen3.5-4B",
            "type": "huggingface_model",
            "revision": "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a",
            "revision_date": "2026-03-02T00:52:52Z",
            "retrieved_utc": "2026-12-04T15:53:30Z",
            "note": "Existence and identifier checked via the HF API; not downloaded.",
        },
        {
            "role": "independent AndroidWorld comparison figures",
            "url": "https://arxiv.org/abs/2512.22047",
            "type": "arxiv",
            "version": "v1 (html: https://arxiv.org/html/2512.22047v1)",
            "retrieved_utc": "2026-12-04T15:54:00Z",
            "note": "MAI-UI technical report, Table 6. Text extraction included.",
        },
    ],
    "excluded": [
        {"what": "PDF and PNG binaries", "why": "requested: no binaries"},
        {"what": "traces/1336/payloads/", "why": "raw model request bodies; 3 of 31 embed the "
         "agent harness system prompt. Excluded to avoid redistributing vendor prompt text. "
         "Span-level traces are included and contain the same call structure."},
        {"what": "/root/.codebuddy/system-prompt.md", "why": "harness configuration, not session data"},
        {"what": "GitHub source tree of microsoft/Sico", "why": "requested: URL + commit only"},
        {"what": "Model weights", "why": "out of scope; see HF revision hashes above"},
    ],
}
write(f"{PKG}/07-provenance/sources.json", json.dumps(sources, indent=2) + "\n")

prov_md = ["# Provenance", "", "Every external claim in the review traces to one of these.", ""]
for s in sources["sources"]:
    prov_md += [f"## {s['role']}", "", f"- URL: {s['url']}"]
    for k in ("repo", "commit", "commit_date", "commit_subject", "revision", "revision_date",
              "version", "retrieved_utc", "bytes", "sha256_prefix", "note"):
        if k in s:
            prov_md.append(f"- {k}: `{s[k]}`" if k in ("commit", "revision", "sha256_prefix") else f"- {k}: {s[k]}")
    prov_md.append("")
prov_md += ["## Deliberate exclusions", ""]
for e in sources["excluded"]:
    prov_md.append(f"- **{e['what']}** — {e['why']}")
write(f"{PKG}/07-provenance/sources.md", "\n".join(prov_md) + "\n")

# ---------------------------------------------------------------- README
readme = f"""# Sico-GUI-4B review — audit package

Everything produced and consulted while reviewing
[`microsoft/Sico-GUI-4B`](https://huggingface.co/microsoft/Sico-GUI-4B), packaged so an
independent party can check the reasoning without access to this machine.

- **Session**: `{SID}`
- **Window (UTC)**: {iso(start_ms)} → {iso(end_ms)}
- **Tool calls**: {len(rows)} · **Tokens**: {tot_p:,} in / {tot_c:,} out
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
  **{redactions} lines** of the application log echoed the CLI argv, which carries the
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

Generated {iso(int(dt.datetime.now(dt.timezone.utc).timestamp()*1000))}.
"""
write(f"{PKG}/README.md", readme)

# -------------------------------------------------------------- manifest
lines = []
for dirpath, dirnames, filenames in os.walk(PKG):
    dirnames.sort()
    for fn in sorted(filenames):
        p = os.path.join(dirpath, fn)
        rel = os.path.relpath(p, PKG)
        lines.append((rel, os.path.getsize(p), sha256(p)))

with open(f"{PKG}/MANIFEST.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write(f"{'bytes':>10}  {'sha256':<16}  path\n")
    f.write("-" * 78 + "\n")
    for rel, size, h in lines:
        f.write(f"{size:>10}  {h[:16]}  {rel}\n")
    f.write("-" * 78 + "\n")
    f.write(f"{sum(s for _, s, _ in lines):>10}  {'':<16}  {len(lines)} files\n")

with open(f"{PKG}/checksums.sha256", "w", encoding="utf-8", newline="\n") as f:
    for rel, _, h in lines:
        f.write(f"{h}  {rel}\n")

# ------------------------------------------------------------------- zip
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for dirpath, dirnames, filenames in os.walk(PKG):
        dirnames.sort()
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            z.write(p, os.path.join("sico-gui-4b-review", os.path.relpath(p, PKG)))

print(f"files: {len(lines)}")
print(f"uncompressed: {sum(s for _, s, _ in lines)/1024:.0f} KB")
print(f"zip: {os.path.getsize(OUT_ZIP)/1024:.0f} KB -> {OUT_ZIP}")
