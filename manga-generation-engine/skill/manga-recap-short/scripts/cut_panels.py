#!/usr/bin/env python3
"""Route B: use your own pages instead of generated art.  Cuts panels out of a PDF or long-strip images and turns them into the
9:16 frames the recap pipeline expects (gen_<style>/sNN.png), and writes the beat sheet from a plan.

ONLY for pages the user has the right to use (their own work, a licence, or an open licence such as CC BY). The skill asks first;
see SKILL.md, "Step 0".  Needs: pdfimages/pdftoppm (poppler) for PDFs, and python with Pillow + numpy (the library venv has both: $PY).

usage
  cut_panels.py extract <pdf | folder of images> <workdir>      pull the page images out (long webtoon strips stay one image)
  cut_panels.py detect  <workdir>                               find every panel; writes panels.json, panels/pNNN.jpg and numbered contact sheets psheetNN.png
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

def frame(im, W, H):
    from PIL import Image, ImageFilter, ImageEnhance
    s = max(W / im.width, H / im.height)
    bg = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(38))
    bg = ImageEnhance.Brightness(bg).enhance(0.42)
    f = min(W / im.width, H / im.height)
    fg = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2)); return bg

def cmd_compose(a):
    need_pil()
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    W, P = a.workdir, a.project.rstrip('/')
    panels = json.load(open(os.path.join(W, 'panels.json')))
    plan = json.load(open(a.plan))
    lines = plan.get('lines')
    order = [(ln, p) for ln in sorted(lines) for p in lines[ln]] if lines else [(None, p) for p in plan['scenes']]
    bad = [p for _, p in order if not 0 <= p < len(panels)]
    if bad: sys.exit('panel numbers out of range (0..%d): %s' % (len(panels) - 1, bad))
    fw, fh = (int(x) for x in a.size.split('x'))
    out = os.path.join(P, 'gen_' + a.style); os.makedirs(out, exist_ok=True)
    for old in glob.glob(os.path.join(out, 's*.png')): os.remove(old)
    cache = {}
    for n, (ln, pi) in enumerate(order, 1):
        p = panels[pi]
        if p['strip'] not in cache: cache[p['strip']] = Image.open(os.path.join(W, p['strip'])).convert('RGB')
        frame(trim(cache[p['strip']].crop((p['x0'], p['y0'], p['x1'], p['y1']))), fw, fh).save(os.path.join(out, 's%02d.png' % n))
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
                n += 1; beats.append({'line': ln, 'w': [cuts[j], cuts[j + 1]], 'scene': n, 'f2': [0.5, [0.35, 0.6, 0.45][n % 3]]})
        missing = sorted(set(wc) - set(lines))
        if missing: print('warning: narration lines with no panels:', missing)
        json.dump({'beats': beats}, open(os.path.join(P, 'beats.spec.json'), 'w'), indent=0)
        print(len(beats), 'beats -> beats.spec.json (add "sfx" and "hud" to beats by hand; the last beat is the end card)')

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    e = sp.add_parser('extract'); e.add_argument('src'); e.add_argument('workdir'); e.set_defaults(fn=cmd_extract)
    d = sp.add_parser('detect'); d.add_argument('workdir'); d.set_defaults(fn=cmd_detect)
    c = sp.add_parser('compose'); c.add_argument('workdir'); c.add_argument('project'); c.add_argument('--plan', required=True)
    c.add_argument('--style', default='panels'); c.add_argument('--size', default='1080x1920'); c.add_argument('--no-spec', action='store_true'); c.set_defaults(fn=cmd_compose)
    a = ap.parse_args(); a.fn(a)

if __name__ == '__main__':
    main()
