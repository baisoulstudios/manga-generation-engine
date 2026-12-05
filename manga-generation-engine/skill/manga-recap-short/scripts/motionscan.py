"""Per-shot camera motion curves of a vertical video: cuts, then for every frame the zoom (scale vs the shot's first frame), pan (centre shift, fraction of the frame)
and the frame-to-frame speed, so the smoothness and the easing can be compared between videos.  usage: motionscan.py video out.json [fps]"""
import json, subprocess, sys
import numpy as np, cv2
V, OUT = sys.argv[1], sys.argv[2]; FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 30
W, H = 270, 480
def grab(hw):
    cmd = ['ffmpeg', '-v', 'error'] + (['-hwaccel', 'videotoolbox'] if hw else []) + ['-i', V, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
    return subprocess.run(cmd, capture_output=True).stdout
raw = grab(True)
if len(raw) < W * H * 10: raw = grab(False)
n = len(raw) // (W * H); F = np.frombuffer(raw[:n * W * H], np.uint8).reshape(n, H, W)
diff = np.array([np.abs(F[i].astype(np.int16) - F[i-1].astype(np.int16)).mean() if i else 0 for i in range(n)])
cuts = [0] + [i for i in range(1, n) if diff[i] > 14 and diff[i] > 2.5 * max(diff[max(0, i-4):i].mean(), 1.5)]
cuts = [c for k, c in enumerate(cuts) if k == 0 or c - cuts[k-1] > 4] + [n]
shots = []
for a, b in zip(cuts[:-1], cuts[1:]):
    T = np.eye(3); curve = [(0.0, 0.0, 0.0)]; prev = F[a]
    for i in range(a + 1, b):
        p0 = cv2.goodFeaturesToTrack(prev, 150, 0.01, 6)
        if p0 is not None and len(p0) >= 8:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, F[i], p0, None); ok = st.ravel() == 1
            if ok.sum() >= 8:
                M, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
                if M is not None: T = np.vstack([M, [0, 0, 1]]) @ T
        s = float(np.hypot(T[0, 0], T[1, 0]))
        # centre of the original frame after the transform, as a fraction of the frame
        c = T @ np.array([W / 2, H / 2, 1.0])
        curve.append((float(np.log(max(s, 1e-3))), float((c[0] - W / 2) / W), float((c[1] - H / 2) / H)))
        prev = F[i]
    shots.append({'start': round(a / FPS, 3), 'len': round((b - a) / FPS, 3), 'curve': [[round(v, 4) for v in p] for p in curve]})
json.dump({'fps': FPS, 'frames': n, 'shots': shots}, open(OUT, 'w'))
print(len(shots), 'shots,', n, 'frames')
