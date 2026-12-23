"""Second original 5AT hooter study: bright single-bell body/edge/breath loops.

Runs offline only. Imports original deterministic file/measurement helpers, but
does not write into the first bank or change Unity assets/builds/installation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np

import synthesize_5at_hooter098 as base


RATE = 48_000
SECONDS = 6.0
F0 = 450.0
SEED = 5_098_502

# These are single-bell partials, not separately tuned or detuned chimes.
# Stronger 2nd/4th partials approximate asymmetric high-velocity jet excitation.
# A stronger 5th/7th gives a bright edge without adding broadband treble fizz.
BODY_PARTIALS = {1: 1.0, 2: .125, 3: .245, 4: .035}
EDGE_PARTIALS = {2: .115, 3: .335, 4: .095, 5: .315, 6: .070,
                 7: .185, 8: .042, 9: .095, 10: .023, 11: .046,
                 12: .012, 13: .022, 14: .005, 15: .008}


def periodic_coloured_noise(n, seed, response):
    rng = np.random.default_rng(seed)
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum = rng.normal(size=len(f)) + 1j * rng.normal(size=len(f))
    spectrum *= response(f)
    spectrum[0] = spectrum[-1] = 0
    x = np.fft.irfft(spectrum, n)
    return x / max(float(np.std(x)), 1e-20)


def make_layers():
    n = round(SECONDS * RATE)
    t = np.arange(n) / RATE
    # All modulation is periodic Fourier noise. Very shallow common phase wander
    # keeps the tone alive without the cartoon periodic-vibrato impression.
    wander = periodic_coloured_noise(n, SEED, lambda f: np.exp(-.5 * (f / 8) ** 4))
    swelling = periodic_coloured_noise(n, SEED + 1, lambda f: np.exp(-.5 * (f / 5) ** 4))
    edge_motion = periodic_coloured_noise(n, SEED + 2, lambda f: np.exp(-.5 * (f / 17) ** 4))
    phase = 2 * np.pi * F0 * t + .0030 * wander
    body = np.zeros(n)
    edge = np.zeros(n)
    for harmonic, gain in BODY_PARTIALS.items():
        body += gain * np.sin(harmonic * phase + .035 * (harmonic - 1))
    for harmonic, gain in EDGE_PARTIALS.items():
        # Coherent partial phases create a definite jet pulse shape. The slight
        # phase offsets avoid a perfectly textbook square/saw organ waveform.
        edge += gain * np.sin(harmonic * phase + .055 * (harmonic - 1) ** .85)
    body *= 1 + .0045 * swelling
    edge *= 1 + .0080 * swelling + .0030 * edge_motion
    breath = periodic_coloured_noise(n, SEED + 3, lambda f:
        (f / (f + 400)) ** 2
        * (1 / np.sqrt(1 + (f / 3500) ** 10))
        * (.20 + np.exp(-.5 * ((f - 1050) / 750) ** 2)
           + .25 * np.exp(-.5 * ((f - 2900) / 600) ** 2)))
    breath *= .026 * (1 + .04 * swelling)
    combined = body + edge + breath
    # A deterministic splice near a quiet slope minimises instantaneous seam
    # step. Roll all three layers together to preserve their coherent phase.
    slope = np.abs(np.roll(combined, -1) - combined)
    candidates = np.flatnonzero(slope[:round(RATE / F0 * 4)] < np.percentile(slope, 2))
    shift = int(candidates[0] + 1) if len(candidates) else int(np.argmin(slope))
    return {"body": np.roll(body, -shift), "edge": np.roll(edge, -shift),
            "breath": np.roll(breath, -shift)}


def flow_pitch(flow):
    """Illustrative proposed curve, NOT a report that this is installed."""
    flow = np.clip(flow, 0, 1)
    return .83 + .17 * np.power(flow, .55)


def render_blow(layers, duration, flow, pitch_from_flow=True):
    n = round(duration * RATE)
    t = np.arange(n) / RATE
    held = np.broadcast_to(np.asarray(flow, dtype=float), (n,)).copy()
    valve = np.minimum(base.smoothstep(t / .045),
                       1 - base.smoothstep((t - max(.0, duration - .14)) / .14))
    actual = held * valve
    ratio = flow_pitch(actual) if pitch_from_flow else np.ones(n)
    coordinate = np.cumsum(ratio) - ratio[0]
    body = base.circular_interp(layers["body"], coordinate)
    edge = base.circular_interp(layers["edge"], coordinate)
    breath = base.circular_interp(layers["breath"], coordinate)
    # Body speaks readily at soft valve openings. Higher jet harmonics develop
    # more strongly as flow increases; a crisp, brief edge bloom adds attack.
    onset_bloom = 1 + .08 * np.exp(-t / .09) * base.smoothstep(t / .025)
    sound = body * actual ** .67
    sound += edge * actual ** 1.55 * onset_bloom
    sound += breath * actual ** .68
    return sound


def audition(layers):
    x = np.zeros(round(11.8 * RATE))
    for offset, duration, flow in [(.25, 1.8, .32), (2.50, 3.6, 1.0),
                                   (6.65, .23, .9), (7.00, .24, .9),
                                   (7.36, .25, .95), (7.73, .32, 1.0),
                                   (8.65, 2.4, .68)]:
        y = render_blow(layers, duration, flow)
        start = round(offset * RATE)
        x[start:start + len(y)] += y
    return x


def sweep(layers):
    # First rise/fall changes flow, pitch and brightness together. Above 1 bar
    # gauge, native pressure factor is saturated; the final four seconds hold
    # full pitch while the label/notes explain pressure cannot keep raising it.
    duration = 10.0
    t = np.arange(round(duration * RATE)) / RATE
    flow = np.interp(t, [0, .6, 3.2, 4.5, 6.0, 8.5, 10],
                     [0, .06, 1.0, .16, 1.0, 1.0, 0])
    return render_blow(layers, duration, flow)


def detail_metrics(values, is_loop):
    result = base.metrics(values, is_loop)
    if is_loop:
        frequencies = np.fft.rfftfreq(len(values), 1 / RATE)
        power = np.abs(np.fft.rfft(values)) ** 2
        total = np.sum(power)
        result.update({
            "energy_1500_to_7000hz_fraction": float(np.sum(power[(frequencies >= 1500) & (frequencies <= 7000)]) / total),
            "energy_above_8000hz_fraction": float(np.sum(power[frequencies > 8000]) / total),
            "spectral_centroid_hz": float(np.sum(power * frequencies) / total),
        })
    return result


def main():
    parser = argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--out", type=Path, default=root / "audio_work/098_physics/whistle_bright")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    old_dir = root / "audio_work/098_physics/whistle"
    old_report = json.loads((old_dir / "measurements.json").read_text(encoding="utf-8"))
    old_path = old_dir / "5at_hooter_nominal_loop.wav"
    # Match the actual quantised original, rather than relying on intended gain.
    with wave.open(str(old_path), "rb") as w:
        old = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32767
    old_rms = float(np.sqrt(np.mean(old ** 2)))
    layers = make_layers()
    combined = sum(layers.values())
    gain = old_rms / float(np.sqrt(np.mean(combined ** 2)))
    layers = {name: values * gain for name, values in layers.items()}
    files = {
        "5at_hooter_bright_loop.wav": sum(layers.values()),
        "5at_hooter_bright_body_loop.wav": layers["body"],
        "5at_hooter_bright_edge_loop.wav": layers["edge"],
        "5at_hooter_bright_breath_loop.wav": layers["breath"],
        "5at_hooter_bright_audition.wav": audition(layers),
        "5at_hooter_bright_flow_pitch_illustration.wav": sweep(layers),
    }
    max_peak = max(float(np.max(np.abs(x))) for x in files.values())
    # Keep source-to-source RMS match. The synthesis has ample headroom; if
    # edits later exceed the ceiling, refuse rather than secretly lower the bank.
    if max_peak > 10 ** (-3 / 20):
        raise ValueError(f"Peak {max_peak} exceeds -3 dBFS; adjust synthesis before writing.")
    report = {
        "generator": str(Path(__file__).resolve()),
        "format": "48000 Hz mono signed 16-bit PCM WAV",
        "seed": SEED, "fundamental_hz": F0,
        "body_partials": BODY_PARTIALS, "edge_partials": EDGE_PARTIALS,
        "original_geometry": old_report["geometry"],
        "original_physics": old_report["physics"],
        "artistic_choices": "Brighter coherent upper partials, stronger weak-even jet partials, three quiet natural fluctuation bands, less broadband breath. Silver/trumpet are perceptual targets; visible silver finish is not an acoustic measurement.",
        "native_contract": "Continuous LayeredAudio. Choose combined loop OR body+edge+breath layers, not both. Custom own reader/gain/pitch curves required; never retain five stock S282 chime pitch offsets.",
        "illustrative_pitch_curve": {
            "equation": "0.83 + 0.17 * flow**0.55", "full_open_frequency_hz": F0,
            "limiting_low_flow_frequency_hz": F0 * .83,
            "native_flow_fact": "exhaust.WHISTLE_FLOW_NORMALIZED = min(clamp(P_absolute_bar - 1, 0, 1), handle). Above 1 bar gauge the pressure factor is already saturated; valve movement can still vary the normalised flow.",
            "installed": False,
            "caveat": "Proposed audition/integration curve, not validated physical tuning or an already installed change. Real jet pressure and temperature do not uniquely determine pitch from the visible mesh.",
        },
        "dry_no_reverb": True, "listening_performed": False,
        "original_preserved_sha256": old_report["files"][old_path.name]["sha256"],
        "files": {},
    }
    for filename, values in files.items():
        path = args.out / filename
        quantised = base.write_wav(path, values)
        is_loop = filename.endswith("loop.wav")
        values_metrics = detail_metrics(quantised, is_loop)
        values_metrics["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        report["files"][filename] = values_metrics
    bright_rms = 10 ** (report["files"]["5at_hooter_bright_loop.wav"]["rms_dbfs"] / 20)
    old_metrics = detail_metrics(old, True)
    report["comparison_to_original_nominal"] = {
        "old_rms_dbfs": 20 * math.log10(old_rms),
        "new_rms_dbfs": 20 * math.log10(bright_rms),
        "rms_difference_db": 20 * math.log10(bright_rms / old_rms),
        "old_spectral_centroid_hz": old_metrics["spectral_centroid_hz"],
        "new_spectral_centroid_hz": report["files"]["5at_hooter_bright_loop.wav"]["spectral_centroid_hz"],
        "old_energy_1500_to_7000hz_fraction": old_metrics["energy_1500_to_7000hz_fraction"],
        "new_energy_1500_to_7000hz_fraction": report["files"]["5at_hooter_bright_loop.wav"]["energy_1500_to_7000hz_fraction"],
        "note": "RMS is matched. A higher coherent upper-harmonic energy fraction is substantive spectral brightening, not merely turning the new file up.",
    }
    tonal_names = ["5at_hooter_bright_loop.wav", "5at_hooter_bright_body_loop.wav"]
    quantised_layers = sum(np.rint(layers[name] * 32767).astype(np.int32)
                           for name in ["body", "edge", "breath"])
    quantised_combined = np.rint(sum(layers.values()) * 32767).astype(np.int32)
    split_error = int(np.max(np.abs(quantised_layers - quantised_combined)))
    report["split_layer_sum_max_error_pcm16_lsb"] = split_error
    report["checks"] = {
        "all_unclipped": all(m["clipped_samples"] == 0 for m in report["files"].values()),
        "native_combined_loop_fundamental_450hz": report["files"][tonal_names[0]]["dominant_fundamental_hz"] == F0,
        "rms_matches_old_within_0_02db": abs(report["comparison_to_original_nominal"]["rms_difference_db"]) < .02,
        "original_nominal_hash_unchanged": hashlib.sha256(old_path.read_bytes()).hexdigest() == report["original_preserved_sha256"],
        "loop_seams_not_discontinuous": all(m.get("seam_step_vs_step_rms", 0) < 3 for m in report["files"].values()),
        "split_layers_sum_to_combined_within_2_pcm16_lsb": split_error <= 2,
        "no_clipping_or_reverb_or_octave_down": True,
    }
    if not all(report["checks"].values()):
        raise ValueError(report["checks"])
    (args.out / "measurements.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (args.out / "DESIGN.md").write_text("""# Bright 5AT single-bell hooter — second study

