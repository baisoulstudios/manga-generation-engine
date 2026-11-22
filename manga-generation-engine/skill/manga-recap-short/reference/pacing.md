# Pacing: what was measured and what this skill does

## The reference (6 Shorts from the channel, transcribed word by word)

| Measure | Reference | This skill |
|---|---|---|
| Narration speed | 247-269 words/min | **184 wpm** (Kokoro am_michael, speed 1.2) |
| Silence inside narration | none of 0.12 s or longer | **0.3 s between sentences**, 0.55 s before the last line |
| Cut rhythm | a new picture every 1.1-1.2 s | a new picture every **1.7 s** on average, 3.2 s at most |
| Captions | plain white, 1-3 words, about 53% of the height | same: Fredoka 700 up to 96 px, white, dark outline + soft shadow, 53% height |
| On-screen "warnings" (HUD) | game-style windows that are part of the original panels | HUD cards drawn by the engine at the top (cyan; red when the title has WARN, BOSS or ELIM) |
| Length | 40-60 s | 50-55 s |

Why slower: the user could not follow the first version (250 wpm + 1.1 s cuts). Slower voice, short pauses and fewer cuts made the story understandable; the look and energy stayed.

## Script rules

- 10-14 lines, 150-160 words. Line 1 is a hook with the situation, not a greeting.
- One event per line; short sentences; numbers and names spoken plainly ("Four witches had entered").
- The last two lines: the turn, then the sign-off ("So what could she possibly do now?" / "Find out in part two."). The music stops before them.
- It is part one. Do not resolve the story.

## Beat rules (`beats.spec.json`)

- A beat every 4-8 words. At a sentence start the beat starts on the first word.
- Reuse a scene only when the story returns to it; 25-30 scenes cover 50 s.
- Put a sound-effect word on about one beat in three, always on a visible event (impact, crowd, pour, reveal). Alternate left and right.
- A HUD card for a title moment: contest entry, a warning, a boss appearing, an elimination.
- A beat longer than 2.4 s automatically gets a second, tighter angle halfway through.
- Every cut: 7% punch-in plus a small shake (0.09 s). Fast sound words add speed lines; impacts add a 2-frame white flash.
- The last beat is the end card (title, episode line, "to be continued", credit lines).

## Order of work that cost the least

voice -> timing -> beat sheet -> (images in the background) -> mix -> render. Everything except the images takes minutes, so finish and check the timeline before generating pictures.
