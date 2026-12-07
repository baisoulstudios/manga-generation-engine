# Manga generation engine

Make a fast, narrated 9:16 "manga / manhwa recap" Short (about 50 seconds) from a short story, in any art style. One story, one narration, any number of looks. It runs on one Apple-silicon Mac with no cloud API.

The engine is a [Claude Code skill](skill/manga-recap-short/SKILL.md) plus a style registry. Every art style you generate or change is recorded once in `registry/styles.json`, and that one file updates the skill's prompts, the tables in these docs and the [website](https://baisoulstudios.github.io/manga-generation-engine/) in one step.

## What it makes

- 1080x1920 MP4 (and a small 720p copy), voiced, with a sampled score, real foley, 1-3 word captions, kana sound-effect words and HUD cards.
- Pacing is measured, not guessed: a cut about every 1.5-1.9 s, 184-188 words per minute (careful) or 220-235 (snappy), 0.12-0.3 s between sentences, silence before the last line. A Short of 60-65 s matches the channels it was measured on.
- **Style presets measured from a reference video** (`presets/reference-push.json`): shot length, an eased push-in with drift to the subject (zoom 1.9-2.1x, 60 fps, plain white behind the panel), caption style and the chosen Gemini narrator (Kira, hype style, 250 wpm default, faster on request), all as numbers, so the next video repeats the same pattern. **This is a hard rule**: it is the default of every new project and `scripts/stylecheck.py` makes `render.sh` refuse to render when the camera (push-in 1.9-2.1x, `ease: ref`), 60 fps, white page or 250 wpm floor is broken (override only with `--allow-off-style`). Measure a new reference with `scripts/zoomscan.py` and the voice tools described in the skill.
- **Two routes for the pictures, asked every time** (the skill follows whatever you say): **A, generate** original art per scene from text prompts, with one fixed description per character pasted into every prompt; or **B, your own pages**: frames cut straight from your PDF or page images, only when you hold the rights (the skill asks).

## Pipeline

0. **Route and voice**: ask generate or own pages (with a rights check for own pages); play a few narrator samples.
1. **Story**: 10-14 short lines (150-160 words), or about 230 words for a 62 s Short, starting on the strongest fact and ending on a hook. Optionally study a reference channel from files you supply (hook, pace, ending).
2. **Voice**: Gemini in Google AI Studio (voice Kira for the reference-push style), blocks joined, tightened and sped to the target wpm; Kokoro stays for the older generate-art styles.
3. **Timing**: word-level alignment (or an estimate), then a beat sheet: which picture shows on which words.
4. **Pictures**: Route A: Z-Image-Turbo (4-bit, mflux) at 640x1136, one image per scene, per style. Route B: `cut_panels.py` finds the panels in your PDF, you choose them from numbered contact sheets, and it builds the vertical frames and the beat sheet.
5. **Sound**: sampled score plus one foley sound for each kana word on screen; plain, kana and kana-plus-cards versions can be rendered and compared.
6. **Render**: headless Chromium page to MP4, muxed at -14 LUFS.

## Install the skill

```bash
mkdir -p ~/.claude/skills && cp -R skill/manga-recap-short ~/.claude/skills/
sh ~/.claude/skills/manga-recap-short/scripts/setup_check.sh    # lists what is missing and how to fix it
```

Models, voices and what to download: see [REQUIREMENTS.md](REQUIREMENTS.md). Nothing large is stored here.

## Styles

Each style is one paragraph of look traits plus a reference sheet of four scenes of *Pepper&Carrot* episode 6 redrawn with it. This table is generated from `registry/styles.json`.

<!-- STYLES:START -->
| Key | Style | Status | Updated |
|---|---|---|---|
| `bright` | Bright anime webtoon: Glossy colour webtoon look with cel shading and vivid saturation. The friendliest style; the default for a first test. | stable | 2026-11-23 |
| `dark` | Dark-fantasy manhwa: Mature proportions, bold ink line, deep shadow with cyan, violet and amber glow. Needs "not cute, no chibi" and strong character descriptions. | stable | 2026-11-23 |
| `slayer` | Japanese TV-anime (ukiyo-e waves): Premium TV-anime key frames: confident ink line, saturated colour on deep blacks, hazy painted backgrounds, ukiyo-e wave and flame ribbons. Written from published analysis of the look; traits only. The wave motif repeats in almost every frame. | stable | 2026-11-23 |
| `retro` | Retro 90s colour manga: Thick outlines, soft airbrush, faded film-print palette, sparkling highlight eyes. | stable | 2026-11-23 |
| `paint` | Painterly storybook: Gouache and watercolour texture with visible brush strokes, warm light, hand-painted picture-book feel. | stable | 2026-11-23 |
| `three` | Stylised 3D animated film: Smooth sculpted characters, soft global illumination, shallow depth of field. | stable | 2026-11-23 |
| `ember` | Ember and slash: Heavy ink outlines, crimson dusk light, floating embers and cyan slash streaks with radial impact lines, over richly detailed backgrounds. | stable | 2026-11-23 |
<!-- STYLES:END -->

### Add or update a style, and publish it

```bash
S=skill/manga-recap-short/scripts
python3 $S/style_registry.py add mystyle --title "My style" --desc "One line." \
  --prompt-file mystyle.txt --frames a.png,b.png,c.png,d.png     # or: update <key> with only what changed
python3 $S/style_registry.py sync --install     # also updates ~/.claude/skills/manga-recap-short
python3 $S/style_registry.py check              # CI runs this too
python3 $S/style_registry.py publish -m "Add mystyle" --yes     # commit + push; Pages redeploys itself
```

Reference images must be original art you generated. Never use frames of someone else's show, and never name a show, character or costume in a style prompt: describe the traits (line weight, colour, lighting, effects, camera).

## Layout

```
manga-generation-engine/
  skill/manga-recap-short/   the skill: SKILL.md, scripts, template, example story, reference notes
  registry/                  styles.json and models.json (source of truth), images/ (reference sheets)
  site/                      the GitHub Pages site (data/ is generated by `sync`)
  REQUIREMENTS.md            models, voices, versions, licences, setup
```

## Credits and licences

Sample story: *Pepper&Carrot* episode 6 "The Potion Contest" by David Revoy, English translation by Alex Gryson, CC BY 4.0 ([peppercarrot.com](https://www.peppercarrot.com)). Reference sheets are derivative retellings with new art. Music samples: CC0 (VSCO 2 CE, VCSL, Versilian Studios). Models: Apache-2.0. The renderer library is a separate project with its own licence: it is not copied here.
