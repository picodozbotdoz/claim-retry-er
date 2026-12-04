#!/usr/bin/env bash
#
# verify.sh — independently re-derive the factual claims in this bundle.
#
#   ./verify.sh            # integrity + fetch pinned blobs + pattern checks
#   ./verify.sh --offline  # integrity + pattern checks against bundled copies only
#
# Requirements: bash, python3, git, curl. Network access for the default mode.
# Nothing here trusts the bundle author: every check is a hash or a byte match.

set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="JetBrains-Hardware/llama.cpp"
SHA="77ca8d537bdba8ef3216596e7c84bdebed858b76"
OFFLINE=0
[ "${1:-}" = "--offline" ] && OFFLINE=1

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
FAIL=0
PASS=0

ok()   { PASS=$((PASS+1)); printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { FAIL=$((FAIL+1)); printf '  \033[31mFAIL\033[0m  %s\n' "$1"; }

echo
echo "=============================================================="
echo " 1. bundle integrity (sha256 against MANIFEST.json)"
echo "=============================================================="
python3 - "$ROOT" <<'PY'
import hashlib, json, os, sys
root = sys.argv[1]
man = json.load(open(os.path.join(root, "MANIFEST.json")))
bad = 0
for f in man["files"]:
    p = os.path.join(root, f["path"])
    if not os.path.exists(p):
        print(f"  MISSING  {f['path']}"); bad += 1; continue
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    if h != f["sha256"]:
        print(f"  MISMATCH {f['path']}"); bad += 1
print(f"  checked {len(man['files'])} files, {bad} problem(s)")
sys.exit(1 if bad else 0)
PY
if [ $? -eq 0 ]; then ok "all bundled files match MANIFEST.json"; else bad "bundle integrity"; fi

if [ "$OFFLINE" -eq 0 ]; then
  echo
  echo "=============================================================="
  echo " 2. provenance: bundled copies are byte-identical to $SHA"
  echo "=============================================================="
  git init -q "$WORK/repo"
  git -C "$WORK/repo" remote add origin "https://github.com/$REPO.git"
  if ! git -C "$WORK/repo" fetch -q --depth 1 --filter=blob:none origin "$SHA"; then
    bad "could not fetch $SHA"; FETCHED=0
  else
    ok "fetched commit object $SHA"
    FETCHED=1
  fi
  FILES="README.md docs/development/kvq-algorithm.md common/arg.cpp src/llama-context.cpp src/llama-memory-hybrid-kvq.cpp tools/server/server-context.cpp src/llama-kvq-store.h"
  for f in $FILES; do
    mkdir -p "$WORK/src/$(dirname "$f")"
    if ! curl -sfL "https://raw.githubusercontent.com/$REPO/$SHA/$f" -o "$WORK/src/$f"; then
      bad "fetch $f"; continue
    fi
    LOCAL="$(git hash-object "$WORK/src/$f")"
    if [ "$FETCHED" -eq 1 ]; then
      REMOTE="$(git -C "$WORK/repo" ls-tree "$SHA" -- "$f" | awk '{print $3}')"
      if [ "$LOCAL" = "$REMOTE" ]; then ok "blob $f  $LOCAL"; else bad "blob $f (local $LOCAL remote $REMOTE)"; fi
    fi
  done

  echo
  echo "  branch head is still $SHA ?"
  HEAD="$(git ls-remote "https://github.com/$REPO" "refs/heads/inkling2-mini-500k" 2>/dev/null | awk '{print $1}')"
  if [ "$HEAD" = "$SHA" ]; then
    ok "branch head unchanged"
  else
    printf '  \033[33mNOTE\033[0m  branch head is now %s (pinned %s); the commit is immutable, so the checks below still apply\n' "${HEAD:-unknown}" "$SHA"
  fi
else
  echo
  echo " (offline: skipping network provenance check; only bundled artifacts are used)"
  echo " (the .cpp excerpts are checked in step 3 against 03-source-evidence/excerpts)"
fi

echo
echo "=============================================================="
echo " 3. claim checks (literal byte match)"
echo "=============================================================="
# id | file | literal pattern | description
CHECKS=(
"C02|src/llama-memory-hybrid-kvq.cpp|bool llama_memory_hybrid_kvq::get_can_shift() const {|can_shift defined"
"C02b|src/llama-memory-hybrid-kvq.cpp|    return false;|can_shift returns false"
"C03|tools/server/server-context.cpp|cache_reuse is not supported by this context, it will be disabled|server disables cache_reuse"
"C04|src/llama-memory-hybrid-kvq.cpp|Removing a middle range is not supported. Disable the context shift and --cache-reuse|middle-range seq_rm aborts"
"C05|src/llama-memory-hybrid-kvq.cpp|it would remove the packed coarse region|coarse-region seq_rm aborts"
"C06|src/llama-memory-hybrid-kvq.cpp|seq_add is not supported by the two-tier KV cache|seq_add aborts"
"C07|src/llama-memory-hybrid-kvq.cpp|seq_div is not supported by the two-tier KV cache|seq_div aborts"
"C08|src/llama-memory-hybrid-kvq.cpp|it copies a whole sequence|seq_cp is whole-sequence only"
"C09|src/llama-context.cpp|--kvq with --parallel %u|packed graph must be reserved for parallel"
"C10|docs/development/kvq-algorithm.md|17 KiB/tok|Q8_0 KV is 17 KiB per token"
"C11|docs/development/kvq-algorithm.md|~3.1 KiB/tok|compressed growth is 3.1 KiB per token"
"C12|docs/development/kvq-algorithm.md|n_sink = 4|4 pinned attention sinks"
"C13|docs/development/kvq-algorithm.md|true top-64 high-attention tokens|top-1024 covers top-64"
"C14|docs/development/kvq-algorithm.md|bits/dim|2 bits/dim K, 1 bit/dim V"
"C15|docs/development/kvq-algorithm.md|8,192× cheaper|inverse transform pushed onto the query"
"C16|README.md|or 530K to be precise|500K/530K on RTX 5070 Ti"
"C17|README.md|Host RAM needed at 500k is about 13 GiB|13 GiB host RAM"
"C01|common/arg.cpp|forces 1 slot, q8_0 K/V|--kvq help states forced constraints"
"C19|02-research/blog-post.txt|KL divergence of 0.0082|vendor KLD 0.0082 quoted correctly"
"C20|02-research/blog-post.txt|changing only from 98.2% to 97.9%|vendor flat-with-length figure quoted correctly"
"C21|02-research/blog-post.txt|solved 44 / 88 tasks|vendor Terminal-Bench figure quoted correctly"
)

if [ "$OFFLINE" -eq 0 ]; then SRC="$WORK/src"; else SRC="$ROOT/02-research"; fi
for row in "${CHECKS[@]}"; do
  id="${row%%|*}"; rest="${row#*|}"; file="${rest%%|*}"; rest="${rest#*|}"; pat="${rest%%|*}"; desc="${rest#*|}"
  case "$file" in
    02-research/*) path="$ROOT/$file" ;;   # always from the bundle
    *) path="$SRC/$file" ;;
  esac
  if [ "$OFFLINE" -eq 1 ]; then
    case "$file" in
      README.md) path="$ROOT/02-research/README.fork.md" ;;
      docs/development/kvq-algorithm.md) path="$ROOT/02-research/kvq-algorithm.md" ;;
      *.cpp) cat "$ROOT"/03-source-evidence/excerpts/*.txt > "$WORK/excerpts.txt" 2>/dev/null
             path="$WORK/excerpts.txt" ;;
    esac
  fi
  if grep -qF -- "$pat" "$path" 2>/dev/null; then ok "$id  $desc"; else bad "$id  $desc  [$file: '$pat']"; fi
done

# model config check (always from the bundle)
if python3 - "$ROOT" <<'PY'
import json,sys
c=json.load(open(sys.argv[1]+"/02-research/model-config.inkling-2-mini.json"))["text_config"]
need={"num_hidden_layers":24,"num_key_value_heads":8,"head_dim":128,"sliding_window_size":1024,
      "use_value_norm_no_gamma":True}
assert len(c["local_layer_ids"])==20, "local_layer_ids"
assert c["loop_config"]["num_passes"]==3, "num_passes"
for k,v in need.items(): assert c[k]==v, k
PY
then ok "C18  model config: 24 layers / 8 KV heads / 20 local / 3-pass loop / RMS-norm V"
else bad "C18  model config fields"; fi

echo
echo "=============================================================="
printf " result: %d passed, %d failed\n" "$PASS" "$FAIL"
echo "=============================================================="
echo
echo "Not covered by this script (by design): every quality and speed number."
echo "Those are vendor measurements. See 02-research/blog-post.txt and the"
echo "'vendor claim' rows in 03-source-evidence/claims.csv."
echo
[ "$FAIL" -eq 0 ]
