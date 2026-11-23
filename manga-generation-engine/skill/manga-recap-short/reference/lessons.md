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
- Route B (frames cut from the user's pages) is allowed only with a clear yes to the rights question; a bare "it's ours" on pages from an unofficial reader site is not enough: ask, and fall back to Route A on any no. With rights confirmed, credit the series and author and drop the "fan recap, not affiliated" wording.
- Pepper&Carrot (CC BY 4.0, David Revoy) is the sample story: credit author, licence and translator on the end card. Popular commercial manga/anime cannot be downloaded or re-used; describe the style instead (see styles.md).

## Route B (own pages) and pacing, learned Nov 2026
- `cut_panels.py detect` found 83 panels in a 5-strip webtoon PDF; about 40% were bubble-only slivers or duplicates, so choose from the numbered sheets, do not take them in order.
- Strips carry black reader margins and white page margins: `compose` trims them before framing.
- A landscape panel in a 9:16 frame needs the blurred-copy background; the pan/zoom in the engine keeps it from feeling like a slideshow.
- Kokoro `speed` is not linear in wpm (231 words: 207 wpm at 1.2, 222 at 1.3, 264 at 1.35). Tune by reading the printed wpm and length.
- Detailed backgrounds: put the place, props and depth in every scene prompt. Flat coloured backdrops make close-ups unreadable, and the viewer cannot tell where a scene is.
- Kana words and cards: compare plain / kana / kana+cards renders of one cut and let the user choose.
