#!/bin/sh
# new_project.sh <name> [--from examples/pepper-carrot-ep6]
# Creates $LIB/films/<name>/ (the render server only serves files inside the library) with the engine, page, fonts, and a copy of the
# example story files to overwrite: narration.txt, scenes.json, beats.spec.json, config.json.
. "$(dirname "$0")/_env.sh" || exit 1
N="$1"; [ -n "$N" ] || { echo "usage: new_project.sh <name> [--from <example dir>]"; exit 2; }
FROM="$SKILL/examples/pepper-carrot-ep6"; [ "$2" = "--from" ] && FROM="$3"
D="$LIB/films/$N"; [ -e "$D" ] && { echo "$D exists"; exit 1; }
mkdir -p "$D" && cp -R "$SKILL/template/fonts" "$D/fonts" && cp "$SKILL/template/index.html" "$SKILL/template/main.js" "$SKILL/scripts/engine.js" "$D/"
for f in narration.txt scenes.json beats.spec.json config.json; do [ -f "$FROM/$f" ] && cp "$FROM/$f" "$D/$f"; done
echo "$D"
