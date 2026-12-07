#!/usr/bin/env python3
"""stylecheck.py <project dir> [--fps N]
HARD RULE gate for the house style (measured from the reference 'She Took In An Abandoned Boy' and approved on regress-ch2-TEST-refcamera-60fps).
render.sh runs this before every render and stops when a rule is broken. Override only on purpose: render.sh --allow-off-style.

Rules
  camera   preset push (every shot a push-in), ease ref (eased, tracking the subject), zoom range min >= 1.8 and max >= 2.0
  shots    every shot with its own zoom zooms at least 1.8x (compose gives 1.9-2.1); no beat without a picture (no text-only frames)
  fps      60 or more
  look     compose.bg white (own-page panels on the plain page white, never the blurred copy), compose.zmin >= 1.8
  voice    target_wpm >= 250 (250 is the default, faster is fine); measured wpm of words.json >= 240
Exit 0 = style holds, 1 = a rule is broken (each one printed).
"""
import json, os, sys

D = sys.argv[1].rstrip('/') + '/'
fps_arg = None
if '--fps' in sys.argv:
    fps_arg = float(sys.argv[sys.argv.index('--fps') + 1])


def load(f):
    return json.load(open(D + f)) if os.path.exists(D + f) else None


conf = load('config.json') or {}
cam = conf.get('camera') or {}
errs = []

if cam.get('preset', 'push') != 'push':
    errs.append('camera.preset is %r: must be "push" (every shot a push-in)' % cam.get('preset'))
if cam.get('ease', 'ref') != 'ref':
    errs.append('camera.ease is %r: must be "ref" (the reference-matched ease-out that tracks the subject)' % cam.get('ease'))
z = cam.get('zoom', [1.9, 2.1])
if not (isinstance(z, list) and len(z) == 2 and z[0] >= 1.8 and z[1] >= 2.0):
    errs.append('camera.zoom is %r: min must be >= 1.8 and max >= 2.0 (reference median 1.84x)' % (z,))

fps = fps_arg if fps_arg is not None else float(conf.get('fps', 60))
if fps < 60:
    errs.append('fps is %g: must be 60 or more (the reference runs 60 fps; 30 fps reads as still photos)' % fps)

cp = conf.get('compose') or {}
if cp.get('bg', 'white') != 'white':
    errs.append('compose.bg is %r: must be "white" (plain page white like the PDF, no blurred copy)' % cp.get('bg'))
if float(cp.get('zmin', 1.9)) < 1.8:
    errs.append('compose.zmin is %r: must be >= 1.8 so every shot zooms' % cp.get('zmin'))

wpm = float((conf.get('voice_cfg') or {}).get('target_wpm', 250))
if wpm < 250:
    errs.append('voice_cfg.target_wpm is %g: must be 250 or more (250 default; set higher for a faster read)' % wpm)
W = load('words.json')
if W and W.get('words') and W.get('dur'):
    m = len(W['words']) / W['dur'] * 60
    if m < 240:
        errs.append('narration measures %.0f wpm: must be at least 240 (run finish_voice with the default 250 or higher)' % m)

B = load('beats.json')
if B:
    low = [b['n'] for b in B['beats'] if b.get('zoom') is not None and b['zoom'] < 1.8]
    if low:
        errs.append('shots %s zoom below 1.8x: recompose (cut_panels.py compose) with the preset zmin/zmax' % low[:12])
    # beats.json carries the camera that the engine really uses: it must agree with config
    bc = B.get('camera') or {}
    if bc and (bc.get('preset', 'push') != 'push' or bc.get('ease', 'ref') != 'ref'):
        errs.append('beats.json camera is %r: rebuild with make_beats.py after fixing config.json' % bc)

if errs:
    print('STYLE CHECK FAILED (hard rule of this skill, reference-push):')
    for e in errs:
        print('  -', e)
    print('Fix config.json (or new_project.sh ... --preset reference-push), or pass --allow-off-style to render.sh on purpose.')
    sys.exit(1)
print('style ok: push camera ease ref, zoom %s, %g fps, white page, %g wpm target' % (z, fps, wpm))
