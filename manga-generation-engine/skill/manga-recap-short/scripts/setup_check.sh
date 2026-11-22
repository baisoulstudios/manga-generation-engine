#!/bin/sh
# Reports what is missing before you start. Safe to run any time; changes nothing.
. "$(dirname "$0")/_env.sh" || exit 1
ok() { printf '  ok      %s\n' "$1"; }; bad() { printf '  MISSING %s\n          fix: %s\n' "$1" "$2"; MISS=1; }
echo "library: $LIB"
command -v node >/dev/null && ok "node $(node -v)" || bad node "install Node 20+"
command -v ffmpeg >/dev/null && ok ffmpeg || bad ffmpeg "brew install ffmpeg"
[ -x "$LIB/.venv/bin/python" ] && ok "library venv" || bad "library venv" "cd $LIB && sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice"
[ -n "$KOKORO_DIR" ] && ok "Kokoro model ($KOKORO_DIR)" || bad "Kokoro voice model" "put kokoro-v1.0.onnx + voices-v1.0.bin (about 350 MB, github.com/thewh1teagle/kokoro-onnx releases) in a folder and export KOKORO_DIR=<folder>"
[ -n "$TTSPY" ] && ok "kokoro_onnx python ($TTSPY)" || bad "kokoro_onnx" "pip install kokoro-onnx soundfile in a venv and export TTSPY=<that venv>/bin/python"
[ -d "$LIB/core/audio/instruments/vsco2ce" ] && ok "CC0 instrument samples" || bad "instrument samples" "cd $LIB && sh tools/fetch.sh music"
[ -x "$MFLUX" ] && ok "mflux (text-to-image)" || bad "mflux" "uv tool install mflux   (Apple silicon; or set MFLUX_PY to another python that has mflux)"
[ -n "$HYPIT" ] && ok "hypit for word timing ($HYPIT)" || echo "  note    HYPIT not set: word timing will fall back to an estimate (scripts/align.py --estimate). Set HYPIT='node /path/to/hypit.mjs' for exact timing."
[ -z "$MISS" ] && echo "ready" || { echo "fix the MISSING items first"; exit 1; }
