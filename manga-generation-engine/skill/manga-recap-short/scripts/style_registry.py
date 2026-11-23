#!/usr/bin/env python3
"""One registry drives both the skill's art styles and the website.

Source of truth:  <engine>/registry/styles.json  (+ registry/images/<key>.jpg reference sheets)
Derived by `sync`: skill/manga-recap-short/scripts/styles.json   (key -> prompt, what gen_images.py reads)
                   README.md styles table and REQUIREMENTS.md models table (between the <!-- X:START/END --> markers)
                   site/data/styles.json + site/img/*             (what the GitHub Pages site renders)

usage:
  style_registry.py list
  style_registry.py add    <key> --title T --desc D (--prompt P | --prompt-file F) [--frames a.png,b.png,c.png,d.png | --image sheet.jpg] [--notes N] [--status stable|experimental]
  style_registry.py update <key> [same flags, only what changed]
  style_registry.py sync [--install [PATH]]   regenerate derived files; --install also updates the installed skill (default ~/.claude/skills/manga-recap-short)
  style_registry.py check                      exit 1 if derived files are out of date (CI)
  style_registry.py publish -m "message" --yes git add / commit / push the engine repo (ask the user before running this)
  style_registry.py demo <key> <video> [--start 10] [--len 8]   attach a short demo clip (and poster) to a style, route or presentation mode
  style_registry.py preview [keys...] [--dir DIR]   fetch the reference sheet and demo clip of each key (all when none given) into DIR and print their paths,
                                                    so the skill can send them to the user to choose. Works without a clone: it downloads from the gallery site.
  style_registry.py gallery                    print the gallery URL to send the user

Keys: art styles (bright, dark, ...), routes (generate, own-pages) and presentation modes (plain, kana, cards). Routes and modes live in registry/presentations.json.

The engine folder is found from this file's location (when run inside the repo) or from $MANGA_ENGINE_DIR.
Reference images must be original art you generated (never frames of someone else's show). Prompts describe a look; they never name a show, character or costume."""
import sys, os, json, re, argparse, subprocess, shutil, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
NOTEXT = "Absolutely no text, no letters, no words, no speech bubbles, no sound effects, no watermark, no logo, no panel borders."

SITE_URL = os.environ.get('MANGA_SITE_URL', 'https://baisoulstudios.github.io/manga-generation-engine/')
def find_engine():
    cands = [os.environ.get('MANGA_ENGINE_DIR'), os.path.abspath(os.path.join(HERE, '..', '..', '..'))]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'registry', 'styles.json')): return c
    return None
E = find_engine()     # None when only the skill is installed (no clone): then only preview and gallery work, from the website
if E:
    REG = os.path.join(E, 'registry', 'styles.json'); IMGS = os.path.join(E, 'registry', 'images'); DEMOS = os.path.join(E, 'registry', 'demos')
    PRES = os.path.join(E, 'registry', 'presentations.json')
    SKILL_STYLES = os.path.join(E, 'skill', 'manga-recap-short', 'scripts', 'styles.json')
    SITE_DATA = os.path.join(E, 'site', 'data', 'styles.json'); SITE_IMG = os.path.join(E, 'site', 'img'); SITE_DEMO = os.path.join(E, 'site', 'demo')
    SITE_PRES = os.path.join(E, 'site', 'data', 'presentations.json')
    MODELS = os.path.join(E, 'registry', 'models.json'); SITE_MODELS = os.path.join(E, 'site', 'data', 'models.json')
DOCS = {'README.md': ('STYLES', 'styles'), 'REQUIREMENTS.md': ('MODELS', 'models')}   # files whose marked block is generated

