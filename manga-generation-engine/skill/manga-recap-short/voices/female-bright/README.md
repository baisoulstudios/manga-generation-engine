# female-bright voice kit

A bright young-adult female narrator, built to carry the *delivery* measured on a reference Short (continuous, lively, fast) in a female pitch.

- `ref.wav` + `ref.txt`: 10.7 s reference clip and its exact text. It is a Kokoro (Apache-2.0) `af_jessica` reading, speed 1.3, silences tightened. No real person's voice is in it.
- `profile.json`: the reference narrator's measurements, the target for this voice, what was chosen and the known gaps.
- Use: `voice_cfg: {"engine": "omnivoice", "kit": "female-bright", "target_wpm": 245}` in a project's `config.json`; `run.sh narrate <project>` clones the reference with OmniVoice (`$OMNIPY`, `$OMNI_DIR`), calibrates the speed to the target pace, collapses silences over 0.16 s and writes the usual `narration.wav` and `lines.json`.
- To make another kit: put `ref.wav` (8-15 s, clean) and `ref.txt` (exact words) in `voices/<name>/` and set `"kit": "<name>"`.
- To check a voice against a reference: `scripts/voice_match.py` (needs youtube-voice-designer, see SKILL.md).
