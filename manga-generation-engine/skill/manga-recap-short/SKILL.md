---
name: manga-recap-short
description: Make a fast, narrated 9:16 "manga / manhwa recap" Short (about 50 s) from any short story. Writes a voiced script, generates every scene as original art in a chosen style (dark-fantasy manhwa, Japanese TV-anime, retro 90s, painterly, 3D, bright webtoon, or your own), cuts it with 1-3 word captions, kana sound-effect words and HUD cards, mixes real CC0 foley and a sampled score, and exports a sendable MP4. Use when the user wants a manga-style story video, a comic recap Short, the same story redrawn in several art styles, or asks to reuse the Pepper&Carrot recap pipeline for a new story.
---

# Manga recap Short

One story, one narration, any number of art styles. The pipeline is the one that made the Pepper&Carrot ep. 6 recaps in six looks; everything below is measured from it and from the reference channel (Akiel Runes manhwa recaps).

**Result:** `<name>-<style>.mp4` (720p, 6-8 MB, fits a chat attachment) and `<name>-<style>-full.mp4` (1080x1920), about 50-55 s, with voice, sound effects, score and captions.

## What you need

| Need | Where it comes from |
|---|---|
| lemo-opuscar library (renderer, sampler, foley, Kokoro TTS) | clone it; `export LEMO_LIB=/path/to/lemo-opuscar` |
| Python venv + Kokoro voice (350 MB) + CC0 samples | `sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice` and `sh tools/fetch.sh music` inside the library |
| mflux (local text-to-image, Apple silicon) | `uv tool install mflux`; first run downloads the model |
| ffmpeg, node 20+ | brew |
| optional: hypit (word-level timing) | `export HYPIT='node /path/to/hypit/bin/hypit.mjs'` |

Run `sh scripts/setup_check.sh` first. It lists what is missing and the exact fix. No GPU or no mflux: you can still do every other step and bring your own images (one 9:16 PNG per scene named `gen_<style>/sNN.png`).

## Workflow

Paths: `S` = this skill folder. All commands run from anywhere; scripts find the library by `LEMO_LIB`.

1. **Story first.** Read `reference/pacing.md`. Write the first part of the story in 10-14 lines, 150-160 words, ending on a question or a hook ("Find out in part two."). One idea per line, short sentences. Do not tell the whole story: the Short is part one.
2. **Project.** `sh S/scripts/new_project.sh my-story` creates `$LIB/films/my-story/` with the engine, fonts and the example story files to overwrite.
   - `narration.txt` — `01|First sentence.` one row per line.
   - `scenes.json` — `characters` (a full visual description for each recurring character, written once) and `scenes` (what each picture shows, using `{KEY}` where a character appears) and `used` (scene numbers). **Character consistency comes from this**: the same description is pasted into every prompt. Read `reference/lessons.md` before writing prompts.
   - `beats.spec.json` — which scene shows on which words, which beats carry a sound-effect word or a HUD card.
   - `config.json` — voice settings, end-card text, credit lines.
3. **Voice.** `sh S/scripts/run.sh narrate my-story`. Prints words per minute: aim for 175-190 (see pacing.md). (`run.sh` finds the library and the right python; every step takes the project *name*.)
4. **Timing.** `sh S/scripts/run.sh transcribe my-story` with hypit, or `sh S/scripts/run.sh align my-story --estimate` without it. Then `sh S/scripts/run.sh make_beats my-story`. Read its printout: average beat about 1.7 s, none over 3.2 s.
5. **Images.** `STYLES=dark,slayer sh S/scripts/run.sh gen_images my-story`. About 25 s per image on an idle Mac (29 scenes is about 13 min per style). Start `render.sh my-story <style> --wait` per style in the background so each film renders while the next style generates. Look at a contact sheet (ffmpeg `tile`) of each style: check hair, hat, outfit, species and scale against the descriptions; regenerate failures with `ONLY=5,30` after fixing the prompt.
6. **Render + sound.** `sh S/scripts/render.sh my-story dark` (add `--wait` to start early). It mixes the sound once, renders at 30 fps, muxes at -14 LUFS, writes the full and the 720p copy.
7. **Deliver.** Send the 720p file (`SendUserFile` or the platform's equivalent). Always credit the source material and the licence on the end card (config.json `credit_lines`).

## Rules that matter

- **Original art only.** Styles are described, never copied: never download frames or scans of a copyrighted show or manga to use as pictures, and never name a real character or costume in a prompt. To imitate a famous look, research it on the web (director interviews, analyses), then write the traits (line weight, colour, lighting, effects) into the style registry (see "Adding or updating a style"). Use openly licensed stories (CC BY, public domain) or the user's own. A recap of a commercial manga is told in your own words with original art, credits the source and says it is unaffiliated; keep such videos out of the public gallery.
- **No sci-fi sound.** Real foley and sampled instruments only: no pitched glides, risers, drones or shimmer. See `reference/sound.md`.
- **Pacing is a measured number, not a feeling.** Cuts about every 1.7 s, captions 1-3 words, voice 184 wpm with 0.3 s between sentences and silence before the last line. The reference runs 250 wpm; that is too fast to follow, so this skill deliberately slows it.
- **Check what you can, say what you could not.** Frames on a contact sheet are checkable; the audio is not, unless you listen. Report both.

## Adding or updating a style (and publishing it)

The styles live in one registry, `registry/styles.json` in the engine repo (clone: `manga-generation-engine`). `scripts/styles.json` in this skill, the tables in the repo docs and the GitHub Pages site are all generated from it, so a style is never edited in two places.

```bash
R=scripts/style_registry.py            # finds the repo from its location, or set MANGA_ENGINE_DIR
python3 $R list
python3 $R add mystyle --title "My style" --desc "One line." --prompt-file look.txt --frames s01.png,s08.png,s20.png,s27.png
python3 $R update slayer --prompt-file look-v2.txt --frames ...      # only the flags that changed
python3 $R sync --install              # regenerate derived files and update ~/.claude/skills/manga-recap-short too
python3 $R check
python3 $R publish -m "Update slayer" --yes   # commit + push; the site redeploys itself
```

Rules for a style entry:
- The prompt is one paragraph of look traits (medium, line, palette, light, background, camera) ending with the no-text clause (the tool appends it if missing). Never name a show, character or costume.
- The reference sheet (`--frames`, up to six pictures) must be original art you generated: use the sample story's scenes (Pepper&Carrot, CC BY) so the public page never shows a commercial character. Do not use frames of a commercial show, or pictures from a recap of a commercial manga.
- `publish` pushes to a public repo: show the user the `git status` it prints (run it once without `--yes`) and get their yes first.
- A style you only want locally goes in `<project>/styles.json` and stays out of the registry.

`reference/styles.md` lists the built-in styles and how each was written. `REQUIREMENTS.md` in the repo lists the models, voices, versions and licences.

## Files

- `scripts/` — `setup_check.sh`, `new_project.sh`, `narrate.py`, `transcribe.sh`, `align.py`, `make_beats.py`, `gen_images.py`, `mix.py`, `render.sh`, `engine.js`, `styles.json` (generated), `style_registry.py`
- `template/` — page, fonts
- `examples/pepper-carrot-ep6/` — the full worked story (narration, scenes with locked characters, beat sheet with sound words, config)
- `reference/` — `pacing.md`, `sound.md`, `styles.md`, `lessons.md`
