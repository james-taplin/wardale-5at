"""Carry layout-1 artwork onto UV layout 2, then derive 2K built-ins.

Layout 2 only moves and uniformly scales layout-1 islands (no rotation), and the baked
G-buffer records each layout-2 texel's layout-1 UV, so the original paint is resampled
texel for texel. Tangent-space normals keep their frame and are copied, then renormalised.

python remap_builtin.py
Writes textures/uv_layout2/builtin/<Name>/5AT_<atlas>_<ch>.png (4K masters) and
textures/uv_layout2/builtin_2k/<Name>/... (2K delivery):
  DVRTNew   original clean blue (engine, tender) + original cab (layout-1 cab, remapped)
  DVRT      original dirty black (engine, tender)
  SharedCab2K  the new shared cab, 2K (built-in cab)
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbuf

ROOT = gbuf.ROOT; S = gbuf.SIZE
OLD = ROOT / 'reference/uv2_before_0212/textures'
OUT4 = gbuf.L2 / 'builtin'; OUT2 = gbuf.L2 / 'builtin_2k'
CH = ('albedo', 'metallic', 'normal')
FILL = {'albedo': (40, 42, 44, 255), 'metallic': (0, 255, 0, 64), 'normal': (128, 128, 255, 255)}


def sample(img, uv):
    """Bilinear sample of an (H,W,C) float image at layout-1 UVs (origin bottom-left)."""
    x = uv[:, 0] * S - .5; y = (1 - uv[:, 1]) * S - .5
    x0 = np.clip(np.floor(x).astype(np.int32), 0, S - 2); y0 = np.clip(np.floor(y).astype(np.int32), 0, S - 2)
    fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def remap(src_dir, atlas, dst_dir):
    d = gbuf.prepare(atlas)
    dst_dir.mkdir(parents=True, exist_ok=True)
    for ch in CH:
        old = np.asarray(Image.open(src_dir / f'5AT_{atlas}_{ch}.png').convert('RGBA')).astype(np.float32)
        assert old.shape[:2] == (S, S)
        out = np.empty((S * S, 4), np.float32); out[:] = FILL[ch]
        v = sample(old, d['olduv'])
        if ch == 'normal':
            n = v[:, :3] / 127.5 - 1; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            v[:, :3] = (n + 1) * 127.5
        out[d['idx']] = v
        if ch == 'metallic': out[:, 1] = 255
        out[:, 3] = np.where(ch == 'albedo', 255, out[:, 3])
        Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8).reshape(S, S, 4)).save(dst_dir / f'5AT_{atlas}_{ch}.png')
    print('remapped', src_dir.name or 'textures', atlas, '->', dst_dir, flush=True)


def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def enc(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def half(a, mode):
    """4K -> 2K: linear-light Lanczos for colour, box + renormalise for normals."""
    f = a.astype(np.float32) / 255
    def rs(ch, flt=Image.LANCZOS): return np.asarray(Image.fromarray(ch).resize((S // 2, S // 2), flt))
    out = np.zeros((S // 2, S // 2, 4), np.float32)
    if mode == 'albedo':
        for i in range(3): out[..., i] = enc(rs(lin(f[..., i]).astype(np.float32)))
        out[..., 3] = 1
    elif mode == 'metallic':
        out[..., 0] = enc(rs(lin(f[..., 0]).astype(np.float32))); out[..., 1] = 1; out[..., 2] = 0
        out[..., 3] = np.clip(rs(f[..., 3]), 0, 1)
    else:
        n = f[..., :3] * 2 - 1
        m = np.stack([rs(n[..., i].astype(np.float32), Image.BOX) for i in range(3)], -1)
        m /= np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-6)
        out[..., :3] = m * .5 + .5; out[..., 3] = 1
    return np.clip(np.round(out * 255), 0, 255).astype(np.uint8)


def to2k(src_dir, dst_dir):
    dst_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted(src_dir.glob('5AT_*_*.png')):
        ch = p.stem.rsplit('_', 1)[1]
        Image.fromarray(half(np.asarray(Image.open(p).convert('RGBA')), ch)).save(dst_dir / p.name)
    print('2K', dst_dir, flush=True)


if __name__ == '__main__':
    for atlas in ('engine', 'tender', 'cab'):
        remap(OLD, atlas, OUT4 / 'DVRTNew')
    for atlas in ('engine', 'tender'):
        remap(OLD / 'base_liveries/DVRT', atlas, OUT4 / 'DVRT')
    to2k(OUT4 / 'DVRTNew', OUT2 / 'DVRTNew')
    to2k(OUT4 / 'DVRT', OUT2 / 'DVRT')
    to2k(gbuf.L2 / 'skins/SharedCab', OUT2 / 'SharedCab2K')
