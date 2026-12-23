"""Plays each voice the way the game would (single beats at low speed, then running loops) and makes one page to compare them.

python audition.py OUT_FOLDER     writes the clips and choose.html
"""
import sys, os, base64, numpy as np, io, wave
from multiprocessing import Pool
from chuff import *
OLD = os.path.join(HERE, '../UnityProject/Assets/Wardale5AT/Audio')
WHEEL = np.pi * 1.88
SPEEDS = [('Slow', 15), ('Medium', 60), ('Fast', 120)]
LOADS = [('light', dict(low=.75, medium=.25)), ('heavy', dict(high=1.0))]
GAIN = dict(light=.34, heavy=1.0)
ramp = lambda x, *xy: np.interp(x, xy[::2], xy[1::2])
# how loud each running loop is at x beats a second
OLD_LOOPS = {12: (8, 0, 12, 1, 16, 1, 24, 0), 24: (16, 0, 24, 1, 28, 1, 36, 0), 36: (28, 0, 36, 1)}
NEW_LOOPS = {10: (7, 0, 9, 1, 11.5, 1, 12.8, 0), 14: (11.5, 0, 12.8, 1, 16.2, 1, 18, 0), 20: (16.2, 0, 18, 1, 23.5, 1, 26, 0), 29: (23.5, 0, 26, 1)}
OLD_SINGLE, NEW_SINGLE = (8, 1, 12, 0), (7, 1, 9, 0)


def bank(k):
    """Clips for one voice: single beats for each of the four beats of a turn, and the loops."""
    one, run = {}, {}
    for load in POWER:
        if k == 'now':
            for p in range(4): one[load, p] = [read(f'{OLD}/5at_{load}_phase{p}_take{t}.wav') for t in range(3)]
            for r in OLD_LOOPS: run[load, r] = read(f'{OLD}/5at_{load}_{r}chuffs_loop.wav')
        else:
            g = np.random.default_rng(11)
            for p in range(4): one[load, p] = [beat(VOICES[k], POWER[load], .62, g, BEATS[p]) for _ in range(3)]
            for r in NEW_LOOPS: run[load, r] = loop(VOICES[k], load, r, 2.4, g)
    return one, run


def play(b, old, kmh, load, seconds, rng):
    """kmh: speed at each moment (function of time)."""
    one, run = b; n = int(seconds * SR); t = np.arange(n) / SR; f = np.maximum(kmh(t) / 3.6 / WHEEL * 4, .01); turn = np.cumsum(f) / SR; out = np.zeros(n + SR); mix = dict(load)
    for at in np.flatnonzero(np.diff(np.floor(turn))):
        g = ramp(f[at], *(OLD_SINGLE if old else NEW_SINGLE))
        if g > 0:
            ld = max(mix, key=mix.get); x = one[ld, int(turn[at + 1]) % 4][rng.integers(3)]; out[at:at + len(x)] += g * x[:len(out) - at]
    for r, c in (OLD_LOOPS if old else NEW_LOOPS).items():
        g = ramp(f, *c)
        if g.max() > 0:
            pos = np.cumsum(f / r)
            for ld, w in mix.items(): x = run[ld, r]; out[:n] += g * w * np.interp(pos % len(x), np.arange(len(x) + 1), np.append(x, x[0]))
    return out[:n]


def loud(x):
    """Loudness roughly as the ear hears it, so that no voice wins only by being louder."""
    f = np.fft.rfftfreq(len(x), 1 / SR); X = np.abs(np.fft.rfft(x)) ** 2; s = f ** 2 + 1e-9; w = (12194 ** 2 * s ** 2 / ((s + 20.6 ** 2) * np.sqrt((s + 107.7 ** 2) * (s + 737.9 ** 2)) * (s + 12194 ** 2))) ** 2; w = .5 * w + .5 * (f > 45)
    return np.sqrt(2 * (X * w).sum() / len(x) ** 2)


