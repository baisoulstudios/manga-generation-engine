"""Rank the panels of a chapter by how well they work as a cold-open hook (a striking moment from the middle shown first, then the story restarts).
usage: <library python> hook_finder.py <workdir of cut_panels.py detect> [--top 8]
Scores every detected panel: how far into the chapter it is (middle and late score, the opening does not), contrast, red/dark drama, a tall dramatic frame,
and its lettering (OCR with tesseract when installed: shouted caps, '!' and words like kill, die, secret, love, blood, threat score). Writes hook_candidates.json and hooksheet.png
(the top panels, numbered) in the workdir. It only ranks: look at the sheet and pick, then write the teaser line. See SKILL.md, "Hook"."""
import json, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
W = sys.argv[1].rstrip('/') + '/'; TOP = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 8
P = json.load(open(W + 'panels.json')); N = len(P)
KW = re.compile(r'\b(kill|die|dead|death|blood|threat|secret|love|kiss|hate|never|stop|run|scream|monster|vampire|demon|betray|lie|sorry|please|marry|first|friend)\b', re.I)
rows = []
for i, p in enumerate(P):
    f = W + 'panels/p%03d.jpg' % i; im = Image.open(f).convert('RGB'); a = np.asarray(im.resize((180, max(60, int(180 * im.height / im.width))))).astype(float)
    lum = a.mean(2); contrast = float(lum.std() / 64); red = float(np.clip((a[..., 0] - (a[..., 1] + a[..., 2]) / 2).mean() / 40, 0, 1)); dark = float(np.clip((90 - lum.mean()) / 90, 0, 1))
    tall = float(np.clip((p['h'] / p['w'] - 0.8) / 1.0, 0, 1)); pos = i / max(1, N - 1); w_pos = 1.0 if 0.35 <= pos <= 0.92 else 0.55
    txt = ''
    if shutil.which('tesseract'):
        txt = subprocess.run(['tesseract', f, '-', '--psm', '6'], capture_output=True, text=True).stdout
    letters = re.findall(r'[A-Za-z]', txt); caps = (sum(c.isupper() for c in letters) / len(letters)) if len(letters) > 8 else 0
    ts = min(1.0, 0.5 * caps + 0.15 * txt.count('!') + 0.25 * len(KW.findall(txt)))
    slab = (p['h'] < 260)     # lettering-only slivers
    score = w_pos * (0.30 * min(contrast, 1.5) + 0.25 * max(red, dark) + 0.15 * tall + 0.30 * ts) * (0.2 if slab else 1.0)
    rows.append({'panel': i, 'score': round(score, 3), 'position': round(pos, 2), 'contrast': round(contrast, 2), 'red': round(red, 2), 'dark': round(dark, 2), 'tall': round(tall, 2), 'text_score': round(ts, 2), 'text': ' '.join(txt.split())[:90]})
rows.sort(key=lambda r: -r['score']); json.dump(rows, open(W + 'hook_candidates.json', 'w'), indent=1)
top = rows[:TOP]; sheet = Image.new('RGB', (min(4, TOP) * 256, ((TOP + 3) // 4) * 450), (30, 30, 30)); d = ImageDraw.Draw(sheet)
for k, r in enumerate(top):
    t = Image.open(W + 'panels/p%03d.jpg' % r['panel']); t.thumbnail((250, 410)); x, y = (k % 4) * 256 + 3, (k // 4) * 450 + 26
    sheet.paste(t, (x, y)); d.text((x + 2, y - 22), '#%d  score %.2f  at %d%%' % (r['panel'], r['score'], r['position'] * 100), fill=(255, 255, 0))
sheet.save(W + 'hooksheet.png')
for r in top: print('panel #%-3d score %.2f  at %3d%% of the chapter  contrast %.2f red %.2f text %.2f  %s' % (r['panel'], r['score'], r['position'] * 100, r['contrast'], r['red'], r['text_score'], r['text'][:50]))
print('sheet:', W + 'hooksheet.png')
