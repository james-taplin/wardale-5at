"""Writes the 5AT's exhaust clips in the voice James chose (B, deep and heavy) and the four hooter clips (A, British).

    python build.py            writes into the Unity project (python build.py hooter: only the hooter)
Levels: a beat in the running loop and the same beat on its own share one gain, so the change-over at 7 to 9 beats a second is not heard. That gain makes each load
as loud to the ear as 1.2's was, plus a little, so the balance against the wheels, the fan and the hooter stays as approved.
"""
import sys, numpy as np
from multiprocessing import Pool
from chuff import *
from audition import loud
from hooter_voices import game as hooter
VOICE = VOICES['B']; OUT = os.path.join(HERE, '../UnityProject/Assets/Wardale5AT/Audio')
EAR = {l: float(loud(read(f'{HERE}/../../source-release-1.2/Wardale 5AT Source 1.2/UnityProject/Assets/Wardale5AT/Audio/5at_{l}_12chuffs_loop.wav'))) for l in POWER}         # loudness of 1.2's 12-beat loops
LOUDER = 1.15
def limit(x, top=.93, knee=.70): a = abs(x); return np.where(a > knee, np.sign(x) * (knee + (top - knee) * np.tanh((a - knee) / (top - knee))), x)


def bank(load):
    g = np.random.default_rng(dict(low=21, medium=22, high=23)[load]); one = {(p, k): beat(VOICE, POWER[load], .62, g, BEATS[p]) for p in range(4) for k in range(3)}; run = {r: loop(VOICE, load, r, 4.0, g) for r in RATES}
    gain = EAR[load] * LOUDER / loud(run[10]); rows = []
    for (p, k), x in one.items(): write(f'{OUT}/5at_{load}_phase{p}_take{k}.wav', limit(x * gain))
    for r, x in run.items():
        x = x * gain * min(1, EAR[load] * LOUDER * (1 + .10 * np.log2(r / 10)) / (loud(x) * gain)); write(f'{OUT}/5at_{load}_{r}chuffs_loop.wav', limit(x)); rows.append(f'{load:7s}{r:3d}/s  ear {loud(x):.4f}  peak {abs(x).max():.2f}  over the limiter {100 * (abs(x) > .7).mean():.3f}%  centre {balance(x)[0]:.0f} Hz')
    return rows + [f'{load:7s}single  peak {max(abs(x * gain).max() for x in one.values()):.2f}']


if __name__ == '__main__':
    if 'hooter' in sys.argv: hooter(OUT); sys.exit()
    print('1.2:', {l: round(e, 4) for l, e in EAR.items()})
    with Pool(3) as p: print('\n'.join(r for rows in p.map(bank, POWER) for r in rows))
    hooter(OUT)
