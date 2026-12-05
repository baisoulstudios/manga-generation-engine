"""Word timing from the audio itself (for narration made outside the pipeline, e.g. Google AI Studio / Gemini TTS or a recorded voice).
usage: <python with mlx_whisper, e.g. $OMNIPY> align_whisper.py <project dir>
Reads  narration.wav + narration.txt (id|sentence rows); runs local Whisper (mlx-community/whisper-large-v3-mlx, word timestamps),
       maps the heard words onto the script words (difflib over the whole script, interpolating any word Whisper missed).
Writes words.json {"words": [{text,start,end,line}], "dur"} and lines.json [[id, start, end], ...]  (the same files align.py writes)."""
import json, difflib, re, sys, soundfile as sf
D = sys.argv[1].rstrip('/') + '/'
import mlx_whisper
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())
rows = [(l.split('|')[0], l.split('|', 1)[1].split()) for l in open(D + 'narration.txt', encoding='utf-8').read().strip().split('\n') if '|' in l]
toks = [(lid, t) for lid, ts in rows for t in ts]
r = mlx_whisper.transcribe(D + 'narration.wav', path_or_hf_repo='mlx-community/whisper-large-v3-mlx', word_timestamps=True, language='en', condition_on_previous_text=False)
asr = [w for s in r['segments'] for w in s['words']]
sm = difflib.SequenceMatcher(None, [norm(t) for _, t in toks], [norm(w['word']) for w in asr], autojunk=False)
T = [None] * len(toks)
for i, j, n in sm.get_matching_blocks():
    for k in range(n): T[i + k] = (asr[j + k]['start'], asr[j + k]['end'])
dur = len(sf.read(D + 'narration.wav')[0]) / sf.info(D + 'narration.wav').samplerate
idx = [i for i, v in enumerate(T) if v]
for i in range(len(toks)):
    if T[i]: continue
    lo = max([k for k in idx if k < i], default=None); hi = min([k for k in idx if k > i], default=None)
    a = T[lo][1] if lo is not None else 0.0; b = T[hi][0] if hi is not None else dur
    l0 = lo if lo is not None else -1; h0 = hi if hi is not None else len(toks); gap = h0 - l0 - 1; pos = i - l0 - 1
    T[i] = (a + (b - a) * pos / gap, a + (b - a) * (pos + 1) / gap)
words = [{'text': t, 'start': round(s, 3), 'end': round(e, 3), 'line': lid} for (lid, t), (s, e) in zip(toks, T)]
lines = []
for lid, _ in rows:
    ws = [w for w in words if w['line'] == lid]; lines.append([lid, ws[0]['start'], ws[-1]['end']])
json.dump({'words': words, 'dur': round(dur, 3)}, open(D + 'words.json', 'w'), indent=0); json.dump(lines, open(D + 'lines.json', 'w'))
print('%d words, %d heard and matched, %d interpolated, %.1f s' % (len(words), len(idx), len(words) - len(idx), dur))
