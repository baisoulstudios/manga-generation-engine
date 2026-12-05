"""Voice the script with OmniVoice, cloning a saved voice kit (voices/<kit>/ref.wav + ref.txt), and lay the lines on a timeline.
usage: narrate_omni.py <project dir>        (run through scripts/run.sh narrate: it picks this when config.json has voice_cfg.engine = "omnivoice"; needs the OmniVoice python $OMNIPY and weights $OMNI_DIR)
Reads   narration.txt   id|sentence per row
        config.json     voice_cfg: {"engine": "omnivoice", "kit": "female-bright", "target_wpm": 235, "speed": 1.0, "gap": 0.12, "last_gap": 0.35, "tighten": true}
                        target_wpm: calibrate the speed on the first lines so the whole script lands at about that pace (OmniVoice speed is close to linear in wpm); without it "speed" is used as given
Writes  narration.wav (24 kHz mono), lines.json ([[id, start, end], ...]), tts/<id>.wav     (same files as narrate.py, so every later step is unchanged)"""
import sys, os, json, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tighten import tighten
D = sys.argv[1].rstrip('/') + '/'
cfg = {'engine': 'omnivoice', 'kit': 'female-bright', 'speed': 1.0, 'gap': 0.12, 'last_gap': 0.35, 'tighten': True, 'target_wpm': None}
if os.path.exists(D + 'config.json'): cfg.update(json.load(open(D + 'config.json')).get('voice_cfg', {}))
KIT = os.path.join(HERE, '..', 'voices', cfg['kit']); REF, REFT = os.path.join(KIT, 'ref.wav'), open(os.path.join(KIT, 'ref.txt'), encoding='utf-8').read().strip()
OD = os.environ.get('OMNI_DIR') or sys.exit('OMNI_DIR not set: the folder with the OmniVoice weights (model.safetensors, audio_tokenizer/)')
import torch
from omnivoice import OmniVoice
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
model = OmniVoice.from_pretrained(OD, device_map=dev, dtype=torch.float16 if dev == 'mps' else torch.float32)
rows = [l.split('|', 1) for l in open(D + 'narration.txt', encoding='utf-8').read().strip().split('\n') if '|' in l]
SR = 24000
def say(text, speed):
    x = np.asarray(model.generate(text=text.strip(), language='English', ref_audio=REF, ref_text=REFT, speed=speed)[0], dtype=np.float32)
    return tighten(x, SR) if cfg['tighten'] else x
speed = cfg['speed']
if cfg.get('target_wpm'):
    probe = rows[:3]; words = sum(len(t.split()) for _, t in probe)
    secs = sum(len(say(t, 1.0)) / SR for _, t in probe)
    speed = float(np.clip(1.0 * cfg['target_wpm'] / (words / secs * 60), 0.7, 1.7)); print('calibrated speed %.2f (probe %.0f wpm at 1.0, target %d)' % (speed, words / secs * 60, cfg['target_wpm']))
os.makedirs(D + 'tts', exist_ok=True); out = []; marks = []; t = 0.0
for k, (i, text) in enumerate(rows):
    w = say(text, speed); sf.write(f'{D}tts/{i}.wav', w, SR)
    gap = (cfg['last_gap'] if k == len(rows) - 1 else cfg['gap']) if k else 0
    out.append(np.zeros(int(gap * SR), dtype=np.float32)); t += gap
    marks.append([i, round(t, 3), round(t + len(w) / SR, 3)]); out.append(w); t += len(w) / SR
sf.write(D + 'narration.wav', np.concatenate(out).astype(np.float32), SR); json.dump(marks, open(D + 'lines.json', 'w'))
n = sum(len(x.split()) for _, x in rows); print(f'{len(rows)} lines, {n} words, {t:.1f} s, {n / t * 60:.0f} wpm, kit {cfg["kit"]}, speed {speed:.2f} -> narration.wav')
