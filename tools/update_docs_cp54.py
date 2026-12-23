"""Reconcile the nine current documents with the validated, staged 0.2.11 export.

Run only after release-validation.json is complete. This deliberately has no
installation mode: it writes source documentation and four staged pack documents,
never Mods/PROTO 5AT, installation receipts, asset bundles, or manifests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "build_out/release0211_undercarriage_final"
BASELINE = "build_out/release0210_model_panel_paint_final"
PACK = ROOT / RELEASE / "Wardale 5AT"
INSTALLED = Path("B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT")
SMOOTHER = INSTALLED.parent / "DVLocoBogieVisuals" / "Info.json"
FILES = (
    "README.txt", "FEATURES.md", "POWER_AND_PHYSICS.md", "HYBRID_ELECTRICS.md",
    "HANDOFF.md", "PROGRESS.md", "docs/5AT_LOCOMOTIVE_REPORT.md",
    "docs/5AT_OPERATING_GUIDE.md", "docs/CLAUDE_REVIEW_REQUEST.md",
)
CHECKS = (
    ("build", "build"), ("catalogue", "catalogue"),
    ("nativeLiveries", "native liveries"), ("career", "career"),
    ("nativeBrakes", "native brake presentation"), ("geometry", "geometry"),
    ("panelPaint", "Skin Manager panel repaint"),
    ("exportSourceChecks", "export/source preservation"),
)
PATCH_MARKER = "\n## Checkpoint 54 — undercarriage and native brake presentation (0.2.11)\n"
INLINE_START = "<!-- cp54-current:start -->"
INLINE_END = "<!-- cp54-current:end -->"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict:
    result = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(result, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return result


def local_evidence(value: str) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError("Each evidence path must be a nonempty relative path")
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT.resolve()) or not path.exists():
        raise ValueError(f"Evidence is absent or outside the source root: {value}")
    return path


def replace_once(text: str, pattern: str, replacement: str) -> str:
    result, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.M | re.S)
    if count != 1:
        raise ValueError(f"Document anchor missing: {pattern}")
    return result


def intro(text: str, paragraph: str) -> str:
    """Replace the first paragraph after a Markdown title, preserving the rest."""
    return replace_once(text, r"\A(#[^\n]+\n\n)[\s\S]*?(?=\n\n)",
                        text.split("\n\n", 1)[0] + "\n\n" + paragraph)


def managed_after(text: str, heading: str, paragraph: str) -> str:
    block = INLINE_START + "\n" + paragraph + "\n" + INLINE_END + "\n\n"
    if INLINE_START in text:
        return replace_once(text, re.escape(INLINE_START) + r".*?" + re.escape(INLINE_END) + r"\n*", block)
    anchor = heading + "\n\n"
    if text.count(anchor) != 1:
        # The plain-text README uses a heading immediately followed by prose.
        single_newline = heading + "\n"
        if text.count(single_newline) != 1:
            raise ValueError(f"Expected one heading: {heading}")
        return text.replace(single_newline, anchor + block, 1)
    return text.replace(anchor, anchor + block, 1)


def prepare() -> tuple[dict[str, str], str]:
    validation_path = ROOT / RELEASE / "release-validation.json"
    validation = load_json(validation_path)
    bundle_hash = digest(PACK / "ccl_bundle")
    if validation.get("version") != "0.2.11":
        raise ValueError("Final validation must describe version 0.2.11")
    if validation.get("deploymentState") != "staged, installed 0.2.10 untouched":
        raise ValueError("This script only reconciles staged 0.2.11 with installed 0.2.10")
    if validation.get("bundleSha256", "").lower() != bundle_hash:
        raise ValueError("Final validation does not match the exact staged bundle SHA256")
    if type(validation.get("failures")) is not int or validation["failures"] != 0:
        raise ValueError("Final validation must have zero recorded failures")
    if load_json(PACK / "Info.json").get("Version") != "0.2.11":
        raise ValueError("Staged Info.json is not version 0.2.11")
    if load_json(INSTALLED / "Info.json").get("Version") != "0.2.10":
        raise ValueError("Installed baseline has changed; reassess deployment prose before updating")

    counts = validation.get("checks", validation)
    if not isinstance(counts, dict):
        raise ValueError("Validation checks must be an object of integer counts")
    for key, _ in CHECKS:
        if type(counts.get(key)) is not int or counts[key] < 1:
            raise ValueError(f"A positive final check count is required: {key}")
    evidence = validation.get("evidencePaths", {})
    evidence_keys = ["nativeBrakes", "geometry", "panelPaint", "preservationAudit"]
    final_checks = list(CHECKS)
    tyre_scope = ""
    if "tyreFit" in counts or "tyreFit" in evidence:
        if type(counts.get("tyreFit")) is not int or counts["tyreFit"] < 1:
            raise ValueError("A positive final check count is required when tyreFit evidence is provided")
        final_checks.append(("tyreFit", "exported tyre-facet clearance"))
        evidence_keys.append("tyreFit")
        tyre_scope = ("The read-only tyre-fit audit checks static geometry against the actual exported "
                      "tyre facets through the 8 mm shoe stroke, on both sides and all axles, including "
                      "a conservative full-face bound across wheel-spin orientations. It establishes "
                      "geometric clearance, not live wheel/rail contact, braking performance or a game drive. ")
    for key in evidence_keys:
        local_evidence(evidence.get(key))
    live = validation.get("liveAcceptance")
    if not isinstance(live, str) or not live.strip():
        raise ValueError("Validation must state the limits of live acceptance")
    summary = "; ".join(f"{label} {counts[key]:,}/0" for key, label in final_checks)
    evidence_list = "; ".join(f"{key}: `{evidence[key]}`" for key in
                              evidence_keys)
    state = (f"0.2.11 is staged at `{RELEASE}/Wardale 5AT`; installed 0.2.10 remains at "
             "`B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` while James tests it. "
             f"The active installed receipt is `{BASELINE}/installation_receipt.json`. "
             "This pass has no 0.2.11 deployment receipt and does not install the staged pack.")
    model = ("The undercarriage now has simple welded-plate frame reinforcement: heavy transverse "
             "stretchers and flanges, a central sliding boiler bearer, cab bearers, a rear dragbox, "
             "horn stays, stepped leaf-spring packs and short equalising links. Bogie-mounted additions "
             "follow the existing native bogie_car transforms. These are visual components; no mass, "
             "suspension, rigidbody or player-collision changes are made.")
    material = ("New structural steel shares a dark, even, dirty, rust-flecked opaque matte material. "
                "Its restrained variation uses object-space procedural shading: new meshes have no "
                "UV channels or bitmap artwork. Existing livery atlases and their UV layouts are retained. "
                "The friction blocks alone use the supported DV/CCL brake material and stock heating/cooling colours; "
                "the carriers, pins, hangers and pull rods stay dark.")
    wheel_lods = ("Reduced wheel meshes altered the tread profile enough to intrude into the tight brake-shoe "
                  "clearance. Each wheelset now reuses its existing full-detail mesh and original material "
                  "slots at both lower visual levels, retaining the exact tread shape, UVs, wheel centres "
                  "and native wheel/rail physics. Other body/frame detail reductions and distance culling "
                  "remain. Obsolete decimated wheel assets may be unreferenced and therefore absent from "
                  "the exported bundle; preservation does not mean every old mesh asset must still ship. "
                  "This supported LOD choice costs more distant wheel triangles. Runtime frame-rate impact "
                  "has not been measured.")
    brake = ("The engine and tender use native CCL moving tread shoes with clasp braking. Coupled-wheel "
             "shoes have two friction blocks; the trailing axle of the leading bogie has only its forward "
             "shoe, as specified by Wardale's clearance exception. Two simple pull rods and linked carriers "
             "fill out the rigging. Native IndicatorBrakeCylinderReader and IndicatorSlider take up 8 mm "
             "of clearance between 1.0 and 1.5 bar absolute cylinder pressure; higher pressure keeps the "
             "shoe at the contact position. This is visible slack take-up, not a new brake-force curve. "
             "ExtraBrakeRenderers feeds the stock brake-overheat controller, using the installed game's "
             "heat gradient and clearing emission on cooling. Native brake force, heat generation, fade "
             "and the separate Wardale_Brakes companion are unchanged.")
    limitation = ("Shoe motion follows the air brake cylinders, including train/independent application "
                  "and cylinder release/dump. Pure handbrake-only application does not move these shoes: "
                  "no supported native handbrake indicator reader was established, and no helper DLL was "
                  "invented for it. Handbrake force and native combined braking/heat behavior still operate. "
                  "Hot shoe colour is an indication of the existing simulated brake temperature, not an "
                  "independent measurement or a promise of safe stopping distance.")
    design = ("Design basis: David Wardale's York paper, especially sections 19–21, and the BR Standard "
              "Class 5 scale/axle layout. The 5AT specifies welded plate frames and clasp brakes rather "
              "than the older BR5's single-sided coupled brakes and unbraked bogie. Exact new stretcher, "
              "spring, dragbox and brake-rigging dimensions are conservative visual interpretations fitted "
              "to this model. No complete dimensioned manufacturing drawing set was available; this is "
              "not an exact engineering reconstruction. References and confirmed/inferred distinctions: "
              "`reference/cp54_undercarriage/class5_references/DESIGN_NOTES.md`, "
              "`reference/cp54_undercarriage/native_brakes`, and "
              "`reference/Dave_Wardale_York_paper.pdf`.")
    preservation = ("The 0.2.10 whistle bracket, main-rod/crosshead clearance, pin-face separation, nose "
                    "normal correction and standard Skin Manager moving-panel fallback are retained. "
                    "Original animation pivots/clips, texture bytes, retained livery UV layouts, cab "
                    "controls/collision, simulation and career settings are preserved. Existing brake/structure "
                    "visual triangle/material assignments change where the old simple shoes are replaced; "
                    "lower wheel-LOD renderer references now reuse the unchanged full-detail wheel meshes "
                    "and their original material slots as described above. "
                    "There are still exactly two canonical vehicles, PROTO5AT and PROTO5AT_tender, named "
                    "Wardale 5AT and Wardale 5AT Tender. DVRT is dirty black; DVRT New (DVRT_New) is clean "
                    "blue. The 75,000 licence, 160,000/40,000 unit prices, 200,000 complete set and City "
                    "South/West standard locomotive spawn pools remain. No new DLL, dependency, texture, "
                    "UV unwrap, physics tuning, repaint command, save edit or passenger-track placement is added. "
                    "Separate skin, brake, bogie-visual and diagnostic packages remain with their own sessions.")
    proof = (f"Final bundle SHA256: `{bundle_hash}`. Final validation: {summary}. "
             f"Exact release record: `{RELEASE}/release-validation.json`; {evidence_list}. "
             + tyre_scope +
             f"Live acceptance: {live.strip()} "
             "Editor/native fixtures and rendered clearance checks do not establish in-game spawning, "
             "sustained braking/cooling, save/load, bogie-copy presentation or frame time. "
             "Intermediate candidate failures remain diagnostic history; only the final record is cited here.")
    checkpoint = "\n\n".join((state, model, material, brake, limitation, design, wheel_lods, preservation, proof,
                               "Source: `unity_src/Editor/Proto5ATUndercarriage.cs`, "
                               "`Proto5ATUndercarriageBrakes.cs`, and "
                               "`unity_src/Shaders/5ATMatteUnderframe.shader`. "
                               "Structure uses reduced-detail LODs; brake assemblies use native LOD culling. "
                               "`unity_src/Build.ps1` remains build-only. Revalidate the exact bundle after "
                               "authoring changes; do not use old candidate results as final evidence."))
    preamble = ("Checkpoint 54 — 12 October 2026. Wardale 5AT 0.2.11 staged; installed 0.2.10 untouched.\n"
                f"Current staged release: {RELEASE}; see release-validation.json and release_manifest.json.\n"
                f"Installed baseline: {BASELINE}; its installation_receipt.json records deployment/rollback.\n"
                "Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.\n"
                "City South/West normal locomotive pools include the tender; passenger tracks are excluded.\n"
                "Only Wardale 5AT / Wardale 5AT Tender entries; DVRT black and DVRT New blue remain.\n"
                "New native brake visuals and no-UV matte underframe; no force/heat/physics tuning.\n"
                "Dependencies: DVCustomCarLoader + DVCustomLicenses; separate helper/skin sessions untouched.\n"
                "Reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, HANDOFF.md.\n\n")

    result = {}
    for name in FILES:
        text = (ROOT / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        if PATCH_MARKER in text:
            text = text[:text.index(PATCH_MARKER)].rstrip() + "\n"
        if name == "README.txt":
            lines = text.splitlines()
            lines[0] = "Wardale 5AT 0.2.11 — checkpoint 54; staged, installed 0.2.10 untouched"
            text = "\n".join(lines) + "\n"
            text = replace_once(text, r"INSTALLATION / SOURCE\n.*?(?=Source texture provenance:)",
                                "INSTALLATION / SOURCE\n"
                                f"Staged release: {RELEASE}/Wardale 5AT.\n"
                                f"Installed baseline: 0.2.10; receipt {BASELINE}/installation_receipt.json.\n"
                                "No 0.2.11 deployment has occurred. Build.ps1 builds only.\n")
            text = managed_after(text, "MODEL AND CAB", model + "\n\n" + material + "\n\n" + wheel_lods)
        elif name in ("FEATURES.md", "POWER_AND_PHYSICS.md", "HYBRID_ELECTRICS.md", "PROGRESS.md"):
            text = replace_once(text, r"\A.*?(?=^# )", preamble)
            if name == "PROGRESS.md":
                text = managed_after(text, "# Current progress", state + "\n\n" +
                                     model + "\n\n" + brake + "\n\n" + proof +
                                     "\n\nThe older career milestone below is historical; the staged/current state is stated above.")
        elif name == "HANDOFF.md":
            text = intro(text, "Updated 12 October 2026. Checkpoint 54: **Wardale 5AT 0.2.11 staged; "
                         "installed 0.2.10 untouched**. Added restrained underframe reinforcement and native "
                         "moving/heat-coloured brake presentation. No physics, force/heat, career, UV/texture "
                         f"or animation changes. Release `{RELEASE}`; bundle SHA256 `{bundle_hash}`. "
                         "Latest in-game acceptance remains pending.")
            text = replace_once(text, r"^- Current (?:installed|staged) release: [^\n]+",
                                f"- Current staged release: `{RELEASE}/Wardale 5AT`; "
                                f"active installed baseline/receipt: `{BASELINE}/Wardale 5AT` and "
                                f"`{BASELINE}/installation_receipt.json`. "
                                "There is no 0.2.11 deployment receipt; game installation remains 0.2.10.")
            text = text.replace("Current export/source comparison: `tools/audit_release0210.py`",
                                "Current export/source comparison: `tools/audit_release0211.py`; "
                                "undercarriage review: `unity_src/ReviewUndercarriage.ps1`")
            text = replace_once(text, r"^- Base maps are in textures/base_liveries/[^\n]+",
                                "- Base maps are in textures/base_liveries/{WardaleNew,DVRT}. "
                                "Albedo/normal match the skin PNGs promoted at checkpoint 44 exactly. "
                                "Metallic maps use their verified matching linear authoring masters "
                                "(identical smoothness); the delivery red channel was gamma encoded for "
                                "Skin Manager. The main pack has one canonical vehicle variant per engine "
                                "and tender (PROTO5AT / PROTO5AT_tender), with two native paint themes: "
                                "DVRT = dirty black and DVRT New (DVRT_New) = clean blue. "
                                "Dirty DVRT is the canonical original material; the pristine blue substitute "
                                "retains the same canonical material name for native paint substitution and "
                                "Skin Manager's standard original-name fallback. There are no paint-specific "
                                "vehicle variants or custom radio/paint helper requirements.")
        elif name.endswith("5AT_LOCOMOTIVE_REPORT.md"):
            text = intro(text, f"12 October 2026. Model 0.2.11 staged at {RELEASE}; installed model "
                         "remains 0.2.10 while James tests it. Read with the operating guide and HANDOFF.md. "
                         "This report separates serialized CCL behavior, editor/native evidence and pending "
                         "driving acceptance. The undercarriage pass does not tune locomotive performance.")
            text = managed_after(text, "## Traction and brakes", brake + "\n\n" + limitation)
            old = re.search(r"^Optional global bogie interpolation 0\.1\.1 was installed independently .*?(?=\n\n)",
                            text, re.M | re.S)
            if old:
                smoother_version = load_json(SMOOTHER).get("Version") if SMOOTHER.exists() else None
                verified = (f"Read-only installed metadata currently identifies DVLocoBogieVisuals {smoother_version}. "
                            if smoother_version else "Current bogie-visual deployment is tracked in HANDOFF.md. ")
                replacement = ("The old DVLocoBogieInterpolation 0.1.1 was withdrawn after James reported "
                               "jitter and accumulating damage; do not reinstall it. The separate "
                               "DVLocoBogieVisuals presentation mod replaces it and leaves native rail physics "
                               "in control. " + verified + "It is owned by its separate session and is not changed "
                               "by this undercarriage pass. See HANDOFF.md for dated tests, limits and current "
                               "receipts; no new smoother driving acceptance is claimed here.")
                text = text[:old.start()] + replacement + text[old.end():]
        elif name.endswith("5AT_OPERATING_GUIDE.md"):
            text = intro(text, "Model 0.2.11 is staged; installed model remains 0.2.10 on 12 October 2026 "
                         "while James tests it. Separate Wardale Brakes 0.1.1 remains installed. This is a "
                         "DV-style guide for the implemented locomotive; the new undercarriage/brake visuals "
                         "apply after installing 0.2.11. Route limits and DV difficulty settings still apply. "
                         "Operating recommendations require refinement through driving tests.")
            text = managed_after(text, "## Braking and reversing",
                                 "In staged 0.2.11 the shoes visibly approach the wheel tread when air-brake "
                                 "cylinder pressure rises, then withdraw on release. Their stock heat colour "
                                 "follows native temperature and fades on cooling. This changes presentation, "
                                 "not brake force or heat production.\n\n" + limitation)
        elif name.endswith("CLAUDE_REVIEW_REQUEST.md"):
            # Preserve dated patch/deployment history, replace only the current review request.
            history_match = re.search(r"\n## (?:Patch|Deployment|Checkpoint) ", text)
            history = text[history_match.start():] if history_match else ""
            text = f"""# Request to Claude

