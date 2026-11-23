---
name: manga-recap-short
description: Make a fast, narrated 9:16 "manga / manhwa recap" Short (about 50-65 s) from any short story or chapter. Always asks which route to take for the pictures: Route A generates every scene as original art in a chosen style (dark-fantasy manhwa, Japanese TV-anime, ember-and-slash, retro 90s, painterly, 3D, bright webtoon, or your own); Route B cuts frames straight from the user's own pages or PDF (only when they have the rights). Either way it cuts with 1-4 word captions, optional kana sound-effect words and HUD cards, mixes real CC0 foley and a sampled score, and exports a sendable MP4. Use when the user wants a manga-style story video, a comic recap Short, the same story in several looks, a recap of their own manga or webtoon from a PDF, or asks to reuse the Pepper&Carrot recap pipeline for a new story.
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

## Step 0: ask which route (always, before any work)

Ask the user once, with the `AskUserQuestion` tool (or a plain question if it is not available), before writing a script:

> How should the pictures be made?
> 1. **Generate original art** (Route A): every scene is drawn from the story by the local image model, in the art style you pick. Works for any story; nothing is copied.
> 2. **Use your own pages** (Route B): frames are cut straight from your PDF or page images. Fastest and exact, but only for pages you own or may use.

Rules for the answer:
- **Follow what the user asks.** If their request already says which ("use the PDF", "generate the images"), skip the question and do that. If they change their mind, switch; both routes share the same script, voice, timing, sound and render.
- **Route B needs a rights check.** Ask once: "Do you hold the rights to these pages (your own work, a licence, or an open licence such as CC BY)?" Offer yes / no. Only a clear yes starts Route B; note the answer in your reply. If it is no, or the pages come from an unofficial reader site and the user cannot say they hold the rights, do Route A instead: read the pages to understand the story, then tell it in your own words with new art.
- With Route B the credit lines say who made the pages (the series and the author, as the user confirms), and drop the "fan recap, not affiliated" wording only when the user holds the rights.
- You can make both and let the user compare: they share everything except the `gen_<style>` folder (`gen_panels` for Route B).

## Workflow

Paths: `S` = this skill folder. All commands run from anywhere; scripts find the library by `LEMO_LIB`.

0. **Route and voice.** Settle the route (Step 0) and the narrator voice. Voice: offer a few Kokoro samples of the first four script lines (`am_michael`, `af_heart`, `bm_george`, `am_adam`, ...) at the target pace and let the user pick by ear.
1. **Story first.** (Optional but recommended: **study a reference channel**, below, to copy its hook and ending, never its words.) Read `reference/pacing.md`. Write the first part of the story in 10-14 lines, 150-160 words, ending on a question or a hook ("Find out in part two."). One idea per line, short sentences. Do not tell the whole story: the Short is part one.
2. **Project.** `sh S/scripts/new_project.sh my-story` creates `$LIB/films/my-story/` with the engine, fonts and the example story files to overwrite.
   - `narration.txt` — `01|First sentence.` one row per line.
   - `scenes.json` — `characters` (a full visual description for each recurring character, written once) and `scenes` (what each picture shows, using `{KEY}` where a character appears) and `used` (scene numbers). **Character consistency comes from this**: the same description is pasted into every prompt. Read `reference/lessons.md` before writing prompts.
   - `beats.spec.json` — which scene shows on which words, which beats carry a sound-effect word or a HUD card.
   - `config.json` — voice settings, end-card text, credit lines.
3. **Voice.** `sh S/scripts/run.sh narrate my-story`. Prints words per minute: aim for 175-190 (see pacing.md). (`run.sh` finds the library and the right python; every step takes the project *name*.)
4. **Timing.** `sh S/scripts/run.sh transcribe my-story` with hypit, or `sh S/scripts/run.sh align my-story --estimate` without it. Then `sh S/scripts/run.sh make_beats my-story`. Read its printout: average beat about 1.7 s, none over 3.2 s.
5. **Pictures.** By the route from Step 0.
   - **Route A, generate:** `STYLES=dark,slayer sh S/scripts/run.sh gen_images my-story`. About 25 s per image on an idle Mac, 1-5 min when the machine is busy (30 scenes is 13 min to over an hour per style). For richly readable scenes put the place in every prompt (location, props, depth), not just the character; flat colour backdrops make close-ups hard to place. Start `render.sh my-story <style> --wait` per style in the background so each film renders while the next style generates. Look at a contact sheet (ffmpeg `tile`) of each style: check hair, hat, outfit, species and scale against the descriptions; regenerate failures with `ONLY=5,30` after fixing the prompt.
   - **Route B, the user's own pages:** `PY` is the library python. `python S/scripts/cut_panels.py extract their.pdf work` then `detect work` (numbered contact sheets `work/psheet*.png`: look at them and choose), write `plan.json` (`{"lines": {"01": [44, 45, 46, 0], ...}}`: panel numbers per narration line, in the order they show), then `compose work $LIB/films/my-story --plan plan.json`. That writes `gen_panels/` and `beats.spec.json`; add `sfx`/`hud` to beats by hand, run `make_beats`, and render with the style name `panels` (`render.sh my-story panels`). Pick panels in story order that show the action each line names; prefer panels with a clear subject, skip bubble-only slivers. Say plainly which pages were used.
