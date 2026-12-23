"""Record an already completed, verified 0.2.11 deployment and reseal its docs.

This does not install model assets or run Unity/the game. It requires the guarded
installer's receipt, checks all ten installed/source/rollback files first, changes
only current deployment prose, and synchronizes four documentation files. Older
checkpoint history and all live-test/handbrake/performance limitations are retained.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ROOT = Path("B:/GitHub repo/ccl_5AT")
RELEASE = "build_out/release0211_undercarriage_final"
BASELINE = "build_out/release0210_model_panel_paint_final"
OUT = ROOT / RELEASE
PACK = OUT / "Wardale 5AT"
INSTALLED = Path("B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT")
BUNDLE = "b9008920a20d3db3135a092f736f3fbe7b33c17425d0bf6336406009fe44b17d"
DOCS = ("README.txt", "FEATURES.md", "POWER_AND_PHYSICS.md", "HYBRID_ELECTRICS.md",
        "HANDOFF.md", "PROGRESS.md", "docs/5AT_LOCOMOTIVE_REPORT.md",
        "docs/5AT_OPERATING_GUIDE.md", "docs/CLAUDE_REVIEW_REQUEST.md")
NAMES = ("ccl_bundle", "ccl_bundle.manifest", "Info.json", "Wardale 5AT",
         "Wardale 5AT.manifest", *DOCS[:4], "License/license.json")
ARCHIVE = OUT / "Wardale-5AT-0.2.11.zip"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def load(path: Path) -> dict:
    result = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(result, dict), f"Expected JSON object: {path}")
    return result


def inventory(path: Path) -> None:
    require(sorted(p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file())
            == sorted(NAMES), f"Unexpected ten-file pack inventory: {path}")


def hashes(path: Path) -> dict[str, str]:
    inventory(path)
    return {name: sha(path / name) for name in NAMES}


def normalized(values: dict) -> dict[str, str]:
    require(isinstance(values, dict) and sorted(values) == sorted(NAMES),
            "Receipt hash map must contain exactly the ten known pack files")
    require(all(isinstance(v, str) and re.fullmatch(r"[0-9a-fA-F]{64}", v)
                for v in values.values()), "Invalid receipt SHA256")
    return {k: v.lower() for k, v in values.items()}


def archive_check(path: Path, expected: dict[str, str]) -> None:
    with zipfile.ZipFile(path) as archive:
        entries = ["Wardale 5AT/" + name for name in NAMES]
        require(sorted(archive.namelist()) == sorted(entries), "Archive must have exactly ten entries")
        require(archive.testzip() is None, "Archive CRC verification failed")
        for name, digest in expected.items():
            require(sha_bytes(archive.read("Wardale 5AT/" + name)) == digest,
                    f"Archive hash mismatch: {name}")


def replace(text: str, old: str, new: str, *, count: int = 1) -> str:
    # Repeat invocation is safe, but partially rewritten prose is rejected.
    if old not in text:
        require(text.count(new) >= count, f"Missing current-document anchor: {old[:110]}")
        return text
    require(text.count(old) == count, f"Unexpected current-document anchor count: {old[:110]}")
    return text.replace(old, new)


def prepare_documents(receipt: dict, rollback: Path) -> dict[str, bytes]:
    receipt_ref = RELEASE + "/installation_receipt.json"
    backup_ref = rollback.relative_to(ROOT).as_posix()
    previous_state = (f"0.2.11 is staged at `{RELEASE}/Wardale 5AT`; installed 0.2.10 remains at "
                      "`B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` while James tests it. "
                      f"The active installed receipt is `{BASELINE}/installation_receipt.json`. "
                      "This pass has no 0.2.11 deployment receipt and does not install the staged pack.")
    current_state = ("0.2.11 is installed at `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` "
                     f"from `{RELEASE}/Wardale 5AT`. James authorized deployment of 0.2.11; "
                     f"the guarded installer recorded the game closed at `{receipt['installedUtc']}` UTC "
                     "and verified all ten installed files. "
                     f"The active receipt is `{receipt_ref}`. The complete previous 0.2.10 pack is retained "
                     f"at `{backup_ref}` with all ten rollback hashes verified. "
                     "Separate packages, settings and saves are unchanged by this installation. "
                     "Latest in-game acceptance remains pending; installation verification is not a driving test.")
    result = {}
    for name in DOCS:
        text = (ROOT / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        text = replace(text, previous_state, current_state, count=2 if name == "PROGRESS.md" else 1)
        if name == "README.txt":
            text = replace(text, "Wardale 5AT 0.2.11 — checkpoint 54; staged, installed 0.2.10 untouched",
                           "Wardale 5AT 0.2.11 — checkpoint 54; installed with verified 0.2.10 rollback")
            text = replace(text, f"Staged release: {RELEASE}/Wardale 5AT.\n"
                           f"Installed baseline: 0.2.10; receipt {BASELINE}/installation_receipt.json.\n"
                           "No 0.2.11 deployment has occurred. Build.ps1 builds only.",
                           f"Installed release: 0.2.11; source {RELEASE}/Wardale 5AT.\n"
                           f"Installed receipt: {receipt_ref}; verified 0.2.10 rollback: {backup_ref}.\n"
                           "The game was closed for deployment. Build.ps1 still builds only; "
                           "latest in-game acceptance remains pending.")
        elif name in DOCS[1:4] or name == "PROGRESS.md":
            text = replace(text, "Checkpoint 54 — 12 October 2026. Wardale 5AT 0.2.11 staged; installed 0.2.10 untouched.",
                           "Checkpoint 54 — 12 October 2026. Wardale 5AT 0.2.11 installed; verified 0.2.10 rollback retained.")
            text = replace(text, f"Current staged release: {RELEASE}; see release-validation.json and release_manifest.json.",
                           f"Current installed release: {RELEASE}; see installation_receipt.json, release-validation.json and release_manifest.json.")
            text = replace(text, f"Installed baseline: {BASELINE}; its installation_receipt.json records deployment/rollback.",
                           f"Verified previous-version rollback: {backup_ref}; current installation_receipt.json records all ten backup hashes.")
            if name == "PROGRESS.md":
                text = replace(text, "The older career milestone below is historical; the staged/current state is stated above.",
                               "The older career milestone below is historical; the current installed state is stated above.")
        elif name == "HANDOFF.md":
            text = replace(text, "**Wardale 5AT 0.2.11 staged; installed 0.2.10 untouched**",
                           "**Wardale 5AT 0.2.11 installed; verified 0.2.10 rollback retained**")
            text = replace(text, f"- Current staged release: `{RELEASE}/Wardale 5AT`; "
                           f"active installed baseline/receipt: `{BASELINE}/Wardale 5AT` and "
                           f"`{BASELINE}/installation_receipt.json`. "
                           "There is no 0.2.11 deployment receipt; game installation remains 0.2.10.",
                           f"- Current installed release: `{RELEASE}/Wardale 5AT`; active receipt "
                           f"`{receipt_ref}`; verified ten-file 0.2.10 rollback `{backup_ref}`. "
                           "Game installation is 0.2.11; latest driving acceptance is pending.")
        elif name.endswith("5AT_LOCOMOTIVE_REPORT.md"):
            text = replace(text, f"12 October 2026. Model 0.2.11 staged at {RELEASE}; installed model "
                           "remains 0.2.10 while James tests it.",
                           f"12 October 2026. Model 0.2.11 is installed from {RELEASE}; the complete "
                           "0.2.10 rollback is verified and retained. Latest driving acceptance remains pending.")
        elif name.endswith("5AT_OPERATING_GUIDE.md"):
            text = replace(text, "Model 0.2.11 is staged; installed model remains 0.2.10 on 12 October 2026 "
                           "while James tests it.", "Model 0.2.11 is installed on 12 October 2026 "
                           "with the complete verified 0.2.10 rollback retained. Latest driving acceptance remains pending.")
            text = replace(text, "the new undercarriage/brake visuals apply after installing 0.2.11.",
                           "the new undercarriage/brake visuals are included in installed 0.2.11.")
            text = replace(text, "In staged 0.2.11 the shoes visibly approach", "In 0.2.11 the shoes visibly approach")
        elif name.endswith("CLAUDE_REVIEW_REQUEST.md"):
            text = replace(text, "Please independently review staged Wardale 5AT 0.2.11:",
                           "Please independently review installed Wardale 5AT 0.2.11:")
            text = replace(text, "Installed 0.2.10 is deliberately untouched while James tests it.",
                           "The game was closed for the authorized deployment; all ten installed "
                           "0.2.11 files and the complete 0.2.10 rollback are verified. Latest driving acceptance is pending.")
            text = replace(text, f"Candidate: {RELEASE}/Wardale 5AT/ccl_bundle.",
                           f"Release: {RELEASE}/Wardale 5AT/ccl_bundle.")
            text = replace(text, "Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.10).",
                           "Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.11).")
            text = replace(text, f"Installed receipt: {BASELINE}/installation_receipt.json.",
                           f"Installed receipt: {receipt_ref}.")
        # These are declared current 0.2.11 statements, not older dated history.
        require(not re.search(r"0\.2\.11 (?:is )?staged|staged (?:Wardale 5AT )?0\.2\.11|"
                              r"installed (?:model )?(?:remains )?0\.2\.10|no 0\.2\.11 deployment",
                              text, re.I), f"Stale current deployment prose remains: {name}")
        result[name] = text.encode("utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    require(ROOT.resolve() == EXPECTED_ROOT.resolve(), "Unexpected source root")
    require(OUT.resolve().is_relative_to(ROOT.resolve()), "Release directory outside source workspace")
    receipt_path = OUT / "installation_receipt.json"
    receipt, validation, manifest, package_receipt = [load(OUT / name) for name in
        ("installation_receipt.json", "release-validation.json", "release_manifest.json", "package-receipt.json")]
    require(receipt.get("version") == "0.2.11" and receipt.get("previousVersion") == "0.2.10"
            and receipt.get("filesVerified") == 10 and receipt.get("gameWasClosed") is True,
            "Requires successful guarded 0.2.11 deployment, ten verified files and gameWasClosed=true")
    require(isinstance(receipt.get("installedUtc"), str) and receipt["installedUtc"], "Installation time missing")
    require(receipt.get("bundleSha256") == BUNDLE and all(receipt.get(key) is False for key in
            ("savesModified", "physicsChanged", "brakeForceChanged", "brakeHeatChanged", "runtimeDllAdded")),
            "Deployment receipt exceeds the declared visual-only scope")
    require(Path(receipt["destination"]).resolve() == INSTALLED.resolve()
            and Path(receipt["source"]).resolve() == PACK.resolve(), "Receipt source/destination mismatch")
    backup = Path(receipt["backup"]).resolve()
    require(backup.is_relative_to((ROOT / "build_out/install_backups").resolve()) and backup != PACK.resolve(),
            "Rollback path outside known backup directory")
    previous = normalized(receipt["previousHashes"])
    current = normalized(receipt["installedHashes"])
    require(hashes(backup) == previous, "Complete ten-file rollback hashes do not match")
    require(load(backup / "Info.json").get("Version") == "0.2.10", "Rollback is not 0.2.10")
    require(hashes(PACK) == current == hashes(INSTALLED), "Installed pack does not match sealed source/receipt")
    require(load(INSTALLED / "Info.json").get("Version") == "0.2.11" and current["ccl_bundle"] == BUNDLE,
            "Wrong installed version or exact final bundle")
    require(validation.get("version") == "0.2.11" and validation.get("failures") == 0
            and validation.get("bundleSha256") == BUNDLE
            and validation.get("deploymentState") in ("staged, installed 0.2.10 untouched", "installed"),
            "Invalid exact final validation record")
    require(manifest.get("version") == "0.2.11" and len(manifest.get("files", [])) == 10
            and {row["name"]: row["sha256"] for row in manifest["files"]} == current,
            "Installed/source pack differs from current sealed manifest")
    require(Path(package_receipt["path"]).resolve() == ARCHIVE.resolve()
            and package_receipt.get("version") == "0.2.11"
            and package_receipt.get("sha256") == sha(ARCHIVE), "Archive receipt mismatch")
    archive_check(ARCHIVE, current)
    for name in DOCS[:4]:
        require((ROOT / name).read_bytes() == (PACK / name).read_bytes(), f"Source/pack doc mismatch: {name}")
    texts = prepare_documents(receipt, backup)
    if args.dry_run:
        print("Prepared nine current docs/four synchronized pack docs; installed and rollback ten-file hashes verified; no writes.")
        return

    now = datetime.now(timezone.utc).isoformat()
    receipt.setdefault("originalInstalledHashes", dict(receipt["installedHashes"]))
    normalized(receipt["originalInstalledHashes"])
    new_hashes = dict(current)
    for name in DOCS[:4]:
        new_hashes[name] = sha_bytes(texts[name])
    receipt.update(installedHashes=new_hashes, documentationSynced=True, documentationFilesVerified=4,
                   documentationUpdatedUtc=now, backupFilesVerified=10)
    validation.update(deploymentState="installed", installationReceipt=RELEASE + "/installation_receipt.json",
                      installedUtc=receipt["installedUtc"], installedFilesVerified=10, rollbackFilesVerified=10)
    for row in manifest["files"]:
        row["sha256"] = new_hashes[row["name"]]
    modified = {ROOT / name: data for name, data in texts.items()}
    for name in DOCS[:4]:
        modified[PACK / name] = texts[name]
        modified[INSTALLED / name] = texts[name]
    encode = lambda obj: (json.dumps(obj, indent=2) + "\n").encode("utf-8")
    modified.update({receipt_path: encode(receipt), OUT / "release-validation.json": encode(validation),
                     OUT / "release_manifest.json": encode(manifest)})
    with tempfile.TemporaryDirectory(prefix="deployment-docs-", dir=OUT) as temp_name:
        temp = Path(temp_name)
        require(temp.resolve().is_relative_to(OUT.resolve()), "Temporary reconciliation directory outside release")
        new_archive = temp / "Wardale-5AT-0.2.11.zip"
        with zipfile.ZipFile(new_archive, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in NAMES:
                if name in DOCS[:4]:
                    archive.writestr("Wardale 5AT/" + name, texts[name])
                else:
                    archive.write(PACK / name, "Wardale 5AT/" + name)
        archive_check(new_archive, new_hashes)
        package_receipt.setdefault("originalArchiveSha256", package_receipt["sha256"])
        package_receipt.update(deploymentState="installed", sha256=sha(new_archive), archiveFilesVerified=10,
                               installedFilesVerified=10, rollbackFilesVerified=10, documentationFilesVerified=4,
                               rollbackVersion="0.2.10", installationReceipt=RELEASE + "/installation_receipt.json", resealedUtc=now)
        modified[OUT / "package-receipt.json"] = encode(package_receipt)
        original = {path: path.read_bytes() for path in modified}
        shutil.copy2(ARCHIVE, temp / "original.zip")
        try:
            for path, data in modified.items():
                path.write_bytes(data)
            os.replace(new_archive, ARCHIVE)
            require(hashes(PACK) == new_hashes == hashes(INSTALLED), "Final source/installed hashes differ")
            require(hashes(backup) == previous, "Rollback changed during document reconciliation")
            for name in DOCS[:4]:
                require((ROOT / name).read_bytes() == (PACK / name).read_bytes() == (INSTALLED / name).read_bytes(),
                        f"Final synchronized document mismatch: {name}")
            archive_check(ARCHIVE, new_hashes)
            require(sha(ARCHIVE) == load(OUT / "package-receipt.json")["sha256"], "Final archive receipt mismatch")
        except Exception:
            for path, data in original.items():
                path.write_bytes(data)
            shutil.copy2(temp / "original.zip", ARCHIVE)
            raise
    print("Recorded installed 0.2.11: nine docs updated; four source/pack/installed docs identical; "
          "ten installed, ten rollback and ten archive hashes verified. Original deployment hashes retained. "
          "Latest driving acceptance remains pending.")


if __name__ == "__main__":
    main()
