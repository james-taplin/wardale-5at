"""Rasterise the layout-1 material classes (measured Blender material slots) per atlas.

Writes textures/uv_layout2/materials_uv1_<atlas>.png (uint8 class index, 0 = unknown)
and materials_legend.json. Unity-authored geometry is not in these measurements; the
authoring step classifies those texels from the layout-1 base colours instead.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'textures/uv_layout2'
SIZE = 4096
SS = 2   # stored at 8192 so new-layout texels can be anti-aliased by sub-sampling

ext = json.loads((ROOT / 'renders/exterior_liveries_v2/measured_geometry.json').read_text())
cab = json.loads((ROOT / 'renders/cab_materials_v2/measured_geometry.json').read_text())
tris = ext['triangles'] + cab['triangles']
names = sorted({t['material'] for t in tris})
legend = {n: i + 1 for i, n in enumerate(names)}
for atlas in ('engine', 'tender', 'cab'):
    im = Image.new('L', (SIZE * SS, SIZE * SS)); dr = ImageDraw.Draw(im)
    # Big surfaces first, so small fittings drawn later win shared edge texels.
    sel = [t for t in tris if t['atlas'] == atlas]
    for t in sel:
        dr.polygon([(u * SIZE * SS, (1 - v) * SIZE * SS) for u, v in t['uv']], fill=legend[t['material']])
    out = np.asarray(im)
    Image.fromarray(out.astype(np.uint8)).save(OUT / f'materials_uv1_{atlas}.png')
    print(atlas, 'labelled texels', int((out > 0).sum()), flush=True)
(OUT / 'materials_legend.json').write_text(json.dumps(legend, indent=1))
