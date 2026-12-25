"""The hooter of the 5AT (voice A, chosen by James on 25 December 2026) and the two voices it was chosen from.
Three livelier voices for the 5AT's hooter, at the same two pitches as before (450 Hz and its third, 1350 Hz).

    python hooter_voices.py OUT_FOLDER      writes the clips and choose_hooter.html
    build.py                                writes the four clips of the chosen voice into the Unity project

What real single-note whistles do and the present hooter does not (measured 25 December 2026, see HOOTER_RESEARCH.md): the note wobbles by 6 to 20 cents, every overtone flutters
on its own and the high ones most, steam is heard over the note up to 14 kHz, the note slides up as the steam builds and sinks as it is shut off, and it may squeak just before it speaks.
No recording is used; only those measurements. Four layers, each something the game's own LayeredAudio can play:
    steam   opens first and closes last      note, over   as now, but alive      speak   heard once at the start of each blow (a long loop, silent after its first moment)
Pitch follows boiler pressure times pull, so the handle can be played.
"""
import sys, os, json, wave, numpy as np
from multiprocessing import Pool
from chuff import SR, write
from audition import loud, small
import hooter as now
NOTE, LENGTH = 450.0, 12
N = LENGTH * SR; T = np.arange(N) / SR; F = np.fft.rfftfreq(N, 1 / SR)

VOICES = {
    # note/over: overtone -> dB. cents: wobble. flutter: unsteadiness of the tone. rough: fast flutter that growls. air: steam against the note (dB). ring: steam caught by the bell (dB)
    'A': dict(name='British', cents=6, flutter=.13, rough=.03, air=-23, ring=-27, tilt=5200, chirp=.10, under=-12,
              note={1: 0, 2: -23, 3: -13, 4: -31, 5: -21, 6: -33, 7: -26, 8: -40, 9: -31, 11: -35, 13: -40}, over={2: -30, 4: -29, 5: -23, 6: -22, 7: -31, 9: -14, 12: -29, 15: -22, 18: -33, 21: -30}),
    'B': dict(name='American', cents=13, flutter=.21, rough=.13, air=-18, ring=-19, tilt=3600, chirp=.30, under=-6,
              note={1: 0, 2: -14, 3: -8, 4: -20, 5: -14, 6: -23, 7: -18, 8: -28, 9: -22, 10: -31, 11: -26, 12: -34, 13: -29, 15: -33, 17: -37}, over={2: -17, 4: -20, 5: -16, 6: -14, 7: -23, 9: -11, 10: -27, 12: -20, 15: -18, 18: -25, 21: -24, 24: -30, 27: -31}),
    'C': dict(name='In between', cents=9, flutter=.17, rough=.07, air=-20.5, ring=-23, tilt=4400, chirp=.18, under=-9,
              note={1: 0, 2: -18, 3: -10, 4: -25, 5: -17, 6: -28, 7: -21, 8: -33, 9: -26, 10: -37, 11: -30, 13: -34, 15: -39}, over={2: -23, 4: -24, 5: -19, 6: -17, 7: -27, 9: -12, 12: -24, 15: -20, 18: -29, 21: -27, 24: -35}),
}
rms = lambda x: np.sqrt((x ** 2).mean())
db = lambda v: 10 ** (v / 20)


def noise(g, shape):
    """Endless noise with a given spectrum, level 1; it joins up at the ends."""
    x = np.fft.irfft(shape(F) * np.exp(2j * np.pi * g.random(len(F))), N); return x / rms(x)


def slow(g, low, high): return noise(g, lambda f: ((f >= low) & (f <= high)) / np.maximum(f, 1) ** .5)


