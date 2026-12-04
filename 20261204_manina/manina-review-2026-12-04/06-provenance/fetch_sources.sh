#!/usr/bin/env bash
# fetch_sources.sh — re-download every external artifact used in this review,
# pinned to the exact revision that was examined, and verify checksums.
#
#   cd manina-review-2026-12-04
#   bash 06-provenance/fetch_sources.sh
#
# Requires: curl, sha256sum. No auth needed (all artifacts are public).
set -eu
cd "$(dirname "$0")/.." || exit 1
DEST=06-provenance/refetched
mkdir -p "$DEST"

HF_REPO="manina-ai/Manina-4B-HD-1.0"
HF_SHA="a43fca875af8f911e381962f8e18b44e29d318dd"   # repo revision examined
BASE_REPO="Qwen/Qwen3.5-4B"
BASE_SHA="851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
GH_REPO="onehumanbeing/esp32-iphone-agent"
GH_SHA="abaac922f89c86a0cb2c1da682da623e6990f0ce"    # main @ 2026-12-04T04:55:47Z

fetch() { # url outfile
  echo "-> $2"
  curl -sSL --fail "$1" -o "$DEST/$2"
}

# Hugging Face model repo, pinned by revision SHA (not by branch name)
B="https://huggingface.co/${HF_REPO}/resolve/${HF_SHA}"
fetch "$B/README.md"                  "hf-README.md"
fetch "$B/LICENSE"                    "hf-LICENSE.txt"
fetch "$B/config.json"                "hf-config.json"
fetch "$B/.eval_results/screenspot_v2.yaml" "hf-screenspot_v2.yaml"
fetch "$B/manina_hd.py"               "hf-manina_hd.py"
fetch "$B/screenspot_v2_predictions.jsonl" "hf-screenspot_v2_predictions.jsonl"

# GitHub: README only — the source tree is not vendored here by design.
fetch "https://raw.githubusercontent.com/${GH_REPO}/${GH_SHA}/README.md" "gh-README.md"
fetch "https://raw.githubusercontent.com/${GH_REPO}/${GH_SHA}/LICENSE"   "gh-LICENSE.txt"

echo
echo "=== checksums of refetched files ==="
( cd "$DEST" && sha256sum * | sort )
echo
echo "Compare against 06-provenance/SOURCES.md. The HF artifacts should match"
echo "04-evidence/ byte-for-byte; if they do not, the upstream repo changed."
