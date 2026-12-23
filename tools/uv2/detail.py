"""Tiled close-range detail for the Standard exterior materials (UV layout 2).

Writes textures/uv_layout2/detail/:
  5AT_detail_albedo.png   1024 tile, neutral 128 sRGB grain (Unity _DETAIL_MULX2)
  5AT_detail_normal.png   1024 tile, orange peel + fine handling scratches (OpenGL)
  5AT_<atlas>_detailmask.png  2048, alpha = detail strength by material class
  detail_tiling_<atlas>.txt   repeats across the atlas so one tile spans TILE_M metres
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbuf

OUT = gbuf.L2 / 'detail'; OUT.mkdir(exist_ok=True)
T = 1024
TILE_M = 0.25
rng = np.random.default_rng(55)


def band_noise(lo, hi, seed):
    """Periodic band-limited noise; wavelengths lo..hi in texels."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(T)[:, None] ** 2 + np.fft.fftfreq(T)[None, :] ** 2
    f = np.sqrt(f) + 1e-9
    band = np.exp(-((np.log(f) - np.log(2 / (lo + hi))) / 0.55) ** 2)
    spec = np.fft.fft2(r.standard_normal((T, T))) * band
    a = np.real(np.fft.ifft2(spec)); return a / a.std()


# Height: orange peel (2-4 mm) + low ripple (8-15 mm) + sparse fine scratches.
peel = band_noise(8, 16, 1) * 1.0 + band_noise(30, 60, 2) * .35
scr = Image.new('F', (T * 3, T * 3)); dr = ImageDraw.Draw(scr)
for _ in range(140):
    x0, y0 = rng.uniform(0, T * 3, 2); ang = rng.normal(0.25, 0.5); ln = rng.uniform(30, 260)
    x1, y1 = x0 + np.cos(ang) * ln, y0 + np.sin(ang) * ln
    dr.line([(x0, y0), (x1, y1)], fill=float(rng.uniform(.4, 1)), width=1)
s = np.asarray(scr)
s = s[:T, :T] + s[T:2 * T, :T] + s[:T, T:2 * T] + s[T:2 * T, T:2 * T] + s[2 * T:, :T] + s[:T, 2 * T:]   # wrap-fold keeps it periodic
h = peel * .5 - np.clip(s, 0, 1) * 1.6
gy, gx = np.gradient(np.pad(h, 1, mode='wrap'))
gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]
k = 0.1
nrm = np.stack([-gx * k, gy * k, np.ones_like(gx)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
Image.fromarray(np.round((nrm * .5 + .5) * 255).astype(np.uint8)).save(OUT / '5AT_detail_normal.png')
grain = band_noise(3, 9, 3) * .55 + band_noise(20, 60, 4) * .45
alb = 128 + grain * 5.0 - np.clip(s, 0, 1) * 14
Image.fromarray(np.clip(np.round(np.repeat(alb[..., None], 3, -1)), 0, 255).astype(np.uint8)).save(OUT / '5AT_detail_albedo.png')

L = gbuf.LEGEND
strength = {'paint_blue': .85, 'paint_orange': .85, 'paint_yellow': .85, 'paint_black': .8, 'paint_white': .8, 'paint_red': .8,
            'cabinet_grey': .8, 'cab_interior': .8, 'steel_bright': .35, 'steel_dark': .55, 'tyre_steel': .25,
            'cast_iron': 1.0, 'rubber': .7, 'soot': .6, 'brass': .3, 'dial_face': 0, 'wood': .6, 'cloth': .5, 'leather': .5}
report = json.loads((gbuf.L2 / 'uv2_pack_report.json').read_text())
for atlas in ('engine', 'tender'):
    d = gbuf.prepare(atlas)
    m = np.zeros(gbuf.SIZE * gbuf.SIZE, np.float32)
    lut = np.zeros(len(L) + 1, np.float32)
    for k, v in strength.items(): lut[L[k]] = v
    m[d['idx']] = lut[d['cls']]
    m = m.reshape(gbuf.SIZE, gbuf.SIZE)
    m2 = m.reshape(2048, 2, 2048, 2).mean((1, 3))
    rgba = np.zeros((2048, 2048, 4), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = np.round(m2 * 255)
    Image.fromarray(rgba).save(OUT / f'5AT_{atlas}_detailmask.png')
    D = report['atlases'][atlas]['density_px_per_m']
    tiles = gbuf.SIZE / D / TILE_M
    (OUT / f'detail_tiling_{atlas}.txt').write_text(f'{tiles:.3f}')
    print(atlas, 'tiling', round(tiles, 2))
