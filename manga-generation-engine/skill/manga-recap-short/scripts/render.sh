#!/bin/sh
# render.sh <project name> <style> [--wait] [--fps 30] [--out-dir DIR] [--presentation plain|kana|cards]
#   Mixes the sound (once per project), renders the picture for that style, muxes picture + sound (loudness -14 LUFS) and writes
#   <out-dir>/<name>-<style>-full.mp4 (1080p) and <out-dir>/<name>-<style>.mp4 (720p, CRF 27, 6-8 MB: small enough to send).
#   The picture is always 1080x1920: the page canvas is that size and a smaller --size would crop it, not scale it (lower --fps for a quick test).
#   --presentation: plain (captions only), kana (+ Japanese sound words and their foley) or cards (kana + HUD cards). Rebuilds beats.json and the sound
#     for that mode and adds the mode to the file name (<name>-<style>-<mode>.mp4). Run modes one after another on the same project, not at once.
#   --wait: block until gen_<style>/DONE exists, so you can start this in the background while the images are still being made.
. "$(dirname "$0")/_env.sh" || exit 1
N="$1"; ST="$2"; shift 2; FPS=30; OUTD="$LIB/films/$N/out"; WAIT=0; PRES=""
while [ $# -gt 0 ]; do case "$1" in --wait) WAIT=1;; --fps) FPS=$2; shift;; --out-dir) OUTD=$2; shift;; --presentation) PRES=$2; shift;; esac; shift; done
D="films/$N"; cd "$LIB" || exit 1; mkdir -p "$OUTD" "$D/out"
[ $WAIT = 1 ] && until [ -f "$D/gen_$ST/DONE" ]; do sleep 20; done
[ -f "$D/gen_$ST/DONE" ] || { echo "images for style '$ST' are not finished (no $D/gen_$ST/DONE)"; exit 1; }
[ -z "$PRES" ] || { PRESENT="$PRES" "$PY" "$SKILL/scripts/make_beats.py" "$D" || exit 1; OUT="$N-$ST-$PRES"; }
: "${OUT:=$N-$ST}"
{ [ ! -f "$D/mix.wav" ] || [ "$D/beats.json" -nt "$D/mix.wav" ]; } && { "$PY" "$SKILL/scripts/mix.py" "$D" || exit 1; }
node core/render/video.mjs "$D" --size 1080x1920 --fps "$FPS" --workers 2 --q "style=$ST" --out "$D/out/video-$ST.mp4" >/dev/null 2>&1 || { echo "render failed: run it without >/dev/null to see why"; exit 1; }
sh core/render/mux.sh "$D/out/video-$ST.mp4" "$D/mix.wav" "$D/out/$OUT.mp4" "$FPS" 0 >/dev/null 2>&1 || exit 1
cp "$D/out/$OUT.mp4" "$OUTD/$OUT-full.mp4"
ffmpeg -v error -y -i "$OUTD/$OUT-full.mp4" -c:v libx264 -crf 27 -preset medium -vf scale=720:-2 -c:a aac -b:a 128k -movflags +faststart "$OUTD/$OUT.mp4"
echo "READY $OUTD/$OUT.mp4 ($(ls -la "$OUTD/$OUT.mp4" | awk '{print $5}') bytes) and $OUTD/$OUT-full.mp4"
