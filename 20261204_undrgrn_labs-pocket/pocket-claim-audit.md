# Is `undrgrnd-labs/pocket` what the announcement claims?

**Short answer:** the runtime is real and the engineering is unusually serious. The headline numbers in the tweet are not in the repo, and the one I could measure (boot time) is off by roughly 600×. The bug-hunting demo is genuine, at the scale of *dozens* of agents and a few dollars — not thousands.

I cloned both repos, read the implementation, built them with the pinned toolchain, ran the test suite, measured boot time and memory, and checked the demo's flagship kernel finding against Linux git.

---

## What the repo actually is

| | |
|---|---|
| Language / size | Rust, ~80,200 lines across 11 crates (`pocket-sandbox`, `-vfs`, `-wasmtime`, `-quickjs`, `-wasi`, `-store`, `-abi`, `-http`, …) |
| History | 27 commits, 1 author (Matt Mastracci), first commit 2026-11-19, last 2026-12-03 |
| Popularity | 9 stars, 0 forks, 0 issues, version `0.1.0`, no releases |
| Tests | **614 pass** on my machine, 1 fails only because I ran as root (see below) |

The architecture matches the description: QuickJS is compiled to `wasm32-wasip1` in a build script and precompiled with Cranelift, then instantiated per agent under Wasmtime. Everything the agent sees — files, processes, pipes, signals, `node:fs`, `child_process`, shebangs, `PATH` — is served by a kernel written in Rust that intercepts every request. There is no container, no VM, no host filesystem access unless a `HostDir` is mounted.

This is not a landing page with a stub crate. The doc comments describe real invariants (effect classes, generation logs, call ids, byte budgets), and the tests exercise them.

## Claim by claim

| Claim | Verdict | Evidence |
|---|---|---|
| WASM sandbox, no full OS, no native JS JIT | **Verified** | `pocket-quickjs` builds only for `wasm32-wasip1`; `pocket-wasmtime` embeds a Cranelift-precompiled module; the engine is empty on host targets |
| Unix-y, Node-like world with filesystem and executables | **Verified** | VFS with mounts, `node:fs`/`fs/promises`, spawn with shebang parsing, pipes, `PATH=/usr/bin:/bin`, WASI commands |
| "Full C compiler" in the demo | **Verified, with caveat** | `cc/wcc.wasm` (537 KB) is xcc's `wcc` + a 212 KB libc sysroot, targeting `wasm32-wasip1`. It is a real C compiler, but a small one: `-O`, `-g`, `-std=` are accepted and ignored |
| Suspend / resume, including on another machine | **Verified** | `park()` snapshots only changed 4 KiB pages, deflated; `unpark()` restores them. `tests/park.rs` pauses a script holding 200 live objects, parks it, and resumes it **on another thread** with the heap intact |
| Rewind and fork sandboxes | **Verified** | Every commit is a generation in a manifest log; `checkout(manifest)` rewinds, `fork_at(generation)` forks, and the bugfinder gives each hunter a copy-on-write tree |
| Cooperatively scheduled, with runaway checks | **Verified** | `sliced` runners yield after a fuel budget through a `Gate`; an interrupt handler stops loops that never yield. An infinite loop is trapped in **1.2 s** in the test suite |
| "Micro-second boot times" | **Partly** | A sandbox object builds in **≈5–6 µs** (median). A runnable JS agent — `WasmRunner::new` + `start` + first tick — takes **3.1 ms** (median). That is ~40× faster than Firecracker, not microsecond |
| "1000s of agents at a time, almost no load, $2" | **Not demonstrated** | The demo defaults to `--agents 3`; its two published reports used **30 agents, 16–19 min, $3.81 and $6.58**. No orchestrator, Raspberry Pi code, or benchmark exists in either repo |
| "Better than Firecracker for a lot of use-cases" | **Opinion, unsupported** | No comparison benchmark in the repo. The qualitative argument (no kernel boot, page-level images, cheaper snapshots) is sound |

### My measurements

```
sandbox build          median 5.0–6.3 µs (two runs)   p90 6.3–7.7 µs
WasmRunner::new        median 3.06 ms   p90 3.11 ms
+ start + first tick   median 3.19 ms   p90 3.24 ms
1,000 live idle agents 1.02 GB RSS      (≈979 KiB each), 3.3 s serial to boot
```

