# Code Review & Analysis: `bkerler/emu-rpc`

**Reviewed:** 2026-12-06 · **Commit:** `b9cc5ce` ("First release", 2026-12-05) · **Version:** 0.1.0
**Repository:** https://github.com/bkerler/emu-rpc · **Author:** Bjoern Kerler

---

## 1. Executive Summary

`emu-rpc` is an early-stage (v0.1.0, single commit) **Unicorn-based emulation framework designed from the ground up for AI-agent consumption**. It wraps a mature Python emulation codebase (`emulator.py` + `Library/`, in the lineage of `ida_emu`) in three machine-friendly interfaces: a **Click CLI**, a **newline-delimited JSON-RPC daemon** (Unix socket or loopback TCP), and an **MCP server** (Streamable HTTP) — plus special plumbing for OpenAI Codex sandboxes.

**Verdict:** A well-structured, thoughtfully documented project with unusually good security instincts for agent-driven emulation (declarative bounded hooks, loopback-only sandbox networking). It is **not yet production-ready** due to a license metadata conflict, no authentication on any RPC surface, a near-empty README, and first-release maturity. Best fit: local, single-user firmware/RE workflows driven by an AI assistant.

| Snapshot | Value |
|---|---|
| Stars / Forks / Open issues | 3 / 0 / 0 |
| License (GitHub / LICENSE file) | AGPL-3.0 |
| License (pyproject.toml) | **MIT — conflict (see §5.1)** |
| Python LOC (core + tests + examples) | ~16,800 |
| Test result | **116 passed, 1 skipped, 14 subtests** (8.8s) |
| E2E smoke test | start → status → create → setData → mem-map → stop: **all OK** |

---

## 2. What the Project Does

- Emulates **ARM, AArch64, x86 (16/32/64), and MIPS** via Unicorn 2.1.4.
- Loads raw files and ELF images (segments + symbols via `pyelftools`); optional IDA and Binary Ninja backends for analysis-database-driven emulation.
- Exposes ~50 commands for lifecycle, execution, memory, registers, hooks/breakpoints, and tracing.
- Targets real firmware workflows: bundled examples cover MediaTek DA/Brom handshakes, Huawei BootROM, Netgear telnetenable, decompressors, and a Windows DLL emulation.

### Architecture

```
AI agent (Codex / MCP client / human)
   │  JSON-lines over Unix socket or 127.0.0.1 TCP
   ▼
emu-rpc CLI ── client.py ── transport.py ── session.py (JSON state)
                                  │
                                  ▼
                     server/main.py (handler registry, thread per connection)
                                  │
                        EmuContext (Emu facade + register resolution)
                                  │
               Emu (emulator.py) ─┼─ Memory (auto-map, stack, args)
                                  │
       Library/: arm | aarch64 | x86 | mips backends → Unicorn 2.1.4
```

**Alternative frontends:** `mcp_server.py` builds an MCP server whose `emu_call` tool dynamically invokes any public method on an emulator instance (bytes are enveloped as `{"__bytes__": "hex|base64", "data": ...}`); `emu-rpc-codex` launches Codex with `workspace-write` sandboxing and a network proxy allow-listing only `127.0.0.1`, setting `EMU_RPC_TRANSPORT=tcp`.

---

## 3. Strengths

