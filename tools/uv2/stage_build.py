"""Stage UV layout 2 textures into the repo and the PROTO 5AT Unity project for 0.2.12.

Built-in themes (2K, 0.9): DVRT New = original clean blue and DVRT = original dirty black,
both remapped from layout 1 (remap_builtin.py); cab = the ORIGINAL cab remapped, 2K.
The new shared cab lives only in the optional 4K pack.
The 4K Wardale liveries are the optional Skin Manager pack. Layout-1 originals stay in
reference/uv2_before_0212.
"""
import shutil, sys, json
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbuf

ROOT = gbuf.ROOT
SK = ROOT / 'textures/uv_layout2/builtin_2k'
TEX = ROOT / 'textures'
ASSETS = ROOT / 'PROTO 5AT/Assets/5AT'
CH = ('albedo', 'metallic', 'normal')


def copy(src, *dests):
    for d in dests:
        d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, d)


for atlas, skin in (('engine', 'DVRTNew'), ('tender', 'DVRTNew'), ('cab', 'DVRTNew')):
    for ch in CH:
        f = SK / skin / f'5AT_{atlas}_{ch}.png'
        copy(f, TEX / f.name, ASSETS / 'Textures' / f.name)
        if atlas != 'cab': copy(f, TEX / 'base_liveries/WardaleNew' / f.name)
for atlas in ('engine', 'tender'):
    for ch in CH:
        f = SK / 'DVRT' / f'5AT_{atlas}_{ch}.png'
        copy(f, TEX / 'base_liveries/DVRT' / f.name, ASSETS / 'BaseLiveries/DVRT' / f.name)
for f in (gbuf.L2 / 'detail').glob('*.png'):
    copy(f, TEX / f.name, ASSETS / 'Textures' / f.name)
# Cab microdetail mask: the fabric weave only on cloth; no carpet on the steel floor.
d = gbuf.prepare('cab')
m = np.zeros((gbuf.SIZE * gbuf.SIZE, 4), np.uint8); m[:, 3] = 255
m[d['idx'][d['cls'] == gbuf.LEGEND['cloth']], 0] = 255
Image.fromarray(m.reshape(gbuf.SIZE, gbuf.SIZE, 4)).resize((2048, 2048), Image.BOX).save(TEX / '5AT_cab_detail_mask.png')
copy(TEX / '5AT_cab_detail_mask.png', ASSETS / 'Textures/5AT_cab_detail_mask.png')
print('staged layout-2 textures into textures/ and', ASSETS)
