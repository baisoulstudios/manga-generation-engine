"""Voice the script and lay the lines on a timeline.
usage: narrate.py <project dir>        (run through scripts/run.sh: needs kokoro_onnx + the Kokoro model)
Reads   narration.txt   one line per row:  id|sentence      (ids 01, 02, ... in order)
        config.json     optional: {"voice": "am_michael", "speed": 1.2, "gap": 0.3, "last_gap": 0.55}
Writes  narration.wav (24 kHz mono), lines.json ([[id, start, end], ...]), tts/<id>.wav
The measured defaults give about 184 words per minute: slower than the reference Shorts (250) on purpose, so the story can be followed."""
import sys, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kokoro_onnx import Kokoro
D = sys.argv[1].rstrip('/') + '/'
LIB = os.environ.get('LIB') or os.getcwd()   # run through scripts/run.sh, which sets LIB and the working directory
cfg = {'voice': 'am_michael', 'speed': 1.2, 'gap': 0.3, 'last_gap': 0.55}
if os.path.exists(D + 'config.json'): cfg.update(json.load(open(D + 'config.json')).get('voice_cfg', {}))
rows = [l.split('|', 1) for l in open(D + 'narration.txt', encoding='utf-8').read().strip().split('\n') if '|' in l]
os.makedirs(D + 'tts', exist_ok=True)
KD = os.environ.get('KOKORO_DIR') or sys.exit('KOKORO_DIR not set: put kokoro-v1.0.onnx and voices-v1.0.bin in a folder and export KOKORO_DIR (scripts/setup_check.sh says how)')
tts = Kokoro(KD + '/kokoro-v1.0.onnx', KD + '/voices-v1.0.bin')
for i, t in rows:
    x, sr = tts.create(t.strip(), voice=cfg['voice'], speed=cfg['speed'], lang='en-us'); sf.write(f'{D}tts/{i}.wav', x, sr)
SR = 24000; out = []; marks = []; t = 0.0
for k, (i, _) in enumerate(rows):
    w, sr = sf.read(f'{D}tts/{i}.wav'); w = w if w.ndim == 1 else w.mean(1)
    if cfg.get('tighten'):   # collapse silences over 0.16 s inside a line (continuous-narrator feel); set "tighten": true in voice_cfg
        from tighten import tighten; w = tighten(w, sr)
    assert sr == SR, f'unexpected sample rate {sr}'
    gap = (cfg['last_gap'] if k == len(rows) - 1 else cfg['gap']) if k else 0
    out.append(np.zeros(int(gap * SR))); t += gap
    marks.append([i, round(t, 3), round(t + len(w) / SR, 3)]); out.append(w); t += len(w) / SR
a = np.concatenate(out); sf.write(D + 'narration.wav', a.astype(np.float32), SR)
json.dump(marks, open(D + 'lines.json', 'w'))
words = sum(len(t.split()) for _, t in rows)
print(f'{len(rows)} lines, {words} words, {t:.1f} s, {words / t * 60:.0f} wpm -> narration.wav')
