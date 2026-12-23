"""Small repeating textures for the bare materials: wood grain, tread plate, brushed and stained metal. One picture is one metre (tread plate half)."""
import numpy as np, sys, os; from PIL import Image
out = sys.argv[1]; os.makedirs(out, exist_ok=True); R = np.random.default_rng(5); N = 1024
def noise(fx, fy, n=N):
    """Smooth repeating noise with fx, fy cells across the picture."""
    g = R.random((fy, fx)); x = np.arange(n) / n * fx; y = np.arange(n) / n * fy; i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); a = a[None]; b = b[:, None]; q = lambda dy, dx: g[(j + dy) % fy][:, (i + dx) % fx]
    return (q(0, 0) * (1 - a) + q(0, 1) * a) * (1 - b) + (q(1, 0) * (1 - a) + q(1, 1) * a) * b
def save(name, a, mode=None): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), mode).save(f'{out}/{name}.png')
def normal(h, k): dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; v = np.dstack([-dx, -dy, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2, keepdims=True); return v * .5 + .5
u = np.arange(N)[None] / N; warp = noise(6, 2) * .06 + noise(14, 4) * .02; rings = .5 + .5 * np.sin(2 * np.pi * (11 * (u + warp) + 1.2 * noise(5, 1))); fine = noise(420, 7) * .6 + noise(256, 14) * .4; h = .55 * rings + .45 * fine
dark, light = np.array([.125, .078, .046]), np.array([.30, .20, .122]); dirt = (.62 + .55 * noise(5, 5) * .7 + .25 * noise(23, 23)); a = (dark + (light - dark) * (h ** 1.3)[..., None]) * dirt[..., None]; save('wood_a', a); save('wood_n', normal(h, 1.6)); save('wood_m', np.dstack([np.zeros((N, N))] * 3 + [.22 + .22 * (1 - fine) * dirt]))
# tread plate: raised lozenges, alternately turned
y, x = np.mgrid[0:N, 0:N] / N * 16; cx, cy = x % 1 - .5, y % 1 - .5; turn = ((x.astype(int) + y.astype(int)) % 2 * 2 - 1) * np.pi / 4; p, q = cx * np.cos(turn) + cy * np.sin(turn), -cx * np.sin(turn) + cy * np.cos(turn); e = np.clip(1.15 - (np.abs(p) / .40) ** 2 - np.abs(q) / .095, 0, 1); e = np.minimum(e * 2.2, 1); wear = .5 * noise(7, 7) + .5 * noise(40, 40); a = .105 + .06 * wear + .17 * e * (.4 + wear); save('tread_a', np.dstack([a, a * .985, a * .96])); save('tread_n', normal(e, 3.2)); save('tread_m', np.dstack([.35 + .5 * e] * 3 + [.24 + .30 * e * (.5 + wear)]))
# metal: finger marks, stain and fine scratches; used as a tint over the metal's own colour
s = .60 * noise(9, 9) + .25 * noise(37, 37) + .15 * noise(150, 150); a = .70 + .42 * s; save('metal_a', np.dstack([a, a * (.97 + .03 * s), a * (.93 + .07 * s)])); save('metal_m', np.dstack([.55 + .55 * s] * 3 + [.30 + .42 * (.6 * s + .4 * noise(300, 11))]))
