"""Compares each painted sheet with the zones of 1.2 at the pixels the model really uses, small parts included: a brass ring must still be brass. The blue (Relic) is the paint that keeps the 1.2 colours.
python paint/check.py EXCHANGE PAINT_FOLDER"""
import sys, os, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../model'); from exchange import *; from PIL import Image
m = Model(sys.argv[1]); L = lambda p: np.array(Image.open(p).convert('RGB')).astype(int); bad = 0
for sheet, z in (('engine', 'New_engine'), ('tender', 'New_tender'), ('cab', 'old_cab')):
    old = L(f'{H}/zones/{z}_albedo.png'); new = L(f'{sys.argv[2]}/Relic/5AT_{sheet}_albedo.png'); O, C, n = [], [], []
    for i, p in enumerate(m.path):
        k = m.nodes[i]
        if not k['mesh'] or k['mesh'].startswith('builtin') or not k['render']: continue
        g = m.mesh(i)
        for j, q in enumerate(k['materials']):
            if not q or f'5AT_{sheet}_surface' not in q or 0 not in g.uv or j >= len(g.sub) or not len(g.sub[j]): continue
            c = g.uv[0][g.sub[j]][:, :, :2]; e = np.ptp(c, axis=1).max(1) * 2048 < 1.5; u = c.mean(1)[e]      # only faces that sit on one pixel
            y = np.clip((1 - u[:, 1]) * 2048, 0, 2047).astype(int); x = np.clip(u[:, 0] * 2048, 0, 2047).astype(int); O.append(old[y, x]); C.append(new[y, x]); n += [p] * len(y)
    if not O: continue
    O, C, n = np.concatenate(O), np.concatenate(C), np.array(n); key = (O // 24 * 24); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); wrong = np.zeros(len(O), bool)
    for a in range(len(u)): k = inv == a; wrong[k] = np.abs(C[k] - np.median(C[k], 0)).max(1) > 60
    print('W13 paint check', sheet, len(O), 'single-pixel faces,', wrong.sum(), 'in a colour unlike the rest of their zone'); bad += wrong.mean() > .02
    for q, c in sorted(((q, (n[wrong] == q).sum()) for q in set(n[wrong])), key=lambda x: -x[1])[:5]: print('   ', q[-70:], c)
print('W13 paint check', 'FAILED' if bad else 'passed'); sys.exit(bad)
