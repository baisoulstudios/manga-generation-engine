"""Turn the beat sheet into timed beats.
usage: make_beats.py <project dir>
Reads  beats.spec.json   {"beats": [ {"line":"01","w":[0,6],"scene":1,"f2":[.5,.3],"sfx":"ガバッ","hud":"TITLE|MAIN TEXT"}, ... ]}
         line   narration line id from narration.txt
         w      [first word, one past the last word] inside that line: the beat starts when its first word is spoken
         scene  which image to show (gen_<style>/sNN.png)
         f2     where the second, tighter angle looks, as fractions of the image (only used when the beat lasts over 2.4 s)
         sfx    optional kana sound-effect word shown on screen AND the foley sound it triggers (see reference/sound.md for the list mix.py knows)
         hud    optional "TITLE|MAIN" card (a title with WARN, BOSS or ELIM in it turns red)
       The LAST beat is the end card; give it any scene.
       words.json  from align.py
Writes beats.json  (the engine and mix.py read it).  Rule of thumb: a beat every 4-8 words, never longer than 3 s (about 1.7 s on average)."""
import json, os, sys
D = sys.argv[1].rstrip('/') + '/'
# Presentation mode: what is drawn on top of the pictures. plain = captions only; kana = + Japanese sound words with their foley;
# cards = kana + HUD title cards (default). From env PRESENT, else config.json "presentation". One beat sheet holds every sfx/hud mark; this picks which to use.
PRESENT = os.environ.get('PRESENT') or (json.load(open(D + 'config.json')).get('presentation') if os.path.exists(D + 'config.json') else None) or 'cards'
if PRESENT not in ('plain', 'kana', 'cards'): sys.exit('presentation must be plain, kana or cards (got %r)' % PRESENT)
WD = json.load(open(D + 'words.json')); W = WD['words']; DUR = WD['dur']
spec = json.load(open(D + 'beats.spec.json'))['beats']
L = {}
for w in W: L.setdefault(w['line'], []).append(w)
beats = []
for k, s in enumerate(spec):
    ws = L[s['line']]; a = s.get('w', [0, 0])[0]
    beats.append({'n': k + 1, 'line': s['line'], 't0': round(ws[a]['start'] if a > 0 else ws[0]['start'], 3), 'crop': s.get('crop'), 'f1': s.get('f1'), 'f2': s.get('f2'),
                  'scene': s['scene'], 'focus': s.get('focus'), 'zoom': s.get('zoom'), 'reset': s.get('reset'), 'bf2': s.get('f2'), 'sfx': s.get('sfx') if PRESENT != 'plain' else None, 'hud': s.get('hud') if PRESENT == 'cards' else None})
for k, b in enumerate(beats): b['t1'] = beats[k + 1]['t0'] if k + 1 < len(beats) else DUR + 2.0
cam = json.load(open(D + 'config.json')).get('camera') if os.path.exists(D + 'config.json') else None   # {'preset': 'push', 'zoom': [1.55, 2.2], 'ease': 1.32} or absent
cam = dict({'preset': 'push', 'zoom': [1.9, 2.1], 'ease': 'ref'}, **(cam or {}))   # HARD RULE: reference push camera unless config says preset legacy
json.dump({'beats': beats, 'dur': DUR, 'camera': cam}, open(D + 'beats.json', 'w'), indent=0)
ds = [b['t1'] - b['t0'] for b in beats[:-1]]
print(len(beats), 'beats, avg %.2f s, longest %.2f s, presentation %s (%d sound words, %d cards) -> beats.json' % (sum(ds) / len(ds), max(ds), PRESENT, sum(1 for b in beats if b['sfx']), sum(1 for b in beats if b['hud'])))
if max(ds) > 3.2: print('warning: a beat is longer than 3.2 s; add a cut inside it')