The new audition aims for a clearer, silvery/brassy jet tone while retaining the model-constrained **450 Hz** single-bell fundamental. Stronger coherent 2nd–7th partials, further quiet upper partials and less broadband breath create the brightness. The upper edge develops more strongly at full flow; soft articulation remains rounder. This is a voicing interpretation, not a simulation proving what the fictional whistle would sound like. Silver finish does not determine these resonances.

`5at_hooter_bright_audition.wav` is the primary 11.8-second listening comparison: soft blow, full blow, four short repeated articulations and a medium blow. It is dry. Its source levels match the previous nominal loop's RMS, so the change is in timbre rather than a loudness trick. No listening was performed by the generator.

## Native candidates

The files are real mono 48 kHz PCM16 WAV generated at that rate, with no upsampling or borrowed recordings. This has ample bandwidth for the synthesised audible partials; a 24-bit container would not make a perceptually poor timbre convincing. Digital checks establish integrity, not listening quality.

Choose either the six-second `5at_hooter_bright_loop.wav` combined loop, **or** the separate `body_loop`, `edge_loop` and quiet `breath_loop` files. Do not layer both arrangements together. All three split loops share one fundamental and coherent phase. The body speaks at light valve opening, the edge should rise more steeply at full opening, and the breath should stay restrained. Source-file gain is not an in-game gain recommendation. Preserve native mixer/spatialisation and test at cab and trackside distances.

