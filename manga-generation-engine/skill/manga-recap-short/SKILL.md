---
name: manga-recap-short
description: Make a fast, narrated 9:16 "manga / manhwa recap" Short (about 50-65 s) from any short story or chapter. Always asks which route to take for the pictures: Route A generates every scene as original art in a chosen style (dark-fantasy manhwa, Japanese TV-anime, ember-and-slash, retro 90s, painterly, 3D, bright webtoon, or your own); Route B cuts frames straight from the user's own pages or PDF (only when they have the rights). Either way it cuts with 1-4 word captions, optional kana sound-effect words and HUD cards, mixes real CC0 foley and a sampled score, and exports a sendable MP4. Use when the user wants a manga-style story video, a comic recap Short, the same story in several looks, a recap of their own manga or webtoon from a PDF, or asks to reuse the Pepper&Carrot recap pipeline for a new story.
---

# Manga recap Short

One story, one narration, any number of art styles. The pipeline is the one that made the Pepper&Carrot ep. 6 recaps in six looks; everything below is measured from it and from the reference channel (Akiel Runes manhwa recaps).

**Result:** `<name>-<style>.mp4` (720p, 6-8 MB, fits a chat attachment) and `<name>-<style>-full.mp4` (1080x1920), about 50-55 s, with voice, sound effects, score and captions.

## HARD RULE: the house style (locked, checked before every render)

Every recap this skill makes looks and sounds like the approved output (`regress-ch2-TEST-refcamera-60fps`), measured from the reference 'She Took In An Abandoned Boy'. It is the default for every new project (`new_project.sh` applies the `reference-push` preset unless told `--preset none`) and `scripts/stylecheck.py` enforces it: `render.sh` refuses to render when any of it is broken. Do not weaken, skip or re-tune it on your own; the only override is the user asking for another look, then `render.sh ... --allow-off-style`.

- **Camera:** every shot zooms IN, never still: push-in 1.9-2.1x (reference median 1.84x), eased with `ease: ref` (zoom speed starts 1.4x the average and ends 0.73x, never stops) while the view drifts to the subject (about 16% of the frame), tracking faces, whole characters or the named object, never empty space and never cutting a character. A shot about every 1.2 s.
- **Picture:** the whole panel on plain white, like the PDF (no blurred glass), art panels only (no text-only frames), 60 fps, smooth linear-fast feel (no jerk, no repeated frames).
- **Voice:** Gemini Kira (hype), tightened, default **250 wpm**. Faster is the user's choice: `voice_cfg.target_wpm` or `finish_voice ... --wpm 270` (the approved video ran 270). Never slower than 250.
- **Check:** `python3 scripts/stylecheck.py films/<name>` prints `style ok` or each broken rule; run it after editing `config.json`. After a render, `scripts/motionscan.py` + `motionstats.py` should show zoom about 1.8x median, drift about 0.16, rate about 0.48 log/s.

## The user flow (what the user experiences)

1. **Ask.** "Make a recap Short of <story>" or "from my PDF".
2. **Route.** Generate original art, or use their own pages. (Skipped when the request already says; own pages trigger the rights question.)
3. **Look.** The skill runs `style_registry.py preview <keys>` and sends each option as a reference sheet plus a 9 s demo clip (`SendUserFile`), then asks which they want: an art style (generate route: `bright dark slayer ember retro paint three`) and a presentation mode (both routes: `plain`, `kana`, `cards`). Anyone can browse the same library at the gallery URL (`style_registry.py gallery`).
4. **Voice: always Gemini, never local.** The channel voice is chosen: **Kira, hype style** (`voices/selected/`). The skill generates it in Google AI Studio (`reference/gemini-voice.md`); no Kokoro or OmniVoice generation. Only if the user wants a different voice, send fast-and-tight Gemini samples (male and female) and let them pick by ear. The `reference-push` preset already carries the voice, camera and caption settings.
5. **Script and hook.** About 230 words for a 62 s Short (60-65 s like the reference channels). The skill finds the hook in the pages (`hook_finder.py`): a striking moment from the middle shown first for about 4 s, then a flash cut and the story from the start, a cliffhanger last. They can change it.
6. **Build.** Voice, timing, beat sheet, pictures (generated or cut), sound, render. A frame strip is checked before anything is sent.
7. **Deliver and switch.** The 720p MP4 is sent. Another look or mode is a re-render, not a restart: `render.sh <name> <style> --presentation plain|kana|cards`.

