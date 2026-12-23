"""Offline loop-only repair candidate for 5AT 0.9.8 exhaust blending.

This writes only audio_work/098_physics/exhaust_beds_fix. It does not install,
import, or change gameplay code. The unchanged 36 low-speed event clips remain
in exhaust_hiss/oneshots. The nine new running beds keep the existing periodic
noise carriers, spectral profiles, pressure strengths, hiss RMS budgets, lengths
and native frequency/pitch contract. Their broad periodic envelopes tolerate
independently started native layers better than the former hard release trains.
This is sound design, not a new acoustic or simulation claim.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import wave

import numpy as np

import synthesize_5at_exhaust098 as base
import synthesize_5at_exhaust_hiss098 as hiss

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "audio_work/098_physics/exhaust_hiss"
OUT = ROOT / "audio_work/098_physics/exhaust_beds_fix"
RATE = base.RATE
RATES = (12, 24, 36)
FLOORS = {12: .60, 24: .66, 36: .72}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_wave(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 1 or handle.getsampwidth() != 2 or handle.getframerate() != RATE:
            raise ValueError("Expected existing mono 48 kHz PCM16: " + str(path))
        return np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2").astype(float) / 32768


def broad_envelope(phase: np.ndarray, floor: float, centre: float, width: float) -> np.ndarray:
    # A periodic smooth raised exponential. No narrow temporal attack or splice
    # edge can become a competing second beat when another bank starts late.
    circular = np.exp(width * (np.cos(2 * np.pi * (phase - centre)) - 1))
    circular = (circular - np.exp(-2 * width)) / (1 - np.exp(-2 * width))
    return floor + (1 - floor) * circular


def make_bed(profile: str, hz: int) -> tuple[np.ndarray, dict]:
    n = 4 * RATE
    phases = np.arange(n) / RATE * hz
    p = base.PROFILES[profile]
    main_env = broad_envelope(phases, FLOORS[hz], .22, 1.55)
    main_env *= 1 + .012 * np.sin(2 * np.pi * phases / 4) + .009 * np.cos(2 * np.pi * phases / 2)
    main = base.coloured_noise(n, 598000 + list(base.PROFILES).index(profile) * 1000 + hz,
                               p["loop_noise_centre_Hz"], True) * main_env * .23 * p["strength"]
    frequency = np.fft.rfftfreq(n, 1 / RATE)
    spectrum = np.fft.rfft(main)
    spectrum *= (frequency / np.maximum(frequency + 35, 1)) ** 1.4
    spectrum[0] = 0
    main = np.fft.irfft(spectrum, n=n)
    # Retain the previous main texture's RMS before adding its bounded hiss.
    old_main = base.loop(profile, hz)
    main *= base.rms(old_main) / max(base.rms(main), 1e-12)

    hiss_env = broad_envelope(phases, max(.52, FLOORS[hz] - .06), .18, 1.8)
    hiss_env *= 1 + .012 * np.sin(2 * np.pi * phases / 4)
    jet = hiss.sharp_noise(n, 798098 + list(base.PROFILES).index(profile) * 1000 + hz) * hiss_env
    spectrum = np.fft.rfft(jet)
    spectrum *= frequency / np.maximum(frequency + 35, 1)
    spectrum[0] = 0
    jet = np.fft.irfft(spectrum, n=n)
    jet *= base.rms(main) * hiss.HISS_RMS_RATIO[profile] / max(base.rms(jet), 1e-12)

    mixed = main + jet
    previous = read_wave(OLD / "loops" / f"5at_{profile}_{hz}chuffs_loop.wav")
    # Comparison/production gain is not a per-preview loudness normalizer. Each
    # replacement keeps its predecessor's complete-file RMS and pressure level.
    gain = base.rms(previous) / max(base.rms(mixed), 1e-12)
    mixed *= gain
    return mixed, {
        "profile": profile, "base_chuffs_per_second": hz,
        "main_envelope_floor": FLOORS[hz], "hiss_envelope_floor": max(.52, FLOORS[hz] - .06),
        "hiss_to_main_rms_ratio": base.rms(jet) / base.rms(main),
        "old_rms_dbfs": base.db(base.rms(previous)), "new_rms_dbfs_before_quantization": base.db(base.rms(mixed)),
        "rms_matched_gain": gain,
        "old_source_sha256": sha(OLD / "loops" / f"5at_{profile}_{hz}chuffs_loop.wav"),
    }


def write_wave(path: Path, audio: np.ndarray) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) >= .995:
        raise ValueError("Non-finite or clipped digital output: " + str(path))
    pcm = np.round(audio * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(pcm.tobytes())
    measured = pcm.astype(float) / 32768
    return {
        "file": path.relative_to(OUT).as_posix(), "samples": len(pcm), "seconds": len(pcm) / RATE,
        "channels": 1, "rate": RATE, "format": "PCM16", "sha256": sha(path),
        "peak_dbfs": base.db(np.max(np.abs(measured))), "rms_dbfs": base.db(base.rms(measured)),
        "dc": float(measured.mean()), "boundary_sample_step": float(abs(measured[0] - measured[-1])),
        "ordinary_sample_step_p99": float(np.quantile(np.abs(np.diff(measured)), .99)),
    }


def main() -> None:
    protected = [ROOT / "tools/synthesize_5at_exhaust098.py", ROOT / "tools/synthesize_5at_exhaust_hiss098.py",
                 ROOT / "runtime/Wardale5ATAudio.cs", ROOT / "unity_src/Editor/Proto5ATExhaustAudio098.cs"]
    protected += sorted((OLD / "oneshots").glob("*.wav"))
    protected += sorted((OLD / "loops").glob("*.wav"))
    protected += sorted((ROOT / "audio_work/098_physics/whistle_bright").glob("*.wav"))
    before = {str(path): sha(path) for path in protected}
    files = []
    for profile in base.PROFILES:
        for hz in RATES:
            audio, info = make_bed(profile, hz)
            record = write_wave(OUT / "loops" / f"5at_{profile}_{hz}chuffs_loop.wav", audio)
            files.append({**record, **info})
    if before != {str(path): sha(path) for path in protected}:
        raise RuntimeError("Protected source or event clips changed during offline generation")
    report = {
        "status": "OFFLINE loop-only candidate; not imported, built, installed or native playback acceptance",
        "method": "Existing deterministic carrier spectra and pressure strength; broadened smooth running envelopes; RMS matched to each old complete loop",
        "target": "Reduce competing rhythmic attacks when native speed/pressure layers are independently restarted and mixed",
        "not_claimed": ["Sample phase synchronization", "Fix for main-thread or audio-DSP stalls", "Fix for low-speed batched event delivery", "Recovered real 5AT sound"],
        "contract": "Nine unchanged basenames; mono48kPCM16; four seconds; base12/24/36 events per second; existing runtime and native frequency curves unchanged",
        "preserved": "36 low-speed event clips and all hooter files untouched; wet/ash and playback code untouched",
        "protected_hashes": before, "files": files,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "generation.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps({"output": str(OUT), "loops": len(files),
                      "largest_peak_dbfs": max(f["peak_dbfs"] for f in files),
                      "largest_RMS_change_db": max(abs(f["rms_dbfs"] - f["old_rms_dbfs"]) for f in files)}, indent=2))


if __name__ == "__main__":
    main()
