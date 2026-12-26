#!/usr/bin/env bash
# Package the skill for the Claude app: annotate-music-score.skill, a zip with the skill's folder inside.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$PWD/annotate-music-score.skill}"
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
rm -f "$out"
cp "$root/LICENSE" "$root/plugins/annotate-music-score/skills/annotate-music-score/LICENSE"
trap 'rm -f "$root/plugins/annotate-music-score/skills/annotate-music-score/LICENSE"' EXIT
cd "$root/plugins/annotate-music-score/skills"
zip -qr -X "$out" annotate-music-score -x '*/__pycache__/*' '*.DS_Store'
echo "$out"