Please independently review staged Wardale 5AT 0.2.11: the undercarriage and supported native brake presentation. Begin read-only and return evidence before changes. Installed 0.2.10 is deliberately untouched while James tests it. Agree file/editor ownership before concurrent edits; no bridge is active and this document does not itself dispatch a message.

Project: B:/GitHub repo/ccl_5AT.
Candidate: {RELEASE}/Wardale 5AT/ccl_bundle.
Bundle SHA256: {bundle_hash}.
Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.10).
Installed receipt: {BASELINE}/installation_receipt.json.
Source authority: unity_src/Editor and unity_src/Shaders; Blender alone does not reproduce the later derived-mesh polish. Exact final evidence: {RELEASE}/release-validation.json.

Check:

1. Read the current HANDOFF and Wardale sections 19–21 before proposing workarounds. Compare installed CCL brake examples/implementation. Verify simple welded-plate stretchers, flanges, central boiler bearer, rear dragbox, horn stays, leaf packs/equalisers and their credible support/join geometry. Distinguish sourced 5AT layout from inferred fitted dimensions; do not claim an exact reconstruction.
2. Verify native clasp shoes, double coupled blocks, and forward-side-only braking on the trailing leading-bogie axle. Read IndicatorBrakeCylinderReader/IndicatorSlider and ExtraBrakeRenderers references in the exported pack. Confirm 8 mm take-up over 1.0–1.5 bar absolute, release/reapply and both train/independent cylinder paths. Pure handbrake-only shoe motion is a documented native limitation, not justification for a new DLL.
3. Confirm stock DV heating/cooling colour reaches every friction block, including moving/copy renderers, without making structural carriers glow. New steel must remain dark, matte, evenly dirty with sparse rust; no UV channels/bitmap artwork on added geometry. Native pressure/force/heat/fade, Wardale_Brakes and suspension remain unchanged.
4. Inspect both sides, leading/tender bogies, under-cab joints and all LODs. Verify coned tread/flange fit, shoes/hangers versus cylinders at bogie yaw/lateral/suspension allowance, rod/wheel sweeps at all cutoff clips, and no old shoe overlap/z-fighting. New bogie parts belong to existing bogie_car; no added Rigidbody/collider or animated-pivot changes. Both lower wheel visual levels deliberately reuse the existing full-detail wheelset mesh and original material slots because decimation distorted the tread profile. Check unchanged full-detail shape/UVs/centres, retained body/frame reductions and distance culling. Obsolete reduced wheel assets need not remain referenced/exported. More distant wheel triangles are the explicit tradeoff; measure runtime frame time rather than infer it from offline counts.
5. Preserve all 0.2.10 fixes: whistle support, main-rod clearance, proud gudgeon/expansion-link caps, smooth nose normals and moving-panel Skin Manager fallback. Recheck blue/black repaint on both vehicles' movable panels/LODs. Keep original texture bytes, retained livery UV layouts, animations, cab/door collision, fire window, controls and native simulation intact except the declared visual triangle/material assignments and lower wheel-LOD references. Do not misreport the exported mesh inventory as identical when old decimated wheel assets are no longer used.
6. Retain two canonical vehicles PROTO5AT/PROTO5AT_tender with Wardale 5AT/Wardale 5AT Tender radio/catalogue names; native DVRT black/DVRT New blue paints. Preserve licence 75,000, engine/tender 160,000/40,000, complete-set 200,000 and City South/West normal locomotive spawn pools. Passenger tracks, separate skin/brake/bogie-visual/probe packages, settings and saves are outside this pass. Do not revive the rejected radio DLL.