def small(x):
    """The clip at 32 kHz, to keep the page light."""
    m = int(len(x) * 32000 / SR); y = np.fft.irfft(np.fft.rfft(x)[:m // 2 + 1], m) * m / len(x); f = io.BytesIO(); w = wave.open(f, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(32000)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); return base64.b64encode(f.getvalue()).decode()


def voice(k):
    b = bank(k); old = k == 'now'; out = {}; rng = np.random.default_rng(3)
    for sname, v in SPEEDS:
        for lname, mix in LOADS: x = play(b, old, lambda t: np.full(len(t), float(v)), mix, 4.5, rng); out[f'{sname} {lname}'] = x / loud(x) * GAIN[lname]
    x = play(b, old, lambda t: 2 + 108 * (t / 16) ** 1.25, dict(high=1.0), 16, rng); out['Pulling away'] = x / loud(x)
    m = int(.12 * SR)
    for q in out.values(): q[:m // 8] *= np.linspace(0, 1, m // 8); q[-m:] *= np.linspace(1, 0, m)
    return k, out


if __name__ == '__main__':
    dst = sys.argv[1]; os.makedirs(dst, exist_ok=True)
    with Pool(4) as p: res = dict(p.map(voice, ['now', 'A', 'B', 'C']))
    top = max(np.quantile(abs(x), .9995) for o in res.values() for x in o.values()); clip = {}
    for k, o in res.items():
        for name, x in o.items():
            x = np.tanh(x / top * 1.1) * .92; path = f'{dst}/{k}_{name.replace(" ", "_").lower()}.wav'; write(path, x); clip[k, name] = small(x); c, lo, hi = balance(x); print(f'{k:4s}{name:14s} centre {c:5.0f}  below160 {lo:3.0f}%  above2500 {hi:4.1f}%  rms {np.sqrt((x**2).mean()):.3f}')
    heads = dict(now=('Now', 'the sounds in 1.2'), A=('A', 'Crisp and modern'), B=('B', 'Deep and heavy'), C=('C', 'Built on a recording of a real 4-6-0'))
    rows = [(f'{s} {l}', f'{s}, {l} working', f'{v} km/h') for s, v in SPEEDS for l, _ in LOADS] + [('Pulling away', 'Pulling away, full regulator', '0 to 110 km/h, squeezed into 16 seconds')]
    body = ''.join(f'<tr><th scope="row">{t}<small>{d}</small></th>' + ''.join(f'<td><button aria-label="{heads[k][0]}, {t}" data-k="{k}"><i></i>Play</button><audio preload="auto" src="data:audio/wav;base64,{clip[k, n]}"></audio></td>' for k in heads) + '</tr>' for n, t, d in rows)
    open(f'{dst}/choose.html', 'w', encoding='utf-8').write('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Wardale 5AT chuffs</title><style>
:root{--g:#0f3b2c;--b:#f3f1ea;--o:#d9541e;--l:#c9c5b6}body{margin:0;background:var(--b);color:#1c1f1d;font:16px/1.45 "Segoe UI",sans-serif}main{max-width:980px;margin:0 auto;padding:28px 20px 60px}h1{font-size:28px;margin:0 0 6px}p{max-width:68ch;margin:0 0 18px}
table{border-collapse:collapse;width:100%}th,td{padding:9px 8px;border-top:1px solid var(--l);text-align:left;vertical-align:middle}thead th{border:0;vertical-align:bottom;font-size:20px}small{display:block;font-weight:400;font-size:13px;color:#565b57}
button{font:inherit;width:100%;min-height:42px;border:1px solid var(--g);background:#fff;color:var(--g);border-radius:4px;cursor:pointer;position:relative;overflow:hidden}button[data-k=now]{border-color:#8a8d86;color:#4c504b}button:hover{background:#e6ece6}button:focus-visible{outline:3px solid var(--o);outline-offset:2px}button.on{background:var(--g);color:#fff}button i{position:absolute;left:0;bottom:0;height:4px;width:0;background:var(--o)}
</style><main><h1>Wardale 5AT: choose a chuff</h1><p>Play across a row to compare. Every clip in a row is set to the same loudness, so listen to the character, not the volume. These are only samples: nothing is built into the locomotive until you choose. You can mix, for example “A, but deeper”.</p><table><thead><tr><th></th>''' + ''.join(f'<th scope="col">{a}<small>{b}</small></th>' for a, b in heads.values()) + '</tr></thead><tbody>' + body + '''</tbody></table></main><script>
let cur;document.querySelectorAll('button').forEach(b=>{const a=b.nextElementSibling,i=b.firstChild,off=()=>{b.classList.remove('on');b.lastChild.data='Play';i.style.width=0;if(cur===stop)cur=null},stop=()=>{a.pause();a.currentTime=0;off()};a.onended=off;a.ontimeupdate=()=>{if(!a.paused)i.style.width=100*a.currentTime/a.duration+'%'};b.onclick=()=>{const was=cur===stop;if(cur)cur();if(!was){cur=stop;a.play();b.classList.add('on');b.lastChild.data='Stop'}}})</script></html>''')
    print(os.path.getsize(f'{dst}/choose.html') // 1024, 'KB')
