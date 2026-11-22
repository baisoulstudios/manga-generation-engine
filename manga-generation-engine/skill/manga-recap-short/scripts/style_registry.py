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

The engine folder is found from this file's location (when run inside the repo) or from $MANGA_ENGINE_DIR.
Reference images must be original art you generated (never frames of someone else's show). Prompts describe a look; they never name a show, character or costume."""
import sys, os, json, re, argparse, subprocess, shutil, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
NOTEXT = "Absolutely no text, no letters, no words, no speech bubbles, no sound effects, no watermark, no logo, no panel borders."

def find_engine():
    cands = [os.environ.get('MANGA_ENGINE_DIR'), os.path.abspath(os.path.join(HERE, '..', '..', '..'))]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'registry', 'styles.json')): return c
    sys.exit('manga-engine folder not found. Run this from a clone of the repo, or export MANGA_ENGINE_DIR=/path/to/manga-generation-engine')
E = find_engine()
REG = os.path.join(E, 'registry', 'styles.json'); IMGS = os.path.join(E, 'registry', 'images')
SKILL_STYLES = os.path.join(E, 'skill', 'manga-recap-short', 'scripts', 'styles.json')
SITE_DATA = os.path.join(E, 'site', 'data', 'styles.json'); SITE_IMG = os.path.join(E, 'site', 'img')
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

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('key', nargs='?')
    for a in ('title', 'desc', 'prompt', 'prompt_file', 'frames', 'image', 'notes', 'status'): ap.add_argument('--' + a.replace('_', '-'), dest=a)
    ap.add_argument('-m', dest='m')
    ap.add_argument('--install', nargs='?', const='', default=None); ap.add_argument('--yes', action='store_true')
    a = ap.parse_args()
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
