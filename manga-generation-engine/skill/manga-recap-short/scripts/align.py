"""Put a time on every word of the script (captions and cuts are driven by these).
usage: align.py <project dir> [--estimate]
Default: reads narration-asr.json (hypit transcribe output: passages[].words[].{text,start_seconds,end_seconds}) and maps the recognised words
onto the script words with difflib, interpolating any word the recogniser missed.
--estimate: no recogniser available; spread each line's words by character count (captions are then only approximately in sync).
Writes words.json  {"words": [{text,start,end,line}], "dur": seconds}"""
import json, difflib, re, sys, os
D = sys.argv[1].rstrip('/') + '/'; EST = '--estimate' in sys.argv
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())
lines = json.load(open(D + 'lines.json'))
txt = {l.split('|')[0]: l.split('|', 1)[1].split() for l in open(D + 'narration.txt', encoding='utf-8').read().strip().split('\n') if '|' in l}
asr = [] if EST else [w for p in json.load(open(D + 'narration-asr.json'))['passages'] for w in p['words']]
out = []
for lid, a, b in lines:
    toks = txt[lid]
    if EST or not asr:
        tot = sum(len(t) + 1 for t in toks); c = 0
        for t in toks:
            out.append({'text': t, 'start': round(a + (b - a) * c / tot, 3), 'end': round(a + (b - a) * (c + len(t)) / tot, 3), 'line': lid}); c += len(t) + 1
        continue
    aw = [w for w in asr if a - .15 <= w['start_seconds'] < b - .02]
    sm = difflib.SequenceMatcher(None, [norm(t) for t in toks], [norm(w['text']) for w in aw], autojunk=False)
    T = [None] * len(toks)
    for i, j, n in sm.get_matching_blocks():
        for k in range(n): T[i + k] = (aw[j + k]['start_seconds'], aw[j + k]['end_seconds'])
    idx = [i for i, v in enumerate(T) if v]
    if not idx: T = [(a + (b - a) * i / len(toks), a + (b - a) * (i + 1) / len(toks)) for i in range(len(toks))]
    else:
        for i in range(len(toks)):
            if T[i]: continue
            lo = max([k for k in idx if k < i], default=None); hi = min([k for k in idx if k > i], default=None)
            ls = T[lo][1] if lo is not None else a; he = T[hi][0] if hi is not None else b
            l0 = lo if lo is not None else -1; h0 = hi if hi is not None else len(toks)
            gap = h0 - l0 - 1; pos = i - l0 - 1
            T[i] = (ls + (he - ls) * pos / gap, ls + (he - ls) * (pos + 1) / gap)
    miss = len(toks) - len(idx)
    for t, (s, e) in zip(toks, T): out.append({'text': t, 'start': round(s, 3), 'end': round(e, 3), 'line': lid})
    if miss: print('line', lid, 'interpolated', miss, 'of', len(toks), '(many misses = stale narration-asr.json; delete it and transcribe again)')
dur = lines[-1][2]
json.dump({'words': out, 'dur': dur}, open(D + 'words.json', 'w'), indent=0)
print(len(out), 'words', round(len(out) / dur * 60), 'wpm', dur, 's -> words.json')
