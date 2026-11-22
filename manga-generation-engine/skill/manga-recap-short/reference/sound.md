# Sound: all of it is real recordings or sampled instruments

Built by `scripts/mix.py` (48 kHz stereo, then `mux.sh` normalises to -14 LUFS, true peak under -1 dB).

## Layers

1. **Voice** — Kokoro-82M, voice `am_michael`, speed 1.2, high-passed at 85 Hz, gentle compression and soft saturation.
2. **Score** — CC0 samples (VSCO 2 CE, VCSL) played by `core/audio/sampler.py`: 132 bpm, D minor, progression D - Bb - F - C. Pizzicato cello on the root (beats 1 and 3), marimba figure on eighth notes, frame drum on 1 and 3, cajon slap on 2 and 4, shaker on every eighth. The score ducks 55% under the voice. It **stops before the last two lines** (silence before the reveal) and returns for one marimba note and a low cello pluck on the sign-off.
3. **Foley, one per sound word.** The kana word on screen and the sound under it are the same event:

| Word | Sound | Word | Sound |
|---|---|---|---|
| ガバッ | quick whoosh | ゴクリ | gulp |
| ギシッ | wood creak | ガシッ | grab clack |
| ヒュウゥ | long wind whoosh | ゴゴゴ | low rumble |
| ワーッ ワァァ ワーワー | crowd murmur | ドーン ガーン | big thump + crash |
| パチパチ パァァ | applause | ダダダ | four stomps |
| ドボボ ジャバー | liquid pouring | ヒュンッ ヒューン | whoosh |
| ゾワッ | low breathy noise | ビクッ ニャ！ | short clack |
| ポタッ | single drip | キラーン | bright clack |

   Other beats: a short whoosh under every second cut (very quiet), a soft click pair under each HUD card, a clack under a second angle, and a low thump on the end card. To add a word, add it to `G` in `mix.py` and (for speed lines or a flash) to `FAST` / `FLASH` in `engine.js`.

## Never

Pitched glides, risers, drones, shimmer pads, synth stabs, "laser" or "sci-fi" sounds. The channel owner rejected them: the sound must feel like a recorded room. If a moment needs weight, use a low sampled thump or silence.

## Credits

`mix.py` prints the sample credits at the end; put them in the video description. Samples are CC0 (VSCO 2 CE, VCSL).
