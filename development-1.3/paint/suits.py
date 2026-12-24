"""Do the existing skins suit the new shapes? For every new piece that was given a patch of paint away from where it stands: is that patch, in each skin, the colour of the place it stands on, and as bright a metal?
python paint/suits.py PARTS SKIN_FOLDER_PREFIX...      PARTS: the folder tools/w13.sh gear wrote; prefixes as for agree.py. Lists what is off, the largest piece first.
It lists more than is wrong: worn skins are never one colour. Look for a clearly other colour, or for metal where there is none. The handing-out in Model/patches.tsv has been looked at in pictures; use this after new pieces were given a place."""
import sys, os, glob, numpy as np; from PIL import Image; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../Model'); from exchange import read
N = 1024; far = float(os.environ.get('W13_FAR', 60)); parts, skins = sys.argv[1], sys.argv[2:]; found = []; pieces = 0
def look(path):
    """Colour, then metal and gloss on a scale that makes a third of the way as bad as the limit for colour."""
    m = Image.open(path.replace('_albedo', '_metallic')).convert('RGBA').resize((N, N), Image.BOX); m = np.asarray(m, np.float32); return np.dstack([np.asarray(Image.open(path).convert('RGB').resize((N, N), Image.BOX), np.float32), m[..., 0] / 255 * far * 3, m[..., 3] / 255 * far * 2])[::-1]
paint = {s: [(os.path.basename(p), look(f'{p}_{s}/5AT_{s}_albedo.png')) for p in skins] for s in ('engine', 'tender')}
for f in sorted(glob.glob(parts + '/*.ask.npz')):
    d = np.load(f); s = str(d['sheet'])
    if s not in paint: continue
    g = read(f[:-8] + '.mesh'); of, uv, t = d['of'], g.uv[0][:, :2], np.asarray(g.tris); p = np.asarray(g.v)[t]; area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2; own = of[t[:, 0]]; order = np.argsort(own, kind='stable'); start = np.searchsorted(own[order], np.arange(len(d['ask']) + 1))
    B = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)], np.float32); B /= B.sum(1, keepdims=True); q = np.clip((np.einsum('bk,tkc->tbc', B, uv[t]) * N).astype(int), 0, N - 1)
    for i, (x, y, w, h) in enumerate(d['ask']):
        k = order[start[i]:start[i + 1]]; pieces += 1
        if not len(k) or area[k].sum() < 4e-4: continue
        X, Y = int(np.clip(x * N, 3, N - 4)), int(np.clip(y * N, 3, N - 4)); off = []
        for name, im in paint[s]:
            here = np.median(im[Y - 3:Y + 4, X - 3:X + 4].reshape(-1, 5), 0); c = im[q[k][..., 1], q[k][..., 0]].mean(1); e = np.linalg.norm(c - here, axis=1); share = area[k][e > far].sum()
            if share > .12 * area[k].sum() and share > 3e-4: off.append((name, round(float(share * 1e4)), here.astype(int).tolist(), np.average(c[e > far], axis=0, weights=area[k][e > far]).astype(int).tolist()))
        if off: found.append((max(o[1] for o in off), os.path.basename(f)[:-8][:34], i, str(d['key'][i]), np.average(p[k].mean(1), axis=0, weights=area[k]).round(2).tolist(), off))
found.sort(key=lambda r: -r[0]); print('W13 skins:', pieces, 'pieces with a patch,', len(skins), 'skins,', len(found), 'pieces off colour,', sum(r[0] >= 80 for r in found), 'of them larger than a hand')
for size, f, i, key, at, off in found[:int(os.environ.get('W13_LIST', 12))]: print(f'  {size:5d} cm2  {f} #{i} {key} at {at}:', '; '.join(f'{n} {a[:3]} instead of {b[:3]}' + (f', metal {a[3] / far / 3:.1f} for {b[3] / far / 3:.1f}, gloss {a[4] / far / 2:.1f} for {b[4] / far / 2:.1f}' if abs(a[3] - b[3]) + abs(a[4] - b[4]) > far / 2 else '') for n, _, b, a in off[:4]), f'(+{len(off) - 4})' if len(off) > 4 else '')