1. **Clean, extensible layering.** Transport, session persistence, server, and tool modules are separated. Adding a command is documented in `AGENTS.md` as a 4-step process (handler → `register_handler` → import → CLI passthrough).
2. **Serious concurrency hygiene.** `flock`-based advisory locks serialize daemon startup; stale Unix sockets are reclaimed only after a connect probe proves no listener exists; the handler registry is guarded by a lock; `stop_emu` deliberately bypasses that lock so cancellation can interrupt a running emulation; client socket timeouts adapt to `timeout`/`analysis_timeout` args.
3. **Security-aware agent hooks.** `hook_sequence` is a *declarative, bounded* function-replacement language — writes, copies, bounded `stream_copy` (≤1 GiB total, interleaves ≤64 KiB), fills, assertions, and conditional actions. The CLI docstring states "Hooks cannot execute host code." `record_calls` caps events (≤10,000) and memory capture (≤64 KiB). All descriptors are schema-validated at registration time, with runtime errors captured into status rather than crashing the daemon.
4. **Execution observability.** Every execution records `last_execution_error`, `last_execution_stop_reason` (`stop-address`, `step-limit`, `repeated-memory-access`, `error`, …), and `last_execution_steps`; `max_steps` prevents runaway loops.
5. **Exceptional agent-facing documentation.** `SKILL.md` (full command reference + workflow), `AGENTS.md` (layout, wire protocol, pitfalls), `doc/api.md` (529 lines of API reference), and `doc/refactor_plan.md` (7-phase honest improvement plan) are far more thorough than typical for a v0.1 project.
6. **Backward compatibility.** String arch names (`"x86"`, `"arm"`) coexist with legacy Unicorn constants; camelCase public API (`setData`, `eFunc`) is preserved; register names are case-insensitive with aliases.
7. **Static quality gates.** Tests assert core modules contain no mutable literal defaults, bare `except`, or `assert False`.
8. **Verified functional.** The daemon starts, persists session state, answers `ping`/`status`, dispatches lifecycle and memory commands, and shuts down cleanly (smoke-tested in this review).

---

## 4. Code Quality Observations

- `emulator.py` (1,146 lines) and `Library/architecture.py` (947) are large but systematic, with consistent docopt-style docstrings after the refactor plan.
- `Emu` is a thin, consistent facade; variants `IdaEmu`/`BinjaEmu` override only loading and a few execution methods.
- Import-time side effects: `emulator.py` prints "IDA support enabled" / "Generic support enabled" at import, and `lifecycle.py` mutates `sys.path` to locate `emulator.py` — functional but unclean packaging.
- `EmuContext.resolve_reg()` dynamically builds register maps from Unicorn constants and falls back to `getattr(unicorn, name)`; the fallback accepts *any* module attribute, not just registers (minor validation gap).
- The server spawns a thread per connection but serializes all non-`stop` commands under one global lock: long emulations block other commands by design. The `run_on_main_thread` hook is checked in `server/main.py` but **not implemented** by `EmuContext`, so that path is dead code.
- Several intentional-but-broad exception handlers swallow failures (e.g., `daemon.stop_daemon` returns `True` on any exception; `client.send_request_with_auto_restart` hides restart errors; `_initData` prints and continues). Useful for robustness, poor for diagnosis.

---

## 5. Issues & Risks (prioritized)

### P0 — Should fix before adoption

**5.1 License metadata conflict.** `pyproject.toml` declares `license = {text = "MIT"}` while the shipped `LICENSE` is **AGPL-3.0** (34 KB) and GitHub reports AGPL-3.0. Downstream package metadata is legally wrong. Fix `pyproject.toml` to AGPL-3.0 (or add `license-files` and derive from the same source).

**5.2 No authentication on any RPC surface.** The Unix socket uses default umask permissions (typically `0755`, i.e. other local users can connect); TCP mode binds `127.0.0.1` on a *deterministic, easily computed port* (`39000 + SHA256(path)[:8] % 20000`). The MCP server listens on `localhost:8123` with no auth. Any local process can read/write emulated memory, load arbitrary files, and write trace files to arbitrary paths. Acceptable on a trusted single-user workstation; **not** on shared hosts, CI runners, or containers. Mitigate with socket mode `0600`, an optional token/password, and explicit bind-address configuration.

**5.3 README is effectively empty.** `README.md` is 15 lines covering only the Codex sandbox setup — no description, feature list, install guide, or usage example. New visitors land on almost nothing; the real documentation is hidden in `SKILL.md`/`doc/api.md`.

### P1 — Should fix soon

**5.4 `assert` used for input validation.** `Emu.setReg()` uses `assert isinstance(value, int)`; under `python -O` this disappears and invalid values flow into Unicorn. `doc/refactor_plan.md` already calls this out — replace with an explicit `TypeError`/`ValueError`.

**5.5 x86 gaps.** `Library/x86.py` sets `REG_ARGS = []` for 16- and 32-bit modes, so argument passing via `initStackAndArgs`/`eFunc` is effectively unsupported there. `doc/api.md` also claims the 32/64 branches check `self.mode` instead of `mode`; current source uses `mode`, so the doc is stale (or the bug resurfaced) — either way, doc/code drift needs reconciliation and x86 runtime tests.