6. **Render + sound.** `sh S/scripts/render.sh my-story dark` (add `--wait` to start early). It mixes the sound once, renders at 30 fps, muxes at -14 LUFS, writes the full and the 720p copy.
7. **Deliver.** Send the 720p file (`SendUserFile` or the platform's equivalent). Always credit the source material and the licence on the end card (config.json `credit_lines`).

## Study a reference channel (optional, makes the hook better)

When the user names a channel to match (Akiel Runes was measured this way): work from files **they** supply (downloaded Shorts in a folder) and never download videos yourself. Transcribe locally (`mlx_whisper` with `word_timestamps=True`, or faster-whisper) and measure per video: length, words, wpm, pauses over 0.35 s, the first sentence (the hook), the last two (the ending). Copy the *structure*, never the sentences. Measured on the ten latest Akiel Runes Shorts (Nov 2026): 61-65 s, about 264 words, 253 wpm, speech from 0.0 s with no intro, no pauses over 0.35 s, the hero named only as "he"/"she", the funniest or most absurd fact first, chained clauses ("but ... only to ... so"), the narration stops at a cliffhanger and the last line is "The name is <title>.". Our default is slower (see Pacing) so the story stays easy to follow; match the reference's *length*, not its speed, unless the user asks for its speed.

## Sound words and cards: compare, then keep the best

Kana sound-effect words (`sfx` in `beats.spec.json`, e.g. ガバッ ゴクリ ゾワッ ドーン) show on screen with the matching real foley, and HUD cards (`"hud": "TITLE|MAIN"`) add a title card. They work on both routes. When unsure, render three versions of the same cut and let the user pick: **plain** (captions only), **kana** (sfx on about 2 of 3 beats, never two in a row that sound alike) and **kana + cards** (the same plus 3-5 cards on the plot turns). To compare: copy the project folder (not `mix.wav`, `out/`, `beats.json`), edit `beats.spec.json`, `run.sh make_beats`, `render.sh <copy> <style>`. Only words listed in `reference/sound.md` have a sound; add new ones to `G` in `mix.py`.

## Rules that matter

- **Rights decide the route.** Route A (original art) is the default for anything the user does not own: styles are described, never copied, and no real character or costume is named in a prompt. To imitate a famous look, research it on the web (director interviews, analyses), then write the traits (line weight, colour, lighting, effects) into the style registry (see "Adding or updating a style"). Route B (cut from pages) is only for the user's own pages or openly licensed ones (CC BY, public domain), and only after the rights question in Step 0 is answered yes. Never download frames, scans or clips of someone else's show or manga yourself, and never take pages from an unofficial reader site on a bare "it's mine": ask the question, and fall back to Route A on any no. A recap of a commercial manga without rights is told in your own words with original art, credits the source and says it is unaffiliated; keep such videos out of the public gallery.
- **No sci-fi sound.** Real foley and sampled instruments only: no pitched glides, risers, drones or shimmer. See `reference/sound.md`.
- **Pacing is a measured number, not a feeling.** Cuts about every 1.5-1.9 s, captions 1-4 words, silence before the last line. Voice: 185 wpm with 0.3 s gaps is the careful default; 220-235 wpm with 0.12-0.25 s gaps is the snappy setting users asked for (`af_heart`). Kokoro's `speed` does not scale wpm evenly (a 231-word script gave 207 wpm at 1.2, 222 at 1.3, 264 at 1.35): set `voice_cfg.speed`, run `narrate`, read the wpm it prints, adjust until the total length matches the target (60-65 s for a Short).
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

- `scripts/` — `setup_check.sh`, `new_project.sh`, `narrate.py`, `transcribe.sh`, `align.py`, `make_beats.py`, `gen_images.py` (Route A), `cut_panels.py` (Route B), `mix.py`, `render.sh`, `engine.js`, `styles.json` (generated), `style_registry.py`
- `template/` — page, fonts
- `examples/pepper-carrot-ep6/` — the full worked story (narration, scenes with locked characters, beat sheet with sound words, config)
- `reference/` — `pacing.md`, `sound.md`, `styles.md`, `lessons.md`
