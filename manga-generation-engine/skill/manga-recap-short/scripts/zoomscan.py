"""Measure cuts, zoom and pan of a vertical video: per shot start, length, total zoom, pan, easing.  usage: zoomscan.py video out.json [fps]"""
import json, subprocess, sys
import numpy as np, cv2
V, OUT = sys.argv[1], sys.argv[2]; FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 30
W, H = 270, 480
cmd = ['ffmpeg', '-v', 'error', '-hwaccel', 'videotoolbox', '-i', V, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
raw = subprocess.run(cmd, capture_output=True).stdout
if len(raw) < W * H * 10:
    raw = subprocess.run([c for c in cmd if c not in ('-hwaccel', 'videotoolbox')], capture_output=True).stdout
n = len(raw) // (W * H); F = np.frombuffer(raw[:n * W * H], np.uint8).reshape(n, W * H // W, W)
print('frames', n, 'at', FPS, 'fps', flush=True)
diff = np.array([np.abs(F[i].astype(np.int16) - F[i-1].astype(np.int16)).mean() if i else 0 for i in range(n)])
cuts = [0] + [i for i in range(1, n) if diff[i] > 14 and diff[i] > 2.5 * max(diff[max(0, i-4):i].mean(), 1.5)]
cuts = [c for k, c in enumerate(cuts) if k == 0 or c - cuts[k-1] > 4] + [n]
shots = []
for a, b in zip(cuts[:-1], cuts[1:]):
    T = np.eye(3); ls = [0.0]; prev = F[a]; logs = 0.0
    for i in range(a + 1, b):
        p0 = cv2.goodFeaturesToTrack(prev, 120, 0.01, 6)
        if p0 is None or len(p0) < 8: prev = F[i]; ls.append(logs); continue
        p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, F[i], p0, None)
        ok = st.ravel() == 1
        if ok.sum() >= 8:
            M, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
            if M is not None:
                T = np.vstack([M, [0, 0, 1]]) @ T; logs = float(np.log(max(np.hypot(T[0, 0], T[1, 0]), 1e-3)))
        ls.append(logs); prev = F[i]
    ls = np.array(ls); L = len(ls)
    st_ = float(np.hypot(T[0, 0], T[1, 0])); fx = fy = None
    if abs(st_ - 1) > 0.05: fx, fy = float(T[0, 2] / (1 - st_) / W), float(T[1, 2] / (1 - st_) / H)
    half = (ls[L // 2] - ls[0]) if L > 3 else 0
    shots.append({'start_s': round(a / FPS, 2), 'len_s': round((b - a) / FPS, 2), 'zoom': round(float(np.exp(ls[-1])), 3), 'focus_x': None if fx is None else round(fx, 2), 'focus_y': None if fy is None else round(fy, 2),
                  'first_half_share': round(float(half / ls[-1]), 2) if abs(ls[-1]) > 0.01 else None})
json.dump({'fps': FPS, 'frames': n, 'shots': shots}, open(OUT, 'w'), indent=0)
print(len(shots), 'shots')
