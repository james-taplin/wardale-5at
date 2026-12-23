"""Independent integrity/reproducibility checks for OFFLINE audio prototypes."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audio_work" / "098_physics"
checks = []


def check(okay, message):
    checks.append({"passed": bool(okay), "check": message})


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    exhaust = json.loads((OUT / "exhaust" / "exhaust_design_and_checks.json").read_text())
    hooter = json.loads((OUT / "whistle" / "measurements.json").read_text())
    files = [(OUT / "exhaust" / record["file"], record["sha256"]) for record in exhaust["files"]]
    files += [(OUT / "whistle" / name, record["sha256"]) for name, record in hooter["files"].items()]
    check(len(files) == 58, "58 current candidate/audition files declared; earlier first exhaust preview excluded")
    check(len(list((OUT / "exhaust" / "oneshots").glob("*.wav"))) == 36, "Three pressures x four event slots x three takes")
    check(len(list((OUT / "exhaust" / "loops").glob("*.wav"))) == 9, "Three loop rates x three pressure textures")
    before = {str(path): hash_file(path) for path, _ in files}
    # Rerun the two actual generators, rather than assuming fixed seeds suffice.
    for script in ("synthesize_5at_exhaust098.py", "synthesize_5at_hooter098.py"):
        result = subprocess.run([sys.executable, str(ROOT / "tools" / script)], capture_output=True, text=True)
        check(result.returncode == 0, "Generator completes: " + script)
        if result.returncode:
            raise RuntimeError(result.stderr)
    check(all(hash_file(Path(path)) == digest for path, digest in before.items()), "Both reruns reproduce all 58 WAVs byte for byte")
    metrics = []
    for path, expected_hash in files:
        relative = path.relative_to(OUT).as_posix()
        with wave.open(str(path), "rb") as handle:
            channels, width, rate, frames, codec, _ = handle.getparams()
            x = np.frombuffer(handle.readframes(frames), dtype="<i2").astype(float) / 32768
        check(channels == 1 and width == 2 and rate == 48000 and codec == "NONE", "Mono48kPCM16: " + relative)
        check(np.isfinite(x).all() and np.max(np.abs(x)) < .995 and np.max(np.abs(x)) > .005, "Finite audible non-clipped digital signal: " + relative)
        check(hash_file(path) == expected_hash, "Declared SHA256 matches: " + relative)
        is_loop = "loop" in path.stem
        step_rms = float(np.sqrt(np.mean(np.diff(x) ** 2)))
        join = abs(float(x[0] - x[-1]))
        if is_loop:
            check(join < max(3 * step_rms, .001), "Loop boundary within ordinary signal-step range: " + relative)
            check(abs(float(np.mean(x))) < .001, "Loop has negligible DC: " + relative)
        if "chuffs_loop" in path.name:
            expected_hz = int(re.search(r"_(\d+)chuffs", path.name).group(1))
            # Measure actual amplitude-envelope periodicity, not carrier pitch.
            envelope = np.mean(x.reshape(-1, 96) ** 2, axis=1)
            spectrum = np.abs(np.fft.rfft(envelope - np.mean(envelope)))
            freq = np.fft.rfftfreq(len(envelope), 96 / rate)
            valid = (freq >= 1) & (freq <= 45)
            dominant = float(freq[valid][np.argmax(spectrum[valid])])
            check(abs(dominant - expected_hz) < .3, f"Measured loop pulse rate {dominant:g}Hz matches {expected_hz}Hz: {relative}")
        if path.parent.name == "whistle" and path.name.endswith("_loop.wav"):
            freq = np.fft.rfftfreq(len(x), 1 / rate)
            spectrum = np.abs(np.fft.rfft(x))
            valid = (freq >= 300) & (freq <= 600)
            fundamental = float(freq[valid][np.argmax(spectrum[valid])])
            check(abs(fundamental - 450) < .3, "Measured single bell fundamental450Hz: " + relative)
        metrics.append({"file": relative, "seconds": frames / rate, "peak_dbfs": float(20 * np.log10(np.max(np.abs(x)))), "rms_dbfs": float(20 * np.log10(np.sqrt(np.mean(x * x))))})
    installed = Path("B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT")
    check(hash_file(installed / "ccl_bundle") == "ca30629f06974a6b121537189f7df8f7f3af3e4938910780b21adc58efb81f1c", "Installed0.9.8 bundle unchanged by sound-prototype work")
    check(hash_file(installed / "Wardale5ATPaints.dll") == "66fa71428a414c2c9dffd2f6d80d58136c0c62db60cccff08791b4f5cb31822f", "Installed0.9.8 runtime unchanged by sound-prototype work")
    failures = sum(not c["passed"] for c in checks)
    report = {"status": "OFFLINE PROTOTYPES; not native playback or human-listening validation", "checks": len(checks), "failures": failures,
              "current_wavs": len(files), "results": checks, "levels": metrics,
              "remaining": ["Human timbre preference", "Native custom chuff sixth-port field integration", "Author/import curves and pressure-layer crossfades", "Compare native mixer/headroom and cab/exterior playback", "Driving/reversing/wheelslip/wet cylinder/rapid whistle tests"]}
    (OUT / "audio-validation.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(f"{len(checks)} checks; {failures} failures; {len(files)} current original WAVs.")
    for result in checks:
        if not result["passed"]:
            print("FAIL " + result["check"])
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
