"""The hooter 1.3.0 first had, kept for comparison; the present one is in hooter_voices.py.

The 5AT's hooter: one stopped bell, 450 Hz, that breaks into its overtone when it is blown hard.

A stopped bell can only sound the odd steps of its note (1, 3, 5 ...). Blown harder than its mouth can hold, it jumps to the next one up, the third: three times the pitch, with the
old note left faintly underneath. Two loops are made, both from the same bell, so they never beat against each other:
  5at_hooter_note_loop.wav       the normal note, with breath
  5at_hooter_overtone_loop.wav   the overblown note, with more breath and a slight shake
"""
import sys, os, numpy as np
from chuff import SR, read, write, HERE
NOTE = 450.0
OUT = os.path.join(HERE, '../UnityProject/Assets/Wardale5AT/Audio')
LENGTH = 6                         # whole seconds, so every partial closes exactly


def wander(n, rng, depth, slowest, fastest):
    """A slow random drift that joins up at the ends."""
    f = np.fft.rfftfreq(n, 1 / SR); X = np.where((f >= slowest) & (f <= fastest), np.exp(2j * np.pi * rng.random(len(f))), 0); x = np.fft.irfft(X, n); return depth * x / np.sqrt((x ** 2).mean())


def breath(n, rng, shape):
    f = np.fft.rfftfreq(n, 1 / SR); x = np.fft.irfft(np.exp(2j * np.pi * rng.random(len(f))) * shape(f), n); return x / np.sqrt((x ** 2).mean())


def bell(partials, air, shake, seed):
    """partials: multiple of the note -> loudness in dB. Each is steadied by the bell but driven by turbulent steam, so level and pitch are never quite still."""
    n = LENGTH * SR; t = np.arange(n) / SR; rng = np.random.default_rng(seed); drift = np.cumsum(wander(n, rng, .0011 * (1 + shake), .5, 9)) / SR; common = 1 + wander(n, rng, .035 * (1 + 2 * shake), 2, 14); out = np.zeros(n)
    drift -= np.linspace(0, drift[-1], n)
    for k, db in partials.items():
        own = 1 + wander(n, rng, .05 * (1 + shake), 3, 30); out += 10 ** (db / 20) * common * own * np.sin(2 * np.pi * NOTE * k * (t + drift) + rng.random() * 6.28)
    peak = max(partials, key=partials.get) * NOTE
    near = breath(n, rng, lambda f: sum(np.exp(-((f - peak * m) / (90 * m ** .5)) ** 2) / m for m in (1, 2, 3)))            # steam caught by the bell
    free = breath(n, rng, lambda f: (f > 250) * (f / 1500) / (1 + (f / 2600) ** 2.6))                                       # steam that misses it
    return out + air * (.55 * near + .45 * free) * common


def loops():
    note = bell({1: 0, 2: -27, 3: -12, 4: -40, 5: -20, 7: -27, 9: -34, 11: -41}, .055, 0, 4)
    over = bell({1: -15, 3: 0, 5: -21, 6: -30, 9: -13, 15: -24}, .10, .6, 9)
    old = read(os.path.join(OUT, '5at_single_note_hooter_pre4_body_loop.wav')) if os.path.exists(os.path.join(OUT, '5at_single_note_hooter_pre4_body_loop.wav')) else None
    level = .256 if old is None else np.sqrt((old ** 2).mean()); return note * level / np.sqrt((note ** 2).mean()), over * level * .80 / np.sqrt((over ** 2).mean())


# how the locomotive mixes them: x is the "hooter drive", 0 to .8 from the pull alone and up to 1 when the boiler has 14 bar or more
NOTE_LEVEL = [(0, 0), (.02, .06), (.10, .22), (.30, .48), (.55, .68), (.80, .90), (.90, .92), (.955, .30), (1, .24)]
OVER_LEVEL = [(0, 0), (.89, 0), (.955, .82), (1, 1)]
def drive(pull, bar): return pull * (.8 + .2 * np.clip((bar - 13.3) / .7, 0, 1))
def pitch(bar): return .94 + .06 * np.sqrt(np.clip(bar / 21, 0, 1))


def blow(pull, bar, seconds):
    n = int(seconds * SR); t = np.arange(n) / SR; p, b = pull(t), bar(t); x = drive(p, b); a, o = loops(); pos = np.cumsum(pitch(b)) % len(a); i = np.arange(len(a) + 1); level = lambda c: np.interp(x, *zip(*c))
    return level(NOTE_LEVEL) * np.interp(pos, i, np.append(a, a[0])) + level(OVER_LEVEL) * np.interp(pos, i, np.append(o, o[0]))


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        for n, x in zip(('note', 'overtone'), loops()): write(f'{OUT}/5at_hooter_{n}_loop.wav', x); print(n, 'peak', round(abs(x).max(), 2), 'rms', round(float(np.sqrt((x ** 2).mean())), 3))
    else:
        d = sys.argv[1]; pull = lambda *k: (lambda t: np.interp(t, *zip(*k)))
        for name, p, b, s in (('full_pull_21_bar', pull((0, 0), (.25, 1), (3, 1), (3.2, 0)), 21, 3.6), ('light_pull_then_full_21_bar', pull((0, 0), (.3, .5), (2, .55), (2.4, 1), (4.4, 1), (4.8, .5), (5.6, .45), (5.8, 0)), 21, 6.2), ('full_pull_10_bar', pull((0, 0), (.25, 1), (3, 1), (3.2, 0)), 10, 3.6), ('two_short_one_long', pull((0, 0), (.1, .7), (.4, .7), (.5, 0), (.8, 0), (.9, .7), (1.2, .7), (1.3, 0), (1.7, 0), (1.9, 1), (4.2, 1), (4.4, 0)), 18, 4.8)):
            x = blow(p, lambda t: np.full(len(t), float(b)), s); write(f'{d}/hooter_{name}.wav', x); print(name, 'peak', round(abs(x).max(), 2))
