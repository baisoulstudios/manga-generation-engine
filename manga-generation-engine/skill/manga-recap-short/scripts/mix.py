"""PC06 mix: narration + a sampled score (pizzicato cello, marimba, frame drum, cajon, shaker; CC0 samples) + real-style foley.
No pitched glides, drones, risers or shimmer. Run through scripts/run.sh (cwd = library root):  sh run.sh mix <project>   -> films/<project>/mix.wav (48 kHz stereo).
Reads <dir>/beats.json + <dir>/narration.wav. Sound words in G must match the kana in beats.spec.json (see reference/sound.md)."""
import sys, json, numpy as np, soundfile as sf
sys.path.insert(0, '.')
from scipy.signal import resample_poly
from core.audio import sampler as S
from core.audio.sfx import SR, add, limit, compress, noise, bp, lp, hp, t_, env_exp, click, clack, crash, whoosh, creak, thump, step, rumble, norm

D = sys.argv[1].rstrip('/') + '/'
BE = json.load(open(D + 'beats.json')); beats = BE['beats']; DUR = BE['dur'] + 2.2; N = int(DUR * SR) + SR
S.seed(5)
rng = np.random.default_rng(11)

# —— voice ——
v, vsr = sf.read(D + 'narration.wav'); v = v if v.ndim == 1 else v.mean(1)
v = resample_poly(v, SR // vsr, 1) if SR % vsr == 0 else resample_poly(v, SR, vsr)
v = hp(v, 85); v = compress(v, .2, 3.0); v = np.tanh(v * 1.3) / np.tanh(1.3)
voice = np.zeros((N, 2)); voice[:len(v), 0] = v[:N]; voice[:len(v), 1] = v[:N]
venv = lp(np.abs(np.pad(v, (0, max(0, N - len(v))))[:N]), 6); venv = np.clip(venv / (venv.max() + 1e-9) * 3, 0, 1)

# —— score: 132 bpm, D minor, pizzicato bass + marimba figure + frame drum / cajon / shaker ——
BPM = 132; beat = 60 / BPM; bar = beat * 4
prog = [('D', 'D2', ['D4', 'F4', 'A4', 'F4']), ('Bb', 'Bb1', ['Bb3', 'D4', 'F4', 'D4']), ('F', 'F2', ['C4', 'F4', 'A4', 'F4']), ('C', 'C2', ['C4', 'E4', 'G4', 'E4'])]
ev = []; t = 0.35; k = 0
T_END = BE['dur']
# music drops out for the last two lines (silence before the reveal), soft pluck for the sign-off
cut_a, cut_b = beats[-2]['t0'] - .05, beats[-1]['t0'] - .0
while t < cut_a - .01:
    root, bass, arp = prog[(k // 1) % 4]; nb = 8
    for i in range(8):
        tt = t + i * beat / 2
        if tt >= cut_a: break
        if i % 4 == 0: ev.append((tt, 'cellos_pizz', bass, .4, .75, -.1, 1.0))
        if i % 4 == 2: ev.append((tt, 'cellos_pizz', bass, .4, .55, -.1, .8))
        ev.append((tt, 'marimba', arp[i % 4], .25, .50 if i % 2 == 0 else .38, .25 * (-1) ** i, .75))
    for b4 in range(4):
        tt = t + b4 * beat
        if tt >= cut_a: break
        if b4 in (0, 2): ev.append((tt, 'frame_drum', 'large', None, .75, 0, .9))
        else: ev.append((tt, 'cajon', 'slap', None, .6, .1, .7))
    for i in range(8):
        tt = t + i * beat / 2
        if tt < cut_a: ev.append((tt, 'shaker', 'down' if i % 2 == 0 else 'up', None, .35 if i % 2 == 0 else .25, .3, .55))
    t += bar; k += 1
ev.append((cut_b, 'marimba', 'D4', 1.2, .5, 0, .8)); ev.append((cut_b + .01, 'cellos_pizz', 'D2', 1.0, .7, 0, 1.0))
mus = S.render(ev, dur=DUR + 1, master=False)
mus = np.pad(mus, ((0, max(0, N - len(mus))), (0, 0)))[:N]
gain = 1 - .55 * venv; mus *= gain[:, None]

# —— foley ——
fol = np.zeros((N, 2))
def crowd(d, v=1.0):   # murmuring crowd: band-limited noise with a slow swell
    n = bp(noise(d), 350, 2600) * (np.sin(np.pi * t_(d) / d) ** 1.5) * (.6 + .4 * np.abs(lp(noise(d), 6)) / (np.abs(lp(noise(d), 6)).max() + 1e-9))
    return norm(n) * v
def applause(d, v=1.0):
    out = np.zeros(int(d * SR))
    for _ in range(int(d * 55)):
        s = int(rng.random() * (len(out) - 600)); c = hp(noise(.012), 1800) * env_exp(.012, .003); out[s:s + len(c)] += c * (.4 + rng.random() * .6)
    return norm(out * np.sin(np.pi * t_(d) / d) ** .6) * v
def pour(d, v=1.0):
    n = bp(noise(d), 500, 3500) * env_exp(d, d * .9); b = np.zeros(len(n))
    for _ in range(int(d * 22)):
        s = int(rng.random() * (len(b) - 900)); f = 700 + rng.random() * 900; tt = t_(.025); b[s:s + len(tt)] += np.sin(2 * np.pi * f * tt) * env_exp(.025, .006) * .5
    return norm(n * .7 + b * .35) * v
def drip(v=1.0):
    return click(2.2, v * .8)
def gulp(v=1.0):
    return norm(lp(noise(.12), 500) * env_exp(.12, .03) + thump(.5, 110)[:int(.12 * SR)] * .6) * v
def stomps(v=1.0):
    out = np.zeros(int(.95 * SR))
    for i in range(4):
        x = thump(.9 - i * .1, 60 + i * 6)[:int(.3 * SR)]; s0 = int(i * .16 * SR); x = x[:max(0, len(out) - s0)]; out[s0:s0 + len(x)] += x
    return norm(out) * v
G = {
 'ガバッ': lambda: (whoosh(.18, .5), .5), 'ギシッ': lambda: (creak(.8), .5), 'ヒュウゥ': lambda: (whoosh(.7, .6), .5),
 'ワーッ': lambda: (crowd(1.3, .8), .45), 'ワァァ': lambda: (crowd(1.4, .9), .5), 'ワーワー': lambda: (crowd(1.4, .9), .5),
 'パチパチ': lambda: (applause(1.2, .9), .5), 'ドボボ': lambda: (pour(.9, .9), .5), 'ジャバー': lambda: (pour(1.0, 1.0), .55),
 'ゾワッ': lambda: (lp(noise(.5), 900) * env_exp(.5, .2) * .6, .4), 'ポタッ': lambda: (drip(.9), .45),
 'キラーン': lambda: (clack(1.6, .6), .35), 'ガーン': lambda: (S_big(), .7), 'ゴクリ': lambda: (gulp(.9), .5), 'ガシッ': lambda: (clack(.9, .9), .5),
 'ゴゴゴ': lambda: (rumble(1.4, .7), .5), 'ドーン': lambda: (S_big(), .75), 'ダダダ': lambda: (stomps(1.0), .6), 'ヒュンッ': lambda: (whoosh(.4, .7), .55),
 'ヒューン': lambda: (whoosh(.9, .7), .5), 'ジー': lambda: (lp(noise(.5), 800) * np.sin(np.pi * t_(.5) / .5) * .25, .3), 'ビクッ': lambda: (clack(1.3, .8), .5),
 'パァァ': lambda: (applause(.8, .5), .35), 'ニャ！': lambda: (clack(1.8, .5), .3),
}
def S_big():
    a = thump(1.0, 52); c = crash(.7); n = max(len(a), len(c)); return norm(np.pad(a, (0, n - len(a))) + .5 * np.pad(c, (0, n - len(c))))
whoosh_cut = 0
for b in beats:
    t0 = b['t0']
    if b.get('sfx') in G:
        snd, g = G[b['sfx']](); add(fol, snd, t0 + .02, g, pan=rng.uniform(-.2, .2))
    elif b['n'] % 2 == 0 and b['n'] != len(beats):
        add(fol, whoosh(.16, .3), t0 - .03, .22, pan=rng.uniform(-.3, .3))
    if b.get('hud'): add(fol, click(1.0, .7), t0 + .1, .35); add(fol, click(1.4, .5), t0 + .2, .3)
    d = b['t1'] - b['t0']
    if d > 1.5: add(fol, clack(1.2, .5), t0 + d * .5, .22)      # second angle
add(fol, thump(.8, 55), beats[-1]['t0'], .55)
mix = voice * 1.0 + mus * .62 + fol * .85
mix[:, 0] = limit(mix[:, 0], .93); mix[:, 1] = limit(mix[:, 1], .93)
sf.write(D + 'mix.wav', mix.astype(np.float32), SR, subtype='PCM_16'); print(D + 'mix.wav', round(len(mix) / SR, 2), 's peak', round(float(np.abs(mix).max()), 2))
print('\n'.join(S.credits(['cellos_pizz', 'marimba', 'frame_drum', 'cajon', 'shaker'])))
