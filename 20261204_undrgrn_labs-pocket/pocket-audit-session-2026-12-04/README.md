# pocket claim audit — session archive

Everything behind the audit of [`undrgrnd-labs/pocket`](https://github.com/undrgrnd-labs/pocket)
and its bug-hunting demo: the conversation, the tool calls, the evidence, the
measurements, and the code I wrote. Intended for independent review.

- Session: `2f8a7d30-9c21-4f0b-1d8a-a9ba4e69c000`
- Date: 2026-12-04, ~11:58–12:20 UTC+8
- Model recorded on tool calls: `deepseek-v4.1-flash-sg` (harness: CodeBuddy CLI)
- Working directory: `/workspace`
- Deliverable under review: `report/pocket-claim-audit.md`

## Read this first

1. **`report/pocket-claim-audit.md`** — the audit itself. Claim-by-claim table,
   measurements, and the kernel cross-check.
2. **`transcript/conversation.md`** — the full session, in order: user turns,
   assistant turns, every tool call with its arguments, every result, and the
   model's reasoning blocks (collapsed, for auditability).
3. **`evidence/commands.md`** — all 97 shell commands in execution order with
   exit codes. This is the shortest path to reproducing the work.
4. **`evidence/repo-pins.md`** — repo URLs and the exact commits used.

## Contents

```
report/
  pocket-claim-audit.md        the audit (same file as /workspace)
transcript/
  session.jsonl                raw session record, one JSON object per line
  conversation.md              human-readable rendering of the above
  tool-results/                rendered tool outputs referenced by the session
trajectory/
  traces/*.jsonl               runtime spans: turn/tool/generation timing
  session-runtime.json         process/session metadata
logs/
  bg-tasks/*.log               stdout/stderr of the four background commands
evidence/
  commands.md                  every shell command, in order, with exit codes
  repo-pins.md                 URLs, commit hashes, local modifications
  tests-summary.md             614 pass / 2 root-only failures, explained
  tests-full.txt               full `cargo test --workspace` output
  measurements.txt             boot-time and memory benchmark output
  environment.txt              host, CPU, RAM, toolchain versions
code/
  examples/boot.rs             benchmark I wrote (the only repo change)
  file-history/                harness backups of files edited this session
tools/
  render_transcript.py         how conversation.md was produced
  extract_commands.py          how commands.md was produced
```

## Reproduce the key numbers

```sh
git clone --depth 100 https://github.com/undrgrnd-labs/pocket.git
cd pocket && git checkout 3309fa2e3fadb0a33db07c10e4d73181a2db1951

# 614 tests (as non-root; two permission tests fail as root)
cargo test --workspace --release

# my benchmark: sandbox build, engine instantiation, N live agents
cp <this-archive>/code/examples/boot.rs crates/pocket-wasmtime/examples/
cargo run --release -p pocket-wasmtime --example boot -- 500 1000
```

Expected, on 32 vCPU / 123 GiB:

```
sandbox build          median ~5–6 µs
WasmRunner::new        median ~3.07 ms
+ start + first tick   median ~3.20 ms
1,000 live agents      ~1.02 GiB RSS (~979 KiB each), ~3.3 s serial
```

## Scope and exclusions

Included: everything produced by this session — conversation, reasoning, tool
calls and results, traces, background logs, the audit, the benchmark source,
and the evidence files.

Excluded, deliberately:

- **Source of the two GitHub repos.** Only URLs and commit hashes, per the
  request. Re-clone with the pins in `evidence/repo-pins.md`.
- **Binaries.** `cc/wcc.wasm` (537 KB), the libc sysroot, and all `target/`
  build output are not here; they are reproducible from the repos.
- **Harness internals.** The application log
  (`~/.codebuddy/logs/.../workspace__*.log`, 5.2 MB) and the trace *payload*
  blobs contain the harness's own configuration and system prompt. They are not
  part of the audit record and are not included. The trace spans themselves
  (`trajectory/traces/*.jsonl`) contain only prompt text, span names, timings
  and token counts, and are included.
- **Task list.** None was created; the session used no task tracker, so there
  is nothing to include. The background-command notifications are preserved in
  the transcript.

## Known limits of this archive

- The transcript is a snapshot taken immediately before the zip was written.
  The packaging step itself and the final chat reply are therefore not inside
  it; everything up to that point is.
- `conversation.md` truncates individual tool outputs at 12,000 characters.
  `session.jsonl` is untruncated and is the authoritative record.
- Reasoning blocks are the model's working notes. They are included so a
  reviewer can see how conclusions were reached, but they are not evidence.
  The evidence is in `evidence/` and in the cited upstream commits.
- The bug-hunting demo was **not** re-run: it needs an OpenRouter key,
  `wasm-opt`, and paid model calls. Its reports were checked by reading them
  and cross-checking the cited kernel source at the pinned commits.
- The audit's verdict is only as good as the commit pins. If either repo moves,
  re-run `evidence/commands.md` against the new hashes.
