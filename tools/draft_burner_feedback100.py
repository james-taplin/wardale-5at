"""Original short starting-burner feedback; no edits to existing motor/fan audio."""
from pathlib import Path
import hashlib
import json
import math
import random
import struct
import wave

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'audio_work/100_start_feedback'
RATE = 48000


def transient(length, strikes, seed, peak):
    rng = random.Random(seed)
    samples = []
    previous_noise = 0.0
    for i in range(round(length * RATE)):
        time = i / RATE
        noise = rng.uniform(-1, 1)
        high_noise = noise - previous_noise * .82
        previous_noise = noise
        value = 0.0
        for start, level, decay, frequency in strikes:
            elapsed = time - start
            if elapsed < 0:
                continue
            attack = min(1, elapsed / .0004)
            body = math.sin(2 * math.pi * frequency * elapsed) * math.exp(-elapsed / decay)
            edge = high_noise * math.exp(-elapsed / (decay * .32))
            value += level * attack * (.45 * body + .55 * edge)
        # The silence at each end is intentional, including a bounded tail.
        fade = min(1.0, time / .001, (length - time) / .006)
        samples.append(value * max(0, fade))
    scale = peak / max(abs(x) for x in samples)
    return [round(max(-1, min(1, x * scale)) * 32767) for x in samples]


MODE_GAIN = 14.0


def contactor(length, events, seed, peak):
    """Mechanical impact: broadband strike exciting damped inharmonic metal modes
    (two-pole resonators) plus a low body thump. No single pitched tone (cp92:
    the old sine-body transients sounded like water drops)."""
    rng = random.Random(seed)
    n = round(length * RATE)
    out = [0.0] * n
    for start, level, modes, thump in events:
        s0 = round(start * RATE)
        # excitation: 1.2 ms of shaped white noise with an instant attack
        exc = [rng.uniform(-1, 1) * math.exp(-i / (RATE * .0004)) for i in range(round(.0012 * RATE))]
        for freq, decay, amp in modes:
            r = math.exp(-1 / (decay * RATE))
            w = 2 * math.pi * freq / RATE
            a1, a2 = 2 * r * math.cos(w), -r * r
            y1 = y2 = 0.0
            for i in range(n - s0):
                x = exc[i] if i < len(exc) else 0.0
                y = x + a1 * y1 + a2 * y2
                y2, y1 = y1, y
                out[s0 + i] += level * amp * y * (1 - r) * MODE_GAIN
                if i > len(exc) and abs(y) < 1e-7:
                    break
        if thump:
            f, d, a = thump
            for i in range(n - s0):
                t = i / RATE
                out[s0 + i] += level * a * math.sin(2 * math.pi * f * t) * math.exp(-t / d) * min(1, t / .0006)
        # direct strike crack
        for i, x in enumerate(exc):
            if s0 + i < n:
                out[s0 + i] += level * .35 * x
    fade = [min(1.0, i / RATE / .0005, (length - i / RATE) / .008) for i in range(n)]
    out = [x * max(0, f) for x, f in zip(out, fade)]
    scale = peak / max(abs(x) for x in out)
    return [round(max(-1, min(1, x * scale)) * 32767) for x in out]


def write(name, samples):
    path = OUT / name
    with wave.open(str(path), 'wb') as stream:
        stream.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        stream.writeframes(struct.pack('<' + 'h' * len(samples), *samples))
    return {
        'name': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'samples': len(samples), 'peak': max(abs(x) for x in samples) / 32768,
        'first': samples[0], 'last': samples[-1],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # A damped contactor, not a pitched tone or an indication that flame exists.
    # cp92: louder relay (James) and a heavier contactor clunk when the starter drops out.
    # Relay pull-in: bright small-frame click with one armature bounce.
    relay_modes = [(1730, .011, 1.0), (2910, .007, .8), (4370, .005, .7), (6150, .003, .5), (870, .016, .35)]
    relay = contactor(.22, [(0, 1, relay_modes, (150, .008, .04)), (.009, .38, relay_modes, None)], 51001, .90)
    # Starter contactor drop-out: heavy steel armature hitting its stop, short rattle.
    clunk_modes = [(212, .020, .55), (517, .016, .85), (1043, .012, .85), (1689, .009, .75), (2731, .006, .6), (4120, .004, .45)]
    clunk = contactor(.30, [(0, 1, clunk_modes, (78, .030, .22)), (.021, .32, clunk_modes, None), (.034, .14, clunk_modes, None)], 51003, .90)
    # Two dry spark clicks per .24-second loop. No fuel roar or replacement whirr.
    sparks = transient(.24, [(0, 1, .0025, 4100), (.12, .92, .0025, 5700)], 51002, .45)
    rows = [write('5AT_start_accepted_relay.wav', relay), write('5AT_ignition_sparks_loop.wav', sparks),
            write('5AT_starter_off_clunk.wav', clunk)]
    assert all(r['peak'] < .91 and abs(r['first']) < 2 and abs(r['last']) < 2 for r in rows)
    (OUT / 'generation.json').write_text(json.dumps({
        'source': 'Original deterministic modal contactor synthesis (cp92) and spark transients; no borrowed samples',
        'rate': RATE, 'channels': 1, 'bits': 16,
        'binding': 'Accepted relay on STATE == 1; clunk when STARTER_RUN falls to 0; sparks only while IGNITION == 1',
        'preserved': 'Existing fan and burner motor audio assets and playback settings',
        'limits': 'Signal/headroom checks only; no subjective or game mix acceptance',
        'files': rows,
    }, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
