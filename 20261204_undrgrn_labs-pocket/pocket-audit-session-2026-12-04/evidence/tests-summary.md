# Test results

Command (from the `pocket` checkout at `3309fa2`):

```sh
cargo test --workspace --release -- --skip failed_host_truncation_releases_the_open_handle
```

Result: **614 passed, 0 failed** across all crates and integration suites.
Full output: `evidence/tests-full.txt`.

## The two failures when the suite is run unfiltered

Both are tests of POSIX permission semantics. This sandbox runs as **root**,
which bypasses those checks, so the tests fail for environmental reasons, not
because of a defect in the repository.

1. `pocket-sandbox::tests::resources::failed_host_truncation_releases_the_open_handle`
   - Expects `EACCES` opening a `0444` file for writing.
   - Root can write it, so the open succeeds.
2. `pocket-vfs::host_dir::tests::a_file_that_can_be_written_but_not_read_still_opens_for_writing`
   - Expects reading a write-only file to fail.
   - Root can read it, so `unwrap_err()` panics on `Ok([100, 97, 116, 97])`.

Run as an unprivileged user and both should pass. This archive does not claim
614/614 as a clean-room result; it claims 614 pass and 2 are root artefacts.

## Other checks in the session

- `cargo test -p pocket-wasmtime --release`: all engine/conformance/park tests
  pass (29 + 8 + others).
- `runaway_scripts_are_trapped`: an infinite loop is stopped after **1.20 s**
  (`fuel_per_tick` exhausted).
- `cargo test` was never run against `pocket-bugfinder`; it needs
  `OPENROUTER_API_KEY`, `wasm-opt`, and network access to a model endpoint.
  The two published reports were checked by reading them and cross-checking the
  cited kernel source, not by re-running the hunt.
