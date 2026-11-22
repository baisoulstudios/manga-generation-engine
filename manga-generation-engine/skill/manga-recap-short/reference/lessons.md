# Lessons (each one cost a re-render)

## Character consistency
- Text-to-image does not remember faces. The only lever is **the same long description pasted into every prompt** (`{KEY}` in scenes.json). Describe: age and build, hair colour + length + texture, eye colour, hat / headwear, every garment with colour, one or two accessories, species and size for animals.
- Use fixed seeds (`700 + scene`) so a fix to one prompt does not reshuffle the rest.
- Every scene that shows a character must include their description. A scene that says only "close-up of a hand holding a bottle" will invent a person. If a person should not appear, say so ("a small hand", "tiny witch hat visible").
- Check a contact sheet of the whole set per style. Failures seen: a black-haired boy instead of the heroine in a bottle close-up; "a giant canary" drawn as two chicks (say "a gigantic monster ... as big as a house filling the sky" and describe the scale contrast). Fix the prompt, `ONLY=5,30` regenerate, re-render.
- Image-to-image from another style's picture does **not** work for restyling: `image_strength` is how much of the input to keep, so high values keep the old style and low values lose the character. Generate each style from scratch.
- Some drift remains between styles (hair tone, small props). Say so in the report.

## Layout
- Captions and kana sound words must never share the same place: captions at 53% of the height, sound words at the frame edges (top third) in redrawn mode. A dark band behind captions was tried and rejected: it looked bad; use outline + shadow.
- Words overlapping on screen = captions and sound word in the same band, or a HUD card too long. HUD main text shrinks to fit 820 px; keep it under about 24 characters.
- Fredoka for Latin text (Dela has no Latin glyphs: it falls back to a serif); Dela only for kana sound words.

## Pipeline
- hypit transcribe needs to run from the hypit project root with the runtime up, and refuses to overwrite: delete `narration-asr.json` first. A stale ASR file makes every word "interpolated"; align.py prints that.
- Two renders at once are fine (own `--out`), but the GPU makes one image at a time.
- Other processes on the machine (ffmpeg, browsers) can stretch image generation from 25 s to 90 s per image. Do not kill processes you did not start.
- Everything is checked on frames and numbers; the audio is not heard by the agent. Say so.

## Licensing
- Pepper&Carrot (CC BY 4.0, David Revoy) is the sample story: credit author, licence and translator on the end card. Popular commercial manga/anime cannot be downloaded or re-used; describe the style instead (see styles.md).
