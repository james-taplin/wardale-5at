"""Prints the balance and beat clarity of each voice, next to the sounds in 1.2."""
import sys, numpy as np, glob, os
from multiprocessing import Pool
from chuff import *
def clarity(x, rate):
    """How far the loudness falls between beats (dB): a loop with none of this is only noise."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same')); p = int(SR / rate); k = len(e) // p; m = e[:k * p].reshape(k, p); return float(np.median(20 * np.log10(m.max(1) / (m.min(1) + 1e-6))))
def one(k):
    v = VOICES[k]; r = np.random.default_rng(5); out = []
    for l in POWER:
        x = np.concatenate([beat(v, POWER[l], .62, r) for _ in range(4)]); c, lo, hi = balance(x); out.append(f'{k} {l:7s} single  centre {c:5.0f}  below160 {lo:3.0f}%  above2500 {hi:4.1f}%  peak {abs(x).max():.2f}')
    for rate in RATES:
        x = loop(v, 'high', rate, 2, r); c, lo, hi = balance(x); out.append(f'{k} high    {rate:2d}/s    centre {c:5.0f}  below160 {lo:3.0f}%  above2500 {hi:4.1f}%  dip {clarity(x, rate):4.1f} dB  peak {abs(x).max():.2f}')
    return out
if __name__ == '__main__':
    with Pool(3) as p:
        for o in p.map(one, VOICES): print('\n'.join(o))
