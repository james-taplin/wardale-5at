"""Original 5AT single-bell whistle study; NumPy + Python standard library only.

This is a geometry-constrained, perceptual synthesis, not a CFD/acoustic solution.
No samples, recordings, synthesis libraries, reverberation, or extra oscillating
bells are used.  See the generated DESIGN.md and measurements.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np


RATE = 48_000
LOOP_SECONDS = 4.0
ONSET_SECONDS = 0.50
RELEASE_SECONDS = 0.42
FUNDAMENTAL = 450.0
SEED = 5_098_501
GEOMETRY = {
    "model_outer_bell_diameter_m": 0.110,
    "model_inner_bell_diameter_m": 0.090,
    "model_central_stem_diameter_m": 0.028,
    "crown_to_inner_lip_m": 0.182,
    "crown_to_outer_lip_m": 0.194,
    "crown_to_languid_disc_m": 0.218,
    "assumed_open_end_correction_factor": 0.60,
    "note": "Visible mouth gap is not a measured fluid jet slit. Gas composition, actual sound speed, wall temperature, slit dimensions and jet feedback are unknown.",
}

# The second/fourth partials model weak jet nonlinearity. Stronger odd partials
# are consistent with a closed bell's quarter-wave resonances. These weights
# and noise spectra are artistic voicing parameters, not measured predictions.
VOICES = {
    "nominal": {
        "harmonics": [1.0, .095, .39, .045, .145, .020, .063, .012, .025],
        "breath": .090, "roughness": .010, "drive": 1.06,
        "description": "Balanced, throaty single bell; recommended starting candidate.",
    },
    "dark": {
        "harmonics": [1.0, .065, .31, .026, .080, .011, .024, .006, .009],
        "breath": .110, "roughness": .013, "drive": .98,
        "description": "Same 450 Hz bell pitch, softer upper harmonics and more breath; no octave-down layer.",
    },
    "clear": {
        "harmonics": [1.0, .115, .45, .060, .205, .032, .105, .020, .048],
        "breath": .070, "roughness": .007, "drive": 1.10,
        "description": "Same 450 Hz bell pitch, brighter odd harmonics and cleaner sustained jet.",
    },
}


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def periodic_noise(n: int, seed: int, kind: str) -> np.ndarray:
    """Periodic Fourier noise: every band and the complete loop share a period."""
    rng = np.random.default_rng(seed)
    freqs = np.fft.rfftfreq(n, 1 / RATE)
    z = rng.normal(size=len(freqs)) + 1j * rng.normal(size=len(freqs))
    hp = np.power(freqs / (freqs + 230.0), 2)
    lp = 1.0 / np.sqrt(1.0 + (freqs / 4200.0) ** 6)
    if kind == "breath":
        # Broad jet noise plus noisy excitation of the single bell's modes.
        modes = (.22 + .8 * np.exp(-.5 * ((freqs - FUNDAMENTAL) / 70) ** 2)
                 + .45 * np.exp(-.5 * ((freqs - 3 * FUNDAMENTAL) / 130) ** 2)
                 + .12 * np.exp(-.5 * ((freqs - 5 * FUNDAMENTAL) / 220) ** 2))
    else:
        modes = np.exp(-.5 * ((freqs - FUNDAMENTAL) / 18) ** 2)
    z *= hp * lp * modes
    z[0] = 0
    z[-1] = 0
    result = np.fft.irfft(z, n)
    return result / max(float(np.std(result)), 1e-12)


def circular_interp(values: np.ndarray, coordinate: np.ndarray) -> np.ndarray:
    p = np.mod(coordinate, len(values))
    a = p.astype(np.int64)
    f = p - a
    return values[a] * (1 - f) + values[(a + 1) % len(values)] * f


def tone(phase: np.ndarray, t: np.ndarray, voice: dict,
         pressure: np.ndarray | float = 1.0) -> np.ndarray:
    """A single fundamental and its partials, no independent chord frequencies."""
    p = np.asarray(pressure)
    # Integer multiples of loop frequency ensure all modulation also loops.
    wander = (.0070 * np.sin(2 * np.pi * 2.75 * t + .20)
              + .0035 * np.sin(2 * np.pi * 7.25 * t + 1.10)
              + .0016 * np.sin(2 * np.pi * 11.5 * t + 2.00))
    amp = (1 + voice["roughness"] * (
        .60 * np.sin(2 * np.pi * 3.75 * t + .30)
        + .27 * np.sin(2 * np.pi * 8.5 * t + 1.40)
        + .13 * np.sin(2 * np.pi * 13.25 * t + 2.30)))
    signal = np.zeros_like(phase)
    for harmonic, weight in enumerate(voice["harmonics"], 1):
        # Softer blows lose upper harmonic energy, not the physical fundamental.
        strength = np.power(np.maximum(p, 0), .12 * (harmonic - 1))
        offset = .10 * (harmonic - 1) ** .7
        signal += weight * strength * np.sin(harmonic * (phase + wander) + offset)
    # Weak smooth saturation approximates jet nonlinearity; no hard clipping.
    return np.tanh(signal * .62 * voice["drive"]) * amp


def synth_voice(name: str, voice: dict) -> dict[str, np.ndarray]:
    n = round(RATE * LOOP_SECONDS)
    t = np.arange(n) / RATE
    breath = periodic_noise(n, SEED, "breath")
    rattle = periodic_noise(n, SEED + 1, "mode")
    # Put the loop splice near a tone crest, where waveform slope is small.
    # Every partial/noise sample still repeats naturally; this is not a fade.
    phase = 2 * np.pi * FUNDAMENTAL * t + .5 * np.pi
    loop = tone(phase, t, voice) + voice["breath"] * .38 * breath
    loop += voice["roughness"] * .6 * rattle

    n_on = round(RATE * ONSET_SECONDS)
    u = np.arange(n_on) / RATE
    # Assumed transient air/steam mixture: 375 -> 450 Hz in about 0.25 s.
    # Ending phase is exactly the loop-start phase; onset amplitude starts zero.
    tau = .053
    freq_integral = FUNDAMENTAL * u + 75 * tau * np.exp(-u / tau)
    end_integral = (FUNDAMENTAL * ONSET_SECONDS
                    + 75 * tau * math.exp(-ONSET_SECONDS / tau))
    phase_on = 2 * np.pi * (freq_integral - end_integral) + .5 * np.pi
    local = u - ONSET_SECONDS
    air = circular_interp(breath, local * RATE)
    near_mode = circular_interp(rattle, local * RATE)
    env = smoothstep(u / .055)
    maturity = .25 + .75 * smoothstep(u / .23)
    start = (tone(phase_on, local, voice, maturity)
             + voice["breath"] * .38 * air
             + voice["roughness"] * .6 * near_mode) * env
    # Extra initial jet breath fades before the sustained part. Its envelope
    # ends exactly zero so it cannot produce a sample-boundary discontinuity.
    start += voice["breath"] * .2 * air * np.sin(np.pi * u / ONSET_SECONDS) ** 2

    n_end = round(RATE * RELEASE_SECONDS)
    v = np.arange(n_end) / RATE
    # Little pitch change on valve closure; breath outlives coherent oscillation.
    phase_end = 2 * np.pi * (FUNDAMENTAL * v - 2.8 * v ** 2) + .5 * np.pi
    p = np.maximum(0.0, 1.0 - v / RELEASE_SECONDS)
    env_end = np.power(1 - smoothstep(v / RELEASE_SECONDS), 1.45)
    tone_env = np.exp(-3.0 * v / RELEASE_SECONDS) * env_end
    release = tone(phase_end, v, voice, p) * tone_env
    release += voice["breath"] * .38 * circular_interp(breath, v * RATE) * env_end
    release += voice["roughness"] * .6 * circular_interp(rattle, v * RATE) * tone_env

    # No reverb. Articulations use the same pressure-driven harmonic/noise model.
    def blast(duration: float, strength: float, start_at: float) -> np.ndarray:
        count = round(duration * RATE)
        btime = np.arange(count) / RATE
        attack = smoothstep(btime / min(.060, duration * .20))
        tail = 1 - smoothstep((btime - max(.0, duration - .18)) / .18)
        form = np.minimum(attack, tail)
        pressure = strength * form
        # A held warm whistle doesn't cool to room-air sound speed between trills.
        attack_pitch = FUNDAMENTAL - (75 if start_at <= .25 else 8) * np.exp(-btime / .055)
        int_phase = 2 * np.pi * np.cumsum(attack_pitch) / RATE
        carrier = tone(int_phase, btime + start_at, voice, pressure)
        noisy = circular_interp(breath, (btime + start_at) * RATE)
        acoustic = carrier + voice["breath"] * .38 * noisy * (1 + .25 * strength)
        return acoustic * form * strength ** .62

    demo = np.zeros(round(11.2 * RATE))
    for offset, duration, strength in [(0.25, 2.0, .42), (2.75, 3.3, 1.0),
                                        (6.65, .35, .85), (7.20, .30, .85),
                                        (7.75, .40, .9), (8.65, 1.85, .70)]:
        sig = blast(duration, strength, offset)
        pos = round(offset * RATE)
        demo[pos:pos + len(sig)] += sig
    return {"start": start, "loop": loop, "release": release, "audition": demo}


def metrics(samples: np.ndarray, loop: bool) -> dict:
    x = samples.astype(np.float64)
    result = {
        "duration_seconds": len(x) / RATE,
        "samples": len(x),
        "peak_dbfs": 20 * math.log10(max(float(np.max(np.abs(x))), 1e-20)),
        "rms_dbfs": 20 * math.log10(max(float(np.sqrt(np.mean(x * x))), 1e-20)),
        "dc": float(np.mean(x)),
        "clipped_samples": int(np.sum(np.abs(x) >= 1.0)),
    }
    if loop:
        differences = np.diff(x)
        seam = float(x[0] - x[-1])
        result.update({
            "seam_step": seam,
            "seam_step_dbfs": 20 * math.log10(max(abs(seam), 1e-20)),
            "ordinary_sample_step_rms": float(np.sqrt(np.mean(differences ** 2))),
            "seam_step_vs_step_rms": abs(seam) / max(float(np.std(differences)), 1e-20),
            "seam_slope_change": float((x[1] - x[0]) - (x[0] - x[-1])),
        })
        spectrum = np.abs(np.fft.rfft(x)) ** 2
        frequencies = np.fft.rfftfreq(len(x), 1 / RATE)
        fundamental_band = (frequencies > 400) & (frequencies < 500)
        result["dominant_fundamental_hz"] = float(frequencies[np.flatnonzero(fundamental_band)[np.argmax(spectrum[fundamental_band])]])
        result["below_250hz_energy_fraction"] = float(np.sum(spectrum[frequencies < 250]) / np.sum(spectrum))
        result["partial_energy_fraction_+/-12hz"] = {
            str(h): float(np.sum(spectrum[np.abs(frequencies - h * FUNDAMENTAL) < 12]) / np.sum(spectrum))
            for h in range(1, 10)
        }
    return result


def write_wav(path: Path, values: np.ndarray):
    # Dither is deliberately omitted: deterministic quantisation preserves exact
    # repeated loop waveform, with 16-bit quantisation far below the jet noise.
    quantised = np.rint(np.clip(values, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(quantised.tobytes())
    return quantised.astype(np.float64) / 32767.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "audio_work/098_physics/whistle")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    voices = {name: synth_voice(name, params) for name, params in VOICES.items()}
    # Equalise sustained loudness across voices; a single global ceiling applies
    # to ALL start/loop/release/demo files, preserving between-file relationships.
    for bank in voices.values():
        bank_gain = .205 / float(np.sqrt(np.mean(bank["loop"] ** 2)))
        for part in bank:
            bank[part] *= bank_gain
    max_peak = max(float(np.max(np.abs(x))) for bank in voices.values() for x in bank.values())
    global_gain = min(1.0, 10 ** (-3 / 20) / max_peak)
    report = {
        "generator": str(Path(__file__).resolve()), "seed": SEED,
        "format": "48000 Hz mono little-endian PCM signed 16-bit WAV",
        "native_contract": "LayeredAudio continuous whistle loop driven by exhaust.WHISTLE_FLOW_NORMALIZED. Only *_loop.wav is the native candidate; *_start.wav and *_release.wav are optional offline design studies, not required native phases.",
        "fundamental_hz": FUNDAMENTAL, "geometry": GEOMETRY,
        "physics": {}, "voicing": VOICES, "files": {},
        "no_borrowed_recordings": True, "dry_no_reverb": True,
        "listening_performed": False,
    }
    r_annulus = math.sqrt(.045 ** 2 - .014 ** 2)
    effective_range = [.182 + .60 * r_annulus, .218 + .60 * r_annulus]
    report["physics"] = {
        "annular_equivalent_radius_m": r_annulus,
        "effective_length_m": effective_range,
        "quarter_wave_frequency_hz_by_assumed_sound_speed": {
            str(c): [c / (4 * max(effective_range)), c / (4 * min(effective_range))]
            for c in [343, 400, 450, 500]
        },
        "nominal_450hz_implied_sound_speed_m_s": [4 * FUNDAMENTAL * l for l in effective_range],
        "onset_pitch_hz": [375, 450],
        "interpretation": "Geometry constrains pitch to a plausible mid register. Hot steam/air-mixture sound speed is assumed. Exact tuning, harmonic balance and onset are unvalidated perceptual choices.",
    }
    for voice_name, bank in voices.items():
        for part, values in bank.items():
            path = args.out / f"5at_hooter_{voice_name}_{part}.wav"
            values = write_wav(path, values * global_gain)
            record = metrics(values, part == "loop")
            record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            report["files"][path.name] = record
        # Segment joins, using an unquantised full loop reset at start/release.
        q = lambda x: np.rint(x * global_gain * 32767) / 32767
        report.setdefault("segment_joins", {})[voice_name] = {
            "start_to_loop_step": float(q(bank["loop"])[0] - q(bank["start"])[-1]),
            "loop_to_release_step": float(q(bank["release"])[0] - q(bank["loop"])[-1]),
            "note": "Offline studies meet at the chosen loop reset phase. Native DV whistle uses continuous LayeredAudio, not these separate phases. A release spliced at arbitrary loop phase would need a fade.",
        }
    report["checks"] = {
        "files_written": len(report["files"]),
        "all_unclipped": all(v["clipped_samples"] == 0 for v in report["files"].values()),
        "all_450hz_loop_fundamentals": all(v.get("dominant_fundamental_hz", 450) == 450 for v in report["files"].values()),
        "no_octave_down_oscillator": True,
        "all_loop_seams_within_3x_ordinary_step_rms": all(v.get("seam_step_vs_step_rms", 0) < 3 for v in report["files"].values()),
    }
    (args.out / "measurements.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (args.out / "DESIGN.md").write_text("""# 5AT original single-bell hooter study

