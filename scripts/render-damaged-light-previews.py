#!/usr/bin/env python3
"""Card thumbnails for the « Endommagé » (damaged-light) models, rendered from their own GLB.

The Store never shows the intact model's picture as the damaged one, so these cards had no thumbnail (violet hexagon).
This renders each damaged-light GLB with the Engine's browserless renderer (flat shading, isometric 45°/30°, thin outline)
on the same grey gradient as the intact previews, 256 px, next to them: <collection>/previews/<slug>-damaged-light.png,
and sets `thumbnailUrl` on the record in assets/free/warlike-originals/models.json. Idempotent.

  python3 scripts/render-damaged-light-previews.py ../WarLike-Engine [--only id,id]
"""
import importlib.util, json, os, sys
import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor

STORE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MANIFEST = os.path.join(STORE, 'assets/free/warlike-originals/models.json')
TOP, BOTTOM = (202, 208, 215), (158, 164, 171)  # background of the existing intact previews

def load_renderer(engine):
    path = os.path.join(engine, 'scripts/assets/render-warlike-sprites.py')
    spec = importlib.util.spec_from_file_location('render_warlike_sprites', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def gradient(size=256):
    t = np.linspace(0, 1, size)[:, None, None]
    column = np.array(TOP)[None, None, :] * (1 - t) + np.array(BOTTOM)[None, None, :] * t
    return Image.fromarray(np.repeat(column, size, axis=1).astype(np.uint8), 'RGB').convert('RGBA')

def render_one(job):
    engine, glb, out = job
    rws = load_renderer(engine)
    image, _ = rws.render(rws.read_glb(glb), 45, 30, 256, margin=0.3)
    background = gradient(); background.alpha_composite(image)
    tmp = out + '.tmp'
    background.convert('RGB').save(tmp, format='PNG'); os.replace(tmp, out)
    return out

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    engine = os.path.abspath(args[0] if args else '../WarLike-Engine')
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    if not os.path.exists(os.path.join(engine, 'scripts/assets/render-warlike-sprites.py')):
        raise SystemExit('Engine renderer not found in ' + engine)
    with open(MANIFEST, encoding='utf-8') as f:
        models = json.load(f)
    jobs, targets = [], {}
    for model in models:
        if model.get('assetState') != 'damagedLight' or (only and model['id'] not in only):
            continue
        url = model['url']; folder = os.path.dirname(os.path.dirname(url))  # <collection>/damaged-light/<slug>.glb
        slug = os.path.basename(url)[:-4]
        out_rel = folder + '/previews/' + slug + '-damaged-light.png'
        out = os.path.join(STORE, out_rel[2:])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        jobs.append((engine, os.path.join(STORE, url[2:]), out)); targets[model['id']] = out_rel
    with ProcessPoolExecutor() as pool:
        for done in pool.map(render_one, jobs):
            pass
    changed = 0
    for model in models:
        rel = targets.get(model['id'])
        if rel and model.get('thumbnailUrl') != rel:
            model['thumbnailUrl'] = rel; changed += 1
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(models, f, indent=2, ensure_ascii=False); f.write('\n')
    print(len(jobs), 'previews rendered,', changed, 'records updated')

if __name__ == '__main__':
    main()
