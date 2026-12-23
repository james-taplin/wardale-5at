"""Paint Kit UV2 for the Wardale 5AT 0.2.12+ (UV layout 2).

python paint_kit2.py <applied_dump.bin>
Writes 5AT/Paint Kit UV2/ and PROTO_5AT_Paint_Kit_UV2.zip beside it.
"""
import sys, json, shutil, zipfile, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from uv2lib import read_dump, is_lod0, world, ATLASES

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / 'Paint Kit UV2'
SK = ROOT / 'textures/uv_layout2/skins'
meshes = read_dump(sys.argv[1])
if KIT.exists(): shutil.rmtree(KIT)
names = sorted({m['name'] for m in meshes if is_lod0(m['inst'])})
rng = np.random.default_rng(3)
colours = {n: tuple(int(c) for c in rng.integers(70, 245, 3)) for n in names}
legend = []
for ai, atlas in enumerate(ATLASES):
    d = KIT / ('Cab' if atlas == 'cab' else 'Exterior') / atlas; d.mkdir(parents=True)
    S = 4096
    wire = Image.new('RGBA', (S, S)); dw = ImageDraw.Draw(wire)
    part = Image.new('RGB', (S, S), (16, 17, 20)); dp = ImageDraw.Draw(part)
    for m in meshes:
        if not is_lod0(m['inst']): continue
        for a, tris in m['subs']:
            if a != ai: continue
            uv = m['uv'][tris] * S; uv[..., 1] = S - uv[..., 1]
            for t in uv:
                pts = [tuple(p) for p in t]
                dp.polygon(pts, fill=colours[m['name']])
                dw.line(pts + [pts[0]], fill=(255, 255, 255, 200), width=1)
    wire.save(d / 'UV_wire_4K.png'); part.save(d / 'Part_colours_4K.png')
    wire.resize((2048, 2048), Image.LANCZOS).save(d / 'UV_wire_2K.png')
    for ch in ('albedo', 'metallic', 'normal'):
        src = SK / ('SharedCab' if atlas == 'cab' else 'WardaleService') / f'5AT_{atlas}_{ch}.png'
        shutil.copy2(src, d / f'5AT_{atlas}_{ch}_4K.png')
legend = [{'part': n, 'guide_colour': '#%02x%02x%02x' % colours[n]} for n in names]
(KIT / 'part_legend.json').write_text(json.dumps(legend, indent=1))
# 3D reference: static OBJ of the LOD0 atlas meshes with UV2 coordinates.
ref = KIT / '3D Preview'; ref.mkdir()
lines = ['mtllib 5AT_paint_reference_uv2.mtl']; vo = 1
for m in meshes:
    if not is_lod0(m['inst']): continue
    v, n, _ = world(m, next(i for i, x in enumerate(m['inst']) if 'Visual LOD' not in x['path']))
    lines.append('o ' + m['name'].replace(' ', '_'))
    lines += ['v %.5f %.5f %.5f' % (-p[0], p[1], p[2]) for p in v]           # Unity LH -> OBJ RH
    lines += ['vt %.6f %.6f' % tuple(t) for t in m['uv']]
    lines += ['vn %.4f %.4f %.4f' % (-q[0], q[1], q[2]) for q in n]
    for a, tris in m['subs']:
        if a < 0: continue
        lines.append('usemtl 5AT_' + ATLASES[a])
        lines += ['f %d/%d/%d %d/%d/%d %d/%d/%d' % tuple(x for i in t[::-1] for x in (i + vo,) * 3) for t in tris]
    vo += m['vc']
(ref / '5AT_paint_reference_uv2.obj').write_text('\n'.join(lines))
(ref / '5AT_paint_reference_uv2.mtl').write_text('\n'.join(
    f'newmtl 5AT_{a}\nKd 1 1 1\nmap_Kd 5AT_{a}_albedo.png' for a in ATLASES))
for a in ATLASES:
    shutil.copy2(SK / ('SharedCab' if a == 'cab' else 'WardaleService') / f'5AT_{a}_albedo.png', ref / f'5AT_{a}_albedo.png')
shutil.copy2(ROOT / 'tools/uv2/PAINT_KIT_START_HERE.txt', KIT / 'START HERE.txt')
shutil.copy2(ROOT / 'textures/uv_layout2/uv2_pack_report.json', KIT / 'layout2_report.json')
z = ROOT / 'PROTO_5AT_Paint_Kit_UV2.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(KIT.rglob('*')):
        zf.write(p, Path('Paint Kit UV2') / p.relative_to(KIT))
print('kit', KIT, '->', z, round(z.stat().st_size / 1e6, 1), 'MB')