## What you need

| Need | Where it comes from |
|---|---|
| lemo-opuscar library (renderer, sampler, foley) | clone it; `export LEMO_LIB=/path/to/lemo-opuscar` |
| Python venv + CC0 samples | `sh plugin/skills/lemo-opuscar/scripts/setup.sh deps` and `sh tools/fetch.sh music` inside the library (no voice model: the voice comes from Gemini) |
| Voice: Google AI Studio in Claude in Chrome (signed-in profile; a free account works) | `reference/gemini-voice.md`; local Whisper (`$WHISPER_PY`, a python with `mlx_whisper`) only for word timing |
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

0. **Route, look and voice.** Settle the route (Step 0), then the look: send the previews (art style on the generate route, presentation mode on both) and let the user choose. Then the narrator voice: offer a few Kokoro samples of the first four script lines (`am_michael`, `af_heart`, `bm_george`, `am_adam`, ...) at the target pace and let the user pick by ear.
1. **Story first.** (Optional but recommended: **study a reference channel**, below, to copy its hook and ending, never its words.) Read `reference/pacing.md`. Write the first part of the story in 10-14 lines, 150-160 words, ending on a question or a hook ("Find out in part two."). One idea per line, short sentences. Do not tell the whole story: the Short is part one.
2. **Project.** `sh S/scripts/new_project.sh my-story` creates `$LIB/films/my-story/` with the engine, fonts and the example story files to overwrite.
   - `narration.txt` — `01|First sentence.` one row per line.
   - `scenes.json` — `characters` (a full visual description for each recurring character, written once) and `scenes` (what each picture shows, using `{KEY}` where a character appears) and `used` (scene numbers). **Character consistency comes from this**: the same description is pasted into every prompt. Read `reference/lessons.md` before writing prompts.
   - `beats.spec.json` — which scene shows on which words, which beats carry a sound-effect word or a HUD card.
   - `config.json` — voice settings, end-card text, credit lines.
