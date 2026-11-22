#!/bin/sh
# transcribe.sh <project dir> — word-level timing of narration.wav with hypit (WhisperX). Needs HYPIT='node /path/to/hypit/bin/hypit.mjs'.
# Run it with the hypit project root as the working directory and the runtime up (hypit runtime up). Deletes any old result first (hypit refuses to overwrite).
. "$(dirname "$0")/_env.sh" || exit 1
[ -n "$HYPIT" ] || { echo "HYPIT is not set. Without it use:  $PY $SKILL/scripts/align.py <project> --estimate"; exit 1; }
cd "${HYPIT_ROOT:-$PWD}" || exit 1
D="$1"; rm -f "$D/narration-asr.json"
# the hypit project root is wherever this is run from; hypit refuses paths it cannot see, so run from there
$HYPIT transcribe "$D/narration.wav" --language en --to "$D/narration-asr.json" && (cd "$LIB" && "$PY" "$SKILL/scripts/align.py" "$D")
