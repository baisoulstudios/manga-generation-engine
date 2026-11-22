#!/bin/sh
# run.sh <step> <project name> [extra args]
#   steps: narrate | align | make_beats | mix | gen_images | transcribe
# Resolves the library, picks the right python for the step and runs it from the library root on films/<project>.
#   run.sh narrate my-story            voice the script
#   run.sh transcribe my-story         word timing with hypit (needs HYPIT)
#   run.sh align my-story --estimate   word timing without hypit
#   run.sh make_beats my-story         beat sheet -> beats.json
#   STYLES=dark,slayer run.sh gen_images my-story
#   run.sh mix my-story                (render.sh does this for you)
. "$(dirname "$0")/_env.sh" || exit 1
STEP="$1"; N="$2"; shift 2
cd "$LIB" || exit 1; D="films/$N"; [ -d "$D" ] || { echo "no project $D (new_project.sh $N first)"; exit 1; }
case "$STEP" in
  gen_images) exec "$MFLUX" "$SKILL/scripts/gen_images.py" "$D" "$@" ;;
  transcribe) exec sh "$SKILL/scripts/transcribe.sh" "$LIB/$D" ;;
  narrate) exec "$TTSPY" "$SKILL/scripts/narrate.py" "$D" "$@" ;;
  align|make_beats|mix) exec "$PY" "$SKILL/scripts/$STEP.py" "$D" "$@" ;;
  *) echo "unknown step $STEP"; exit 2 ;;
esac