So "1000s of agents" is *plausible* on an 8 GB Pi 5 — 1,000 idle agents cost about 1 GB, and 3,000 about 3 GB. But "almost no load" is generous, and the claim is about *idle* agents; a working QuickJS heap grows well past 1 MB. More importantly, the public demo never runs more than a few dozen, and it runs each hunter on its own OS thread with the blocking runner, not on the cooperative scheduler that would make thousands cheap.

## The bug-hunting demo is real, and I checked it

This is the part I expected to be fake, so I verified it against upstream Linux.

The report [`ext4-migrate-swap-frees-live-index`](https://github.com/undrgrnd-labs/pocket-bugfinder/blob/main/reports/ext4-migrate-swap-frees-live-index/report.md) claims `ext4_ext_swap_inode_data()` copies the new extent tree into the inode, then a failed `free_ind_block()` makes `ext4_ext_migrate()` call `free_ext_block()` on the *same* blocks — leaving the file pointing at freed metadata.

- At the audited commit `63fdb511` (2026-11-17), `fs/ext4/migrate.c` has **no** `ext4_ext_init_root()` guard. The bug is present. The report's status line is accurate.
- Today's master **does** contain the guard (`ext4_ext_init_root(tmp_inode)` plus `tmp_inode->i_blocks = 0`), added by a commit dated 2026-10-25 but merged after that snapshot.
- The second report is even more candid: it labels its finding "already known, not merged" and credits an independent patch from an AI review bot.

So the fleet found a genuine, previously unfixed kernel bug that upstream has since fixed. That is much stronger evidence than a demo video. It also shows the reports are honest about what they did and didn't prove — the "confirmed by hunters 7, 25, 26 and 27" line is LLM consensus, and they say so rather than dressing it up as human review.

## Where the pitch outruns the code

1. **Boot time.** 5 µs is the sandbox bookkeeping object. A runnable agent is 3 ms. The tweet's "micro-second boot" is true only if you measure the cheapest possible thing.
2. **Scale.** The repos contain no orchestrator, no Pi deployment, no thousand-agent run, and no cost benchmark. The published numbers are 30 agents for $3.81–$6.58. "$2 at a time" is roughly right for a small swarm; "1000s of agents" is an extrapolation.
3. **"Full C compiler."** `wcc` is a small single-pass C compiler targeting WASI, with a minimal libc. Fine for agent experiments; not gcc, and it ignores optimisation flags.
4. **Security posture.** The README is refreshingly honest: resource exhaustion and DoS are *not* fully solved, and it says not to let untrusted actors allocate resources. The demo then calls `.allow_guest_wasm()`, the exact mode the README says is "not recommended", because the agents compile and run their own C. So the demo's threat model is weaker than the marketing implies.
5. **Maturity.** Three weeks old, one author, 0.1.0, no external audit, no releases, API still moving. The 614 passing tests are a good sign, not a substitute for review.
6. **Cross-machine resume** requires the same build: park images carry a digest of the precompiled base module and are rejected against a different one. "Another completely different machine" works within one build/target, not across versions.

### The one test failure

`failed_host_truncation_releases_the_open_handle` expects `EACCES` when opening a `0444` file for write. I ran the suite as root, which bypasses permission checks, so the open succeeded. It is an environment artefact, not a code defect; the same suite passes 614/614 otherwise.

## Bottom line

**The runtime is as advertised; the scale is not.** `pocket` is a genuine, well-tested WASM sandbox with real page-level snapshots, real fork/rewind, and a demo that found a real ext4 bug. Treat "1000s of agents for $2 on a Raspberry Pi" as an unpublished internal result, and "microsecond boot" as ~5 µs of sandbox plus ~3 ms of JavaScript engine. For a three-week-old, single-author, 0.1.0 project, the code is far more credible than the tweet.

---

### Reproducing

```sh
git clone https://github.com/undrgrnd-labs/pocket
cd pocket && cargo test --workspace --release        # 614 pass (non-root)
cargo run --release -p pocket-wasmtime --example boot -- 500 1000
```

The benchmark example is mine, added locally: it times sandbox construction, runner instantiation, and RSS for N live agents.
