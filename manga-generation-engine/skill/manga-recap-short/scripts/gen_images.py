"""Generate one image per scene in one or more art styles, from scratch (text-to-image) with locked character descriptions.
usage: <mflux python> gen_images.py <project dir>
env:   STYLES=dark,slayer   styles to make (keys of scripts/styles.json, or of <project>/styles.json which overrides it)
       ONLY=5,30            regenerate just these scenes (existing files for them are replaced)
Reads  <project>/scenes.json  {"characters": {"PEP": "Pepper, a young witch with ..."}, "scenes": {"1": "{PEP} asleep on a bed ..."}, "used": [1,2,...]}
       {KEY} inside a scene is replaced by that character's full description, every time: this is what keeps a character the same in every picture.
Writes <project>/gen_<style>/sNN.png (640x1136, 9 steps, seed 700+scene) and a DONE file when the style is complete.
One image takes about 25 s on an idle Apple-silicon Mac (more than 80 s when the machine is busy). The GPU makes one image at a time: running styles in parallel does not help."""
import os, sys, json, time
D = sys.argv[1].rstrip('/') + '/'
SK = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(D + 'scenes.json')); styles = json.load(open(SK + '/styles.json'))
if os.path.exists(D + 'styles.json'): styles.update(json.load(open(D + 'styles.json')))
chars = S['characters']
def prompt(n):
    t = S['scenes'][str(n)]
    for k, v in chars.items(): t = t.replace('{' + k + '}', v)
    return t
only = {int(x) for x in os.environ.get('ONLY', '').split(',') if x}
from mflux.models.z_image.variants.z_image import ZImage
from mflux.models.common.resolution.config_resolution import ConfigResolution
REPO = 'mflux-community/z-image-turbo-mflux-q4'
cfg = ConfigResolution.resolve_restricted('z-image-turbo', 'z-image-turbo', model_path=REPO, base_model='z-image-turbo')
m = ZImage(model_config=cfg, quantize=None, model_path=REPO)
for name in os.environ.get('STYLES', 'dark').split(','):
    d = f'{D}gen_{name}'; os.makedirs(d, exist_ok=True)
    for n in S['used']:
        out = f'{d}/s{n:02d}.png'
        if only and n not in only: continue
        if os.path.exists(out) and not only: continue
        t = time.time()
        if os.path.exists(out): os.remove(out)   # mflux never overwrites: it would save s03_1.png instead
        m.generate_image(prompt=prompt(n) + ' ' + styles[name], seed=700 + n, num_inference_steps=9, width=640, height=1136).save(out)
        print(name, 'scene', n, round(time.time() - t), 's', flush=True)
    open(f'{d}/DONE', 'w').write('1'); print('STYLE_DONE', name, flush=True)
print('ALL_DONE', flush=True)