3. **Voice (Gemini only).** `sh S/scripts/run.sh chunks my-story` prints the script in blocks; make each block with the selected voice in Google AI Studio (`reference/gemini-voice.md`), then `sh S/scripts/run.sh finish_voice my-story block1.wav block2.wav ...` (tightens, speeds to the target wpm (250 default), writes `narration.wav`, `words.json`, `lines.json`). Never run a local TTS. Old note: the local `narrate` step is legacy and unused. (`run.sh` finds the library and the right python; every step takes the project *name*.)
4. **Timing.** `sh S/scripts/run.sh transcribe my-story` with hypit, or `sh S/scripts/run.sh align my-story --estimate` without it. Then `sh S/scripts/run.sh make_beats my-story`. Read its printout: average beat about 1.7 s, none over 3.2 s.
5. **Pictures.** By the route from Step 0.
   - **Route A, generate:** `STYLES=dark,slayer sh S/scripts/run.sh gen_images my-story`. About 25 s per image on an idle Mac, 1-5 min when the machine is busy (30 scenes is 13 min to over an hour per style). For richly readable scenes put the place in every prompt (location, props, depth), not just the character; flat colour backdrops make close-ups hard to place. Start `render.sh my-story <style> --wait` per style in the background so each film renders while the next style generates. Look at a contact sheet (ffmpeg `tile`) of each style: check hair, hat, outfit, species and scale against the descriptions; regenerate failures with `ONLY=5,30` after fixing the prompt.
   - **Route B, the user's own pages:** `PY` is the library python. `python S/scripts/cut_panels.py extract their.pdf work` then `detect work` (numbered contact sheets `work/psheet*.png`: look at them and choose), write `plan.json` (`{"lines": {"01": [44, 45, 46, 0], ...}}`: panel numbers per narration line, in the order they show), then `compose work $LIB/films/my-story --plan plan.json`. That writes `gen_panels/` and `beats.spec.json`; add `sfx`/`hud` to beats by hand, run `make_beats`, and render with the style name `panels` (`render.sh my-story panels`). Pick panels in story order that show the action each line names; prefer panels with a clear subject, skip bubble-only slivers. Say plainly which pages were used.
   - **Route B shot rules (user-set, 2026-12-05; every shot must pass):** (1) *Art only*: a shot is always real artwork, never a panel that is only a speech bubble, lettering, a sound word, a sunburst or a blank background; write `work/catalog.json` (`{"panels": {"12": {"art": false, "desc": "...", "subjects": [...]}}}`) while looking at the sheets and `compose` refuses `art: false` panels. (2) *Whole panel*: the panel is never cropped in the frame (plain white bars above/below, like the PDF: no blurred copy behind it, no vignette); avoid very wide thin panels. (3) *Zoom only on a subject*: give every shot a subject box `[panel, x0, y0, x1, y1]` (fractions of the panel) around a face, a whole character, or the whole object the words name (the whole car, never the street); `compose --strict` picks the largest zoom (between `zmin` and `zmax`, from the camera zoom in `config.json`: 1.9-2.1 for `reference-push`, else 1.2-1.9) that keeps the whole box in view. The zoom always moves (a push-in on every shot, never a still photo), so a very large subject may be trimmed at the edges; the camera never goes to empty space, a hand or a body part. The camera is one eased push-in per shot with drift to the subject (`engine.js`, `ease: ref`), rendered at 60 fps. (4) The subject matches the words spoken. After `compose` and `make_beats` run `cut_panels.py preview <project>` and look at `zoomsheet*.png` (the end-of-shot view of every shot) before rendering.