def clips(k):
    v = VOICES[k]; g = np.random.default_rng(dict(A=5, B=6, C=7)[k]); out = {}
    for layer, parts, wild in (('note', v['note'], 1), ('over', {1: v['under'], 3: 0, **v['over']}, 1.35)):
        cents = v['cents'] * wild * (.75 * slow(g, .4, 6) + .66 * slow(g, 6, 28)); bend = np.cumsum(2 ** (cents / 1200) - 1) / SR; bend -= T / LENGTH * bend[-1]; turn = 2 * np.pi * NOTE * (T + bend)
        push = v['flutter'] * wild * (.6 * slow(g, .5, 5) + .8 * slow(g, 5, 24)) + v['rough'] * wild * slow(g, 24, 85); x = np.zeros(N)
        for m, level in parts.items():
            order = m if layer == 'note' else max(1, m / 3); own = push * order ** .35 + v['flutter'] * .8 * wild * (1 - 1 / (1 + order)) * slow(g, 2, 34)
            x += db(level) * np.exp(np.clip(own, -1.6, .9)) * np.sin(m * turn + g.random() * 6.283)
        main = 1 if layer == 'note' else 3
        ring = noise(g, lambda f: sum(np.exp(-((f - NOTE * m) / (28 + 14 * m ** .7)) ** 2) * db(-3 * abs(m - main)) for m in (1, 3, 5, 7, 9)))
        puff = noise(g, lambda f: (f > 900) * (f / 3000) ** .5 / (1 + (f / 7000) ** 3))                       # steam that comes in time with the note, so it belongs to it
        x += rms(x) * wild * (db(v['ring']) * ring + db(v['air'] - 3) * puff * (1 + .8 * np.sin(main * turn)) * np.exp(np.clip(push, -1, .8))); out[layer] = x / rms(x)
    gust = np.exp(.22 * slow(g, .6, 9) + .10 * slow(g, 9, 60)); out['steam'] = noise(g, lambda f: (f > 180) * (f / v['tilt']) ** .8 / (1 + (f / v['tilt']) ** 2) / (1 + (f / 13500) ** 8)) * gust; out['steam'] /= rms(out['steam'])
    # the squeak: the bell first catches a high step, slides, and drops into its note
    t = T[:int(.30 * SR)]; f = NOTE * np.interp(t, (0, .03, .09, .14, .3), (2.55, 3.05, 2.86, 2.05, 1.95)); e = np.interp(t, (0, .012, .05, .10, .17, .3), (0, 1, .55, .8, .15, 0)) * (1 + .25 * np.interp(t, T[:len(t)], slow(g, 20, 90)[:len(t)]))
    s = np.zeros(N); p = 2 * np.pi * np.cumsum(f) / SR; s[:len(t)] = e * (np.sin(p) + .22 * np.sin(2 * p + 1) + .10 * np.sin(3 * p)); out['speak'] = s * v['chirp'] / .8
    return out


# loudness of each layer against the hooter drive (pull; the top fifth needs 14 bar), and pitch against pressure x pull
LEVELS = dict(note=now.NOTE_LEVEL, over=now.OVER_LEVEL, steam=[(0, 0), (.015, .30), (.10, .62), (.35, .80), (.80, .92), (1, 1)], speak=[(0, 0), (.04, 0), (.12, .7), (.5, .9), (1, 1)])
PITCH = [(0, .88), (.05, .915), (.12, .945), (.30, .968), (.50, .981), (.75, .991), (1, 1)]


def blow(c, k, pull, bar):
    n = len(pull); v = VOICES[k]; x = now.drive(pull, bar); step = np.interp((bar + 1) / 22 * pull, *zip(*PITCH)); out = np.zeros(n); gain = dict(note=1, over=.80, steam=db(v['air']) * 1.25, speak=1)
    for layer, curve in LEVELS.items():
        level = np.interp(x, *zip(*curve)); on = level >= .01; i = np.arange(n); start = np.where(on & ~np.r_[False, on[:-1]], i, 0); start = np.maximum.accumulate(start)                # every layer starts from its beginning, as in the game
        rate = step if layer != 'steam' else np.ones(n); walk = np.r_[0, np.cumsum(rate)[:-1]]; pos = (walk - walk[start]) % N; a = c[layer]; out += gain[layer] * level * on * np.interp(pos, np.arange(N + 1), np.append(a, a[0]))
    return out


