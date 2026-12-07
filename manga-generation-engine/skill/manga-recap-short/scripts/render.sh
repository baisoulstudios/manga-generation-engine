#!/bin/sh
# render.sh <project name> <style> [--wait] [--fps 30] [--out-dir DIR] [--presentation plain|kana|cards]
#   Mixes the sound (once per project), renders the picture for that style, muxes picture + sound (loudness -14 LUFS) and writes
#   <out-dir>/<name>-<style>-full.mp4 (1080p) and <out-dir>/<name>-<style>.mp4 (720p, CRF 27, 6-8 MB: small enough to send).
#   The picture is always 1080x1920: the page canvas is that size and a smaller --size would crop it, not scale it (lower --fps for a quick test).
#   --presentation: plain (captions only), kana (+ Japanese sound words and their foley) or cards (kana + HUD cards). Rebuilds beats.json and the sound
#     for that mode and adds the mode to the file name (<name>-<style>-<mode>.mp4). Run modes one after another on the same project, not at once.
#   fps: --fps, else config.json "fps", else 60 (the house style; 30 fps fails the style check). 60 fps takes about twice as long to render.
#   HARD RULE: stylecheck.py runs first and refuses the render when the house style is broken (push camera ease ref, zoom >= 1.8x, 60 fps, white page, >= 250 wpm). --allow-off-style skips it on purpose.
#   --wait: block until gen_<style>/DONE exists, so you can start this in the background while the images are still being made.
. "$(dirname "$0")/_env.sh" || exit 1
N="$1"; ST="$2"; shift 2; FPS=$("$PY" -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('fps',60)))" "$LIB/films/$N/config.json" 2>/dev/null || echo 60); OUTD="$LIB/films/$N/out"; WAIT=0; PRES=""; OFFSTYLE=0
while [ $# -gt 0 ]; do case "$1" in --wait) WAIT=1;; --fps) FPS=$2; shift;; --out-dir) OUTD=$2; shift;; --presentation) PRES=$2; shift;; --allow-off-style) OFFSTYLE=1;; esac; shift; done
D="films/$N"; cd "$LIB" || exit 1; mkdir -p "$OUTD" "$D/out"
[ $WAIT = 1 ] && until [ -f "$D/gen_$ST/DONE" ]; do sleep 20; done
[ -f "$D/gen_$ST/DONE" ] || { echo "images for style '$ST' are not finished (no $D/gen_$ST/DONE)"; exit 1; }
cp "$SKILL/scripts/engine.js" "$D/engine.js"   # always the current engine: an old project copy would ignore per-shot zoom
[ -z "$PRES" ] || { PRESENT="$PRES" "$PY" "$SKILL/scripts/make_beats.py" "$D" || exit 1; OUT="$N-$ST-$PRES"; }
[ "$OFFSTYLE" = 1 ] || "$PY" "$SKILL/scripts/stylecheck.py" "$D" --fps "$FPS" || exit 1
: "${OUT:=$N-$ST}"
{ [ ! -f "$D/mix.wav" ] || [ "$D/beats.json" -nt "$D/mix.wav" ]; } && { "$PY" "$SKILL/scripts/mix.py" "$D" || exit 1; }
node core/render/video.mjs "$D" --size 1080x1920 --fps "$FPS" --workers 2 --q "style=$ST" --out "$D/out/video-$ST.mp4" >/dev/null 2>&1 || { echo "render failed: run it without >/dev/null to see why"; exit 1; }
sh core/render/mux.sh "$D/out/video-$ST.mp4" "$D/mix.wav" "$D/out/$OUT.mp4" "$FPS" 0 >/dev/null 2>&1 || exit 1
cp "$D/out/$OUT.mp4" "$OUTD/$OUT-full.mp4"
ffmpeg -v error -y -i "$OUTD/$OUT-full.mp4" -c:v h264_videotoolbox -b:v 1100k -allow_sw 0 -vf scale=720:-2 -c:a aac_at -b:a 128k -movflags +faststart "$OUTD/$OUT.mp4"
echo "READY $OUTD/$OUT.mp4 ($(ls -la "$OUTD/$OUT.mp4" | awk '{print $5}') bytes) and $OUTD/$OUT-full.mp4"
