"""Direct old/new fan response preview using ONLY the accepted source PCM.

No source edit or Unity import. This does not model game attenuation or mixing.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'PROTO 5AT/Assets/5AT/Electrical/5AT_draught_fan.wav'
OUT = ROOT / 'audio_work/100_pre4_fan_preview'
RATE = 48000
OLD = [(0, 0), (.1, .12), (.35, .36), (.7, .72), (1, 1)]
NEW = [(0, 0), (.1, .28), (.3, .62), (.6, .84), (1, 1)]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def curve(points, x):
    # new Keyframe(time,value) has zero in/out tangents, so use the actual
    # cubic-Hermite interpolation rather than a linear amplitude shortcut.
    out = np.zeros_like(x)
    for (a, y), (b, z) in zip(points[:-1], points[1:]):
        inside = (x >= a) & (x <= b)
        t = np.clip((x[inside] - a) / (b - a), 0, 1)
        out[inside] = y + (z - y) * t*t*(3 - 2*t)
    return out


def smooth(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x*x*(3 - 2*x)


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x)**2)))


def db(x):
    return float(20*np.log10(max(float(x), 1e-15)))


def write(name, x):
    assert np.isfinite(x).all() and abs(x).max() < .98
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.rint(x * 32767).astype('<i2')
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm.tobytes())
    return dict(path=name, sha256=sha(p), seconds=len(x)/RATE, peak_dbfs=db(abs(x).max()),
                rms_dbfs=db(rms(x)), clipped_samples=int(np.sum(abs(pcm.astype(np.int32)) >= 32767)))


def render(loop, speed, current):
    pitch = (.65 + .55 * speed) if current else (.88 + .27 * speed)
    level = .30 * curve(OLD if current else NEW, speed)
    position = np.cumsum(pitch) - pitch[0]
    x = np.interp(position % len(loop), np.arange(len(loop)+1), np.r_[loop, loop[0]])
    return x * level


def main():
    before = sha(SOURCE)
    with wave.open(str(SOURCE), 'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes()) == (22050,1,2,88200)
        original = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)/32768
    # Exact duration and integer-bin Fourier interpolation preserve the original
    # 4-second periodic PCM, without introducing any new motor/noise source.
    n = 4 * RATE
    spec = np.zeros(n//2+1, dtype=complex)
    raw = np.fft.rfft(original)
    spec[:len(raw)] = raw
    loop = np.fft.irfft(spec, n) * n / len(original)
    OUT.mkdir(parents=True, exist_ok=True)
    joined, cues, outputs = [], [], []
    at = 0.
    for speed in [.25, .30, .60, 1.0]:
        t = np.arange(round(3 * RATE)) / RATE
        # Illustrative smoothed powered state, not a new control/physics model.
        flow = speed * smooth(0,.25,t) * (1 - smooth(2.7,3,t))
        old, new = render(loop, flow, True), render(loop, flow, False)
        section = np.r_[old, np.zeros(round(.35*RATE)), new, np.zeros(round(.65*RATE))]
        outputs.append(write(f'fan_{round(speed*100)}percent_current_then_pre4.wav', section))
        old_gain, new_gain = float(.3*curve(OLD,np.array([speed]))[0]), float(.3*curve(NEW,np.array([speed]))[0])
        cues.append(dict(powered_speed=speed,current_starts_s=at,pre4_starts_s=at+3.35,
                         current_gain=old_gain,pre4_gain=new_gain,
                         relative_gain_db=db(new_gain/max(old_gain,1e-15)),
                         current_pitch=.65+.55*speed,pre4_pitch=.88+.27*speed))
        joined.append(section);at += len(section)/RATE
    outputs.append(write('all_current_then_pre4_at_25_30_60_100percent.wav',np.concatenate(joined)))
    report = dict(source=str(SOURCE),source_sha256=before,source_unchanged=sha(SOURCE)==before,
                  method='Original accepted mono22050 PCM, Fourier-interpolated to mono48k for preview only. Current/proposed native response modeled with actual zero-tangent Hermite volume curves, fixed .30 master, and respective pitch curves. No RMS matching or limiter.',
                  cues=cues,outputs=outputs,
                  limits='Direct raw response preview. Native spatial rolloff, cabin/Engine mixer, other locomotive noises, listener hardware and actual electrical/smoothed-state trajectory excluded. Does not establish in-game audibility.')
    (OUT/'generation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (OUT/'README.md').write_text('Fan response preview only\n\nEach file plays current then proposed at the named powered speed. The combined file runs25,30,60,100percent in that order. Both use the accepted original PCM and unchanged.30maximum gain, without loudness matching. Only response/pitch changes are heard. No game attenuation or mixer is modeled; this is not a listening verdict. No source or Unity asset has been changed.\n',encoding='utf-8')
    print(json.dumps(dict(source_sha256=before,source_unchanged=report['source_unchanged'],cues=cues),indent=2))
    assert report['source_unchanged'] and all(x['clipped_samples']==0 for x in outputs)


if __name__ == '__main__':
    main()
