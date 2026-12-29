#!/bin/bash
# Run from the repo folder. Fetches Quran text + fonts, builds q.ttf and a.ttf.
set -e
cd "$(dirname "$0")"
pip install -q --break-system-packages brotli fonttools numpy pillow 2>/dev/null || true
mkdir -p dl raw out
for p in quran-json@3.1.2 @fontsource/amiri-quran@6.0.0 @fontsource/amiri@6.0.0; do (cd dl && npm pack --silent "$p" >/dev/null); done
for f in dl/*.tgz; do d="${f%.tgz}"; mkdir -p "$d"; tar xzf "$f" -C "$d"; done
python3 - <<'P'
from fontTools.ttLib import TTFont
for s,d in (("amiri-quran-6.0.0/package/files/amiri-quran-arabic-400-normal","q.ttf"),("amiri-6.0.0/package/files/amiri-arabic-400-normal","a.ttf")):
    f=TTFont(f"dl/fontsource-{s}.woff2");f.flavor=None;f.save(d)
P
echo ready
