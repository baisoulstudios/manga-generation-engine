"""Collapse silences longer than max_gap inside a narration wav to keep_gap (continuous-narrator feel).  usage: tighten.py in.wav out.wav [max_gap=0.16] [keep=0.09]"""
import sys, numpy as np, soundfile as sf
def tighten(x, sr, max_gap=0.16, keep=0.09, thr_db=-42):
    win = int(sr * 0.01); n = len(x) // win
    e = 20 * np.log10(np.sqrt((x[:n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
    quiet = e < thr_db; out = []; i = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            L = (j - i) * win / sr
            seg = x[i * win:j * win]
            out.append(seg if L <= max_gap else np.concatenate([seg[:int(keep * sr / 2)], seg[-int(keep * sr / 2):]]))
            i = j
        else:
            out.append(x[i * win:(i + 1) * win]); i += 1
    return np.concatenate(out + [x[n * win:]])
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1]); x = x if x.ndim == 1 else x.mean(1)
    mg = float(sys.argv[3]) if len(sys.argv) > 3 else .16; kp = float(sys.argv[4]) if len(sys.argv) > 4 else .09
    y = tighten(x, sr, mg, kp); sf.write(sys.argv[2], y.astype(np.float32), sr); print('%.1f s -> %.1f s' % (len(x) / sr, len(y) / sr))
