#!/usr/bin/env python3
"""Route B: use your own pages instead of generated art.  Cuts panels out of a PDF or long-strip images and turns them into the
9:16 frames the recap pipeline expects (gen_<style>/sNN.png), and writes the beat sheet from a plan.

ONLY for pages the user has the right to use (their own work, a licence, or an open licence such as CC BY). The skill asks first;
see SKILL.md, "Step 0".  Needs: pdfimages/pdftoppm (poppler) for PDFs, and python with Pillow + numpy (the library venv has both: $PY).

usage
  cut_panels.py extract <pdf | folder of images> <workdir>      pull the page images out (long webtoon strips stay one image)
  cut_panels.py detect  <workdir>                               find every panel; writes panels.json, panels/pNNN.jpg and numbered contact sheets psheetNN.png
  cut_panels.py preview <project dir>                           contact sheets of the zoomed end view of every shot (check zoom before rendering)
  cut_panels.py compose <workdir> <project dir> --plan plan.json [--style panels] [--size 1080x1920] [--no-spec]
        plan.json  {"lines": {"01": [44, 45, 46, 0], "02": [80, 40, 57], ...}}   panel numbers per narration line, in the order they show
               or  {"scenes": [44, 45, 46, 0, ...]}                               one panel per beat; you write beats.spec.json yourself
        writes <project>/gen_<style>/s01.png ... + DONE and, for a "lines" plan, <project>/beats.spec.json
        (each line's words are split evenly over its panels: about one cut every 4-6 words)

Typical run:  extract -> detect -> look at psheet*.png -> write plan.json -> compose -> run.sh make_beats -> render.sh <name> panels
Each frame = the panel as large as it fits, sharp, over a blurred and darkened copy of itself; the engine adds the slow pan/zoom."""
import argparse, glob, json, os, shutil, subprocess, sys

def need_pil():
    try:
        import numpy, PIL  # noqa
    except ImportError:
        sys.exit('needs Pillow and numpy: run this through the library python ($PY from scripts/_env.sh) or pip install pillow numpy')