def load(): return json.load(open(REG, encoding='utf-8'))
def save(d): json.dump(d, open(REG, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); open(REG, 'a').write('\n')
def today(): return datetime.date.today().isoformat()

def derived():
    d = load(); s = d['styles']
    skill = json.dumps({x['key']: x['prompt'] for x in s}, indent=1, ensure_ascii=False) + '\n'
    site = json.dumps({'updated': max([x['updated'] for x in s] or [today()]), 'styles': s}, indent=1, ensure_ascii=False) + '\n'
    return skill, site

def block(kind):
    if kind == 'styles':
        r = ['| Key | Style | Status | Updated |', '|---|---|---|---|'] + [f"| `{x['key']}` | {x['title']}: {x['desc']} | {x['status']} | {x['updated']} |" for x in load()['styles']]
    else:
        r = ['| Role | Model | Where | Licence | Settings |', '|---|---|---|---|---|'] + [f"| {m['role']} | [{m['name']}]({m['link']}) | {m['via']}; `{m['id']}` | {m['license']} | {m['settings']} |" for m in json.load(open(MODELS, encoding='utf-8'))['models']]
    return '\n'.join(r)

def docs():
    out = {}
    for f, (tag, kind) in DOCS.items():
        p = os.path.join(E, f)
        if not os.path.exists(p): continue
        t = open(p, encoding='utf-8').read(); a, b = f'<!-- {tag}:START -->', f'<!-- {tag}:END -->'
        if a in t and b in t: out[p] = t[:t.index(a) + len(a)] + '\n' + block(kind) + '\n' + t[t.index(b):]
    return out

def sync(install=None):
    skill, site = derived()
    open(SKILL_STYLES, 'w', encoding='utf-8').write(skill); open(SITE_DATA, 'w', encoding='utf-8').write(site)
    os.makedirs(SITE_IMG, exist_ok=True)
    for f in os.listdir(IMGS):
        if f.lower().endswith(('.jpg', '.png')): shutil.copy2(os.path.join(IMGS, f), os.path.join(SITE_IMG, f))
    shutil.copy2(MODELS, SITE_MODELS)
    if os.path.exists(PRES): shutil.copy2(PRES, SITE_PRES)
    if os.path.isdir(DEMOS):
        os.makedirs(SITE_DEMO, exist_ok=True)
        for f in os.listdir(DEMOS):
            if f.lower().endswith('.mp4'): shutil.copy2(os.path.join(DEMOS, f), os.path.join(SITE_DEMO, f))
    for p, t in docs().items(): open(p, 'w', encoding='utf-8').write(t)
    print('synced', len(load()['styles']), 'styles: skill styles.json, site/data/styles.json, site/img')
    if install is not None:
        dest = install or os.path.expanduser('~/.claude/skills/manga-recap-short')
        p = os.path.join(dest, 'scripts', 'styles.json')
        if os.path.isdir(os.path.dirname(p)): open(p, 'w', encoding='utf-8').write(skill); print('installed ->', p)
        else: print('installed skill not found at', dest)

def check():
    skill, site = derived(); bad = []
    if not os.path.exists(SKILL_STYLES) or open(SKILL_STYLES, encoding='utf-8').read() != skill: bad.append('skill styles.json')
    if not os.path.exists(SITE_DATA) or open(SITE_DATA, encoding='utf-8').read() != site: bad.append('site/data/styles.json')
    if not os.path.exists(SITE_MODELS) or open(SITE_MODELS, encoding='utf-8').read() != open(MODELS, encoding='utf-8').read(): bad.append('site/data/models.json')
    if os.path.exists(PRES) and (not os.path.exists(SITE_PRES) or open(SITE_PRES, encoding='utf-8').read() != open(PRES, encoding='utf-8').read()): bad.append('site/data/presentations.json')
    entries = list(load()['styles']) + (list(json.load(open(PRES, encoding='utf-8'))['routes']) + list(json.load(open(PRES, encoding='utf-8'))['presentations']) if os.path.exists(PRES) else [])
    for x in entries:
        for f in [x.get('demo')]:
            if f and not os.path.exists(os.path.join(SITE_DEMO, os.path.basename(f))): bad.append('demo not copied to site: ' + f)
    for p, t in docs().items():
        if open(p, encoding='utf-8').read() != t: bad.append(os.path.basename(p) + ' table')
    for x in load()['styles']:
        if not os.path.exists(os.path.join(IMGS, os.path.basename(x['image']))): bad.append('missing image ' + x['image'])
        elif not os.path.exists(os.path.join(SITE_IMG, os.path.basename(x['image']))): bad.append('site image not copied ' + x['image'])
        if 'no text' not in x['prompt'].lower(): bad.append(x['key'] + ' prompt lacks the no-text clause')
    if bad: print('OUT OF SYNC:', ', '.join(bad), '\nrun: style_registry.py sync'); sys.exit(1)
    print('in sync')

def make_sheet(key, frames):
    fs = [f.strip() for f in frames.split(',') if f.strip()]
    if not 1 <= len(fs) <= 6: sys.exit('--frames takes 1-6 image files')
    for f in fs:
        if not os.path.isfile(f): sys.exit('no such file: ' + f)
    out = os.path.join(IMGS, key + '.jpg'); os.makedirs(IMGS, exist_ok=True)
    cmd = ['ffmpeg', '-v', 'error', '-y']; [cmd.extend(['-i', f]) for f in fs]
    chain = ''.join(f'[{i}]scale=240:-2[v{i}];' for i in range(len(fs))) + ''.join(f'[v{i}]' for i in range(len(fs))) + (f'hstack=inputs={len(fs)}' if len(fs) > 1 else 'null')
    subprocess.check_call(cmd + ['-filter_complex', chain, '-frames:v', '1', '-q:v', '5', out]); return os.path.basename(out)

def entries_local():
    pres = json.load(open(PRES, encoding='utf-8')) if os.path.exists(PRES) else {'routes': [], 'presentations': []}
    return load()['styles'], pres

def cmd_demo(key, video, start, length):
    if not os.path.isfile(video): sys.exit('no such file: ' + video)
    os.makedirs(DEMOS, exist_ok=True); os.makedirs(IMGS, exist_ok=True)
    out = os.path.join(DEMOS, key + '.mp4'); poster = os.path.join(IMGS, key + '-poster.jpg')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(length), '-i', video, '-vf', 'scale=360:-2', '-c:v', 'libx264', '-crf', '31', '-preset', 'slow',
                           '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', out])
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(start + length / 2), '-i', video, '-frames:v', '1', '-vf', 'scale=360:-2', '-q:v', '6', poster])
    styles, pres = entries_local(); hit = False
    for lst, store in ((styles, None), (pres['routes'], 'routes'), (pres['presentations'], 'presentations')):
        for x in lst:
            if x['key'] == key: x['demo'] = 'demo/' + key + '.mp4'; x['poster'] = 'img/' + key + '-poster.jpg'; x['updated'] = today(); hit = True
    if not hit: sys.exit(key + ' is not a style, route or presentation key')
    d = load(); d['styles'] = styles; save(d)
    json.dump(pres, open(PRES, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); open(PRES, 'a').write('\n')
    print('demo clip %.1f MB, poster ok' % (os.path.getsize(out) / 1e6)); sync(None)

def fetch(url, dest):
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'manga-recap-short'}), timeout=60) as r: open(dest, 'wb').write(r.read())

