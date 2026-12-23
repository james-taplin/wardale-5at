"""Whistle-only pre4 voicing; all chuff, fan and burner inputs are protected.

The approved Aeolus-derived single-note body is preserved, with headroom for
a louder top end. A quiet exact second harmonic blooms only in the final
15 percent of native flow. Native DV still handles valves, onset/release,
steam consumption, Doppler and spatial/mixer processing.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'audio_work/100_pre4_whistle'
RATE = 48000
FUNDAMENTAL = 450.0
BODY_SCALE = 1.25
TOP_FRACTION = .35
MIN_PITCH = .94
APPROVED = ROOT / 'audio_work/100_timbre_v2/hooter/5at_single_note_hooter_loop.wav'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)))


def db(x):
    return float(20 * np.log10(max(float(x), 1e-15)))


def read(path):
    with wave.open(str(path), 'rb') as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def body_volume(flow):
    x = np.clip(flow, 0, 1)
    # Body file is 1.25 times approved. Below .70 this equals the old .8*x^.67
    # effective level; the increase is concentrated in the top of the pull.
    return .64 * x ** .67 + .36 * smoothstep(.70, 1, x)


def top_volume(flow):
    return smoothstep(.85, 1, flow)


def pressure_pitch(pressure_abs):
    return MIN_PITCH + (1 - MIN_PITCH) * np.sqrt(np.clip((pressure_abs - 1) / 21, 0, 1))


def write(name, x, loop=False):
    assert np.isfinite(x).all() and abs(x).max() < .98
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.rint(x * 32767).astype('<i2')
    unchanged = False
    if path.exists():
        with wave.open(str(path), 'rb') as previous:
            unchanged = ((previous.getnchannels(), previous.getsampwidth(), previous.getframerate(), previous.getnframes()) ==
                         (1, 2, RATE, len(pcm)) and previous.readframes(len(pcm)) == pcm.tobytes())
    if not unchanged:
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
    y = pcm.astype(float) / 32768
    result = dict(path=name, rate=RATE, channels=1, format='PCM16', seconds=len(y) / RATE,
                  sha256=sha(path), peak_dbfs=db(abs(y).max()), rms_dbfs=db(rms(y)),
                  dc=float(y.mean()), clipped_samples=int(np.sum(abs(pcm.astype(np.int32)) >= 32767)))
    if loop:
        result['seam_step'] = float(abs(y[0] - y[-1]))
        result['seam_vs_p99_step'] = float(abs(y[0] - y[-1]) / max(np.quantile(abs(np.diff(y)), .99), 1e-12))
    return result


def circular(x, position):
    return np.interp(np.asarray(position) % len(x), np.arange(len(x) + 1), np.r_[x, x[0]])


def render(body, top, flow, pressure_abs, current=False):
    """Offline ordered native source model, including layer threshold restarts.

    No cab mixer, attenuation, Doppler or engine output. The flow envelope is
    supplied here, not a replacement for the unchanged physical control.
    """
    pitch = (.96 + .04 * np.sqrt(flow)) if current else pressure_pitch(pressure_abs)
    gains = [.8 * flow ** .67] if current else [body_volume(flow), top_volume(flow)]
    sources = [body] if current else [body, top]
    output = np.zeros(len(flow))
    for source, gain in zip(sources, gains):
        # Native LayeredAudio stops below .01 and restarts the source at0.
        active = gain >= .01
        starts = np.flatnonzero(active & ~np.r_[False, active[:-1]])
        ends = np.flatnonzero(active & ~np.r_[active[1:], False]) + 1
        for start, end in zip(starts, ends):
            position = np.cumsum(pitch[start:end]) - pitch[start]
            output[start:end] += circular(source, position) * gain[start:end]
    return output


def envelope(seconds, strength=1):
    t = np.arange(round(seconds * RATE)) / RATE
    return strength * smoothstep(0, .055, t) * (1 - smoothstep(seconds - .12, seconds, t))


def main():
    protected = [p for p in (ROOT / 'audio_work/100_timbre_v2').rglob('*') if p.is_file()]
    protected += [p for p in (ROOT / 'PROTO 5AT/Assets/5AT/Electrical').glob('*.wav')]
    protected += [ROOT / 'runtime/Wardale5ATAudio.cs', ROOT / 'unity_src/Editor/Proto5ATExhaustAudio098.cs']
    before = {str(p): sha(p) for p in protected}
    OUT.mkdir(parents=True, exist_ok=True)
    old = read(APPROVED)
    assert len(old) == 6 * RATE
    body = old * BODY_SCALE

    # Isolate the approved body's fundamental analytically. Doubling its phase
    # creates its second harmonic, never a separately tuned note/register.
    spectrum = np.fft.fft(body)
    frequencies = np.fft.fftfreq(len(body), 1 / RATE)
    harmonic = np.fft.ifft(2 * spectrum * ((frequencies > 444) & (frequencies < 456)))
    phase = np.unwrap(np.angle(harmonic))
    fundamental_amplitude = float(np.median(abs(harmonic)))
    # Use the captured second harmonic's relative phase. A source may begin at
    # another phase at the top-flow threshold; its frequency remains an exact
    # octave, and the fundamental dominates at every possible starting phase.
    h2 = np.sum(body * np.exp(-2j * np.pi * FUNDAMENTAL * 2 * np.arange(len(body)) / RATE))
    h1 = np.sum(body * np.exp(-2j * np.pi * FUNDAMENTAL * np.arange(len(body)) / RATE))
    offset = float(np.angle(h2) - 2 * np.angle(h1))
    top = TOP_FRACTION * fundamental_amplitude * np.cos(2 * phase + offset)
    top -= top.mean()

    records = [write('5at_single_note_hooter_pre4_body_loop.wav', body, True),
               write('5at_single_note_hooter_pre4_top_octave_loop.wav', top, True)]
    checks = []
    def check(ok, caption):
        checks.append(dict(passed=bool(ok), check=caption))

    flow = np.linspace(0, 1, 10001)
    bv, tv = body_volume(flow), top_volume(flow)
    check(np.all(np.diff(bv) >= -1e-12) and bv[0] == 0 and bv[-1] == 1,
          'body native curve monotonic and exactly0..1')
    check(np.all(tv[flow <= .85] == 0) and tv[-1] == 1 and np.all(np.diff(tv) >= -1e-12),
          'octave bloom silent through85percent and smooth tofull')
    check(np.max(abs(BODY_SCALE * bv[flow <= .7] - .8 * flow[flow <= .7] ** .67)) < 1e-12,
          'approved effective body loudness preserved below70percent pull')
    check(abs(body).max() + abs(top).max() < .60,
          'worst possible two-source phase peak below.60FS before native spatial mix')
    check(np.all(np.diff(pressure_pitch(np.linspace(1, 22, 10001))) >= 0),
          'genuine pressure pitch curve monotonic')
    check(abs(pressure_pitch(22) - 1) < 1e-12 and abs(pressure_pitch(1) - .94) < 1e-12,
          'full boiler450Hz falls gently to423Hz atzero gauge')

    # Common phases and reset-phase uncertainty are both covered numerically.
    fft = np.fft.rfft(body)
    ff = np.fft.rfftfreq(len(body), 1 / RATE)
    def harmonic_amplitude(x, h):
        z = np.fft.rfft(x)
        return float(abs(z[np.argmin(abs(ff - FUNDAMENTAL * h))]) * 2 / len(x))
    fundamental_a = harmonic_amplitude(body, 1)
    body_octave_a = harmonic_amplitude(body, 2)
    top_octave_a = harmonic_amplitude(top, 2)
    octave_dominance_range = [db(fundamental_a / (body_octave_a + top_octave_a)),
                             db(fundamental_a / abs(top_octave_a - body_octave_a))]
    check(octave_dominance_range[0] > 8,
          'full-register fundamental remains more than8dB above the octave at every relative source phase')
    def band_power(x, centre):
        z = abs(np.fft.rfft(x)) ** 2
        return float(z[abs(ff - centre) < 4].sum())
    fundamental_power = band_power(body, 450)
    strongest = max(band_power(body, h * 450) for h in range(2, 12))
    check(10 * np.log10(fundamental_power / strongest) > 12,
          'fundamental remains at least12dB stronger than every other body partial')
    check(band_power(top, 900) / max(float(np.sum(abs(np.fft.rfft(top)) ** 2)), 1e-20) > .999,
          'top layer is only the exact second harmonic, no chord or suboctave')

    # A/B at authentic proposed gain, not RMS-matched: listen for peak increase.
    preview = []
    cues = []
    at = 0.
    for strength in (.35, .70, .88, 1.0):
        f = envelope(2.6, strength)
        p = np.full(len(f), 22.)
        a = render(old, None, f, p, True)
        b = render(body, top, f, p)
        section = np.r_[a, np.zeros(round(.35 * RATE)), b, np.zeros(round(.65 * RATE))]
        preview.append(section)
        cues.append(dict(flow=strength, current_starts_s=at, proposed_starts_s=at + 2.95,
                         body_gain_db_at_plateau=db(BODY_SCALE * float(body_volume(strength)) /
                                                        max(.8 * strength ** .67, 1e-20))))
        at += len(section) / RATE
    records.append(write('previews/01_current_then_pre4_at_each_pull.wav', np.concatenate(preview)))

    f = envelope(12, 1.)
    p = np.linspace(22, 1, len(f))
    # The native flow collapses only in the last1bar; do not let a zero-pressure
    # sound continue simply because the handle stays pulled.
    f = np.minimum(f, np.clip(p - 1, 0, 1))
    fall = render(body, top, f, p)
    records.append(write('previews/02_pressure_falling_21_to_0bar.wav', fall))

    trill = np.zeros(6 * RATE)
    for start, seconds, strength in [(.25, .38, .70), (.85, .35, .85), (1.4, .4, 1), (2.05, 2.8, 1)]:
        f = envelope(seconds, strength)
        x = render(body, top, f, np.full(len(f), 22.))
        k = round(start * RATE)
        trill[k:k + len(x)] += x
    records.append(write('previews/03_trills_then_full_blow.wav', trill))

    for item in records:
        check(item['clipped_samples'] == 0, 'no clipped PCM: ' + item['path'])
        check(abs(item['dc']) < .001, 'bounded DC: ' + item['path'])
        if 'seam_vs_p99_step' in item:
            check(item['seam_vs_p99_step'] < 2, 'loop seam an ordinary waveform step: ' + item['path'])
    check(all(sha(Path(p)) == value for p, value in before.items()),
          'all protected chuffs fan burner runtime and prior audio bytes unchanged')

    sources = json.loads((ROOT / 'audio_work/100_timbre/SOURCES.json').read_text())
    report = dict(status='offline pre4 whistle-only candidate; native integration and listening pending',
                  parent_body=str(APPROVED), parent_body_sha256=sha(APPROVED),
                  source_provenance=sources[0], body_scale=BODY_SCALE,
                  top_harmonic=2, top_fraction_of_fundamental=TOP_FRACTION,
                  common_fundamental_hz=FUNDAMENTAL, independently_tuned_voices=0,
                  full_body_gain_db_vs_pre3=db(BODY_SCALE / .8),
                  worst_phase_peak_bound=float(abs(body).max() + abs(top).max()),
                  full_register_octave_below_fundamental_db_arbitrary_start_phase=octave_dominance_range,
                  native_curves=dict(master=1, body='0.64*x^0.67 +0.36*smoothstep(0.70,1,x)',
                                     octave='smoothstep(0.85,1,x)',
                                     pitch='0.94+0.06*sqrt(clamp((Pabs-1)/21,0,1))'),
                  pressure_examples=[dict(gauge_bar=p, nominal_hz=450*float(pressure_pitch(p + 1)))
                                     for p in [21, 15, 10, 5, 3, 1, .5, 0]],
                  previews=cues, files=records, checks=checks,
                  failures=sum(not c['passed'] for c in checks),
                  protected_files=len(before), limits='Offline direct sound only. No Unity mixer/cab attenuation, audible pass-by, native pressure dynamics, or listening verdict. The sound changes do not modify physical controls, pressure consumption, chuffs, fans or burner.')
    (OUT / 'generation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['failures', 'protected_files', 'full_body_gain_db_vs_pre3', 'worst_phase_peak_bound', 'pressure_examples']}, indent=2))
    assert report['failures'] == 0


if __name__ == '__main__':
    main()