These are original, dry synthesized prototypes, not recordings or measured predictions. No build, installation, model change, or existing Unity asset change is performed by this script. The final sound must be heard in game before judging volume or quality.

## Geometry and physics

The model describes one closed bell: outside diameter 110 mm, internal diameter 90 mm, central stem diameter 28 mm. The crown-to-lip distance is 182–194 mm, with 218 mm crown-to-languid distance. The visible model does not establish the exact acoustically effective driving plane, so 182–218 mm brackets it. Treating the annular mouth as an equivalent circular opening gives radius 42.77 mm; an assumed 0.6-radius end correction gives effective length about 208–244 mm. The textbook quarter-wave estimate `f = c / (4 L)` gives 352–413 Hz at room-air sound speed 343 m/s; assumed hot steam-rich values of 400–500 m/s imply about 410–602 Hz.

The shared nominal pitch is **450 Hz**, consistent with an assumed sound speed of about 374–439 m/s. This is a plausible warm whistle pitch, not a tuning measurement. A short assumed air/steam transient approaches that pitch from roughly 375 Hz. The gas mixture and real jet slit are not defined by the visible mesh. Boiler pressure alone does not determine pitch, and steam temperature in the boiler is not the temperature throughout the external bell.

The closed bell motivates stronger odd resonances. Weak even harmonics and broad turbulent breath approximate nonlinear jet excitation; their exact strengths are voicing decisions. The three candidates share the same fundamental: dark does not contain an invented low octave or multiple independent bells. There is no relationship between silver surface colour and fundamental pitch in this model.

