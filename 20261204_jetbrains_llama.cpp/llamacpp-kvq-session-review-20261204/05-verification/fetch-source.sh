#!/usr/bin/env bash
# fetch-source.sh — clone the exact commit this bundle analyses.
#
#   ./fetch-source.sh [target-dir]
#
# Produces a full checkout at 77ca8d537bdba8ef3216596e7c84bdebed858b76 and prints
# the lines the analysis cites. No binaries or model weights are involved.

set -euo pipefail
REPO="https://github.com/JetBrains-Hardware/llama.cpp.git"
SHA="77ca8d537bdba8ef3216596e7c84bdebed858b76"
DEST="${1:-./llamacpp-kvq}"

echo "==> cloning (blobless, then checking out $SHA)"
git clone --filter=blob:none --no-checkout "$REPO" "$DEST"
cd "$DEST"
git fetch --depth 1 origin "$SHA"
git checkout --detach "$SHA"

echo
echo "==> HEAD"
git log -1 --format='%H%n%ad%n%s' --date=iso

echo
echo "==> the five lines that make context shift and cache reuse impossible"
sed -n '459,461p' src/llama-memory-hybrid-kvq.cpp
echo "---"
sed -n '543,546p' src/llama-memory-hybrid-kvq.cpp
echo "---"
sed -n '699,702p' src/llama-memory-hybrid-kvq.cpp

echo
echo "==> diff size against upstream"
git remote add upstream https://github.com/ggml-org/llama.cpp.git 2>/dev/null || true
git fetch --depth 1 upstream master 2>/dev/null || echo "(upstream fetch skipped)"
git diff --stat HEAD upstream/master 2>/dev/null | tail -1 || true

echo
echo "done: $DEST"
