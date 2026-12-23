"""Package the explicit validated 0.9.3 candidate; never deploy to the game."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build_out/release093_casings_cold_lights"
PACK = OUT / "Wardale 5AT"
INSTALLED = Path("B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT")
EXPECTED = "6be24d2f225f98b534742ed63d9b89b45bf8d8bd61ca5f684e0c00d85e598fa1"
BASELINE = "4dfe49b6174a6e3cb47dd36d5e94a775d751d288acce08a57386539e531c6c44"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


assert digest(PACK / "ccl_bundle") == EXPECTED
assert json.loads((PACK / "Info.json").read_text(encoding="utf-8-sig"))["Version"] == "0.9.3"
assert digest(INSTALLED / "ccl_bundle") == BASELINE
assert json.loads((INSTALLED / "Info.json").read_text(encoding="utf-8-sig"))["Version"] == "0.9.2"

casing = json.loads((ROOT / "reference/cp59_casings/final_audit/report.json").read_text())
lighting = json.loads((OUT / "checks/cold-lighting-exported-audit.json").read_text())
assert casing["candidateSha256"] == EXPECTED and casing["checks"] == 841 and casing["failures"] == 0
assert lighting["candidate_sha256"] == EXPECTED and lighting["checks"] == 23 and lighting["failures"] == 0
assert "TOTAL 1799 checks; 0 failures" in (OUT / "validation.txt").read_text()
assert "Checks: 22; failed assertions: 0; baseline=False; exit code: 0" in (ROOT / "renders/cp59_cold_lighting093/checks.txt").read_text()

for name in ("README.txt", "FEATURES.md", "POWER_AND_PHYSICS.md", "HYBRID_ELECTRICS.md"):
    shutil.copy2(ROOT / name, PACK / name)
for name in ("HANDOFF.md",):
    shutil.copy2(ROOT / name, OUT / name)
for name in ("5AT_OPERATING_GUIDE.md", "5AT_LOCOMOTIVE_REPORT.md"):
    shutil.copy2(ROOT / "docs" / name, OUT / name)

evidence = OUT / "checks"
for directory in ("Casings", "ColdLights", "Visual"):
    (evidence / directory).mkdir(exist_ok=True)
for name in ("report.json", "checks.txt"):
    shutil.copy2(ROOT / "reference/cp59_casings/final_audit" / name, evidence / "Casings" / name)
shutil.copy2(ROOT / "renders/cp59_cold_lighting093/checks.txt", evidence / "ColdLights/checks.txt")
for name in ("cold_ceiling.png", "main_only_warning.png", "powered_ceiling.png"):
    shutil.copy2(ROOT / "renders/cp59_cold_lighting093" / name, evidence / "ColdLights" / name)
for name in ("casing_context_L_LOD0.png", "casing_context_R_LOD0.png", "visual-context.txt"):
    shutil.copy2(ROOT / "renders/cp59_casings093" / name, evidence / "Visual" / name)

source_hashes = []
for source in sorted((ROOT / "unity_src/Editor").glob("*.cs")):
    copied = ROOT / "PROTO 5AT/Assets/5AT/Editor" / source.name
    assert digest(source) == digest(copied), f"Editor source out of sync: {source.name}"
    source_hashes.append({"name": source.name, "sha256": digest(source)})

files = sorted(p for p in PACK.rglob("*") if p.is_file())
assert len(files) == 10, f"Unexpected package file count: {len(files)}"
archive = OUT / "PROTO5AT-0.9.3-candidate.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for path in files:
        z.write(path, path.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist()) == len(files)
    for path in files:
        data = z.read(path.relative_to(OUT).as_posix())
        assert hashlib.sha256(data).hexdigest() == digest(path)

timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
manifest = {
    "timestamp_utc": timestamp,
    "version": "0.9.3",
    "package": "Wardale 5AT",
    "files": [{"path": p.relative_to(OUT).as_posix(), "bytes": p.stat().st_size, "sha256": digest(p)} for p in files],
    "archive": {"path": archive.name, "bytes": archive.stat().st_size, "sha256": digest(archive)},
    "archive_entries_verified": len(files),
}
save(OUT / "candidate_sha256.json", manifest)
save(OUT / "release-validation.json", {
    "timestamp_utc": timestamp,
    "version": "0.9.3",
    "status": "Candidate packaged and validated; not installed; live acceptance pending",
    "installed_version": "0.9.2",
    "installed_bundle_sha256": digest(INSTALLED / "ccl_bundle"),
    "bundle_sha256": EXPECTED,
    "bundle_bytes": (PACK / "ccl_bundle").stat().st_size,
    "archive_sha256": digest(archive),
    "checks": {"build": 1799, "exported_states": 324, "base_paints": 54, "catalogue": 32, "career": 16,
               "casing_export_audit": 841, "cold_lighting_native_fixture": 22, "cold_lighting_export_audit": 23},
    "failures": 0,
    "build_warnings": 0,
    "protected_data": {"moving_gear_meshes_and_poses": 107, "textures": 42, "animation_clips": 10,
                       "animator_controllers": 2, "animators": 2, "comparison": "exact against 0.9.2"},
    "source_editor_cs_hashes": source_hashes,
    "preview_scope": "12 source-prefab images generated; 8 inspected: context both sides/all 3 LODs plus isolated LOD0. Fixture-only lighting; not game screenshots.",
    "native_fixture_scope": "Generated source prefabs mapped through installed CCL/native code; native default/save/broadcast/fuse/indicator behavior. Proximity SetActive contract driven explicitly; no full game/coroutine acceptance claim.",
    "fixture_timing": "Cold-light fixture ran before final spindle-alignment export; lighting sources/data unchanged. Final exported-data audits bind the exact final hash.",
    "failed_attempts_retained": ["renders/cp59_cold_baseline092/failed_fixture_path", "reference/cp59_report/first_casing_export"],
    "game_acceptance_pending": ["fresh engine/tender cold ceiling dark", "MAIN-only fuel warning with master shut", "master open clears/closed relights",
                                "powered cab switch and proximity", "in-game casing/entry view", "prior native sand/explosion/save/streaming/repair acceptance"],
    "saved_state_note": "Existing saved open tender masters remain open. Spawn a fresh pair or close master explicitly for warning acceptance.",
    "log_evidence": "reference/cp59_report/logs/review.json; last 5AT healthy/near-stationary. Valve/lamp states absent. Later Leader storm separate from earlier 5AT inspection.",
    "no_installation_performed": True,
})
print(json.dumps({"archive": str(archive), "files_verified": len(files), "bundle_sha256": EXPECTED,
                  "archive_sha256": digest(archive), "installed": "0.9.2 unchanged"}, indent=2))
