"""Exhaust beats for the Wardale 5AT.

A beat is made the way a real one is. Steam leaves the cylinder fast and then slower, and the pitch and loudness of the
roar follow the speed of the jet: bright and hard at the start, darker and softer as it dies. Added to that are the low
push of the pressure pulse and the ring of the chimney. Every number is in a voice, so the voices can be compared.
Voice C takes its roar from real beats instead: twelve releases of a Hall class 4-6-0 leaving Moor Street, recorded by
keithpeter (freesound 125211, CC0).
"""
import numpy as np, wave, os
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
HALL = os.path.join(HERE, '../../audio_work/100_timbre/sources/freesound_125211_preview_mono48.wav')

VOICES = {
    # peak: where the roar is strongest (Hz) at full jet speed; low: weight of the push; crack: hard edge at the start
    'A': dict(name='Crisp and modern', peak=410, slope=.70, low=.50, thump=76, ring=.36, pipe=98, crack=.40, hiss=.060, rise=.006, hold=.105, tail=.33, real=0),
    'B': dict(name='Deep and heavy',   peak=260, slope=.86, low=.85, thump=58, ring=.50, pipe=82, crack=.24, hiss=.034, rise=.009, hold=.150, tail=.42, real=0),
    'C': dict(name='Recorded steam',   peak=350, slope=.70, low=.55, thump=66, ring=.22, pipe=88, crack=.18, hiss=.048, rise=.008, hold=.125, tail=.37, real=.72),
}
EDGES = np.geomspace(35, 15000, 27)
CENTRES = np.sqrt(EDGES[1:] * EDGES[:-1])


def read(path):
    w = wave.open(path); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    x = x.reshape(-1, w.getnchannels()).mean(1); r = w.getframerate()
    if r != SR:
        n = int(len(x) * SR / r); X = np.fft.rfft(x); Y = np.zeros(n // 2 + 1, complex); k = min(len(X), len(Y)); Y[:k] = X[:k]; x = np.fft.irfft(Y, n) * n / len(x)
    return x


def write(path, x):
    x = np.asarray(x); os.makedirs(os.path.dirname(path) or '.', exist_ok=True); w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    d = np.random.default_rng(1).triangular(-1, 0, 1, len(x)) / 32768; w.writeframes((np.clip(x + d, -1, 1) * 32767).astype('<i2').tobytes()); w.close()


_gain = {}
def gains(m):
    """Band filters for one transform length, worked out once."""
    if m not in _gain:
        f = np.fft.rfftfreq(m, 1 / SR); lf = np.log(np.maximum(f, 1)); c = np.log(CENTRES); G = np.zeros((len(c), len(f)), np.float32)
        for i in range(len(c)):
            a = c[i - 1] if i else -9; b = c[i + 1] if i + 1 < len(c) else 99
            up = (lf >= a) & (lf <= c[i]); dn = (lf > c[i]) & (lf <= b); G[i, up] = 1 if i == 0 else .5 - .5 * np.cos(np.pi * (lf[up] - a) / (c[i] - a)); G[i, dn] = 1 if i + 1 == len(c) else .5 + .5 * np.cos(np.pi * (lf[dn] - c[i]) / (b - c[i]))
        G[0, f < 24] = 0; G[-1, f > 15500] = 0; _gain[m] = G
    return _gain[m]


def bands(x):
    """Splits a sound into narrow bands that add up to the original again."""
    m = 1 << int(np.ceil(np.log2(len(x)))); return np.fft.irfft(np.fft.rfft(x, m) * gains(m), m, axis=1)[:, :len(x)]


_hall = None
def hall():
    """Twelve real beats, each cut from just before its start, with the station hum taken out and the balance evened."""
    global _hall
    if _hall is None:
        x = read(HALL); h = SR // 200; e = np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same')); _hall = []; t = 46.35
        for _ in range(12):
            a = int(t * SR); k = a + np.argmax(e[a:a + int(.62 * SR)]); start = k
            while start > a and e[start] > .16 * e[k]: start -= 1
            _hall.append(x[start:start + int(.62 * SR)].copy()); t = k / SR + .30
    return _hall


def beat(v, power, seconds, rng, first=1.0):
    """One beat. power 0 (drifting) to 1 (full regulator, full gear); seconds: how long the steam takes to leave."""
    n = int(seconds * SR); t = np.arange(n) / SR; soft = 1 - power
    room = min(1, seconds / .62); rise = v['rise'] * (1 + 2.2 * soft); hold = v['hold'] * (.75 + .45 * power) * room ** .8; push = min(v['tail'], seconds * .62)
    jet = (1 - np.exp(-t / rise)) ** 1.6 * (.34 * np.exp(-t / .022) + .52 * np.exp(-(t / hold) ** 1.8) + .22 * np.exp(-(t / push) ** 1.7)); jet /= jet.max(); jet *= .5 + .5 * power
    wob = np.interp(t, np.arange(0, seconds + .03, .011), rng.normal(0, 1, int(seconds / .011) + 4)[:len(np.arange(0, seconds + .03, .011))]); jet = jet * np.clip(1 + .07 * wob, .7, 1.4)
    if v['real']:
        h = hall()[rng.integers(12)]; src = np.zeros(n); k = min(n, len(h)); src[:k] = h[:k]; hb = bands(src); lvl = np.sqrt(np.convolve(src ** 2, np.ones(900) / 900, 'same')) + .004; hb = hb / lvl     # keep its grain, not its loudness
        nb = bands(rng.normal(0, 1, n)); norm = lambda q: q / (np.sqrt((q ** 2).mean(1, keepdims=True)) + 1e-9); src = v['real'] * norm(hb) + (1 - v['real']) * norm(nb)
    else:
        src = bands(rng.normal(0, 1, n)); src /= np.sqrt((src ** 2).mean(1, keepdims=True))
    out = np.zeros(n); width = np.log(EDGES[1] / EDGES[0])
    for i, f in enumerate(CENTRES):
        s = f / (v['peak'] * np.maximum(jet, .05)); shape = s ** .9 / (1 + s ** 2) ** (.45 + v['slope'] * .5)      # broad hump that moves down as the jet slows
        ring = 1 + v['ring'] * sum(np.exp(-((f / (v['pipe'] * k) - 1) / .11) ** 2) / k ** .5 for k in (1, 2, 3, 4, 5))
        out += src[i] * shape * ring * jet ** 1.7
    out /= np.sqrt((out[:int(.12 * SR)] ** 2).mean()) + 1e-9; out *= .20
    # the push: one pressure pulse, rounded, ringing down once or twice
    a = np.exp(-t / .045) * (1 - np.exp(-t / .004)); fr = v['thump'] * (1 + .5 * np.exp(-t / .018)); out += v['low'] * (.45 + .55 * power) * .42 * a * np.sin(2 * np.pi * np.cumsum(fr) / SR)
    # the hard edge: a few thousandths of a second of mid-range noise
    c = bands(rng.normal(0, 1, n)); m = (CENTRES > 500) & (CENTRES < 3600); e = c[m].sum(0); e /= np.sqrt((e ** 2).mean()); out += v['crack'] * power ** 1.5 * .28 * e * np.exp(-t / .011) * (1 - np.exp(-t / .0012))
    m = CENTRES > 3600; e = c[m].sum(0); e /= np.sqrt((e ** 2).mean()); out += v['hiss'] * (.6 + .4 * power) * e * jet
    fade = min(n, int(.18 * seconds * SR)); out[-fade:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, fade)); return out * first