**5.6 Dependency/config divergence.** `requirements.txt` lists `jupyter`, `jupyter_client` but omits `click` and `mcp`, which `pyproject.toml` requires; `pytest` is a runtime dependency instead of a dev extra; `setuptools` is unnecessary at runtime. Two install paths will produce different environments.

**5.7 No CI, tags, or automation.** Single commit, no workflows, no releases, no issue activity. `pytest` + the existing static-quality tests should run on every PR.

### P2 — Nice to have

**5.8 MCP `emu_call` is an unbounded dynamic dispatcher.** Private methods (leading `_`) are blocked, but all public methods are callable: `set_filename` reads arbitrary files, `writeTrace`/`setTraceFilename` write arbitrary paths, and there is no method allowlist, size cap, or duration cap at the MCP layer. Consider an explicit allowlist and path sandboxing.

**5.9 Fragile TCP session markers.** In TCP mode a `touch()`ed `socket_path` acts as a liveness marker while the actual listener is on a computed port; races between marker creation and listener readiness are possible despite locks. Session files live next to the binary (or `EMU_RPC_STATE_DIR`) with no atomic writes.

**5.10 Examples are field notes, not tutorial material.** 6.4 MB of bundled binaries and 1,000-line firmware-specific scripts with dozens of `NotImplementedError` stubs (e.g. USB shims in `5g_da2.py`/`mt6789_da2.py`). Valuable as real-world reference, but keep them clearly separated from maintained examples; `doc/refactor_plan.md` already plans this.

**5.11 Minor.** `Emu.stop()` calls `self._uc.emu_stop()` without a None check; `get_bytes()` silently zero-fills gaps (can mask a wrong base address); SHA256 truncated to 8 hex chars gives only a 32-bit collision space for socket naming; `stop_daemon` reports "stopped" even when the stop request fails.

---

## 6. Test & Validation Evidence

- `pip install -e .` → success (one unrelated `gtts`/`click` version warning from the environment).
- `python -m pytest tests/ -q` → **116 passed, 1 skipped, 14 subtests**; only skip is `test_example_api_usage` requiring optional `pycryptodomex`.
- Coverage spans protocol, daemon startup, CLI, hooks (21 tests), integration (21 tests), memory, architectures, AArch64 pointer auth, MCP server, static quality, and docstrings.
- Manual daemon smoke test: `start --detach` → `status` → `create` → `setData` → `mem-map` → `stop` — all returned well-formed JSON with `ok: true`.

---

## 7. Recommendations / Next Steps

1. **Immediately:** align license metadata (AGPL-3.0) across `pyproject.toml`, `LICENSE`, and GitHub; rewrite `README.md` with overview, install, quick start, and links to `SKILL.md`/`doc/api.md`.
2. **Before any shared deployment:** set socket permissions to `0600`, add optional token auth for TCP/MCP, and make the MCP bind address configurable.
3. **Engineering hygiene:** replace `assert` validation, narrow broad exception handlers, fix x86 argument registers, consolidate `requirements.txt` into `pyproject.toml` extras, add GitHub Actions for pytest + static checks.
4. **Follow the existing plan:** `doc/refactor_plan.md` is a credible roadmap (API freeze → renames → docstrings → example audit → reliability → optimization → tests). Phase 5 items align with the findings above.
5. **Consider:** method allowlist for MCP `emu_call`, atomic session writes, implementing or removing `run_on_main_thread`, and a small "minimal example" set independent of the bundled firmware.

---

## 8. Bottom Line

This is a **promising, well-engineered v0.1 framework** whose differentiator is treating an LLM as a first-class client: structured JSON responses, bounded declarative hooks instead of arbitrary Python callbacks, and a Codex sandbox launcher. The core emulation stack is inherited and battle-tested; the new RPC/MCP layer is cleanly designed and passes a solid test suite. The gaps are maturity issues — licensing metadata, authentication, documentation discoverability, and CI — rather than architectural flaws. With the P0 items fixed, it would be a strong tool for local AI-assisted firmware reverse engineering.
