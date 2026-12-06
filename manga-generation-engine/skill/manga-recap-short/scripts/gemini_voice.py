"""Narration from Gemini TTS (Google AI Studio): the only voice route. No local TTS.
usage
  gemini_voice.py chunks <project dir> [--max-words 100]    print the script in blocks of whole lines (about 4 lines each) to paste into AI Studio, one run per block
  gemini_voice.py finish <project dir> <block1.wav> <block2.wav> ... [--wpm N]  (default: voice_cfg.target_wpm from config.json, else 250)
        joins the downloaded blocks in order, collapses silences over 0.10 s to 0.05 s, speeds the result with atempo to the target wpm,
        writes narration.wav (24 kHz mono) and word times (words.json, lines.json) with local Whisper (align_whisper.py; python from $WHISPER_PY, else $OMNIPY).
Voice settings come from voices/selected/voice.json (voice Kira, hype style). Setup of the browser side: reference/gemini-voice.md."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[1:]
if len(a) < 2 or a[0] not in ('chunks', 'finish'): sys.exit(__doc__)
cmd, D = a[0], a[1].rstrip('/') + '/'
rows = [l.split('|', 1) for l in open(D + 'narration.txt', encoding='utf-8').read().strip().split('\n') if '|' in l]
if cmd == 'chunks':
    mx = int(a[a.index('--max-words') + 1]) if '--max-words' in a else 100
    chunks, cur, n = [], [], 0
    for i, t in rows:
        w = len(t.split())
        if cur and n + w > mx: chunks.append(cur); cur, n = [], 0
        cur.append((i, t.strip())); n += w
    if cur: chunks.append(cur)
    json.dump([[i for i, _ in c] for c in chunks], open(D + 'gemini_chunks.json', 'w'))
    V = json.load(open(os.path.join(HERE, '..', 'voices', 'selected', 'voice.json')))
    print('voice %s, style: %s\n' % (V['voice'], V['style']))
    for k, c in enumerate(chunks, 1): print('--- block %d (lines %s-%s, %d words) ---\n%s\n' % (k, c[0][0], c[-1][0], sum(len(t.split()) for _, t in c), ' '.join(t for _, t in c)))
    sys.exit(0)
import numpy as np, soundfile as sf
from tighten import tighten
rest = list(a[2:]); wpm = 250.0
_cj = os.path.join(a[1].rstrip('/'), 'config.json')
if os.path.exists(_cj): wpm = float((json.load(open(_cj)).get('voice_cfg') or {}).get('target_wpm', wpm))
if '--wpm' in rest: k = rest.index('--wpm'); wpm = float(rest[k + 1]); del rest[k:k + 2]
files = [x for x in rest if not x.startswith('--')]
if not files: sys.exit('give the downloaded wav files in order')
parts, sr0 = [], None
for f in files:
    x, sr = sf.read(f); x = x if x.ndim == 1 else x.mean(1); sr0 = sr0 or sr
    parts += [tighten(x, sr, .10, .05), np.zeros(int(.08 * sr))]
y = np.concatenate(parts[:-1]); sf.write('/tmp/_gemini_joined.wav', y, sr0)
words = sum(len(t.split()) for _, t in rows); now = words / (len(y) / sr0) * 60; tempo = min(1.5, max(1.0, wpm / now))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/_gemini_joined.wav', '-af', 'atempo=%.3f' % tempo, '-ar', '24000', '-ac', '1', D + 'narration.wav'], check=True)
print('%d words, joined %.1f s = %.0f wpm -> atempo %.3f -> narration.wav %.1f s' % (words, len(y) / sr0, now, tempo, sf.info(D + 'narration.wav').duration))
cfg = json.load(open(D + 'config.json')) if os.path.exists(D + 'config.json') else {}
cfg.setdefault('voice_cfg', {}).update({'engine': 'gemini', 'kit': 'selected', 'target_wpm': wpm}); json.dump(cfg, open(D + 'config.json', 'w'), indent=1)
py = os.environ.get('WHISPER_PY') or os.environ.get('OMNIPY') or sys.executable
subprocess.run([py, '-I', os.path.join(HERE, 'align_whisper.py'), D], check=True)
