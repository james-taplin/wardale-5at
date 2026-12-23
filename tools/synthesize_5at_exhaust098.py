"""Original, offline 5AT exhaust prototypes; no game or Unity assets are edited.

Generate with the project's existing numpy-capable Python. Geometry fixes the
event rate and cylinder volume, not a unique far-field waveform. The coloured
jet noise, broad tract resonances and envelopes are explicitly voicing choices.
Native one-shots are individual events; native high-speed banks are periodic
four-beat-cycle textures for the existing frequency-driven layered-audio path.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import wave
from functools import lru_cache

import numpy as np

RATE = 48000
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audio_work" / "098_physics" / "exhaust"
WHEEL_M = 1.880
BORE_M = .450
ROD_M = .090
STROKE_M = .800
CYLINDERS = 2
BEATS_PER_REV = 4
PROFILES = {
    "low": {"pressure_abs_bar": 3.0, "strength": .43, "loop_noise_centre_Hz": 1450.0},
    "medium": {"pressure_abs_bar": 7.5, "strength": .72, "loop_noise_centre_Hz": 2050.0},
    "high": {"pressure_abs_bar": 11.0, "strength": 1.0, "loop_noise_centre_Hz": 2700.0},
}
GAS_R = 461.5
GAMMA = 1.30
CLEARANCE_FRACTION = .106  # Wardale's quoted cylinder clearance/swept volume
RELEASE_FRACTION = .90  # assumed piston release position, not recovered valve data
NOZZLE_AREA_M2 = .01654  # quoted Lempor reference total exit area, before tuning
AREA_PARTICIPATION = .45  # assumed effective passage/nozzle participation per event
DISCHARGE_COEFFICIENT = .72
REPRESENTATIVE_NOZZLE_M = .0513  # 2005 presentation's individual nozzle exit


def db(x: float) -> float:
    return float(20 * np.log10(max(float(x), 1e-12)))


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x * x)))


def coloured_noise(n: int, seed: int, centre: float, periodic: bool = False) -> np.ndarray:
    """FFT-shaped independent noise; periodic IFFT avoids a cut-noise loop seam."""
    rng = np.random.default_rng(seed)
    freq = np.fft.rfftfreq(n, 1 / RATE)
    # Broad low-mid pressure body plus the band-limited steam jet spectrum.
    high_pass = (freq / np.maximum(freq + 55, 1)) ** 1.4
    jet = (freq / max(centre, 1)) ** .55 / (1 + (freq / centre) ** 2.4)
    body = .32 * np.exp(-.5 * (np.log(np.maximum(freq, 1) / 190) / .65) ** 2)
    spectrum = (rng.normal(size=len(freq)) + 1j * rng.normal(size=len(freq))) * high_pass * (jet + body)
    spectrum[0] = 0
    spectrum[-1] = spectrum[-1].real
    x = np.fft.irfft(spectrum, n=n)
    return x / max(rms(x), 1e-12)


@lru_cache(maxsize=3)
def blowdown(profile: str) -> tuple[np.ndarray, dict]:
    """Adiabatic ideal-gas fixed-volume venting: a bounded envelope hypothesis.

    This derives decay from cylinder/nozzle scale. It omits piston motion,
    valve-area history, condensation, heat transfer and entrainment feedback;
    it is not a replacement for the native engine solver or a noise prediction.
    """
    p0 = PROFILES[profile]["pressure_abs_bar"] * 1e5
    volume = np.pi * (BORE_M ** 2 - ROD_M ** 2) / 4 * STROKE_M * (CLEARANCE_FRACTION + RELEASE_FRACTION)
    temperature0 = (450 + 273.15) * (p0 / 22e5) ** ((GAMMA - 1) / GAMMA)
    mass0 = p0 * volume / (GAS_R * temperature0)
    mass = mass0
    flow = np.zeros(round(.480 * RATE))
    pressure = p0
    area = NOZZLE_AREA_M2 * AREA_PARTICIPATION
    critical_ratio = (2 / (GAMMA + 1)) ** (GAMMA / (GAMMA - 1))
    for index in range(len(flow)):
        if pressure <= 100010:
            break
        time = index / RATE
        opened = (1 - math.exp(-time / .0045)) ** 1.5
        temperature = temperature0 * (mass / mass0) ** (GAMMA - 1)
        ratio = 1e5 / pressure
        if ratio <= critical_ratio:
            factor = math.sqrt(GAMMA / (GAS_R * temperature)) * (2 / (GAMMA + 1)) ** ((GAMMA + 1) / (2 * (GAMMA - 1)))
        else:
            factor = math.sqrt(max(0, 2 * GAMMA / (GAS_R * temperature * (GAMMA - 1)) * (ratio ** (2 / GAMMA) - ratio ** ((GAMMA + 1) / GAMMA))))
        outflow = DISCHARGE_COEFFICIENT * area * opened * pressure * factor
        flow[index] = outflow
        mass = max(mass0 * .01, mass - outflow / RATE)
        pressure = p0 * (mass / mass0) ** GAMMA
    peak = max(float(np.max(flow)), 1e-12)
    cumulative = np.cumsum(flow) / RATE
    target = cumulative[-1] * .90
    t90 = float(np.searchsorted(cumulative, target) / RATE)
    throat_speed = math.sqrt(GAMMA * GAS_R * temperature0 * 2 / (GAMMA + 1))
    details = {
        "initial_pressure_bar_abs": p0 / 1e5, "fixed_release_volume_m3": float(volume),
        "initial_ideal_gas_temperature_K": temperature0, "initial_mass_kg": float(mass0),
        "initial_blowdown_mass_kg_not_total_cycle_exhaust": float(cumulative[-1]), "mass_outflow_peak_kg_s": peak,
        "time_to_90percent_of_released_mass_s": t90,
        "ideal_choked_throat_speed_m_s": throat_speed,
        "assumed_Strouhal_02_broad_noise_centre_Hz": .20 * throat_speed / REPRESENTATIVE_NOZZLE_M,
    }
    return flow / peak, details


def pulse(profile: str, phase: int, variation: int) -> np.ndarray:
    p = PROFILES[profile]
    n = round(.480 * RATE)
    t = np.arange(n) / RATE
    seed = 508000 + list(PROFILES).index(profile) * 1000 + phase * 40 + variation
    flow, physical = blowdown(profile)
    centre = physical["assumed_Strouhal_02_broad_noise_centre_Hz"]
    noise = coloured_noise(n, seed, centre)
    noise2 = coloured_noise(n, seed + 30000, centre * .62)
    # Body duration now follows the cylinder/nozzle-scale venting trace.
    # The powers/mix below are perceptual voicing, not calibrated sound power.
    attack = (1 - np.exp(-t / .0045)) ** 1.5
    body_envelope = np.power(flow, .72)
    jet_envelope = np.power(flow, .48)
    x = .46 * noise * body_envelope + .18 * noise2 * jet_envelope
    # Flow acceleration supplies a weak monopole-like pressure front. Absolute
    # acoustic efficiency/distance are unknown, so its gain remains artistic.
    wave_front = np.gradient(flow) * RATE
    wave_front /= max(float(np.max(np.abs(wave_front))), 1e-12)
    x += .15 * wave_front
    # Weak, low-Q chimney/smokebox colouring, NOT claimed measured resonances.
    for frequency, gain, qtime in ((137, .075, .034), (283, .040, .022), (515, .020, .013)):
        x += gain * np.sin(2 * np.pi * frequency * t) * attack * np.exp(-t / qtime)
    x *= p["strength"]
    x *= .99 + .01 * math.sin((phase + 1) * 1.7 + variation)
    fade = np.minimum(1, np.maximum(0, (.480 - t) / .025)) ** 2
    x *= fade
    x[:96] *= np.linspace(0, 1, 96) ** 1.3
    # Remove residual waveform mean with an inaudible smooth compensation bed.
    bed = np.sin(np.pi * np.arange(n) / (n - 1)) ** 2
    x -= np.sum(x) / np.sum(bed) * bed
    x[0] = x[-1] = 0
    return x


def loop(profile: str, base_hz: int) -> np.ndarray:
    p = PROFILES[profile]
    seconds = 4
    n = seconds * RATE
    t = np.arange(n) / RATE
    phases = t * base_hz
    frac = phases % 1
    # Smooth finite front and entrainment tail retain pulses as they merge.
    decay_fraction = .44 if base_hz == 12 else .55 if base_hz == 24 else .68
    env = ((1 - np.exp(-frac / .065)) ** 1.1) * np.exp(-frac / decay_fraction)
    # Smooth wrap: by high speed the background steam carries between releases.
    env *= np.minimum(1, (1 - frac) / .08)
    env = .09 + .91 * env / max(float(np.max(env)), 1e-9)
    four_beat_colour = 1 + .012 * np.sin(2 * np.pi * phases / 4) + .009 * np.cos(2 * np.pi * phases / 2)
    seed = 598000 + list(PROFILES).index(profile) * 1000 + base_hz
    x = coloured_noise(n, seed, p["loop_noise_centre_Hz"], True) * env * four_beat_colour
    x *= .23 * p["strength"]
    # Periodic high-pass suppresses modulation DC without a splice/fade gap.
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum = np.fft.rfft(x)
    spectrum *= (f / np.maximum(f + 35, 1)) ** 1.4
    spectrum[0] = 0
    return np.fft.irfft(spectrum, n=n)


def write_wav(path: Path, x: np.ndarray, gain: float = 1) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.asarray(x, dtype=np.float64) * gain
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= .995:
        raise ValueError(f"Non-finite/clipped output {path}")
    pcm = np.round(x * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(pcm.tobytes())
    quantized = pcm.astype(float) / 32767
    jump = abs(float(quantized[0] - quantized[-1]))
    slope99 = float(np.quantile(np.abs(np.diff(quantized)), .99))
    result = {
        "file": path.relative_to(OUT).as_posix(), "sample_rate": RATE, "channels": 1,
        "pcm_bits": 16, "duration_s": len(x) / RATE,
        "peak_dbfs": db(np.max(np.abs(quantized))), "rms_dbfs": db(rms(quantized)),
        "dc_mean": float(np.mean(quantized)), "end_start_jump": jump,
        "ordinary_step_p99": slope99,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    if path.parent.name == "loops" and jump > max(slope99 * 1.5, .015):
        raise ValueError(f"Loop discontinuity {path}: {jump} > typical {slope99}")
    return result


def audition(bank: dict, gains: dict) -> tuple[np.ndarray, list[dict]]:
    """Dry, stationary-listener approximation, no doppler/track/ambience/reverb."""
    segments = []
    cues = []
    cursor = 0.0
    # Speed only establishes timing. Load changes are separate creative examples,
    # not an invented regulator-to-pressure mapping for the actual simulation.
    scenarios = [(5, "high", 7), (25, "medium", 7), (80, "medium", 7), (160, "high", 7)]
    for idx, (kmh, pressure, seconds) in enumerate(scenarios):
        n = int(seconds * RATE)
        freq = kmh / 3.6 / (np.pi * WHEEL_M) * BEATS_PER_REV
        x = np.zeros(n + int(.5 * RATE))
        for event, start_s in enumerate(np.arange(.25, seconds - .25, 1 / freq)):
            sample = bank[(pressure, event % 4, event % 3)]
            position = round(start_s * RATE)
            stop = min(len(x), position + len(sample))
            x[position:stop] += sample[:stop - position] * gains["oneshots"]
        x = x[:n]
        if freq >= 8:
            base = 12 if freq < 18 else 24 if freq < 30 else 36
            texture = loop(pressure, base)
            # Native's frequency/pitch reader changes sample playback speed.
            positions = np.arange(n) * freq / base
            whole = np.arange(len(texture) + 1)
            periodic = np.append(texture, texture[0])
            xloop = np.interp(positions % len(texture), whole, periodic) * gains["loops"]
            amount = float(np.clip((freq - 8) / 4, 0, 1))
            x = x * (1 - amount) + xloop * amount
        # Smooth scenario boundaries; silence is deliberate between previews.
        x[:int(.08 * RATE)] *= np.linspace(0, 1, int(.08 * RATE))
        x[-int(.25 * RATE):] *= np.linspace(1, 0, int(.25 * RATE))
        cues.append({"starts_s": cursor, "ends_s": cursor + seconds, "kmh": kmh,
                     "chuffs_per_s": float(freq), "pressure_bank": pressure})
        segments.extend((x, np.zeros(RATE)))
        cursor += seconds + 1
    return np.concatenate(segments), cues


def main() -> None:
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    OUT = args.output.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    bank = {(p, phase, take): pulse(p, phase, take) for p in PROFILES for phase in range(4) for take in range(3)}
    loops = {(p, hz): loop(p, hz) for p in PROFILES for hz in (12, 24, 36)}
    # One common bank gain preserves pressure differences and random-take levels.
    shot_gain = .72 / max(float(np.max(np.abs(x))) for x in bank.values())
    loop_gain = .60 / max(float(np.max(np.abs(x))) for x in loops.values())
    files = []
    for (p, phase, take), x in bank.items():
        files.append(write_wav(OUT / "oneshots" / f"5at_{p}_phase{phase}_take{take}.wav", x, shot_gain))
    for (p, hz), x in loops.items():
        files.append(write_wav(OUT / "loops" / f"5at_{p}_{hz}chuffs_loop.wav", x, loop_gain))
    demo, cues = audition(bank, {"oneshots": shot_gain * .65, "loops": loop_gain * .55})
    demo_gain = min(1.0, .78 / max(float(np.max(np.abs(demo))), 1e-9))
    files.append(write_wav(OUT / "5AT_exhaust_physics_audition.wav", demo, demo_gain))
    revs_113 = (113 / 3.6) / (np.pi * WHEEL_M)
    effective_swept = np.pi * (BORE_M ** 2 - ROD_M ** 2) / 4 * STROKE_M
    data = {
        "status": "Original offline prototype; NOT installed; no runtime/physics changes",
        "native_contract": "OrderedChuffClips[4] at each of three pressures; each slot has three random one-shot variations. Speed loops use native chuff-Hz pitch drive. Custom reader proxy in installed CCL3.1.11 omits mandatory ashesInPipesPortId: not drop-in installable until that native field is supplied. Existing stock CopyChuffSystem is left intact.",
        "sourced_inputs": {"driver_diameter_m": WHEEL_M, "cylinder_bore_m": BORE_M, "rod_m": ROD_M,
                          "stroke_m": STROKE_M, "cylinders": CYLINDERS,
                          "working_pressure_bar_gauge": 21, "cylinder_inlet_C": 450,
                          "design_cylinder_steam_kg_s": 16200 / 3600,
                          "York_URL": "https://advanced-steam.org/wp-content/uploads/2017/07/Dave_Wardale_York_paper.pdf"},
        "derived": {"wheel_circumference_m": float(np.pi * WHEEL_M), "exhaust_events_per_rev": BEATS_PER_REV,
                    "effective_swept_m3_per_stroke": float(effective_swept), "event_hz_at_113kmh": float(revs_113 * BEATS_PER_REV),
                    "design_mass_kg_per_exhaust_event_at_113kmh": float(4.5 / (revs_113 * BEATS_PER_REV))},
        "voicing_assumptions": [
            "Quartered double-acting two-cylinder timing produces four evenly spaced exhaust events; engine simulation remains timing authority.",
            "Oil firing does not change beat count. Fuel combustion crackle is not added to cylinder exhaust.",
            "Three pressure textures use representative 3,7.5,11 bar absolute, matching native6/9bar selection bands.",
            "A fixed-volume adiabatic ideal-steam venting trace derives pulse duration from the annular cylinder swept volume,10.6%clearance and nozzle-scale area. It omits piston movement,heat transfer,condensation and actual valve area.",
            "Calculated vented mass is only the initial blowdown portion. Subsequent piston-driven exhaust is omitted; it is not total cycle steam consumption or a validation of the rated4.5kg/s design point.",
            "Release at90%stroke,effective area participation45%,discharge coefficient0.72,gamma1.30 and Strouhal0.20 are explicit modelling assumptions, not measured values.",
            "Jet-noise band centre uses assumed St*ideal throat velocity/51.3mm nozzle diameter. Broadband width, acoustic efficiencies and weak137/283/515Hz tract coloration remain artistic.",
            "High pressure and superheat do not themselves determine perceived pitch. No claim of an authentic unheard locomotive recording.",
            "The drawn chimney cavity has no physical terminating nozzle. No resonance length is inferred from its decorative bottom cap.",
            "Wave files are dry. Actual native spatial attenuation, mixer and enclosed-cab filtering must be auditioned in game.",
        ],
        "profiles": PROFILES, "reduced_blowdown_models": {p: blowdown(p)[1] for p in PROFILES},
        "proposed_native_loop_configuration": {
            "status": "Authoring plan only; custom reader field gap and game audition remain",
            "oneshot_chuff_frequency_to_master_volume": [[0, 1], [8, 1], [12, 0]],
            "loops": [
                {"base_chuff_Hz": 12, "frequency_master_keys": [[0, 0], [8, 0], [12, 1], [16, 1], [24, 0]]},
                {"base_chuff_Hz": 24, "frequency_master_keys": [[0, 0], [16, 0], [24, 1], [28, 1], [36, 0]]},
                {"base_chuff_Hz": 36, "frequency_master_keys": [[0, 0], [28, 0], [36, 1], [50, 1]]}
            ],
            "pitch_for_each_loop": "actual chuff frequency / base chuff frequency",
            "do_not_inherit_stock_oneshot_fade": "Stock fades single chuffs out at2Hz and uses seven lower-frequency banks; copying that fade leaves a gap with this new12Hz first bank.",
            "pressure_selection_absolute_bar": {"medium": 6, "high": 9},
            "loop_layer_volume_input": "native exhaust pressure minus1bar, not regulator",
        },
        "blowdown_model_assumptions": {"gamma": GAMMA, "clearance_fraction": CLEARANCE_FRACTION,
            "release_stroke_fraction": RELEASE_FRACTION, "total_nozzle_area_m2": NOZZLE_AREA_M2,
            "effective_area_participation": AREA_PARTICIPATION, "discharge_coefficient": DISCHARGE_COEFFICIENT,
            "representative_exit_diameter_m": REPRESENTATIVE_NOZZLE_M},
        "common_oneshot_gain": shot_gain, "common_loop_gain": loop_gain,
        "audition_cues": cues, "audition_is_native_render": False,
        "validation": {"file_count": len(files), "finite": True, "pcm_no_clipping": True,
                       "format": "48000 Hz mono signed PCM16 WAV", "loop_seams_checked_against_ordinary_sample_steps": True},
        "files": files,
    }
    (OUT / "exhaust_design_and_checks.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    print(json.dumps({"files": len(files), "output": str(OUT), "demo_seconds": len(demo) / RATE,
                      "demo_peak_dbfs": files[-1]["peak_dbfs"], "event_hz_at_113kmh": revs_113 * 4}, indent=2))


if __name__ == "__main__":
    main()
