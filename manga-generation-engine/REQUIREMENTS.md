# Requirements: models, voices and setup

Everything the engine needs, with versions we actually ran. No model weights, samples or large files are stored in this repo: download them as below. Run `sh skill/manga-recap-short/scripts/setup_check.sh` at any time to see what is missing.

## Models and tools

<!-- MODELS:START -->
| Role | Model | Where | Licence | Settings |
|---|---|---|---|---|
| Text-to-image | [Z-Image-Turbo, 4-bit (MLX)](https://huggingface.co/mflux-community/z-image-turbo-mflux-q4) | mflux 0.24.0 (uv tool install mflux), Apple silicon; `mflux-community/z-image-turbo-mflux-q4` | Apache-2.0 | 640x1136, 9 steps, seed = 700 + scene number, about 25 s per image on an idle Mac (80 s when the machine is busy) |
| Narration voice | [Kokoro-82M ONNX v1.0, voices am_michael and af_heart](https://github.com/thewh1teagle/kokoro-onnx/releases) | kokoro-onnx 0.6.1, Python 3.11-3.13 (we use 3.12); `kokoro-v1.0.onnx (about 326 MB) + voices-v1.0.bin (about 28 MB)` | Apache-2.0 | careful: am_michael, speed 1.2, 0.3 s between sentences, 0.55 s before the last line (about 185 wpm). Snappy: af_heart, speed about 1.3 (tune until the length fits), 0.15 s between sentences (about 220 wpm). lang en-us, 24 kHz |
| Word timing (optional) | [Word-level aligner (WhisperX class)](https://github.com/m-bain/whisperX) | scripts/align.py reads hypit's narration-asr.json; without it use align.py --estimate; `any tool that outputs words with start and end seconds` | n/a | estimate mode spreads words over each line by character count: captions can be a fraction of a second off |
| Score and foley | [VSCO 2 CE and VCSL sample libraries](https://versilian-studios.com/vsco-community/) | lemo-opuscar tools/fetch.sh music, played by core/audio/sampler.py; `cellos_pizz, marimba, frame_drum, cajon, shaker` | CC0 | 132 bpm, D minor, progression D-Bb-F-C; score ducks 55% under the voice and stops before the last two lines; one real foley sound per kana word |
| Renderer | [lemo-opuscar film library](https://github.com/lemomo-ai/lemo-opuscar) | node 20+ (we use 26.8.2), headless Chromium, ffmpeg; `commit 00a7f9ec99c8686265a8ca4ed9a3fdaaf27ea6f4 (2026-11-17)` | mixed, see its LICENSE | 1080x1920, 30 fps, two workers, mux at -14 LUFS, 720p CRF 27 copy for sending |
| Fonts | [Fredoka (captions), Dela Gothic One (kana sound words)](https://fonts.google.com/) | Google Fonts; `woff2 subsets in skill/manga-recap-short/template/fonts` | SIL Open Font License | captions Fredoka 700, 1-3 words at 53% of the frame height; sound words Dela at the frame edges |
<!-- MODELS:END -->

## Machine

An Apple-silicon Mac (the image model runs on MLX), macOS, about 1 GB for the Kokoro files plus the image model download, ffmpeg, Node 20+ and Python 3.11-3.13. One image takes about 25 s; 25-29 scenes is 12-13 minutes per style. The GPU makes one image at a time, so styles do not generate faster in parallel. A busy machine (browsers, ffmpeg) can stretch an image to 90 s.

## Setup

```bash
# 1. Renderer library (separate project; pin the commit listed above)
git clone https://github.com/lemomo-ai/lemo-opuscar.git && export LEMO_LIB="$PWD/lemo-opuscar"
cd "$LEMO_LIB" && sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice && sh tools/fetch.sh music

# 2. Text-to-image
uv tool install mflux            # the model downloads itself on the first image

# 3. Voice: put kokoro-v1.0.onnx and voices-v1.0.bin in one folder
export KOKORO_DIR=$HOME/tts-models
python3 -m venv ~/tts-venv && ~/tts-venv/bin/pip install kokoro-onnx soundfile
export TTSPY=~/tts-venv/bin/python

# 4. Optional exact word timing
export HYPIT='node /path/to/hypit.mjs'     # otherwise: scripts/align.py --estimate
```

Environment variables the skill reads: `LEMO_LIB`, `KOKORO_DIR`, `TTSPY`, `MFLUX_PY` (default `~/.local/share/uv/tools/mflux/bin/python`), `HYPIT`, `HYPIT_ROOT`, `MANGA_ENGINE_DIR`.

## Optional, for Route B and for studying a reference channel

- **Own pages (Route B):** poppler (`brew install poppler`, gives `pdfimages`) and python with Pillow and numpy (the library venv has both). Only for pages you hold the rights to.
- **Reference channel study:** `mlx-whisper` (`mlx-community/whisper-large-v3-mlx`) or faster-whisper, run locally on files you supply. Nothing is downloaded from video sites by the skill.

## Optional, for voice cloning and for matching a reference narrator

- **OmniVoice** (`k2-fsa/OmniVoice`, Apache-2.0) in its own python with torch: `export OMNI_PY=<python>` and `OMNI_DIR=<weights folder>`. `narrate_omni.py` clones a saved kit from `voices/<name>/` (reference clip plus exact text).
- **Voice and sound measurement (third-party, MIT, reviewed before use):** [youtube-voice-designer](https://github.com/enescor4-code/youtube-voice-designer) (Praat/Parselmouth measurements, Demucs separation) and [earshot](https://github.com/Leonxlnx/earshot) (timeline, loudness, listening models of about 1.1 GB). Installed in their own folder and venv (`$VOICE_LAB`), never in the skills folder. Nothing is uploaded: the Gemini listening step is not used.
- **Camera measurement:** `opencv-python-headless` for `scripts/zoomscan.py`.

## Voices used

Three so far:

- `am_michael`, speed 1.2: the careful default (about 185 wpm, 0.3 s between sentences).
- `af_heart`, speed about 1.3: the snappy option the owner chose in Nov 2026 (about 220 wpm, 0.12-0.25 s between sentences). Speed does not scale wpm evenly, so tune it until the length fits.

- `female-bright` (OmniVoice clone of a Kokoro `af_jessica` reference clip, in `skill/manga-recap-short/voices/female-bright`): bright female narrator measured against a reference Short's delivery, about 240 wpm with silences collapsed.

To try another Kokoro voice, set `voice_cfg.voice` in a project's `config.json`, narrate, listen, and keep it only if the pace and length land where you want them. The skill plays samples of a few voices first and lets the user choose by ear.

## Not stored here

Model weights, the Kokoro files, instrument samples, node_modules, rendered videos and per-scene images. Videos are not published: only the reference sheets in `registry/images/` are.