## Candidate files

- `5at_hooter_nominal_*`: balanced and throaty, recommended first audition.
- `5at_hooter_dark_*`: fewer upper partials and more breath, same pitch.
- `5at_hooter_clear_*`: brighter odd partials and a cleaner sustained jet, same pitch.

The **native candidate is the 4 s seamless steady loop**. Each candidate also includes an 11.2 s audition with soft, strong, short repeated and medium blows. Optional 0.5 s start and 0.42 s release files are offline sound-design studies, not a claim that native DV expects separate phases. Auditions are dry. All files are mono 48 kHz PCM16 WAV. Shared gain preserves the design studies' relative levels; sustained variants are RMS matched. Peak ceiling is -3 dBFS. These are source levels, **not a proposed in-game gain**.

Noise, harmonic-phase wander and gentle multi-rate roughness all share the loop period. The loop does not rely on an endpoint crossfade, duplicate endpoint, or a periodic loudness wobble. The audition file is not a substitute for the steady native loop.

Installed DV/CCL uses continuous **LayeredAudio**, with a LayeredAudioPortReader reading `exhaust.WHISTLE_FLOW_NORMALIZED`. Native articulation comes from the valve/flow envelope and layer inertia, not an automatic start/loop/release sequence. A custom LayeredAudioProxy + AudioLayerProxy + LayeredAudioPortReaderProxy can reference the steady loop through supported authoring data. PCM16 mono 48 kHz is supported. Keep native spatialisation and the existing mixer. Do not install the audition recording as a loop, add artificial reverberation, or replay the separate design studies on every valve movement. In-game reader gains, curves and pressure/pitch behaviour still need a dedicated integration and listening pass.

## Evidence and limitations

`measurements.json` records sample format, every file's RMS/peak/DC/clipping, 450 Hz loop peaks, harmonic-band energy, below-250 Hz energy, loop seam steps against ordinary sample steps, segment boundary steps and SHA256. The generator is deterministic and editable. Passing digital checks establishes file integrity and continuity; it does **not** establish pleasant timbre, convincing steam behaviour or correct game loudness. Human listening remains required.
""", encoding="utf-8")
    print(json.dumps(report["checks"], indent=2))
    for filename, record in report["files"].items():
        if "loop" in filename:
            print(f"{filename}: RMS {record['rms_dbfs']:.2f} dBFS; peak {record['peak_dbfs']:.2f} dBFS; seam/step {record['seam_step_vs_step_rms']:.2f}; f0 {record['dominant_fundamental_hz']:.2f} Hz")


if __name__ == "__main__":
    main()

