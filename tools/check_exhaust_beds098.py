"""Check and audition the loop-only repair using production multi-bank mixing.

This is an OFFLINE, dry mono control-path model, not a Unity/game render or a
claim to simulate the DSP, Doppler, cab, frame scheduler or human perception.
Unlike the earlier audition it runs all nine speed/pressure sources together,
uses the actual production curves, source start/stop threshold and held pitch,
and includes the unchanged event clips below their production fade-out.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

import numpy as np

import synthesize_5at_exhaust_beds098 as beds

ROOT = beds.ROOT
OUT = beds.OUT
OLD = beds.OLD
RATE = beds.RATE
PRESSURES = ("low", "medium", "high")
RATES = beds.RATES
checks: list[dict] = []


def check(okay: bool, message: str) -> None:
    checks.append({"passed": bool(okay), "check": message})


def anchors(text: str) -> list[tuple[float, float]]:
    numbers = [float(s.rstrip("f")) for s in text.split(",")]
    return list(zip(numbers[::2], numbers[1::2]))


def production_contract() -> dict:
    runtime = (ROOT / "runtime/Wardale5ATAudio.cs").read_text()
    authoring = (ROOT / "unity_src/Editor/Proto5ATExhaustAudio098.cs").read_text()
    native = (ROOT / "reference/audio098/native_contract/LayeredAudio.cs").read_text()
    gains = []
    for marker in ("case 0:", "case 1:", "default:"):
        found = re.search(re.escape(marker) + r"\s*return LinearCurve\(([^)]+)\)", runtime)
        if not found:
            raise RuntimeError("Production speed-curve layout changed: " + marker)
        gains.append(anchors(found[1]))
    one = re.search(r"chuffFrequencyToMasterVolume = LinearCurve\(([^)]+)\)", runtime)
    if not one:
        raise RuntimeError("Production individual-event frequency curve unavailable")
    check(gains == [[(8, 0), (12, 1), (16, 1), (24, 0)], [(16, 0), (24, 1), (28, 1), (36, 0)],
                    [(28, 0), (36, 1), (50, 1)]], "Speed envelopes parsed from current production C#")
    check("Mathf.InverseLerp(4, 6, pressure)" in authoring and
          "Mathf.InverseLerp(7, 9, pressure)" in authoring and
          "Mathf.InverseLerp(1, 10, pressure)" in authoring and
          "curve.AddKey(pressure, .8f * weight * strength)" in authoring and
          "pressure = i * .5f" in authoring and "TangentMode.Linear" in authoring,
          "Pressure model matches actual half-bar production keys with linear tangents")
    check("source.volume < 0.01f" in native and "source.volume >= 0.01f" in native,
          "Native source playback threshold confirmed at .01 gain")
    snapshot = json.loads((ROOT / "reference/audio098/native_contract/stock_audio_data.json").read_text())["299340"]
    check(snapshot["regularConfig"]["pitch"] == 1, "Donor regular event pitch remains one in stored native contract")
    curve = snapshot.get("pressureVolume") or snapshot.get("pressureToVolumeCurve")
    if curve is None:
        candidates = {k: v for k, v in snapshot.items() if "pressure" in k.lower()}
        raise RuntimeError("Pressure curve key unavailable: " + str(candidates.keys()))
    return {"speed": gains, "event": anchors(one[1]), "pressure_event": curve,
            "source_threshold": .01, "native_rms_gain": .8}


def linear(value: float, pairs: list[tuple[float, float]]) -> float:
    return float(np.interp(value, *zip(*pairs)))


def pressure_weights(gauge: float) -> np.ndarray:
    # Exact interpolation of the sampled production keys, rather than assuming
    # the product of pressure strength and bank weight stays piecewise linear.
    keys = np.arange(61) * .5
    low = 1 - np.clip((keys - 4) / 2, 0, 1)
    high = np.clip((keys - 7) / 2, 0, 1)
    strength = np.where(keys <= 1, .6986543 * keys,
                        .6986543 + (1 - .6986543) * np.clip((keys - 1) / 9, 0, 1))
    return np.array([np.interp(gauge, keys, .8 * weight * strength)
                     for weight in (low, 1 - low - high, high)])


def hermite(value: float, curve: dict) -> float:
    keys = curve["keys"]
    if value <= keys[0]["time"]:
        return keys[0]["value"]
    if value >= keys[-1]["time"]:
        return keys[-1]["value"]
    for first, second in zip(keys, keys[1:]):
        if first["time"] <= value < second["time"]:
            if first["weightedMode"] or second["weightedMode"]:
                raise RuntimeError("Weighted donor pressure tangents require a new model")
            width = second["time"] - first["time"]
            f = (value - first["time"]) / width
            return ((2*f**3 - 3*f**2 + 1) * first["value"] +
                    (f**3 - 2*f**2 + f) * width * first["outSlope"] +
                    (-2*f**3 + 3*f**2) * second["value"] +
                    (f**3 - f**2) * width * second["inSlope"])
    raise AssertionError("Curve interval not found")


def kph_to_hz(speed: np.ndarray | float) -> np.ndarray | float:
    return speed / 3.6 / (math.pi * 1.88) * 4


def events_and_updates(scenario: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    seconds = scenario["seconds"]
    # 1 ms offline phase grid; no assertion that this is DV's simulation step.
    grid = np.arange(math.ceil(seconds * 1000)) / 1000
    speed = np.interp(grid, *zip(*scenario["speed"]))
    frequency = kph_to_hz(speed)
    cumulative = np.cumsum(frequency) / 1000
    events = np.interp(np.arange(1, int(cumulative[-1]) + 1), cumulative, grid)
    events = np.r_[0., events]
    # Delayed control updates model a main-thread hold while audio continues.
    # Queued updates at resume are collapsed; this cannot certify the game's
    # actual fixed-step catch-up, DSP behavior or Doppler correction.
    delivered = events.copy()
    for start, length in scenario.get("stalls", []):
        waiting = (delivered >= start) & (delivered < start + length)
        delivered[waiting] = start + length
    update_times = np.unique(np.r_[delivered, seconds])
    return events, delivered, update_times


def render(loop_root: Path, scenario: dict, contract: dict, loop_only: bool = False) -> tuple[np.ndarray, dict]:
    size = round(scenario["seconds"] * RATE)
    result = np.zeros(size)
    loops = {(i, j): beds.read_wave(loop_root / "loops" / f"5at_{profile}_{hz}chuffs_loop.wav")
             for i, hz in enumerate(RATES) for j, profile in enumerate(PRESSURES)}
    positions = {(i, j): 0. for i in range(3) for j in range(3)}
    playing = {(i, j): False for i in range(3) for j in range(3)}
    old_active = [False] * 3
    event_times, delivered, update_times = events_and_updates(scenario)
    starts = {(i, j): 0 for i in range(3) for j in range(3)}
    largest_active = 0
    phase_offset = scenario.get("phase_offset_cycles", 0.)
    for t0, t1 in zip(update_times, update_times[1:]):
        first = round(t0 * RATE)
        stop = min(size, round(t1 * RATE))
        if first >= stop:
            continue
        speed = float(np.interp(t0, *zip(*scenario["speed"])))
        frequency = float(kph_to_hz(speed))
        gauge = float(np.interp(t0, *zip(*scenario["pressure"])))
        weights = pressure_weights(gauge)
        active_count = 0
        for i, hz in enumerate(RATES):
            master = linear(frequency, contract["speed"][i])
            active = master > 0
            if active != old_active[i]:
                for j in range(3):
                    playing[i, j] = False
            old_active[i] = active
            for j in range(3):
                volume = master * weights[j]
                should_play = active and volume >= contract["source_threshold"]
                if should_play:
                    if not playing[i, j]:
                        # Artificial offset sweeps test robustness to independent
                        # starts; they are not claimed as measured in-game phase.
                        positions[i, j] = ((i + .5*j) * phase_offset) * RATE / hz
                        starts[i, j] += 1
                    active_count += 1
                    clip = loops[i, j]
                    sample = positions[i, j] + np.arange(stop - first) * frequency / hz
                    indices = sample % len(clip)
                    low = indices.astype(np.int64)
                    fraction = indices - low
                    result[first:stop] += (clip[low] * (1-fraction) + clip[(low+1) % len(clip)] * fraction) * volume
                    positions[i, j] = (sample[-1] + frequency / hz) % len(clip)
                playing[i, j] = should_play
        largest_active = max(largest_active, active_count)
    if not loop_only:
        for event, start in enumerate(delivered):
            if start >= scenario["seconds"]:
                continue
            speed = float(np.interp(start, *zip(*scenario["speed"])))
            frequency = float(kph_to_hz(speed))
            factor = linear(frequency, contract["event"])
            gauge = float(np.interp(start, *zip(*scenario["pressure"])))
            if factor <= 0 or gauge <= 0:
                continue
            absolute = gauge + 1
            pressure = "low" if absolute < 6 else "medium" if absolute < 9 else "high"
            clip = beds.read_wave(OLD / "oneshots" / f"5at_{pressure}_phase{event%4}_take{event%3}.wav")
            gain = contract["native_rms_gain"] * hermite(absolute, contract["pressure_event"]) * factor
            first = round(start * RATE)
            stop = min(size, first + len(clip))
            result[first:stop] += clip[:stop-first] * gain
    return result, {"simulated_events": len(event_times), "largest_active_loop_sources": largest_active,
                    "layer_starts": {f"{RATES[i]}Hz_{PRESSURES[j]}": n for (i,j), n in starts.items() if n},
                    "phase_offset_cycles": phase_offset, "control_holds": scenario.get("stalls", [])}


def envelope(audio: np.ndarray, block: int = 240) -> np.ndarray:
    trimmed = audio[:len(audio)//block*block]
    return np.sqrt(np.mean(trimmed.reshape(-1, block)**2, axis=1) + 1e-12)


def metrics(audio: np.ndarray, frequency: float | None = None) -> dict:
    # Exclude start/stop boundaries from transient statistics.
    x = audio[int(.5 * RATE):-int(.5 * RATE)]
    env = envelope(x)
    nonzero = env > max(float(env.max()) * .005, 1e-6)
    env = env[nonzero]
    energy = env * env
    result = {
        "digital_peak_dbfs": beds.base.db(np.max(np.abs(audio))),
        "digital_rms_dbfs": beds.base.db(beds.base.rms(audio)),
        "5ms_RMS_envelope_p95_to_p05_db": beds.base.db(np.quantile(env,.95) / max(np.quantile(env,.05),1e-9)),
        "5ms_energy_envelope_coefficient_of_variation": float(np.std(energy) / max(np.mean(energy),1e-9)),
        "10ms_normalized_RMS_rise_p95": float(np.quantile(np.maximum(0,env[2:]-env[:-2]),.95) / max(np.mean(env),1e-9)),
    }
    if frequency:
        bins = 128
        phase = ((np.arange(len(x)) / RATE * frequency) % 1 * bins).astype(int)
        counts = np.bincount(phase, minlength=bins)
        phase_energy = np.bincount(phase, weights=x*x, minlength=bins) / np.maximum(counts, 1)
        spectrum = np.fft.rfft(phase_energy)
        result["cadence_first_6_harmonics_RMS_over_DC"] = float(np.sqrt(2*np.sum(np.abs(spectrum[1:7])**2)) / max(abs(spectrum[0]),1e-12))
        result["cadence_second_harmonic_over_DC"] = float(2*abs(spectrum[2]) / max(abs(spectrum[0]),1e-12))
    return result


def pair_wave(name: str, old: np.ndarray, new: np.ndarray) -> dict:
    # A and B use one shared headroom factor, not separate normalization.
    gain = min(1., .86 / max(float(np.max(np.abs(old))), float(np.max(np.abs(new))),1e-9))
    pause = np.zeros(RATE)
    pair = np.concatenate((old*gain, pause, new*gain))
    pair[:2400] *= np.linspace(0, 1, 2400)
    pair[len(old)-4800:len(old)] *= np.linspace(1, 0, 4800)
    bstart = len(old) + RATE
    pair[bstart:bstart+2400] *= np.linspace(0, 1, 2400)
    pair[-4800:] *= np.linspace(1, 0, 4800)
    record = beds.write_wave(OUT / "auditions" / (name + "_A_old_B_repair.wav"), pair)
    record.update({"shared_preview_gain": gain, "A_starts_s": 0, "A_ends_s": len(old)/RATE,
                   "B_starts_s": bstart/RATE, "B_ends_s": len(pair)/RATE})
    return record


def main() -> None:
    generation = json.loads((OUT / "generation.json").read_text())
    protected = generation["protected_hashes"]
    check(all(beds.sha(Path(path)) == digest for path,digest in protected.items()),
          "Old generators, production audio C#, authoring C#,36events, nine old loops and hooter WAVs remain byte-identical")
    contract = production_contract()
    before = {record["file"]: beds.sha(OUT / record["file"]) for record in generation["files"]}
    process = subprocess.run([sys.executable, str(ROOT / "tools/synthesize_5at_exhaust_beds098.py")], capture_output=True,text=True)
    check(process.returncode == 0, "New generator reruns successfully")
    if process.returncode:
        raise RuntimeError(process.stderr)
    check(all(beds.sha(OUT / name) == digest for name,digest in before.items()),
          "All nine candidate loop WAVs reproduce byte for byte")
    check(len(generation["files"]) == 9, "Only nine loop replacements declared")
    for record in generation["files"]:
        path = OUT / record["file"]
        audio = beds.read_wave(path)
        old = beds.read_wave(OLD / record["file"])
        check(len(audio) == 192000 and beds.sha(path) == record["sha256"], "Four-second mono48kPCM16 and exact declared hash: " + record["file"])
        check(np.isfinite(audio).all() and np.max(np.abs(audio)) < .995, "Finite non-clipped PCM: " + record["file"])
        check(abs(beds.base.db(beds.base.rms(audio)/beds.base.rms(old))) < .003, "Complete-file RMS matches preceding loop within .003dB: " + record["file"])
        check(abs(audio.mean()) < .0001 and abs(audio[0]-audio[-1]) < max(.015,3*np.sqrt(np.mean(np.diff(audio)**2))),
              "Negligible DC and ordinary-step loop boundary: " + record["file"])
        old_env = envelope(old)
        new_env = envelope(audio)
        check(np.std(new_env**2)/np.mean(new_env**2) < .75 * np.std(old_env**2)/np.mean(old_env**2),
              "Running energy modulation reduced by at least25percent: " + record["file"])

    scenarios = []
    for speed in (100, 120):
        for phase in (0., .25, .5):
            scenarios.append({"name": f"steady_{speed}kph_offset_{str(phase).replace('.','p')}", "seconds": 8,
                "speed": [(0,speed),(8,speed)], "pressure": [(0,6),(8,6)], "phase_offset_cycles": phase})
    scenarios += [
        {"name": "pressure_sweep_100kph", "seconds": 14, "speed": [(0,100),(14,100)],
         "pressure": [(0,2),(5,10),(9,2),(14,10)], "phase_offset_cycles": .25},
        {"name": "speed_sweep_40_to_170kph", "seconds": 16, "speed": [(0,40),(12,170),(16,170)],
         "pressure": [(0,6),(16,6)], "phase_offset_cycles": .25},
        {"name": "coast_reopen_120kph", "seconds": 14, "speed": [(0,120),(14,120)],
         "pressure": [(0,6),(3,6),(4,0),(7,0),(8,6),(14,6)], "phase_offset_cycles": .5},
        {"name": "speed_pressure_sweep_control_stalls", "seconds": 16, "speed": [(0,40),(12,170),(16,170)],
         "pressure": [(0,3),(6,9),(10,4),(16,8)], "phase_offset_cycles": .5,
         "stalls": [(4,.207),(8,.179),(11,.469)]},
    ]
    reports = []
    audible = []
    for scenario in scenarios:
        old, old_state = render(OLD, scenario, contract)
        new, new_state = render(OUT, scenario, contract)
        check(np.isfinite(new).all() and np.max(np.abs(new)) < .995,
              "Multi-bank digital mix finite with headroom: " + scenario["name"])
        check(old_state == new_state, "Exactly the same control times, loop activations and gains in A/B: " + scenario["name"])
        steady = float(kph_to_hz(scenario["speed"][0][1])) if len({k for _,k in scenario["speed"]}) == 1 and "steady" in scenario["name"] else None
        reports.append({"scenario": scenario,"playback":new_state,"old":metrics(old,steady),"repair":metrics(new,steady)})
        audible.append(pair_wave(scenario["name"],old,new))
    steady = [r for r in reports if r["scenario"]["name"].startswith("steady")]
    for key in ("5ms_energy_envelope_coefficient_of_variation", "5ms_RMS_envelope_p95_to_p05_db"):
        check(max(r["repair"][key] for r in steady) < max(r["old"][key] for r in steady),
              "Worst measured steady overlap envelope metric improves across phase offsets: " + key)
    check(all(beds.sha(Path(path)) == digest for path,digest in protected.items()),
          "Protected source,36events, nine old loops and hooter WAVs still byte-identical after complete checks")
    report = {
        "status": "OFFLINE model and PCM checks only; human and native-game acceptance pending",
        "model": "All production speed/pressure banks, actual C# speed keys and sampled pressure curves, native .01 playback threshold, held chuff-Hz pitch and independent source restarts, unchanged regular event clips below fade-out",
        "limits": ["No Unity audio engine, DSP voice allocation, mixer, Doppler, cab occlusion or native fixed-step execution",
                   "Injected phase offsets are controlled stress cases, not measured in-game offsets",
                   "Control holds are illustrative delayed-update scenarios; actual catch-up behavior must be measured in native test",
                   "Metrics measure envelope/transient reduction, not proof that a person cannot hear an artifact",
                   "Data-only change cannot cure frame stalls, an audio driver underrun or batched low-speed chuff events"],
        "checks": len(checks), "failures": sum(not row["passed"] for row in checks),
        "contract": contract, "results": checks, "multi_bank_scenarios": reports, "listening_wavs": audible,
    }
    (OUT / "validation.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps({"checks":report["checks"],"failures":report["failures"],"auditions":len(audible),
                      "worst_steady_old_energy_CV":max(r["old"]["5ms_energy_envelope_coefficient_of_variation"] for r in steady),
                      "worst_steady_repair_energy_CV":max(r["repair"]["5ms_energy_envelope_coefficient_of_variation"] for r in steady)},indent=2))
    for row in checks:
        if not row["passed"]:
            print("FAIL",row["check"])
    if report["failures"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
