#!/bin/sh
# new_project.sh <name> [--from examples/pepper-carrot-ep6] [--preset reference-push]
#   --preset: DEFAULT is reference-push (HARD RULE house style: push camera, 60 fps, white page, Kira 250 wpm). '--preset none' only for a deliberate off-style project (render.sh then needs --allow-off-style). Merges presets/<name>.json "config" (camera, presentation, voice) into the new project's config.json
# Creates $LIB/films/<name>/ (the render server only serves files inside the library) with the engine, page, fonts, and a copy of the
# example story files to overwrite: narration.txt, scenes.json, beats.spec.json, config.json.
. "$(dirname "$0")/_env.sh" || exit 1
N="$1"; [ -n "$N" ] || { echo "usage: new_project.sh <name> [--from <example dir>]"; exit 2; }
FROM="$SKILL/examples/pepper-carrot-ep6"; PRESET="reference-push"
shift; while [ $# -gt 0 ]; do case "$1" in --from) FROM=$2; shift;; --preset) PRESET=$2; shift;; esac; shift; done
D="$LIB/films/$N"; [ -e "$D" ] && { echo "$D exists"; exit 1; }
mkdir -p "$D" && cp -R "$SKILL/template/fonts" "$D/fonts" && cp "$SKILL/template/index.html" "$SKILL/template/main.js" "$SKILL/scripts/engine.js" "$D/"
for f in narration.txt scenes.json beats.spec.json config.json; do [ -f "$FROM/$f" ] && cp "$FROM/$f" "$D/$f"; done
[ "$PRESET" = none ] || python3 - "$SKILL/presets/$PRESET.json" "$D/config.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[2])) if __import__("os").path.exists(sys.argv[2]) else {}
c.update(json.load(open(sys.argv[1]))["config"]); json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
echo "$D"
