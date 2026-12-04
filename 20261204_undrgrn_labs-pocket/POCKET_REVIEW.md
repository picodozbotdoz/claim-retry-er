I'll investigate this repository and verify the claims against what's actually in the code.I cloned both repos, built them with the pinned toolchain, ran the tests, measured boot time and memory, and checked the demo's kernel finding against Linux git. Full write-up is in `/workspace/pocket-claim-audit.md`.

**Verdict: the runtime is real; the scale is marketing.**

**Verified (in code, not just prose):**
- QuickJS is genuinely compiled to `wasm32-wasip1` and precompiled with Cranelift — no native JS JIT. ~80k lines of Rust across 11 crates, with a real VFS, process table, pipes, shebangs, and a closed-by-default HTTP layer.
- **Suspend/resume is real.** `park()` snapshots only changed 4 KiB pages, deflated; `tests/park.rs` pauses a script holding 200 live objects and resumes it on another thread with the heap intact.
- **Rewind/fork is real** — every commit is a generation; `checkout()` rewinds, `fork_at()` forks.
- **Runaway control is real** — an infinite loop is trapped in 1.2 s.
- **614 tests pass** (one fails only because I ran as root, which bypasses the permission check it asserts).

**Where it doesn't hold up:**
- **"Microsecond boot":** a sandbox object builds in 5.0 µs, but a runnable JS agent takes **3.1 ms** (median). True for the bookkeeping object, ~600× off for an agent.
- **"1000s of agents, $2":** no orchestrator, Pi code, or benchmark exists. The demo defaults to 3 agents; its own reports used **30 agents for $3.81 and $6.58**. I measured 1,000 idle agents at ~1 GB RSS (979 KiB each) — plausible on an 8 GB Pi, but "almost no load" is generous, and idle memory is not working memory.
- **"Full C compiler":** it's xcc's `wcc` (537 KB) targeting WASI with a 212 KB libc; it ignores `-O` and `-g`. Real, but small.
- **Security:** the README candidly admits resource-exhaustion and DoS gaps and says not to let untrusted actors allocate resources — then the demo enables `.allow_guest_wasm()`, the exact mode it calls "not recommended", because agents compile and run their own C.

**The bug-hunting demo is genuine.** Its flagship ext4 report is accurate: at the audited commit `63fdb511`, `fs/ext4/migrate.c` lacks the `ext4_ext_init_root()` guard, so the double-free of the extent tree really exists. Today's master has the guard, added after that snapshot. The second report is even more candid — it labels its finding "already known, not merged" and credits an independent patch.

One caveat on maturity: three weeks old, one author, 9 stars, version 0.1.0, no releases or external audit. The code quality is well above the tweet's hype; the numbers are not.
