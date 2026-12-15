#!/usr/bin/env bash
# Fetch the handwriting font: Petaluma Script by Steinberg, SIL Open Font License 1.1.
# https://github.com/steinbergmedia/petaluma
set -euo pipefail
dest="${1:-$HOME/.annotate-music-score/fonts}"
mkdir -p "$dest"
base=https://raw.githubusercontent.com/steinbergmedia/petaluma/master/redist
curl -fsSL "$base/otf/PetalumaScript.otf" -o "$dest/PetalumaScript.otf"
curl -fsSL "$base/OFL.txt" -o "$dest/Petaluma-OFL.txt" || true
echo "Petaluma Script -> $dest"
