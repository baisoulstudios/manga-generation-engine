# Art styles (keys of scripts/styles.json)

Every style is one paragraph pasted after the scene prompt. All end with the "no text / no bubbles / no watermark" clause: the engine adds every letter itself.

| Key | Look | Notes |
|---|---|---|
| `bright` | glossy colour webtoon, cel shading, vivid saturation | the friendliest; the default for a first test |
| `dark` | dark-fantasy manhwa: mature proportions, bold ink, deep shadow, cyan / violet / amber glow | needs "not cute, no chibi"; needed the strongest character descriptions |
| `slayer` | premium Japanese TV-anime key frames: confident ink line, bold saturated colour with deep blacks, painterly hazy backgrounds, ukiyo-e wave and flame ribbons with white foam and ink-brush edges, volumetric glow | written from published analysis of ufotable's look (see below); describes traits only |
| `retro` | 1990s anime cel: thick outlines, soft airbrush, faded film palette | |
| `paint` | gouache and watercolour storybook | |
| `three` | stylised 3D feature-film render: sculpted characters, soft GI, shallow depth of field | |

## How `slayer` was made (the method for any famous look)

1. Search the web for analyses and interviews, not for images. What was found: the director cited Hokusai and ukiyo-e woodblock prints as the model for stylised water and fire; the studio draws characters in 2D and composites them over 3D-built environments with heavy lighting and effects work ("satsuei"); effects read as volumetric but keep a 2D line; backgrounds use atmospheric haze; warm colours for joy, cool for tension.
2. Translate each finding into a visual trait a text-to-image model understands (line weight, saturation, black depth, effect shapes, haze, camera).
3. Do not name the show, its characters or costumes in the prompt; do not download its frames or scans. The result is original art with a similar *grammar*, not copies.
4. Generate 3-4 test scenes first (a close-up, an action wide, an effect shot) and tune the paragraph before the full set.

Sources used: Anime News Network producer interview (2019-08-28), Sportskeeda coverage of the director's remarks, Emory film-blog analysis of the Infinity Castle film, jbsiraudin.github.io "visual grammar" breakdown.

## Adding your own

Copy the closest style, change the medium (what it is made of: ink, gouache, clay, cel), the line (thick, thin, none), the palette (saturated, muted, limited to three hues), the light (rim, flat, volumetric), the background (hazy, flat, detailed) and the camera (low angle, wide, close). Keep the characters' own descriptions out of the style paragraph: they belong in `scenes.json`.