def game(folder, k='A'):
    """The four clips as the game plays them, as loud to the ear as the hooter they replace. The curves in W13Sound.cs are LEVELS and PITCH above."""
    c = clips(k); pull = np.ones(4 * SR); a, o = now.loops(); pos = (np.arange(len(pull)) * now.pitch(21)).astype(int) % len(a); before = {1: .24 * a[pos] + o[pos], .75: np.interp(.75, *zip(*now.NOTE_LEVEL)) * a[pos]}
    ratio = {p: loud(before[p][SR:]) / loud(blow(c, k, pull * p, 21)[SR:]) for p in before}; s = np.sqrt(ratio[1] * ratio[.75]); print('hooter: old/new loudness ratio by pull', {p: round(float(r / s), 2) for p, r in ratio.items()})
    for layer, x in dict(note=c['note'], overtone=.80 * c['over'], steam=db(VOICES[k]['air']) * 1.25 * c['steam']).items(): x = x * s; write(f'{folder}/5at_hooter_{layer}_loop.wav', x); print('hooter', layer, 'peak', round(float(abs(x).max()), 2))
    # 30 seconds at half rate, silent after the squeak, so that a long blow does not squeak again
    y = c['speak'][:int(.30 * SR) // 2 * 2]; n = len(y) // 2; y = np.fft.irfft(np.fft.rfft(y)[:n // 2 + 1], n) / 2 * s; y[-200:] *= np.linspace(1, 0, 200); out = np.zeros(30 * SR // 2); out[:n] = y; print('hooter speak peak', round(float(abs(y).max()), 3))
    with wave.open(f'{folder}/5at_hooter_speak_loop.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR // 2); w.writeframes((out * 32767).astype('<i2').tobytes())


line = lambda s, *k: np.interp(np.arange(int(s * SR)) / SR, *zip(*k))
PASSAGES = {
    'full': ('One full pull', 'Full boiler, handle right open', line(4.0, (0, 0), (.16, 1), (3.1, 1), (3.35, 0)), 21),
    'half': ('Gentle, then right open', 'Half pull first, then the note breaks upward', line(5.4, (0, 0), (.35, .5), (2.3, .55), (2.7, 1), (4.3, 1), (4.75, 0)), 21),
    'crossing': ('Two long, one short, one long', 'The American crossing call', line(8.6, (0, 0), (.15, .75), (1.7, .75), (1.95, 0), (2.4, 0), (2.55, .75), (4.0, .75), (4.25, 0), (4.6, 0), (4.72, .8), (5.05, .8), (5.25, 0), (5.6, 0), (5.8, .78), (7.0, .78), (8.0, .25), (8.3, 0)), 20),
    'played': ('Playing the handle', 'Swelling and falling, as a driver would', line(6.8, (0, 0), (.5, .25), (1.1, .8), (1.7, .35), (2.4, .85), (2.9, .5), (3.6, 1), (4.5, 1), (5.2, .5), (6.2, .08), (6.4, 0)), 21),
}


def voice(k):
    if k == 'now':
        a, o = now.loops(); a, o = np.append(a, a[0]), np.append(o, o[0]); out = {}; i = np.arange(len(a))
        for n, (_, _, p, bar) in PASSAGES.items(): x = now.drive(p, bar); pos = np.arange(len(p)) * now.pitch(bar) % (len(a) - 1); out[n] = np.interp(x, *zip(*now.NOTE_LEVEL)) * np.interp(pos, i, a) + np.interp(x, *zip(*now.OVER_LEVEL)) * np.interp(pos, i, o)
    else: c = clips(k); out = {n: blow(c, k, p, bar) for n, (_, _, p, bar) in PASSAGES.items()}
    return k, {n: x / loud(x) for n, x in out.items()}


if __name__ == '__main__':
    dst = sys.argv[1]; os.makedirs(dst, exist_ok=True)
    with Pool(4) as p: res = dict(p.map(voice, ['now', *VOICES]))
    top = max(np.quantile(abs(x), .9998) for o in res.values() for x in o.values()); data = {}
    for k, o in res.items():
        for n, x in o.items(): x = np.tanh(x / top * .95) * .95; write(f'{dst}/{k}_{n}.wav', x); data[f'{k}_{n}'] = small(x)
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hooter_page.html'), encoding='utf-8').read()
    open(f'{dst}/choose_hooter.html', 'w', encoding='utf-8').write(page.replace('/*ROWS*/', json.dumps([[n, a, b] for n, (a, b, *_) in PASSAGES.items()])).replace('/*DATA*/', json.dumps(data))); print(os.path.getsize(f'{dst}/choose_hooter.html') // 1024, 'KB')