def cmd_extract(a):
    src, out = a.src, a.workdir
    os.makedirs(out, exist_ok=True)
    if os.path.isdir(src):
        files = sorted(f for f in glob.glob(os.path.join(src, '*')) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')))
        if not files: sys.exit('no images in ' + src)
        for i, f in enumerate(files):
            shutil.copy(f, os.path.join(out, 'strip-%03d%s' % (i, os.path.splitext(f)[1].lower())))
    elif src.lower().endswith('.pdf'):
        if not shutil.which('pdfimages'): sys.exit('poppler is missing: brew install poppler')
        listing = subprocess.run(['pdfimages', '-list', src], capture_output=True, text=True).stdout.strip().split('\n')[2:]
        if listing:
            subprocess.run(['pdfimages', '-all', src, os.path.join(out, 'strip')], check=True)
        else:   # vector or text-only pages: rasterise them
            subprocess.run(['pdftoppm', '-r', '150', '-png', src, os.path.join(out, 'strip')], check=True)
        for f in glob.glob(os.path.join(out, 'strip-*.ppm')) + glob.glob(os.path.join(out, 'strip-*.pbm')):
            from PIL import Image
            Image.open(f).convert('RGB').save(f.rsplit('.', 1)[0] + '.png'); os.remove(f)
    else:
        sys.exit('give a .pdf or a folder of images')
    strips = sorted(glob.glob(os.path.join(out, 'strip-*')))
    print(len(strips), 'page images in', out)

def strips_in(workdir):
    return sorted(f for f in glob.glob(os.path.join(workdir, 'strip-*')) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')))

def cmd_detect(a):
    need_pil()
    import numpy as np
    from PIL import Image, ImageDraw
    Image.MAX_IMAGE_PIXELS = None
    W = a.workdir; os.makedirs(os.path.join(W, 'panels'), exist_ok=True)
    panels = []
    for si, f in enumerate(strips_in(W)):
        g = np.asarray(Image.open(f).convert('L')).astype(np.float32)
        nonbg = ~((g >= 250) | (g <= 8))                 # not page-white and not page-black
        art = nonbg.mean(axis=1) > 0.25                  # rows that carry picture, not just lettering on a blank page
        y, H, runs = 0, len(art), []
        while y < H:
            if art[y]:
                y0, gap, end = y, 0, y
                while y < H and (art[y] or gap < 60):    # bridge gaps up to 60 px inside one panel
                    if art[y]: gap, end = 0, y
                    else: gap += 1
                    y += 1
                runs.append((y0, end + 1))
            else: y += 1
        for y0, y1 in runs:
            if y1 - y0 < 120: continue
            xs = np.where(nonbg[y0:y1].mean(axis=0) > 0.5)[0]
            if len(xs) < 100: continue
            panels.append({'strip': os.path.basename(f), 'y0': int(y0), 'y1': int(y1), 'x0': int(xs[0]), 'x1': int(xs[-1]) + 1})
    for i, p in enumerate(panels):
        im = Image.open(os.path.join(W, p['strip'])).convert('RGB').crop((p['x0'], p['y0'], p['x1'], p['y1']))
        im.save(os.path.join(W, 'panels', 'p%03d.jpg' % i), quality=92); p['w'], p['h'] = im.size
    json.dump(panels, open(os.path.join(W, 'panels.json'), 'w'), indent=0)
    for s in range(0, len(panels), 14):
        sheet = Image.new('RGB', (7 * 256, 2 * 440), (30, 30, 30)); d = ImageDraw.Draw(sheet)
        for k, i in enumerate(range(s, min(s + 14, len(panels)))):
            t = Image.open(os.path.join(W, 'panels', 'p%03d.jpg' % i)); t.thumbnail((250, 410))
            x, y = (k % 7) * 256 + 3, (k // 7) * 440 + 26
            sheet.paste(t, (x, y)); d.text((x + 2, y - 22), '#%d  %dx%d' % (i, panels[i]['w'], panels[i]['h']), fill=(255, 255, 0))
        sheet.save(os.path.join(W, 'psheet%02d.png' % (s // 14)))
    print(len(panels), 'panels;', (len(panels) + 13) // 14, 'contact sheets:', os.path.join(W, 'psheet00.png'), '...')

def trim(im):
    import numpy as np
    a = np.asarray(im.convert('L')).astype(float); cm, rm = a.mean(axis=0), a.mean(axis=1)
    bad = lambda v: v < 25 or v > 249                   # black reader margins, white page margins
    l, r, t, b = 0, a.shape[1], 0, a.shape[0]
    while l < r - 50 and bad(cm[l]): l += 1
    while r > l + 50 and bad(cm[r - 1]): r -= 1
    while t < b - 50 and rm[t] < 25: t += 1
    while b > t + 50 and rm[b - 1] < 25: b -= 1
    return im.crop((l, t, r, b))

def frame(im, W, H, bg='white'):
    from PIL import Image, ImageFilter, ImageEnhance
    f = min(W / im.width, H / im.height)
    fg = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
    if bg == 'white':     # plain page white, like the PDF: no blurred copy behind the panel
        bgi = Image.new('RGB', (W, H), (255, 255, 255))
    else:
        s = max(W / im.width, H / im.height)
        bgi = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
        bgi = bgi.crop(((bgi.width - W) // 2, (bgi.height - H) // 2, (bgi.width - W) // 2 + W, (bgi.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(38))
        bgi = ImageEnhance.Brightness(bgi).enhance(0.42)
    ox, oy = (W - fg.width) // 2, (H - fg.height) // 2; bgi.paste(fg, (ox, oy)); return bgi, (ox, oy, fg.width, fg.height)

def cmd_compose(a):
    need_pil()
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    W, P = a.workdir, a.project.rstrip('/')
    cj = os.path.join(P, 'config.json'); conf = json.load(open(cj)) if os.path.exists(cj) else {}
    cz = (conf.get('camera') or {}).get('zoom') or [1.2, 1.9]; cc = conf.get('compose') or {}
    if a.zmin is None: a.zmin = cc.get('zmin', cz[0])
    if a.zmax is None: a.zmax = cc.get('zmax', cz[1])
    if a.bg is None: a.bg = cc.get('bg', 'white')
    panels = json.load(open(os.path.join(W, 'panels.json')))
    plan = json.load(open(a.plan))
    lines = dict(plan.get('lines') or {})
    hook = plan.get('hook')      # {"line": "teaser text", "panels": [[60, .5, .35], ...]}: shown first as line 00, then the story restarts at line 01
    if hook:
        lines['00'] = hook['panels']
        nt = os.path.join(P, 'narration.txt'); t = open(nt, encoding='utf-8').read()
        if not t.startswith('00|'): open(nt, 'w', encoding='utf-8').write('00|' + hook['line'].strip() + '\n' + t)
    lines = lines or None
    # shot entry: n | [n, fx, fy] (focus point) | [n, x0, y0, x1, y1] (the SUBJECT box, a face or a whole character, as fractions of the panel; compose picks the zoom that keeps the whole box inside the view)
    def norm(e):
        if not isinstance(e, list): return (e, None, None, None)
        if len(e) == 3: return (e[0], e[1], e[2], None)
        if len(e) >= 5: return (e[0], (e[1] + e[3]) / 2, (e[2] + e[4]) / 2, e[1:5])
        sys.exit('bad plan entry %r' % (e,))
    order = [(ln, *norm(p)) for ln in sorted(lines) for p in lines[ln]] if lines else [(None, *norm(p)) for p in plan['scenes']]
    bad = [p for _, p, _, _, _ in order if not 0 <= p < len(panels)]
    if bad: sys.exit('panel numbers out of range (0..%d): %s' % (len(panels) - 1, bad))
    # art-only rule: panels the catalog marks art=false (text only, speech bubble only, sound word only, empty) are never used
    cat_path = os.path.join(W, 'catalog.json')
    if os.path.exists(cat_path):
        cat = json.load(open(cat_path)).get('panels', {})
        noart = sorted({p for _, p, _, _, _ in order if cat.get(str(p), {}).get('art') is False})
        if noart: sys.exit('these panels are text-only / no picture (catalog art=false): %s' % noart)
        nobox = sorted({p for _, p, _, _, b in order if b is None and p < len(panels)})
        if nobox and a.strict: sys.exit('shots without a subject box: %s' % nobox)
    fw, fh = (int(x) for x in a.size.split('x'))
    out = os.path.join(P, 'gen_' + a.style); os.makedirs(out, exist_ok=True)
    for old in glob.glob(os.path.join(out, 's*.png')): os.remove(old)
    cache, foci = {}, []
    zooms = []
    for n, (ln, pi, px, py, box) in enumerate(order, 1):
        p = panels[pi]
        if p['strip'] not in cache: cache[p['strip']] = Image.open(os.path.join(W, p['strip'])).convert('RGB')
        img, (ox, oy, pw, ph) = frame(trim(cache[p['strip']].crop((p['x0'], p['y0'], p['x1'], p['y1']))), fw, fh, a.bg)
        img.save(os.path.join(out, 's%02d.png' % n))
        foci.append(None if px is None else [round((ox + px * pw) / fw, 3), round((oy + py * ph) / fh, 3)])
        zooms.append(None if box else a.zmin)
        if box:      # largest zoom (<= zmax) at which the whole subject box stays inside the view, with a margin, after the engine clamps the view to the frame
            bx0, by0, bx1, by1 = (ox + box[0] * pw) / fw, (oy + box[1] * ph) / fh, (ox + box[2] * pw) / fw, (oy + box[3] * ph) / fh
            fcx, fcy = foci[-1]; z = a.zmax
            while z > 1.0:
                vw = 1 / z; cx = min(max(fcx, vw / 2), 1 - vw / 2); cy = min(max(fcy, vw / 2), 1 - vw / 2)
                m = .05 * vw
                if cx - vw / 2 <= bx0 - m + 1e-9 and cx + vw / 2 >= bx1 + m - 1e-9 and cy - vw / 2 <= by0 - m + 1e-9 and cy + vw / 2 >= by1 + m - 1e-9: break
                z -= .02
            zooms[-1] = round(max(z, a.zmin), 2)
    open(os.path.join(out, 'DONE'), 'w').write('1')
    print(len(order), 'frames ->', out)
    if lines and not a.no_spec:
        rows = [l.split('|', 1) for l in open(os.path.join(P, 'narration.txt'), encoding='utf-8').read().strip().split('\n') if '|' in l]
        wc = {i.strip(): len(t.split()) for i, t in rows}
        beats, n = [], 0
        for ln in sorted(lines):
            if ln not in wc: sys.exit('plan line %s is not in narration.txt' % ln)
            k = len(lines[ln]); cuts = [round(wc[ln] * j / k) for j in range(k + 1)]
            for j in range(k):
                n += 1; b = {'line': ln, 'w': [cuts[j], cuts[j + 1]], 'scene': n, 'f2': [0.5, [0.35, 0.6, 0.45][n % 3]]}
                if foci[n - 1]: b['focus'] = foci[n - 1]
                if zooms[n - 1] is not None: b['zoom'] = zooms[n - 1]
                if hook and ln == '01' and j == 0: b['reset'] = True      # the story restarts here: the engine flashes the cut
                beats.append(b)
        missing = sorted(set(wc) - set(lines))
        if missing: print('warning: narration lines with no panels:', missing)
        json.dump({'beats': beats}, open(os.path.join(P, 'beats.spec.json'), 'w'), indent=0)
        print(len(beats), 'beats -> beats.spec.json (add "sfx" and "hud" to beats by hand; the last beat is the end card)')

def cmd_preview(a):
    """Contact sheets of what the camera ends on in every shot (the zoomed view at the end of the push-in), numbered by scene, so zoom mistakes show before a render."""
    need_pil()
    from PIL import Image, ImageDraw
    P = a.project.rstrip('/'); spec = json.load(open(os.path.join(P, 'beats.spec.json')))['beats']
    TW, TH, COLS, PER = 216, 384, 10, 30
    for s0 in range(0, len(spec), PER):
        chunk = spec[s0:s0 + PER]; rows = (len(chunk) + COLS - 1) // COLS
        sheet = Image.new('RGB', (COLS * (TW + 4), rows * (TH + 22)), (25, 25, 25)); d = ImageDraw.Draw(sheet)
        for k, b in enumerate(chunk):
            im = Image.open(os.path.join(P, 'gen_panels', 's%02d.png' % b['scene'])).convert('RGB'); w, h = im.size
            z = b.get('zoom') or 1.0; fx, fy = b.get('focus') or [.5, .5]; vw, vh = w / z, h / z
            cx = min(max(fx * w, vw / 2), w - vw / 2); cy = min(max(fy * h, vh / 2), h - vh / 2)
            t = im.crop((int(cx - vw / 2), int(cy - vh / 2), int(cx + vw / 2), int(cy + vh / 2))).resize((TW, TH))
            x, y = (k % COLS) * (TW + 4), (k // COLS) * (TH + 22) + 18
            sheet.paste(t, (x, y)); d.text((x + 2, y - 16), 's%02d L%s z%.2f' % (b['scene'], b['line'], z), fill=(255, 255, 0))
        out = os.path.join(P, 'zoomsheet%d.png' % (s0 // PER)); sheet.save(out); print(out)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    e = sp.add_parser('extract'); e.add_argument('src'); e.add_argument('workdir'); e.set_defaults(fn=cmd_extract)
    d = sp.add_parser('detect'); d.add_argument('workdir'); d.set_defaults(fn=cmd_detect)
    c = sp.add_parser('compose'); c.add_argument('workdir'); c.add_argument('project'); c.add_argument('--plan', required=True)
    c.add_argument('--style', default='panels'); c.add_argument('--size', default='1080x1920'); c.add_argument('--no-spec', action='store_true'); c.add_argument('--zmax', type=float, default=None, help='largest push-in zoom of a shot (default: camera zoom max from config.json, else 1.9)'); c.add_argument('--bg', choices=['white', 'blur'], default=None, help='behind the panel: plain white (default, like the PDF) or a blurred dark copy'); c.add_argument('--zmin', type=float, default=None, help='smallest zoom of any shot, every shot moves (default: camera zoom min from config.json, else 1.2)'); c.add_argument('--strict', action='store_true', help='refuse shots without a subject box'); c.set_defaults(fn=cmd_compose)
    v = sp.add_parser('preview'); v.add_argument('project'); v.set_defaults(fn=cmd_preview)
    a = ap.parse_args(); a.fn(a)

if __name__ == '__main__':
    main()
