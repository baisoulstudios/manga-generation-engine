#!/bin/sh
# Sourced by the other scripts. Resolves:
#   SKILL  the folder of this skill
#   LIB    the lemo-opuscar library root (render + audio + TTS core). Set LEMO_LIB, or keep a clone at ./lemo-opuscar or ~/lemo-opuscar
#   PY     python of the library venv (numpy, scipy, soundfile, kokoro)
#   MFLUX  python of the mflux tool install (text-to-image)
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
if [ -z "$LEMO_LIB" ]; then
  for c in "$PWD/lemo-opuscar" "$PWD/../lemo-opuscar" "$HOME/lemo-opuscar" "$HOME/repos/lemo-opuscar" "$SKILL/../../lemo-opuscar" "$SKILL/../lemo-opuscar"; do
    [ -f "$c/core/render/video.mjs" ] && LEMO_LIB="$c" && break
  done
fi
[ -f "$LEMO_LIB/core/render/video.mjs" ] || { echo "manga-recap-short: lemo-opuscar library not found. Clone it and export LEMO_LIB=/path/to/lemo-opuscar (see SKILL.md, Setup)." >&2; exit 1; }
LIB="$(cd "$LEMO_LIB" && pwd)"
PY="$LIB/.venv/bin/python"; [ -x "$PY" ] || PY=python3
MFLUX="${MFLUX_PY:-$HOME/.local/share/uv/tools/mflux/bin/python}"
export SKILL LIB PY MFLUX
# Voice: Kokoro through the kokoro_onnx package. KOKORO_DIR must hold kokoro-v1.0.onnx + voices-v1.0.bin; TTSPY is a python that can import kokoro_onnx.
if [ -z "$KOKORO_DIR" ]; then
  for c in "$LIB/core/tts" "$LIB/../tools/tts-models" "$HOME/tts-models"; do [ -f "$c/kokoro-v1.0.onnx" ] && KOKORO_DIR="$c" && break; done
fi
if [ -z "$TTSPY" ]; then
  for c in "$PY" "$LIB/../tools/tts-venv/bin/python" "$HOME/tts-venv/bin/python"; do "$c" -c 'import kokoro_onnx, soundfile' 2>/dev/null && TTSPY="$c" && break; done
fi
export KOKORO_DIR TTSPY
# Voice cloning (voices/<kit>): OmniVoice runs in its own python. OMNIPY = a python with omnivoice + torch; OMNI_DIR = the folder with its weights.
OMNIPY="${OMNI_PY:-$HOME/repos/ytverse/bengali-clone/.venv/bin/python}"; [ -x "$OMNIPY" ] || OMNIPY=""
OMNI_DIR="${OMNI_DIR:-$HOME/repos/ytverse/bengali-clone/om}"; [ -f "$OMNI_DIR/model.safetensors" ] || OMNI_DIR=""
export OMNIPY OMNI_DIR
