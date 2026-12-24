"""The fine layer of old paint that repeats over the worn finish: small chips, pits, scratches and brush grain, about 1.7 m to the picture. Made here from random numbers; it wraps at every edge.
python paint/detail.py OUT_FOLDER"""
import sys, math, numpy as np; from PIL import Image
N = 1024; R = np.random.default_rng(1957); f = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N))
def grain(lo, hi, slope=1.):
    """Random relief whose lumps are between N/hi and N/lo pixels wide, scaled to a spread of 1."""
    w = np.fft.fft2(R.standard_normal((N, N))) * np.where(f > 0, np.maximum(f, 1e-6) ** -slope, 0) * np.exp(-(f / hi) ** 2) * (1 - np.exp(-(f / lo) ** 2)); a = np.fft.ifft2(w).real; return a / a.std()
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
where = grain(3, 9); lumps = grain(26, 170, .9); mark = lumps * .8 + where * .7 + .25 * grain(120, 400, 0); chips = S(1.80, 2.15, mark); rim = S(1.45, 1.80, mark) * (1 - chips); pits = S(2.15, 2.5, grain(90, 260, 0) * .85 + .5 * where)
scratch = np.zeros((N, N))
for _ in range(420):
    x, y = R.random(2) * N; a = R.normal(math.pi / 2, .5) if R.random() < .6 else R.random() * math.pi; L = 12 + R.exponential(38); s = np.arange(0, L, .5); bow = R.normal(0, .004); X = x + s * np.cos(a + bow * s); Y = y + s * np.sin(a + bow * s); v = R.uniform(.25, 1) * np.sin(np.pi * s / L) ** .5; i, j = np.floor(Y).astype(int), np.floor(X).astype(int); fy, fx = Y - i, X - j
    for di, dj, w in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)): np.maximum.at(scratch, ((i + di) % N, (j + dj) % N), v * w)
tone = 3.4 * grain(60, 420, .2) + 3.0 * grain(6, 60, .8) - 21 * chips + 6 * rim - 16 * pits + 15 * scratch; tone = 128 + tone - tone.mean(); warm = 2.2 * chips
height = -1.3 * chips + .25 * rim - .8 * pits - .55 * scratch + .10 * grain(60, 420, .2) + .22 * grain(8, 40, .6); dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * .5; dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * .5
n = np.dstack([-dx * .55, -dy * .55, np.ones_like(dx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); b = lambda a: np.clip(a + .5, 0, 255).astype(np.uint8)
Image.fromarray(np.dstack([b(tone + warm), b(tone), b(tone - warm)])).save(sys.argv[1] + '/oldpaint_a.png'); Image.fromarray(b((n * .5 + .5) * 255)).save(sys.argv[1] + '/oldpaint_n.png'); print('W13 old paint: spread %.1f, chips %.1f%%' % (tone.std(), chips.mean() * 100))
