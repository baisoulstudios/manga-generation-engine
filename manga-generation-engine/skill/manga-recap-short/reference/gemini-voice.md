# Voice: always Gemini (Google AI Studio), never local

Decision 2026-12-05: the channel voice is **Kira, hype style** (`voices/selected/`, sample.m4a is the file the user picked). Generate every narration with Gemini TTS in Google AI Studio through Claude in Chrome. Do not generate voices locally (no Kokoro, no OmniVoice). Local tools below are only for measuring.

## Steps
1. `sh S/scripts/run.sh chunks <project>` prints the script in blocks of whole lines (about 100 words each) and the voice and style text. (`voices/selected/voice.json` holds them.)
2. Browser (Claude in Chrome, user's signed-in profile, a free account is enough): `https://aistudio.google.com/generate-speech`. Wait about 5 s for the page. Click **Create new dialog** (not "Create new voice": Voice Design and searching voices by words need a paid key; never click them, never link a key or upgrade).
3. Voice: click the voice name at the top left of the block ("Speaker 1 - ..."), **wait 1 s**, open the Gender filter and choose Feminine, click **Kira** (6th entry: Cleo, Enya, Fola, Hali, Jori, Kira, ...), close the panel with the X (top right).
4. Style: click the Style button of the block, click the free-text box, select all, type the style text from `voice.json`, click an empty area to close it.
5. Text: click the text box, select all, type block 1, Run (button bottom right, or Cmd+Return). Generation takes 15-25 s; waits in the browser tool are at most 10 s per call, so wait 10 + 10 + 5. Click the download arrow in the player (bottom, a real click, not a script) and click an empty area afterwards. Repeat from "Text" for every block.
6. Files land in `~/Downloads` as `Generated Audio <date> - <time>.wav` (a second one in the same minute gets ` (1)`). Order them by modification time: that is the block order. Check each length (a 100-word block is about 25-30 s).
7. `sh S/scripts/run.sh finish_voice <project> block1.wav block2.wav block3.wav`: joins, collapses silences over 0.10 s to 0.05 s, speeds with `atempo` to the target wpm (`--wpm N`, else `voice_cfg.target_wpm` from `config.json`: 250 for the `reference-push` preset; the approved test video ran 270), writes `narration.wav`, then Whisper gives exact word times (`words.json`, `lines.json`). It should report every word matched; a few interpolated words are fine. Then `make_beats`, render.

## Measured (Kira hype, fast and tight): pitch 248 Hz, pitch movement 4.2 st, 4.8 syllables per second, continuity 0.87, ends -0.45 st, 250 wpm.

## Pitfalls seen
- Opening the voice list and clicking a name in the same instant fails: wait 1 s.
- After a download, click an empty area before opening Style again, or the style change silently fails.
- A tool call with a wait over 10 s is rejected.
- Style text does not change the pace much: Gemini reads about 180 wpm whatever it says; the speed-up is done afterwards with `atempo`.
- Another voice or tone: send fast and tight Gemini samples (same steps, one voice per run) and let the user choose; then update `voices/selected/voice.json`.
