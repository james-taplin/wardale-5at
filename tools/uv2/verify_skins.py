"""Technical checks for the UV2 skins (format, encoding, shared backhead/cab)."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbuf
SK = gbuf.ROOT / 'textures/uv_layout2/skins'
SKINS = ['WardaleService', 'WardaleHardWorked', 'DVRTMaintained', 'DVRTWorkhorse']
checks = []
def check(ok, msg): checks.append((bool(ok), msg)); print(('PASS ' if ok else 'FAIL ') + msg)
for k in SKINS + ['SharedCab']:
    for atlas in (['cab'] if k == 'SharedCab' else ['engine', 'tender']):
        for ch in ('albedo', 'metallic', 'normal'):
            im = Image.open(SK / k / f'5AT_{atlas}_{ch}.png')
            check(im.size == (4096, 4096) and im.mode == 'RGBA', f'{k}/{atlas}/{ch}: 4096 RGBA')
            a = np.asarray(im)
            if ch == 'metallic': check((a[..., 1] == 255).all() and (a[..., 2] == 0).all(), f'{k}/{atlas}: metallic G=255 neutral AO, B=0')
            if ch == 'normal':
                v = a[..., :3].astype(np.float32) / 127.5 - 1
                ln = np.linalg.norm(v, axis=-1)
                check(np.percentile(np.abs(ln - 1), 99.9) < .03 and (v[..., 2] > 0).mean() > .999, f'{k}/{atlas}: unit tangent normals, z>0')
            if ch == 'albedo': check((a[..., 3] == 255).all(), f'{k}/{atlas}: opaque albedo')
d = gbuf.prepare('engine'); P, N = d['P'], d['N']; x, y, z = P.T
bh = d['idx'][(z > -3.25) & (z < -2.35) & (N[:, 2] < -.55) & (y > 1.35) & (y < 3.75) & (np.abs(x) < 1.15)]
ref = None
for k in SKINS:
    a = np.asarray(Image.open(SK / k / '5AT_engine_albedo.png')).reshape(-1, 4)[bh]
    if ref is None: ref = a
    else: check(np.array_equal(a, ref), f'{k}: backhead albedo identical to Wardale Service ({len(bh)} texels)')
dial = d['idx'][d['cls'] == gbuf.LEGEND['dial_face']] if (d['cls'] == gbuf.LEGEND['dial_face']).any() else []
fails = sum(not ok for ok, _ in checks)
(gbuf.L2 / 'skin_checks.json').write_text(json.dumps([dict(passed=o, check=m) for o, m in checks], indent=1))
print(f'{len(checks)} checks, {fails} failures'); sys.exit(1 if fails else 0)