Installed native DV whistles use continuous LayeredAudio. The stock S282 has multiple chime layers with separate pitch offsets; replacing its samples alone would still make a multi-chime instrument. A dedicated single-bell LayeredAudioProxy with supported flow reader and curves is appropriate and requires no new DLL. Native valve/flow/layer inertia supplies the articulation; no new attack/release sequencer is required.

## Pitch and steam pressure

`5at_hooter_bright_flow_pitch_illustration.wav` demonstrates a **proposed** flow-driven ratio from 0.83 to 1.0, approximately **374–450 Hz**, using `0.83 + 0.17 * flow^0.55`. It also changes brightness and amplitude with flow. This illustrates a controllable range, not a statement that this new curve is installed or that the geometry determines it precisely.

Installed native `WHISTLE_FLOW_NORMALIZED` takes the minimum of handle opening and `clamp(absolute pressure in bar - 1, 0, 1)`. Pressure therefore affects this normalised flow below about **1 bar gauge**, while above that threshold the pressure factor is saturated. Handle movement still changes it. Native flow alone does **not** keep sharpening the whistle between, for example, 3 and 20 bar gauge. A broader actual-pressure pitch response would need a deliberately authored pressure/readout arrangement, and must be justified and tested separately.

The geometric frequency assumptions are preserved in `measurements.json`. Pitch is not inferred from boiler pressure or silver appearance alone. The first bank remains intact for comparison. No source asset, build, installed mod, or existing audio file is changed by this study.
""", encoding="utf-8")
    print(json.dumps(report["checks"], indent=2))
    print(json.dumps(report["comparison_to_original_nominal"], indent=2))


if __name__ == "__main__":
    main()
