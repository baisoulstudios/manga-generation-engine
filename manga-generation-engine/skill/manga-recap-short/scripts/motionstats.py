import json, sys, numpy as np
def stats(path, minlen=0.5):
    d = json.load(open(path)); fps = d['fps']; rows = []
    for s in d['shots']:
        c = np.array(s['curve']); L = len(c)
        if s['len'] < minlen or L < 8: continue
        t = np.arange(L) / fps; z = c[:, 0]; px, py = c[:, 1], c[:, 2]
        zt = float(np.exp(z[-1])); rate = z[-1] / t[-1]                    # log-zoom per second
        slope = (t @ z) / (t @ t); res = float(np.sqrt(np.mean((z - slope * t) ** 2)))   # deviation from a straight zoom ramp
        v = np.diff(z) * fps; a = np.diff(z, 2) * fps * fps                # speed, accel (log/s, log/s2)
        # smooth the noise floor: accel measured on a 5-frame moving average of z
        zs = np.convolve(z, np.ones(5) / 5, 'valid'); jit = float(np.mean(np.abs(np.diff(zs, 2))) * fps * fps) if len(zs) > 4 else 0
        pan = float(np.hypot(px[-1], py[-1])); path = float(np.sum(np.hypot(np.diff(px), np.diff(py))))
        n3 = max(L // 3, 1); v1, v3 = np.mean(np.abs(np.diff(z[:n3 + 1]))), np.mean(np.abs(np.diff(z[-n3 - 1:])))
        rows.append(dict(len=s['len'], zoom=zt, rate=float(rate), resid=res, jerk=jit, pan=pan, path=path, straight=pan / path if path > 1e-6 else 1, first_last=float(v1 / v3) if v3 > 1e-6 else None))
    return rows
def med(rows, k):
    v = [r[k] for r in rows if r[k] is not None]; return np.median(v) if v else float('nan')
for p in sys.argv[1:]:
    r = stats(p)
    print('%-12s shots %3d | len %.2fs | zoom %.2fx (p10 %.2f p90 %.2f) | zoom rate %.2f log/s | straightness resid %.4f | jerk %.2f | pan %.3f path %.3f | speed first/last third %.2f | shots with pan>0.04: %d%%' % (
        p.split('/')[-1][:12], len(r), med(r, 'len'), med(r, 'zoom'), np.percentile([x['zoom'] for x in r], 10), np.percentile([x['zoom'] for x in r], 90), med(r, 'rate'), med(r, 'resid'), med(r, 'jerk'), med(r, 'pan'), med(r, 'path'), med(r, 'first_last'), 100 * np.mean([x['pan'] > .04 for x in r])))
