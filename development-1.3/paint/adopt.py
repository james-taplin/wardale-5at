"""Takes a finished skin as it is and repaints only the surfaces it does not fit on this model: DVRT New is James's skin "5AT SOL Black Maintained 4K" (sheets in skins/Projects/5AT_SOL_UV2_4K_Proof/staged/5AT_SOL_Liveries_4K/BlackMaintained).
python paint/adopt.py SKIN_FOLDER_PREFIX FLAT_FOLDER OUT_FOLDER [size]      prefix: ..._engine holds the engine and cab sheets, ..._tender the tender's; FLAT_FOLDER from paint/bake.sh
Every repaired surface takes colour, metal, gloss and grain from a clean patch of the skin's own paint."""
import sys, os, numpy as np; from PIL import Image; from places import grown, cubby; Image.MAX_IMAGE_PIXELS = None
SKIN, FLAT, OUT = sys.argv[1:4]; SIZE = int(sys.argv[4]) if len(sys.argv) > 4 else 2048; os.makedirs(OUT, exist_ok=True); K = SIZE // 2048
def load(sheet, kind):
    im = Image.open(f'{SKIN}_{"tender" if sheet == "tender" else "engine"}/5AT_{sheet}_{kind}.png').convert('RGBA'); a = np.asarray(im, np.float32) / 255; k = im.width // SIZE
    if kind == 'albedo': a = a.copy(); a[..., :3] = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)      # colours are averaged as light
    if k > 1: a = a.reshape(SIZE, k, SIZE, k, 4).mean((1, 3))
    if kind == 'albedo': a[..., :3] = np.where(a[..., :3] <= .0031308, a[..., :3] * 12.92, 1.055 * a[..., :3] ** (1 / 2.4) - .055)
    if kind == 'normal': v = a[..., :3] * 2 - 1; v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6); a[..., :3] = v * .5 + .5
    return a
def clean(alb, met, like, part):
    """The calmest patch of 96 pixels of one colour inside one part."""
    best = None; n = 96 * K
    for y in range(0, SIZE - n, n // 2):
        for x in range(0, SIZE - n, n // 2):
            p = part[y:y + n, x:x + n]
            if p.min() < 0 or p.min() != p.max(): continue
            a = alb[y:y + n, x:x + n, :3]
            if np.abs(a.mean((0, 1)) * 255 - like).max() > 4: continue
            s = a.std() + met[y:y + n, x:x + n, [0, 3]].std()
            if best is None or s < best[0]: best = s, y, x, n
    assert best, ('no clean patch like', like); return best[1:]
def lay(a, spot, mask):
    y, x, n = spot; t = a[y:y + n, x:x + n]; t = np.concatenate([np.concatenate([t, t[:, ::-1]], 1), np.concatenate([t[::-1], t[::-1, ::-1]], 1)]); r = np.nonzero(mask); a[r] = t[r[0] % (2 * n), r[1] % (2 * n)]
for sheet in ('engine', 'tender', 'cab'):
    d = np.load(f'{FLAT}/{sheet}.npz'); names = [str(n) for n in d['names']]; big = lambda a: a.repeat(K, 0).repeat(K, 1) if K > 1 else a; part = big(d['part']); P = big(d['pos']); N = big(d['nrm']).astype(np.float32); X, Y, Z = (P[..., i] for i in range(3)); is_ = lambda *w: np.isin(part, [i for i, n in enumerate(names) if any(q in n for q in w)])
    alb, met, nor = (load(sheet, k) for k in ('albedo', 'metallic', 'normal')); L = alb[..., :3].mean(2) * 255; off = part < 0; todo = []; BODY, SMOKE, GREY = (11, 13, 15), (19, 23, 24), (30, 33, 35)
    if sheet == 'engine':
        todo += [('slanted front of the cab', is_('cab_shell') & (Z > -2.75) & (abs(X) > .8) & (Y > 2.2) & (N[..., 2] > .3), BODY, True), ('chimney in one colour', is_('chimney') & (L > 30), SMOKE, True), ('boxes and springs on the frame', is_('chassis_') & (Z > 1.15) & (Z < 1.75) & (Y > 1.2) & (L > 24) & (L < 100), SMOKE, True), ('battery box', is_('battery_box') & (L > 40) & (L < 110), GREY, False)]
    if sheet == 'tender':
        todo += [('roof panel round the cubby', big(cubby(d)), BODY, False), ('grilles', is_('tender_battery_door') & (L > 56) & (L < 135), GREY, False)]
    if sheet == 'cab': todo += [('outside of the slanted window frames', is_('cab_front_window') & (N[..., 2] > .15), (11, 13, 15), True)]
    for what, m, like, flat in todo:
        if not m.any(): sys.exit(f'nothing found: {what}')
        m = grown(m, off, 16 * K if what == 'grilles' else 6 * K); was = alb[m][:, :3].mean(0) * 255
        if sheet == 'cab' or like == GREY:                                               # no such paint on this sheet: even colour with the grain already there
            g = alb[m][:, :3]; alb[m, :3] = np.array(like) / 255 * np.clip(g.mean(1, keepdims=True) / max(g.mean(), 1e-3), .85, 1.15); met[m, 0] = 0; met[m, 3] = .79 if like == BODY else .45
        else: spot = clean(alb, met, like, part); lay(alb, spot, m); lay(met, spot, m)
        if sheet == 'cab': m = grown(is_('cab_front_window'), off, 6 * K)                  # its drawn-on bevels run across the corner of these thin frames as a row of bright teeth
        if flat: nor[m, :3] = .5, .5, 1
        print(f'W13 adopted {sheet}: {what}, {m.sum()} pixels, {was.round().astype(int)} -> {(alb[m][:, :3].mean(0) * 255).round().astype(int)}')
    met[..., 1] = 1; met[..., 2] = 0; alb[..., 3] = 1
    for k, a, mode in (('albedo', alb, 'RGBA'), ('metallic', met, 'RGBA'), ('normal', nor[..., :3], 'RGB')): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), mode).save(f'{OUT}/5AT_{sheet}_{k}.png', compress_level=6)