Final evidence: {summary}. Paths: {evidence_list}. {tyre_scope}Live acceptance: {live.strip()} Offline installed-native fixtures are useful evidence but are not a full game drive, spawn/load/save or frame-time test. Read the exact final reports and retain intermediate failures as diagnostics; do not substitute candidate results.

Return prioritized findings with file/line or exported-object evidence, trigger, consequence and smallest supported remedy. Mark confirmed issues, inference and unknowns. Propose a short next-drive check for air application/release, pure-handbrake limitation, hot/cold blocks, both liveries, both bogies under curves, LOD transitions and save/load. Do not install over the running game, rebalance physics or change separate packages.
""" + history
        text = text.rstrip() + "\n" + PATCH_MARKER + "\n" + checkpoint + "\n"
        result[name] = text
    return result, bundle_hash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and prepare text without writing")
    args = parser.parse_args()
    # Prepare all nine texts before any mutation, so missing anchors fail cleanly.
    texts, bundle_hash = prepare()
    if args.dry_run:
        print(f"Prepared {len(texts)} current documents; no writes. Bundle {bundle_hash}")
        return
    for name, text in texts.items():
        (ROOT / name).write_text(text, encoding="utf-8")
    for name in FILES[:4]:
        shutil.copy2(ROOT / name, PACK / name)
    print("Updated 9 source documents and 4 staged pack documents: 0.2.11 staged; installed 0.2.10 untouched")


if __name__ == "__main__":
    main()