BEATS = (1.0, .85, .95, .80)          # the four beats of a turn are never quite equal; that is what makes the rhythm
POWER = dict(low=.12, medium=.52, high=1.0)
LEVEL = dict(low=.30, medium=.62, high=.95)
RATES = (10, 14, 20, 29)              # beats a second in the running loops
def spell(rate): return min(.62, 1.75 / rate + .045) if rate else .62


def loop(v, load, rate, seconds, rng):
    """A running loop: every beat made separately, laid on a circle so that it repeats without a join.
    Between beats the chimney never goes silent: a steady bed of steam fills in more and more as the engine runs faster."""
    beats = int(round(seconds * rate / 4)) * 4; n = int(round(beats * SR / rate)); out = np.zeros(n); d = spell(rate)
    for k in range(beats):
        b = beat(v, POWER[load], d, rng, BEATS[k % 4] * rng.uniform(.93, 1.05)); at = int((k / rate + rng.normal(0, .012) / rate) * SR); np.add.at(out, (at + np.arange(len(b))) % n, b)
    f = np.fft.rfftfreq(n, 1 / SR); s = f / (v['peak'] * (.30 + .25 * POWER[load])); bed = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) * s ** .9 / (1 + s ** 2) ** (.45 + v['slope'] * .5) * (f > 40) / (1 + (f / 1400) ** 2), n)
    return out + bed / np.sqrt((bed ** 2).mean()) * np.sqrt((out ** 2).mean()) * np.interp(rate, RATES, (.40, .46, .54, .60))


def balance(x):
    X = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); ok = f > 20; return (X * f)[ok].sum() / X[ok].sum(), 100 * X[ok & (f < 160)].sum() / X[ok].sum(), 100 * X[f > 2500].sum() / X[ok].sum()
