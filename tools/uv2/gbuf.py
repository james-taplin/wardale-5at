"""UV layout 2 geometry buffers + per-texel material classes for skin authoring.

prepare(atlas) caches textures/uv_layout2/gbuffer/<atlas>_sem.npz with
  idx     flat indices of authored texels (covered + 8 texel margin)
  P,N     car-space position / smooth normal (Unity axes: x lateral, y up, z forward)
  cls     primary material class (legend id), cls2 / frac2 = secondary class and its
          area fraction inside the texel (anti-aliased paint boundaries)
  mid     mesh id (names in mesh_ids.json), olduv = layout-1 UV
  ao,cav,edge, bevel (tangent normal RGB 0..1), tsize = metres per texel
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
L2 = ROOT / 'textures/uv_layout2'
GB = L2 / 'gbuffer'
SIZE = 4096
LEGEND = json.loads((L2 / 'materials_legend.json').read_text())
NAMES = {v: k for k, v in LEGEND.items()}


def _grow_index(valid, steps):
    """For each texel within `steps` of a valid one, the flat index of a valid source texel."""
    src = np.where(valid.ravel(), np.arange(valid.size), -1).reshape(valid.shape)
    for _ in range(steps):
        z = src < 0
        if not z.any(): break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sh = np.roll(src, (dy, dx), (0, 1))
            take = z & (sh >= 0) & (src < 0)
            src[take] = sh[take]
    return src


def prepare(atlas, force=False):
    cache = GB / f'{atlas}_sem.npz'
    if cache.exists() and not force:
        return dict(np.load(cache))
    aux = np.load(GB / f'{atlas}_aux.npy')
    cov = aux[..., 2] > 0.5
    src = _grow_index(cov, 8)
    idx = np.nonzero(src.ravel() >= 0)[0]; s = src.ravel()[idx]
    flat = lambda name: np.load(GB / f'{atlas}_{name}.npy').reshape(SIZE * SIZE, -1)
    P = flat('pos')[s]; N = flat('nrm')[s]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
    a = aux.reshape(-1, 3)
    olduv = a[s, :2]; mid = np.rint(a[s, 2]).astype(np.int32)
    out = dict(idx=idx.astype(np.int32), P=P.astype(np.float32), N=N.astype(np.float32), olduv=olduv.astype(np.float32), mid=mid)
    for name in ('ao', 'cav', 'edge'):
        out[name] = flat(name)[s, 0].astype(np.float32)
    out['bevel'] = flat('bevel')[s].astype(np.float32)
    # Metres per texel from the position field (same island neighbours only).
    pos = np.load(GB / f'{atlas}_pos.npy')
    d = []
    for ax in (0, 1):
        f = np.linalg.norm(np.roll(pos, -1, ax) - pos, axis=-1)
        b = np.linalg.norm(pos - np.roll(pos, 1, ax), axis=-1)
        d.append(np.minimum(f, b))
    ts = np.minimum(d[0], d[1]).ravel()[s]
    ts = np.where((ts > 1e-5) & (ts < 0.05), ts, np.nan)
    med = np.nanmedian(ts); out['tsize'] = np.nan_to_num(ts, nan=med).astype(np.float32)
    # Material classes from the 8192 layout-1 raster with 3x3 sub-texel taps.
    mat = np.asarray(Image.open(L2 / f'materials_uv1_{atlas}.png'))
    M = mat.shape[0]
    g = np.stack(np.gradient(aux[..., :2], axis=(0, 1)), 0)        # (2 axes, H, W, 2)
    gr = np.clip(np.abs(g).reshape(2, -1, 2)[:, s].max(0), 0, 4.0 / SIZE)   # old-uv span of one new texel
    taps = []
    for oy in (-1 / 3, 0, 1 / 3):
        for ox in (-1 / 3, 0, 1 / 3):
            u = olduv[:, 0] + ox * gr[:, 0]; v = olduv[:, 1] + oy * gr[:, 1]
            x = np.clip((u * M).astype(np.int32), 0, M - 1); y = np.clip(((1 - v) * M).astype(np.int32), 0, M - 1)
            taps.append(mat[y, x])
    taps = np.stack(taps, 1)                                          # (n, 9)
    centre = taps[:, 4]
    counts = np.stack([(taps == c).sum(1) for c in range(len(LEGEND) + 1)], 1)
    counts[:, 0] = 0
    cls = counts.argmax(1); cls = np.where(counts.max(1) > 0, cls, 0)
    counts2 = counts.copy(); counts2[np.arange(len(cls)), cls] = 0
    cls2 = counts2.argmax(1); frac2 = counts2.max(1) / 9.0
    # Unity-authored geometry is absent from the measurements: classify it from
    # the layout-1 base colours against per-class colour centroids.
    unk = cls == 0
    if unk.any():
        alb = np.asarray(Image.open(ROOT / f'textures/5AT_{atlas}_albedo.png').convert('RGB')).astype(np.float32)
        met = np.asarray(Image.open(ROOT / f'textures/5AT_{atlas}_metallic.png')).astype(np.float32)
        x = np.clip((olduv[:, 0] * SIZE).astype(np.int32), 0, SIZE - 1); y = np.clip(((1 - olduv[:, 1]) * SIZE).astype(np.int32), 0, SIZE - 1)
        feat = np.concatenate([alb[y, x], met[y, x][:, [0, 3]]], 1)
        cents = {c: np.median(feat[cls == c], 0) for c in np.unique(cls[~unk])}
        keys = np.array(list(cents)); C = np.stack([cents[k] for k in keys])
        dist = ((feat[unk, None, :] - C[None]) ** 2).sum(-1)
        cls[unk] = keys[dist.argmin(1)]; frac2[unk] = 0
    out.update(cls=cls.astype(np.uint8), cls2=cls2.astype(np.uint8), frac2=frac2.astype(np.float32), unknown=unk)
    np.savez(cache, **out)
    return out


def mesh_names():
    return json.loads((GB / 'mesh_ids.json').read_text())


if __name__ == '__main__':
    for a in sys.argv[1:]:
        d = prepare(a, force=True)
        u, c = np.unique(d['cls'], return_counts=True)
        print(a, len(d['idx']), 'texels; unknown', int(d['unknown'].sum()), {NAMES.get(int(k), k): int(v) for k, v in zip(u, c)},
              'tsize median mm', round(float(np.median(d['tsize'])) * 1000, 2), flush=True)