def cmd_preview(keys, outdir):
    os.makedirs(outdir, exist_ok=True)
    if E: styles, pres = entries_local()
    else:
        import urllib.request
        get = lambda p: json.load(urllib.request.urlopen(urllib.request.Request(SITE_URL + p, headers={'User-Agent': 'manga-recap-short'}), timeout=60))
        styles, pres = get('data/styles.json')['styles'], get('data/presentations.json')
    allx = [('route', x) for x in pres['routes']] + [('look', x) for x in styles] + [('presentation', x) for x in pres['presentations']]
    chosen = [(k, x) for k, x in allx if not keys or x['key'] in keys]
    if keys and len(chosen) != len(set(keys)): print('unknown keys:', sorted(set(keys) - {x['key'] for _, x in chosen}), file=sys.stderr)
    for kind, x in chosen:
        paths = []
        for f in (x.get('image') or x.get('poster'), x.get('demo')):
            if not f: paths.append('-'); continue
            dest = os.path.join(outdir, os.path.basename(f))
            if E and os.path.exists(os.path.join(E, 'site', f)): shutil.copy2(os.path.join(E, 'site', f), dest)
            else: fetch(SITE_URL + f, dest)
            paths.append(dest)
        print(f"{kind}\t{x['key']}\t{x['title']}\t{paths[0]}\t{paths[1]}")
    print('gallery:', SITE_URL, file=sys.stderr)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('key', nargs='?')
    for a in ('title', 'desc', 'prompt', 'prompt_file', 'frames', 'image', 'notes', 'status'): ap.add_argument('--' + a.replace('_', '-'), dest=a)
    ap.add_argument('-m', dest='m')
    ap.add_argument('--install', nargs='?', const='', default=None); ap.add_argument('--yes', action='store_true')
    ap.add_argument('--start', type=float, default=10); ap.add_argument('--len', dest='length', type=float, default=8); ap.add_argument('--dir', default=None)
    ap.add_argument('rest', nargs='*')
    a, extra = ap.parse_known_args()
    if a.cmd == 'gallery': print(SITE_URL); return
    if a.cmd == 'preview':
        import tempfile
        cmd_preview(([a.key] if a.key else []) + a.rest + [e for e in extra if not e.startswith('-')], a.dir or tempfile.mkdtemp(prefix='manga-preview-')); return
    if not E: sys.exit('manga-engine folder not found. Run this from a clone of the repo, or export MANGA_ENGINE_DIR=/path/to/manga-generation-engine (only preview and gallery work without it)')
    if a.cmd == 'demo':
        if not a.key or not a.rest: sys.exit('usage: demo <key> <video> [--start S] [--len L]')
        cmd_demo(a.key, a.rest[0], a.start, a.length); return
    if a.cmd == 'list':
        for x in load()['styles']: print(f"{x['key']:8} {x['status']:12} {x['updated']}  {x['title']}")
    elif a.cmd in ('add', 'update'):
        if not a.key or not re.fullmatch(r'[a-z0-9_-]+', a.key): sys.exit('key must be lowercase letters, digits, - or _')
        d = load(); cur = next((x for x in d['styles'] if x['key'] == a.key), None)
        if a.cmd == 'add' and cur: sys.exit(a.key + ' exists: use update')
        if a.cmd == 'update' and not cur: sys.exit(a.key + ' not found: use add')
        new = dict(cur or {'key': a.key, 'status': 'experimental', 'notes': '', 'added': today()})
        pr = open(a.prompt_file, encoding='utf-8').read().strip() if a.prompt_file else a.prompt
        if pr:
            if 'no text' not in pr.lower(): pr = pr.rstrip() + ' ' + NOTEXT
            new['prompt'] = pr
        for k in ('title', 'desc', 'notes', 'status'):
            if getattr(a, k) is not None: new[k] = getattr(a, k)
        if a.frames: new['image'] = 'img/' + make_sheet(a.key, a.frames)
        elif a.image:
            ext = os.path.splitext(a.image)[1].lower(); shutil.copy2(a.image, os.path.join(IMGS, a.key + ext)); new['image'] = 'img/' + a.key + ext
        for k in ('title', 'desc', 'prompt', 'image'):
            if not new.get(k): sys.exit(f'{k} is required (add --{k.replace("_", "-")} or --frames)')
        new['updated'] = today()
        if cur: d['styles'][d['styles'].index(cur)] = new
        else: d['styles'].append(new)
        save(d); sync(a.install); print(a.cmd, 'ok:', a.key)
    elif a.cmd == 'sync': sync(a.install)
    elif a.cmd == 'check': check()
    elif a.cmd == 'publish':
        try: repo = subprocess.check_output(['git', '-C', E, 'rev-parse', '--show-toplevel'], text=True, stderr=subprocess.DEVNULL).strip()
        except subprocess.CalledProcessError: sys.exit('the engine folder is not inside a git clone: clone the repo and run publish there')
        if not a.m: sys.exit('-m "message" required')
        check()
        subprocess.call(['git', '-C', repo, 'status', '--short'])
        if not a.yes: sys.exit('dry run: add --yes to commit and push (only after the user has agreed)')
        subprocess.check_call(['git', '-C', repo, 'add', '-A']); subprocess.check_call(['git', '-C', repo, 'commit', '-m', a.m]); subprocess.check_call(['git', '-C', repo, 'push'])
    else: sys.exit(__doc__)
main()