6. **Render + sound.** `sh S/scripts/render.sh my-story dark` (add `--wait` to start early). It mixes the sound once, renders at 30 fps (60 fps when `config.json` has `"fps": 60`, as the `reference-push` preset does; about twice the render time), muxes at -14 LUFS, writes the full and the 720p copy.
7. **Deliver.** Send the 720p file (`SendUserFile` or the platform's equivalent). Credits (source, author, licence, music samples) go in `description.txt` next to the video; keep the frame free of credit lines unless the user asks (then use config.json `credit_lines`; presets leave it empty). A CC BY licence still needs the credit somewhere: the description is enough.

## Hook: a cold open from the middle, then the story from the start

Every Short opens on its strongest moment, not on the first panel. Pick it from the PDF itself (it differs per chapter), show it for about 4 s, then restart the story in normal order with a flash cut, so the opening looks taken from the middle.
1. **Find it.** After `cut_panels.py detect`, run `python S/scripts/hook_finder.py <workdir>`: it ranks every panel by position in the chapter (middle and late beat the opening), contrast, red or dark drama, tall dramatic frames and lettering (OCR: shouted caps, "!", words like kill, die, secret, love, threat). Look at `hooksheet.png`, take the top peak (the moment that makes the reader gasp: a threat, a reveal, a confession, a monster, an impact) and 2-3 panels around it. Vampire Family ch.1: #60 the grin with "make precious memories together", #61 the red silhouette, #65 the class in panic.
2. **Teaser line.** One sentence, about 15-20 words, in the reference style: the protagonist by trait ("the new girl"), the outcome stated flat, no setup, no names, nothing that the story line repeats word for word. Example: "The new girl smiled at the class, and everyone was sure she had just threatened to kill them."
3. **Plan.** In `plan.json` add `"hook": {"line": "<teaser>", "panels": [[60, 0.5, 0.3], [61, 0.5, 0.4], [65, 0.5, 0.3]]}` (panel, focus x, focus y). `cut_panels.py compose` writes the teaser as line `00` at the top of `narration.txt`, gives it its own shots (about 1.3 s each) and marks the first shot of line `01` with `reset`, which the engine draws as a short white flash (0.3 s) where the story restarts. The rest of the chapter keeps its normal order and the usual last line ("The name is <title>.").
4. **Voice** reads line 00 first with the rest (the same Gemini blocks, `run.sh chunks`).
What the references actually do (13 Akiel Runes Shorts, checked by matching the first frame of every shot against all later shots): none of them replays an opening panel later (0 of 13; 3 shots of 600+ matched, incidental). Their hook is the premise itself, delivered as one dense first sentence that already states the outcome or the funniest beat ("... who choked on her coffee before her system malfunctioned"), over the first panels; the story then runs on in order. The cold open above is the user's chosen design on top of that: strongest moment first, flash, then the story. Keep both parts short: the whole hook stays under 5 s.

## Study a reference channel (optional, makes the hook better)

When the user names a channel to match (Akiel Runes was measured this way): work from files **they** supply (downloaded Shorts in a folder) and never download videos yourself. Transcribe locally (`mlx_whisper` with `word_timestamps=True`, or faster-whisper) and measure per video: length, words, wpm, pauses over 0.35 s, the first sentence (the hook), the last two (the ending). Copy the *structure*, never the sentences. Measured on the ten latest Akiel Runes Shorts (Nov 2026): 61-65 s, about 264 words, 253 wpm, speech from 0.0 s with no intro, no pauses over 0.35 s, the hero named only as "he"/"she", the funniest or most absurd fact first, chained clauses ("but ... only to ... so"), the narration stops at a cliffhanger and the last line is "The name is <title>.". Our default is slower (see Pacing) so the story stays easy to follow; match the reference's *length*, not its speed, unless the user asks for its speed.

### Reference style preset: `reference-push` (voice + camera + captions, measured)

`sh S/scripts/new_project.sh my-story --from <dir> --preset reference-push` writes the measured style into `config.json`: panels route, `presentation: plain`, `fps: 60`, `camera: {preset: push, zoom: [1.9, 2.1], ease: ref}`, `compose: {bg: white, zmin: 1.9, zmax: 2.1}`, `end_card: false` (no title or end card at the end: the narration stops on the cliffhanger and the last panel holds 0.8 s; set `end_card` to a title block to bring it back), and the selected Gemini voice (`voice_cfg.engine: gemini`, voice Kira, hype style, `target_wpm 250`, Kira tightened and sped up). What it copies, all measured on 13 reference Shorts (Dec 2026; per-video numbers in `reference/reference-shorts-13.json`):
- **Cuts and camera:** a shot every 1.2 s (50-56 shots per 63 s); every shot is a push-in (12 of 13 videos), no punch or shake. Plan about 5 words per shot and give a panel one or two shots with different subject boxes. Camera numbers from a frame-by-frame study of 'She Took In An Abandoned Boy' (4K, 60 fps, `scripts/motionscan.py` + `motionstats.py`): zoom 1.84x median (1.6-2.0), zoom rate 0.47 log/s, **drift toward the subject 17% of the frame** (tracking: the view slides to the subject while it zooms), zoom speed **starts at 1.4x the average and ends at 0.73x** (a gentle ease-out that never stops), 0% repeated frames, 60 fps. Our first cut read as still photos because it zoomed 1.25x median, drifted 8%, ran at constant speed and 30 fps. The engine's `ease: ref` curve is `p + 0.22 p (1-p)` for both zoom and drift, so the camera and the subject box move together; the 60 fps test of chapter 2 measured zoom 1.79x, drift 0.159, rate 0.48, speed 1.56x to 0.63x. The preset also fixes `compose.zmin/zmax` (1.9/2.1): every shot zooms, even if a big subject box gets trimmed at the edges (the zoom beats the box when both cannot hold).
- **Frame:** the whole panel on plain page white (`compose --bg white`, no blurred copy, no vignette), art only.
- **Captions:** three words, white, mid-frame. No sound words, no cards.
- **Voice:** continuous (no pause over 0.28 s), 4.4 syllables per second (252 wpm), lively (pitch movement 3.7 semitones, 13 st range), sentence ends hang or rise (median -0.1 st) instead of dropping hard.
- **Sound:** a steady low music bed under the voice (earshot: "corporate background music, confident, cool", no beat grid), loudness -16.7 LUFS integrated, loudness range 2.7 LU. This skill's own score and foley are kept; set the bed lower or drop foley if the user wants it closer.
Across 13 reference Shorts the voice is the same (male, 110-126 Hz, pitch movement 3.3-4.2 st, 4.0-4.6 syl/s, continuity 0.96-0.99, ends median -0.13 st) and 12 of 13 use the push camera; one ('Big Daddy', 28 shots of 2.0 s, zoom 0.8-1.4x in and out) is slower. Hooks open on the protagonist by trait ('He/She/This ...') in 11 of 13; 12 of 13 end 'The name is <title>.'. The preset follows the majority.
Measure a new reference the same way with `scripts/motionscan.py <video> out.json 60` then `scripts/motionstats.py out.json` (per-frame zoom and pan curves, cuts, easing, drift, repeated frames; needs opencv) or the older `scripts/zoomscan.py <video> out.json` (cuts, zoom, focus, easing per shot) and the voice tools below, then write a new preset in `presets/`.

## Match a reference narrator (voice) — measuring only

> The voice is chosen (Gemini Kira, `voices/selected/`) and is always generated with Gemini. The local candidates, OmniVoice clones and kits below were tried before that decision; keep them as measurement history, do not use them to make narration.

Goal: a voice with the reference's *delivery* (continuous, lively, same pace) in the pitch and gender the user wants, then one cloned kit used for every later video so the channel sounds the same.
1. **Tools (third-party, MIT; review before running, install in their own folder):** `git clone` https://github.com/enescor4-code/youtube-voice-designer and https://github.com/Leonxlnx/earshot into `$VOICE_LAB` (default `~/repos/ytverse/tools/voice-lab`, not into `~/.claude/skills`). Make one venv there: `uv venv .venv && uv pip install praat-parselmouth numpy scipy opencv-python-headless librosa soundfile && uv pip install -e "earshot-src[measure,images]"`; for exact timeline and describe also `uv pip install torch transformers` (the two listening models, about 1.1 GB, download on first use). Demucs for music separation goes in `voice-designer/.venv-demucs` (`python3 -m venv`, `pip install torch torchaudio demucs soundfile`; about 0.8 GB). Do not run `gemini_listen.py` (it uploads the audio to Google) and do not run `install.sh` (it installs into the system python).
2. **Measure the reference:** `python voice-designer/scripts/fetch_audio.py "<their file>" --out work/ref --isolate always` (separates the voice from the music), then `voice_analyze.py work/ref/clip.wav --json work/ref/olcum.json` (pitch median and spread, range, syllables per second, pauses, sentence-end drop, dynamics, jitter, HNR). Negative `cumle_sonu_dusus_st` = falling ends; above -0.5 = hanging. Transcribe with Whisper for words and wpm. `earshot timeline <video> --json` tells you what the music bed is, loudness and sections; `earshot measure` gives loudness and spectrum without models.
3. **Candidates:** many Kokoro `af_*` voices at speed 1.3-1.4; OmniVoice voice design (`instruct`: gender, age, pitch level, accent only: it cannot ask for "bright" or "energetic", so delivery has to come from the reference clip); OmniVoice clones of the best Kokoro reading at three speeds.
4. **Score:** `python scripts/voice_match.py cand1.wav cand2.wav ...` ranks them against `voices/female-bright/profile.json` (the reference's relative movement at a female pitch). Pick by score, then by ear.
5. **Save the kit:** `voices/<name>/ref.wav` (8-15 s, clean, tightened) and `ref.txt` (exact words). `narrate_omni.py` clones it per line, calibrates the speed to `target_wpm`, collapses silences over 0.16 s and writes the usual `narration.wav` and `lines.json`.
Google AI Studio route (free account): Gemini TTS voice picker, 2,000+ voices (feminine, pitch and style filters) plus a free-text style box; Voice Design and voice search by words need a paid key, so do not click it. Measured with the style 'bright young adult female manga recap narrator, fast and continuous...': voice Hali, then silences collapsed to 0.12 s and `atempo 1.3`: 240 Hz, pitch movement 4.0 st, range 14 st, 4.56 syl/s (reference 4.58) but sentence ends rise (+2.0 st) and continuity 0.84. Voice Cleo: 187 Hz, 4.6 st, 4.09 syl/s. The sample came out slow (178 wpm) whatever the style text said; speeding and tightening fixes it. Cloning the Cleo sample with OmniVoice was worse (154-166 Hz, ends -2 to -3.4 st) than the Kokoro-based kit.
Measured result for `female-bright` (OmniVoice clone of a Kokoro `af_jessica` reference): pitch 196 Hz, movement 3.4 st (reference 3.9, no TTS tried reached it at a female pitch), 4.55 syl/s (reference 4.58), continuity 0.90 (reference 0.98), but sentence ends fall -2.4 st (reference -0.5): say so, do not claim a match. Checks are numbers; whether it sounds right is the user's ear.

### Outside narration (Google AI Studio / Gemini TTS) and local cloning

- **Gemini narration:** voice Cleo (feminine list, first entry) with the style text "bright young adult female manga recap narrator ..." reads the script best in blocks of about 4 lines (100 words) per run; join the files, collapse silences (`tighten.py`), speed with `atempo` to 250 wpm, put the result in `narration.wav`, set `voice_cfg.engine: external`, then `align_whisper.py` gives exact word times (231 of 231 words matched). The AI Studio picker needs a 1 s wait after opening, and files land in Downloads in generation order.
- **(Not used any more, user decision 2026-12-05: Gemini only) Cloning that voice locally:** kit `voices/cleo-gemini` (a 15.9 s tightened Cleo clip plus its exact text) with `voice_cfg: {"engine": "omnivoice", "kit": "cleo-gemini", "speed": 1.55}`. `target_wpm` calibration undershot here (probe at 1.0 gave 180 wpm, result 224 wpm at 1.39): set `speed` by hand and read the printed wpm.
- **Measured difference, same script, same length (55 s):** speaker similarity (Resemblyzer d-vector cosine) 0.971 (same voice; the Gemini sample against its own video scores 0.954; a different clone 0.77; the male reference 0.74). The clone sits lower and flatter: pitch median 160 Hz vs 179, pitch movement 4.07 vs 4.46 st, sentence ends fall more (-2.3 vs -1.6 st, rising-end share 0.14 vs 0.33), 13 small pauses per minute vs none (continuity 0.81 vs 0.86), louder bed -16.5 vs -14.8 LUFS before the mix, per-line length drifts up to ±20%, and Whisper misheard 4 of 231 words (Gemini 0). Fine for a channel voice; not a match in delivery.

## Presentation modes: what is drawn on top of the pictures

Three modes, the same cut, any route. Put every `sfx` and `hud` mark you want in `beats.spec.json` once; the mode only chooses which marks are used.

| Mode | Shows | Use for |
|---|---|---|
| `plain` | captions only, voice and score | quiet or serious stories; pages that already carry a lot of lettering |
| `kana` | + Japanese sound words (ガバッ ゴクリ ドーン ...) with the matching real foley and speed lines, on about 2 of 3 beats | the manga feel without extra boxes |
| `cards` (default) | kana + HUD title cards (`"hud": "TITLE|MAIN"`, a title with WARN/BOSS/ELIM turns red), 3-5 cards on the plot turns | action and comedy; the most game-like |

Set it with `"presentation": "plain|kana|cards"` in `config.json`, or per render: `sh S/scripts/render.sh my-story <style> --presentation kana` (rebuilds `beats.json` and the sound for that mode, writes `<name>-<style>-<mode>.mp4`; run modes one after another). When the user is unsure, render two or three modes of one cut and let them choose. Watch for sound words landing on top of lettering already in a page (Route B): move them to a beat on a clean panel. Only words listed in `reference/sound.md` have a sound; add new ones to `G` in `mix.py`.

## Showing the options (demos and the library)

The gallery site and the repo carry a reference sheet (four scenes) and a 9 s demo clip for every art style, route and presentation mode, all from the CC BY sample story. To let the user choose:

```bash
R=S/scripts/style_registry.py
python3 $R preview                # all options; or: preview dark slayer kana cards
python3 $R gallery                # the website URL to send them
```

`preview` copies the files from a clone, or downloads them from the gallery site when only the skill is installed, and prints `kind  key  title  sheet  clip` per option. Send the sheets and clips with `SendUserFile` (two or three at a time), then ask. Add or refresh a demo with `style_registry.py demo <key> <finished.mp4> --start 24 --len 9` and publish (see below); demos use only the CC BY sample, never someone else's pages.

## Rules that matter

- **Rights decide the route.** Route A (original art) is the default for anything the user does not own: styles are described, never copied, and no real character or costume is named in a prompt. To imitate a famous look, research it on the web (director interviews, analyses), then write the traits (line weight, colour, lighting, effects) into the style registry (see "Adding or updating a style"). Route B (cut from pages) is only for the user's own pages or openly licensed ones (CC BY, public domain), and only after the rights question in Step 0 is answered yes. Never download frames, scans or clips of someone else's show or manga yourself, and never take pages from an unofficial reader site on a bare "it's mine": ask the question, and fall back to Route A on any no. A recap of a commercial manga without rights is told in your own words with original art, credits the source and says it is unaffiliated; keep such videos out of the public gallery.
- **No sci-fi sound.** Real foley and sampled instruments only: no pitched glides, risers, drones or shimmer. See `reference/sound.md`.
- **Pacing is a measured number, not a feeling.** Cuts about every 1.5-1.9 s, captions 1-4 words, silence before the last line. Voice: Gemini Kira (hype), tightened and sped to 250 wpm by default (the reference is 252; the user may ask for faster, the approved test ran 270). Kokoro's `speed` does not scale wpm evenly (a 231-word script gave 207 wpm at 1.2, 222 at 1.3, 264 at 1.35): set `voice_cfg.speed`, run `narrate`, read the wpm it prints, adjust until the total length matches the target (60-65 s for a Short).
- **Check what you can, say what you could not.** Frames on a contact sheet are checkable; the audio is not, unless you listen. Report both.

## Adding or updating a style (and publishing it)

The styles live in one registry, `registry/styles.json` in the engine repo (clone: `manga-generation-engine`). `scripts/styles.json` in this skill, the tables in the repo docs and the GitHub Pages site are all generated from it, so a style is never edited in two places.

```bash
R=scripts/style_registry.py            # finds the repo from its location, or set MANGA_ENGINE_DIR
python3 $R list
python3 $R add mystyle --title "My style" --desc "One line." --prompt-file look.txt --frames s01.png,s08.png,s20.png,s27.png
python3 $R update slayer --prompt-file look-v2.txt --frames ...      # only the flags that changed
python3 $R demo mystyle finished.mp4 --start 24 --len 9     # attach a 9 s demo clip + poster (CC BY sample story only)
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

- `scripts/` — `setup_check.sh`, `new_project.sh`, `narrate.py`, `transcribe.sh`, `align.py`, `make_beats.py`, `gen_images.py` (Route A), `cut_panels.py` (Route B), `gemini_voice.py` (the voice step), `hook_finder.py` (picks the cold-open moment), `align_whisper.py`, `tighten.py`, legacy: `narrate_omni.py`, `voice_match.py`, `zoomscan.py`, `motionscan.py`, `motionstats.py`, `mix.py`, `render.sh`, `engine.js`, `styles.json` (generated), `style_registry.py`
- `voices/selected/` — the chosen voice (Gemini Kira, hype style: sample, style text, settings); `reference/gemini-voice.md` — how to generate it; `voices/female-bright`, `voices/cleo-gemini` — old local kits (unused); `presets/reference-push.json` — the measured camera, caption and voice preset
- `template/` — page, fonts
- `examples/pepper-carrot-ep6/` — the full worked story (narration, scenes with locked characters, beat sheet with sound words, config)
- `reference/` — `pacing.md`, `sound.md`, `styles.md`, `lessons.md`
