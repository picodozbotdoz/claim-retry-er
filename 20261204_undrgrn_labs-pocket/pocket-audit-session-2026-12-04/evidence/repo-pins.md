# Repo pins

Both repositories were cloned shallowly at the commits below. No source from
either repository is included in this archive — only the URLs and hashes, as
requested.

## Runtime

- URL: https://github.com/undrgrnd-labs/pocket
- Commit: `3309fa2e3fadb0a33db07c10e4d73181a2db1951`
- Commit date: 2026-12-03 17:25:30 -0600
- Commit subject: `Bump rquickjs to 0.15, walrus to 0.29, sha2 and bytes (#30)`
- Clone: `git clone --depth 100 https://github.com/undrgrnd-labs/pocket.git`
- Local modification: one untracked file added by this session,
  `crates/pocket-wasmtime/examples/boot.rs` (included in `code/examples/`).
  Nothing else was changed.

## Demo

- URL: https://github.com/undrgrnd-labs/pocket-bugfinder
- Commit: `f2be1a5b96f14c9c8d0920a6501cdd17fe5ddb3f`
- Commit date: 2026-12-03 12:35:28 -0600
- Clone: `git clone --depth 30 https://github.com/undrgrnd-labs/pocket-bugfinder.git`
- Local modification: none (`git status --porcelain` empty).

## Upstream Linux commits checked

- Audited snapshot: `63fdb511c27a` (2026-11-17), no `ext4_ext_init_root()` in
  `fs/ext4/migrate.c`.
- Earlier snapshot checked: `00ab256f98e3` (2026-11-11), also without the guard.
- Fix present in current master: commit `6bda1a98b7ce` ("ext4: fix failed
  migrate freeing extent tree blocks", authored 2026-10-25, merged after the
  audited snapshot). Current master's `fs/ext4/migrate.c` contains
  `ext4_ext_init_root(tmp_inode)` and `tmp_inode->i_blocks = 0`.
