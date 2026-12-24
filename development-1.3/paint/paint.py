"""Paints one sheet in one finish. Colour zones come from the release 1.2 blue livery, so every skin keeps its layout; dirt, rust, streaks and wear are placed on the loco in space.
python paint.py engine|tender|cab DVRT|DVRT_New|Null FLAT_FOLDER OUT_FOLDER"""
import sys, os, math, numpy as np; from PIL import Image
SHEET, FINISH, FLAT, OUT = sys.argv[1:5]; H = os.path.dirname(os.path.abspath(__file__)); N = 2048; d = np.load(f'{FLAT}/{SHEET}.npz'); on = d['part'] >= 0; names = [str(n) for n in d['names']]
pic = lambda p: np.asarray(Image.open(p).convert('RGBA').resize((N, N)), np.float32) / 255
if SHEET == 'cab': old, om, normal = pic(H + '/zones/old_cab_albedo.png'), pic(H + '/zones/old_cab_metallic.png'), None; nul = old
else: R = f'{H}/zones/'; old, om, nul = (pic(f'{R}{q}_{SHEET}_{k}.png') for q, k in (('New', 'albedo'), ('New', 'metallic'), ('Null', 'albedo')))
c = lambda *a: np.array(a, np.float32) / 255
# ---- everything below works on the pixels in use, one long list
P = d['pos'][on]; Nn = d['nrm'][on].astype(np.float32); part = d['part'][on]; hf = np.repeat(np.repeat(d['half'].astype(np.float32), 2, 0), 2, 1)
k = np.ones(3) / 3; blur = lambda a: sum(np.roll(a, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
A = blur(hf[..., 0])[on]; E = blur(hf[..., 1])[on]; U = hf[..., 2][on]; O = old[on][:, :3]; X, Y, Z = P.T; aX = abs(X); ny = Nn[:, 1]; up = np.clip(ny, 0, 1); side = 1 - abs(ny); is_ = lambda *w: np.isin(part, [i for i, n in enumerate(names) if any(q in n for q in w)])
def noise(f, seed, p=P):
    q = p * np.asarray(f, np.float32) + np.random.default_rng(seed).random(3).astype(np.float32) * 97; i = np.floor(q).astype(np.int32); w = q - i; w = w * w * (3 - 2 * w); r = 0; tab = np.random.default_rng(seed + 1).random(65536).astype(np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1): h = ((i[:, 0] + a) * 73856093 ^ (i[:, 1] + b) * 19349663 ^ (i[:, 2] + e) * 83492791) & 65535; r = r + tab[h] * (w[:, 0] if a else 1 - w[:, 0]) * (w[:, 1] if b else 1 - w[:, 1]) * (w[:, 2] if e else 1 - w[:, 2])
    return r
def fbm(f, seed, n=4): f = np.asarray(f, np.float32); return sum(noise(f * 2.03 ** i, seed * 100 + i * 7) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); M = lambda a, b, t: a + (b - a) * t[:, None]
near = lambda col, r=.16: np.exp(-(((O - c(*col)) ** 2).sum(1) / r ** 2)); wide, mid, fine = fbm(1.1, 1), fbm(5, 2), fbm(28, 3, 3)
rgb = np.zeros((len(P), 3), np.float32) + .1; sm = np.full(len(P), .4, np.float32); me = np.zeros(len(P), np.float32); height = np.zeros(len(P), np.float32)
def coat(col, w, s=None, m=None):
    global rgb, sm, me
    w = np.clip(w, 0, 1).astype(np.float32); rgb = M(rgb, col if getattr(col, 'ndim', 1) == 2 else c(*col), w); sm = sm if s is None else sm + (s - sm) * w; me = me if m is None else me + (m - me) * w
def zones(table):
    """table: old colour -> new colour, smoothness, metal"""
    global rgb, sm, me
    w = np.stack([near(a, .20) + 1e-9 for a, *_ in table], 1) ** 3; w /= w.sum(1, keepdims=True); rgb = w @ np.stack([c(*b) for _, b, *_ in table]); sm = w @ np.array([t[2] for t in table], np.float32); me = w @ np.array([t[3] for t in table], np.float32); return {t[4]: w[:, i] for i, t in enumerate(table) if len(t) > 4}

if SHEET != 'cab':
    BLUE, STEEL, DARK, GREY, ORANGE = (12, 40, 90), (138, 150, 156), (26, 28, 28), (52, 64, 62), (212, 148, 14); new = FINISH == 'DVRT_New'; worn = FINISH == 'DVRT'
    z = zones([(BLUE, (12, 40, 100) if new else (47, 47, 46), .86 if new else .52, 0, 'body'), (ORANGE, (222, 128, 14) if new else (112, 30, 20), .86 if new else .46, 0, 'line'), (DARK, (27, 28, 30) if new else (33, 32, 31), .60 if new else .34, 0, 'dark'), (GREY, (43, 46, 49) if new else (41, 40, 38), .55 if new else .34, 0, 'grey'), (STEEL, (170, 172, 173) if new else (120, 116, 110), .80 if new else .56, 1, 'steel'), ((0, 0, 0), (12, 12, 13), .35, 0, 'black'), ((160, 165, 160), (196, 192, 180) if new else (140, 134, 122), .6, 0, 'pale')])
    body, line, dark, grey, steel = (z[q] for q in ('body', 'line', 'dark', 'grey', 'steel')); painted = np.clip(body + line + dark + grey, 0, 1)
    # wheels: darker centres, a pale rim, a bright tread
    W = is_('wheelset'); axle = {'wheelset_driving': (0, .94), 'wheelset_leading': (2.134, .94), 'wheelset_trailing': (-2.578, .94), 'bogie_wheelset_1': (5.715, .47), 'bogie_wheelset_2': (3.81, .47), 'tender_wheelset_1': (-6.144, .53), 'tender_wheelset_2': (-8.0, .53), 'tender_wheelset_3': (-11.55, .53), 'tender_wheelset_4': (-13.45, .53)}; r = np.zeros(len(P), np.float32); R = np.ones(len(P), np.float32); w0 = np.zeros(len(P), np.float32)
    for n, (az, ar) in axle.items():
        q = is_('/' + n) | np.isin(part, [i for i, x in enumerate(names) if x.split('/')[-1] == n])
        if q.any(): az = (Z[q].min() + Z[q].max()) / 2; ay = (Y[q].min() + Y[q].max()) / 2; r[q] = np.hypot(Y[q] - ay, Z[q] - az); ar = r[q & (aX < .80)].max() if (q & (aX < .80)).any() else ar; R[q] = ar; w0[q] = 1
    face = w0 * S(.35, .7, abs(Nn[:, 0])) * (X * Nn[:, 0] > 0); band = r / R; rim = face * S(.885, .895, band) * (1 - S(.962, .972, band)) * (aX > .70); tyre = w0 * np.maximum(S(.955, .965, band), (1 - face) * S(.93, .94, band)); hub = w0 * (1 - rim) * (1 - tyre) * painted
    if FINISH != 'Null':
        coat((10, 27, 70) if new else (58, 29, 23), hub * (1 - dark * .0), .80 if new else .34, 0); coat((214, 208, 192) if new else (126, 118, 104), rim, .66 if new else .30, 0); coat((150, 151, 152) if new else (112, 107, 101), tyre, .82 if new else .66, 1)
    smoke = is_('chimney') | (is_('boiler') & (Z > 3.75)) 
    if new:
        coat((24, 25, 27), smoke * body, .66, 0); tone = .94 + .12 * wide; rgb *= tone[:, None]; sm *= .95 + .07 * mid; sm -= .10 * (1 - A) * painted; height = .03 * noise(60, 9) * painted
        coat((60, 52, 42), .22 * S(1.5, .4, Y) * mid * (1 - steel) + .16 * (1 - A) * S(.35, .7, mid), .45); coat((34, 30, 26), .35 * (1 - A) * steel, .5)
    if worn:
        coat((36, 35, 34), smoke * body, .30, 0); low = S(1.75, .45, Y); big = S(.42, .66, wide); flow = noise((17, .9, 17), 21) * .6 + noise((41, 2.1, 41), 23) * .4; flow = S(.50, .78, flow) * side * S(.36, .64, fbm((1.6, 1.1, 1.6), 25)) * (.55 if SHEET == 'tender' else 1); under = np.exp(-U / .30) * side * (U < 8); wash = S(.36, .70, noise((9, .5, 9), 31) * .7 + .3 * mid)
        coat((92, 89, 82), painted * (.16 + .50 * up + .28 * side * wash) * S(.30, .72, .5 * wide + .5 * mid) * (1 - .6 * smoke), .33)                                                       # black faded grey by weather
        coat((22, 21, 20), painted * flow * .62 * (Y > 1.0), .62); coat((118, 112, 101), painted * S(.62, .80, noise((23, 1.1, 23), 27)) * side * S(.45, .70, fbm(1.7, 28)) * .34 * (Y > 1.7), .22)                      # dark and chalky runs
        coat((88, 74, 58), painted * up * S(.38, .66, mid) * .52 * (Y < 3.3), .10); coat((74, 60, 45), (painted * .85 + steel * .35) * low * (.30 + .60 * mid), .14, .2)                     # ash and track dust
        soot = np.exp(-((Z - 5.0) / 2.6) ** 2) * S(2.9, 3.6, Y) * (up > .05) if SHEET == 'engine' else 0 * Y; coat((15, 14, 14), soot * (.45 + .5 * mid), .08)
        rusty = S(.50, .72, .55 * fbm(7, 41, 5) + .45 * (1 - A)) + .8 * under * S(.45, .7, mid) + .55 * low * S(.55, .72, fbm(9, 43)); rust = M(np.tile(c(74, 37, 21), (len(P), 1)), c(126, 66, 32), S(.35, .7, fine)); coat(rust, painted * rusty * .80 * (1 - .5 * w0), .07, 0); coat(rust, steel * .35 * S(.55, .8, mid) * (1 - A), .2, .4)
        run = under * S(.52, .74, noise((31, 1.4, 31), 51)); coat((104, 56, 30), painted * run * .55 * (Y > 1.2), .12)                                                                      # rust running down from bolts and bands
        lime = S(.56, .72, noise((19, .8, 19), 61)) * side * (is_('boiler') & (Z < -.2) & (Y < 2.95) & (Y > 1.7)); coat((158, 152, 138), lime * .38 * S(.4, .6, mid), .10)
        chip = S(.30, .62, E) * S(.50, .60, .5 * fine + .5 * mid) * painted; coat((104, 98, 92), chip * .72, .46, .75); oil = np.exp(-(r / .20) ** 2) * w0 + is_('rod', 'link', 'lever', 'crosshead', 'arm') * .55; coat((20, 17, 14), np.clip(oil, 0, 1) * S(.42, .62, mid) * .62, .82)
        grease = steel * (1 - w0) * S(.45, .7, noise((11, 11, 3), 71)); coat((46, 38, 30), grease * .5, .72, .6); sm = np.clip(sm * (.74 + .52 * fine), .02, .9); height = .30 * np.clip(rusty, 0, 1) * painted * fine + .05 * noise(45, 9) - .30 * chip + .10 * chip * 0
    if FINISH == 'Null':
        Q = nul[on][:, :3]; bare = np.exp(-((Q - c(30, 36, 36)) ** 2).sum(1) / .16 ** 2); prime = np.clip(1 - steel * (1 - rim), 0, 1) * (1 - bare); rgb[:] = c(34, 35, 36); sm[:] = .3; me[:] = 0; coat((138, 134, 130), steel, .48, 1); tone = 137 + 14 * (wide - .5) + 8 * (fine - .5); coat(np.stack([tone, tone * 1.0, tone * 1.03], 1).astype(np.float32) / 255, prime, .33, 0)
        fill = fbm(3.1, 81, 5); spot = S(.585, .600, fill); coat((183, 166, 148), prime * spot, .12, 0); coat((160, 152, 146), prime * S(.560, .585, fill) * (1 - spot) * .5, .22); weld = S(.35, .6, E) * S(.5, .62, mid); coat((150, 148, 146), prime * weld * .55, .5, .8); brush = noise((3, 60, 60), 83); sm += .05 * (brush - .5) * prime; coat((96, 92, 88), prime * .30 * (1 - A), .2); coat((140, 138, 135), tyre, .7, 1); height = .16 * spot * prime + .05 * fine
    if SHEET == 'engine':                                                                # edges of the exterior sheet that show inside the cab take the cab's colours
        inside = is_('cab_shell') & (Z > -4.96) & (Z < -1.9) & (aX < 1.262) & (Y > 1.39) & (Y < 3.55); low = inside & (Y < 2.40) & (aX < 1.12); coat((44, 74, 62) if new else (52, 67, 56) if worn else (137, 137, 141), low * 1., .7 if new else .33, 0)
        reveal = is_('cab_shell') & (aX > 1.20) & (aX < 1.305) & (abs(Nn[:, 0]) < .3) & (Y > 2.35) & (Y < 3.3) & (Z < -2.6); coat((26, 27, 29) if new else (33, 32, 31), reveal * 1., .5 if new else .3, 0)
    keep = z['black'] * (1 - painted); coat((12, 12, 13), keep, .35, 0)
else:
    WALL, GREEN, BLACK, BRASS, STEEL, RED = (118, 128, 118), (62, 80, 76), (32, 34, 33), (150, 112, 48), (132, 146, 152), (160, 34, 28); new = FINISH == 'DVRT_New'; worn = FINISH == 'DVRT'
    z = zones([(WALL, (152, 163, 143) if new else (128, 134, 116), .72 if new else .36, 0, 'wall'), ((88, 104, 98), (152, 163, 143) if new else (128, 134, 116), .72 if new else .36, 0, 'wall2'), (GREEN, (38, 66, 58) if new else (44, 60, 53), .72 if new else .36, 0, 'green'), (BLACK, (25, 27, 29) if new else (32, 32, 31), .66 if new else .40, 0, 'black'), (BRASS, (206, 156, 78) if new else (150, 110, 58), .80 if new else .58, .72, 'brass'), (STEEL, (184, 186, 188) if new else (146, 144, 139), .78 if new else .60, .75, 'steel'), (RED, (168, 20, 14) if new else (134, 27, 19), .78 if new else .46, 0, 'red'), ((240, 236, 226), (238, 234, 222) if new else (206, 198, 178), .6, 0, 'white'), ((28, 56, 70), (24, 52, 72) if new else (34, 48, 56), .28, 0, 'seat'), ((228, 182, 20), (232, 176, 16), .6, 0, 'yellow'), ((4, 4, 4), (9, 9, 10), .4, 0, 'dead')])
    wall = np.clip(z['wall'] + z['wall2'], 0, 1); green, black, brass, steel, red = (z[q] for q in ('green', 'black', 'brass', 'steel', 'red')); painted = np.clip(wall + green + black + red, 0, 1); shell = is_('cab_shell', 'cab_door', 'rear_door', 'roof_hatch', 'cab_front_window')
    edge = 2.400 + 0 * Y; dado = wall * shell * (1 - S(edge - .003, edge + .003, Y)); stripe = wall * shell * S(edge - .003, edge + .001, Y) * (1 - S(edge + .017, edge + .021, Y)); roof = wall * shell * S(-.35, -.6, ny) * (Y > 3.2); floor = black * shell * (up > .7) * (Y < 1.5)
    if FINISH != 'Null':
        coat((44, 74, 62) if new else (52, 67, 56), dado, .74 if new else .34); coat((196, 156, 72) if new else (140, 116, 66), stripe, .7 if new else .34); coat((224, 219, 200) if new else (178, 170, 148), roof, .6 if new else .26)
    dirt = S(.40, .70, .55 * wide + .45 * mid)
    if new: rgb *= (.96 + .08 * wide)[:, None]; coat((40, 34, 28), painted * .30 * (1 - A) * S(.35, .65, mid), .4); sm *= .93 + .10 * mid; height = .03 * noise(70, 9)
    if worn:
        coat((70, 60, 48), wall * (1 - A) * .65 * (.4 + .6 * mid), .18); coat((58, 50, 40), painted * S(2.0, 1.4, Y) * (.25 + .6 * mid), .16); flow = S(.55, .80, noise((21, 1.0, 21), 21) * .65 + noise((47, 2.3, 47), 23) * .35) * side * S(.42, .66, fbm(2.2, 25)); coat((74, 60, 44), wall * flow * .50, .30); coat((44, 38, 33), roof * S(.35, .75, wide) * .62 + wall * S(3.0, 3.6, Y) * .30 * mid, .14)
        hand = np.exp(-((Y - 2.42) / .22) ** 2) * wall * S(.45, .7, mid); coat((66, 58, 46), hand * .34, .58); chip = S(.28, .60, E) * S(.49, .60, .5 * fine + .5 * mid); coat((112, 106, 98), painted * chip * .80, .48, .8); under = np.exp(-U / .22) * side * (U < 8); rust = M(np.tile(c(80, 42, 24), (len(P), 1)), c(124, 68, 36), S(.35, .7, fine)); coat(rust, painted * (S(.60, .76, .5 * fbm(8, 41, 5) + .5 * (1 - A)) * .7 + under * S(.60, .78, noise((29, 1.6, 29), 51)) * .5 * (1 - .6 * black)), .1)
        coat((74, 50, 26), brass * (.30 + .6 * (1 - A)) * S(.3, .7, mid), .34, .8); coat((62, 52, 42), steel * (1 - A) * .5, .3, .6); coat((58, 52, 46), black * (1 - floor) * S(.45, .75, mid) * .36 * up, .12); sm = np.clip(sm * (.74 + .52 * fine), .03, .9); height = -.25 * chip + .06 * noise(55, 9)
    if FINISH == 'Null':
        tone = 137 + 14 * (wide - .5) + 8 * (fine - .5); prime = np.clip(wall + green + black * shell * (1 - floor) + black * (~shell), 0, 1) * (1 - z['seat']); coat(np.stack([tone, tone, tone * 1.03], 1).astype(np.float32) / 255, prime, .33, 0); fill = fbm(4.2, 81, 5); spot = S(.585, .600, fill); coat((183, 166, 148), prime * spot, .12, 0); coat((96, 92, 88), prime * .4 * (1 - A), .2); coat((150, 148, 146), prime * S(.35, .6, E) * S(.5, .62, mid) * .5, .5, .8); height = .16 * spot * prime + .05 * fine
# ---- back to a sheet; unused pixels keep the old zones in the new colours, then edges are bled outwards, never into a patch of another colour (small parts such as gauge rings sit on a single pixel)
def sheet(v, fallback):
    a = np.array(fallback, np.float32); a[on] = v; have = on.copy()
    for _ in range(10):
        s = np.zeros_like(a); n = np.zeros(on.shape, np.float32)
        for q in ((0, 1), (0, -1), (1, 0), (-1, 0)): h = np.roll(have, q, (0, 1)) & (np.abs(np.roll(old[..., :3], q, (0, 1)) - old[..., :3]).max(2) < .10); s += np.roll(a, q, (0, 1)) * h[..., None]; n += h
        f = ~have & (n > 0); a[f] = s[f] / n[f][:, None]; have |= f
    return a
lut = old[..., :3].reshape(-1, 3); q = (O * 15.99).astype(int); key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]; cnt = np.bincount(key, minlength=4096).astype(np.float32); full = np.c_[rgb, me, sm]; mean = np.stack([np.bincount(key, full[:, i], 4096) for i in range(5)], 1) / np.maximum(cnt, 1)[:, None]
u = np.array([[i >> 8, i >> 4 & 15, i & 15] for i in range(4096)]); have = np.nonzero(cnt > 30)[0]; best = have[((u[:, None] - u[None, have]) ** 2).sum(2).argmin(1)]; lq = (lut * 15.99).astype(int); back = mean[best[lq[:, 0] * 256 + lq[:, 1] * 16 + lq[:, 2]]].reshape(N, N, 5)
full = sheet(full, back); hh = sheet(height[:, None], np.zeros((N, N, 1)))[..., 0]; os.makedirs(OUT, exist_ok=True); b = lambda a: np.clip(a * 255 + .5, 0, 255).astype(np.uint8)
Image.fromarray(np.dstack([b(full[..., :3]), np.full((N, N), 255, np.uint8)])).save(f'{OUT}/5AT_{SHEET}_albedo.png', compress_level=3); Image.fromarray(np.dstack([b(full[..., 3])] + [np.full((N, N), 255, np.uint8), np.zeros((N, N), np.uint8)] + [b(full[..., 4])])).save(f'{OUT}/5AT_{SHEET}_metallic.png', compress_level=3)
hh = blur(hh); s = 1.6 if FINISH == 'DVRT' else .8; dx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) * s; dy = (np.roll(hh, 1, 0) - np.roll(hh, -1, 0)) * s; ok = on & np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1); dx, dy = np.clip(dx, -.6, .6) * ok, np.clip(dy, -.6, .6) * ok; v = np.dstack([-dx, -dy, np.ones_like(dx)]); v /= np.linalg.norm(v, axis=2, keepdims=True); Image.fromarray(b(v * .5 + .5)).save(f'{OUT}/5AT_{SHEET}_normal.png', compress_level=3)
print('W13 painted', SHEET, FINISH, 'smooth %.2f' % sm.mean(), 'bright %.2f' % rgb.mean())
