"""Which spots of a sheet look alike in every known skin. The 1.2 blue livery and all skins are laid over each other; spots that share one colour in all of them get one label (a plain signal colour, no artwork).
New parts take their paint only from spots with the label of the place they stand on (Model/place.py). Otherwise a lid that is blue everywhere else turns yellow in the one skin that has yellow wheels.
python paint/agree.py SKIN_FOLDER_PREFIX...      each prefix with _engine and _tender behind it holds one skin; writes paint/zones/alike_engine.png and alike_tender.png"""
import sys, os, numpy as np; from PIL import Image, ImageFilter
Z = os.path.dirname(os.path.abspath(__file__)) + '/zones/'; N = 1024; LEVELS = (0, 64, 128, 191, 255)
for sheet in ('engine', 'tender'):
    files = [f'{Z}New_{sheet}_albedo.png'] + [p for p in (f'{s}_{sheet}/5AT_{sheet}_albedo.png' for s in sys.argv[1:]) if os.path.exists(p)]; assert len(files) == len(sys.argv), 'a skin is missing'
    V = np.stack([np.asarray(Image.open(f).convert('RGB').resize((N, N), Image.NEAREST if i == 0 else Image.BOX).filter(ImageFilter.BoxBlur(0 if i == 0 else 1)), np.int16).reshape(-1, 3) for i, f in enumerate(files)], 1)      # pixel, picture, colour
    near = np.array([40] + [66] * (len(files) - 1), np.int32) ** 2; label = np.zeros(N * N, np.uint8); rest = np.arange(N * N); code = np.zeros(N * N, np.uint64)
    for i in range(V.shape[1]):
        for c in range(3): code = code * np.uint64(1099511628211) + (V[:, i, c] // 52).astype(np.uint64) + np.uint64(1)
    for n in range(1, 120):
        k, first, count = np.unique(code[rest], return_index=True, return_counts=True); b = count.argmax()
        if count[b] < 60: break
        lead = np.median(V[rest[code[rest] == k[b]]], 0).astype(np.int16); ok = np.ones(len(rest), bool)
        for i in range(V.shape[1]): d = V[rest, i].astype(np.int32) - lead[i]; ok &= (d * d).sum(1) < near[i]
        if not ok.any(): code[rest[code[rest] == k[b]]] = np.arange((code[rest] == k[b]).sum(), dtype=np.uint64); continue
        label[rest[ok]] = n; rest = rest[~ok]
    # specks and seams inside a larger group join it, and so does what fits nowhere
    label = label.reshape(N, N); best = np.zeros((N, N), np.int32); own = np.zeros((N, N), np.int32); whose = np.zeros((N, N), np.uint8); r = 4; y0, y1 = np.clip(np.arange(N) - r, 0, N), np.clip(np.arange(N) + r + 1, 0, N)
    for n in range(1, label.max() + 1):
        I = np.zeros((N + 1, N + 1), np.int32); I[1:, 1:] = (label == n).cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32); s = I[y1][:, y1] - I[y0][:, y1] - I[y1][:, y0] + I[y0][:, y0]; own = np.where(label == n, s, own); up = s > best; best[up] = s[up]; whose[up] = n
    take = (label == 0) & (best > 0) | (own < 24) & (best > 49); label = np.where(take, whose, label).reshape(-1)
    show = np.array([[LEVELS[(q := i * 37 % 125) // 25], LEVELS[q // 5 % 5], LEVELS[q % 5]] for i in range(125)], np.uint8)
    Image.fromarray(show[label].reshape(N, N, 3)).save(f'{Z}alike_{sheet}.png'); print('W13', sheet, len(files) - 1, 'skins', label.max(), 'groups, no group %.3f' % (label == 0).mean(), 'largest', np.sort(np.bincount(label) / N / N)[::-1][:6].round(3))
