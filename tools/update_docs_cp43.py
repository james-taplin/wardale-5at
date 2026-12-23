"""Refresh current release pointers; preserve the previous handover as history."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
archive=ROOT/'reference/handover_archive/checkpoint42_before_cab_motion'
archive.mkdir(parents=True,exist_ok=True)
for name in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md'):
    if not (archive/name).exists():shutil.copy2(ROOT/name,archive/name)
for source in (ROOT/'docs').glob('*.md'):
    if not (archive/source.name).exists():shutil.copy2(source,archive/source.name)

def replace(path,old,new):
    text=path.read_text(encoding='utf-8-sig')
    if old not in text:raise ValueError(f'Missing text in {path}: {old[:50]}')
    path.write_text(text.replace(old,new),encoding='utf-8')

header='Checkpoint 43 — 10 October 2026. Wardale 5AT 0.2.1; exterior skins 1.0.1.\nRelease: build_out/release021_cab_motion; installation state is recorded in installation_receipt.json.\nSeats removed, continuous reverser reach rod, native F4 percentages and rooted cylinder-cock control.\n0.2.0 power, braking, crash, battery and 120 C feedwater tuning retained.\nOptional global bogie interpolation is staged separately and not installed.\nThe Wardale_Brakes high-speed companion was not installed for the reviewed run.\nFull reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md.\n\n'
for name in ('FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md'):
    p=ROOT/name;t=p.read_text(encoding='utf-8-sig');pos=t.index('\n# ')
    p.write_text(header+t[pos+1:],encoding='utf-8')
replace(ROOT/'FEATURES.md','- Seats/brackets/footrests moved 396 mm back, beneath sliding windows.','- Both operator seats, brackets and footrests removed at every LOD to clear the controls.\n- Reverser reach rod retains original poses without the Euler branch-crossing flip.\n- F4 regulator opening 0–100%; reverser travel −100–100%, using native names.\n- Cylinder-cock lever has a fixed dark mounting enclosure.')
replace(ROOT/'FEATURES.md','Clean working cab: fabric seats, dark grey short-pile carpet','Clean working cab: dark grey short-pile carpet')
replace(ROOT/'FEATURES.md','Coat hooks raised 650 mm; folded jumpseat and toolbox stay in place.','Coat hooks raised 650 mm; toolbox retained. Operator seats are currently removed.')
replace(ROOT/'FEATURES.md','ancillary status plaques and seats beneath sliding windows.','ancillary status plaques and clear standing/leaning-out space beneath sliding windows.')
replace(ROOT/'FEATURES.md','The proposed speed-sensitive Kss high-speed brake stage and a separate aerodynamic\ncoasting model are not implemented. Brakes use the documented low-speed stage.','The CCL-only pack uses the documented low-speed brake stage. The separate\nWardale_Brakes package exists but was not installed in the reviewed run.\nA separate aerodynamic coasting model is not implemented.')
replace(ROOT/'FEATURES.md','F4 shows numerical km/h, sand, Whistle','F4 shows numerical km/h, regulator opening and signed reverser travel percentages, sand, Whistle')
replace(ROOT/'FEATURES.md','Full native playtesting is pending.','James reports a successful 100 km/h drive with six passenger cars and realistic\nderailment/explosion behavior on 0.2.0. The 0.2.1 cab corrections still need in-game inspection.')
replace(ROOT/'FEATURES.md','Native gameplay, charging fittings,','Extended gameplay, charging fittings,')

readme='''Wardale 5AT 0.2.1 — checkpoint 43 (10 October 2026)
Exterior skins: 1.0.1. Main pack requires Custom Car Loader 3.1.9 only.
Optional Wardale Service / DVRT Workhorse 4K skins also require Skin Manager.

WHAT CHANGED
Operator seats, brackets and footrests are removed at all three detail levels.
The reverser reach rod no longer flips at the +/-180-degree angle crossing.
F4 shows regulator opening 0–100% and reverser travel -100–100%. The latter is
wheel travel, not actual admission cutoff; the native engine still uses 5–75%.
The cylinder-cock control has a fixed dark mounting enclosure.
Textures, UVs, materials, power, braking, battery and crash calibration are retained.
Persistent pack/vehicle/livery IDs remain PROTO5AT and PROTO5AT_tender.

INSTALLATION AND TEST STATUS
Release: build_out/release021_cab_motion/Wardale 5AT.
Check its installation_receipt.json for actual installed state and verified hashes.
Do not install a second copy with the same IDs. Close the game before replacement.
James reported a 0.2.0 drive at 100 km/h with six passenger cars, followed by a
realistic derailment/tumble/explosion. New cab fixes still require in-game inspection.
Build 1329/0; catalogue 32/0; native HUD/gameplay 71/0; cab/fuel 87/0;
dense linkage/seat/enclosure checks 6/0. These do not prove every gameplay feature.

TRUCK MOTION AND BRAKES
Optional global locomotive/tender bogie interpolation is prepared separately,
not installed. See tools/bogie_interpolation/README.md for the hypothesis and test.
Wardale_Brakes was not installed in the reviewed Player-prev run. Base native
low-stage braking was used. The log has no pressure/deceleration trace to prove
the braking response. See reference/cp43_brake_review/FINDINGS.md.

OPERATING NOTES
Couple the correct engine and tender. Open the tender oil master, set cab oil
feed/atomiser, prime once with Shovel and ignite separately. Operate water/feed
manually during acceptance. The installed Fireman Assistant is not oil-aware;
FireMode can repeatedly prime the burner and move the damper.
Switch MAIN on manually after radio startup. Run the generator when steam permits:
batteries are finite, 1 MJ engine + 3 MJ tender. Feedwater is configured at 120 C;
there is no simulated exhaust-water recovery.
The seven light positions are rear full/dip/markers, OFF, front markers/dip/full;
the opposite end shows red. Forward throw selects forward lighting.

FRAGILE BY DESIGN
At working pressure, body damage below roughly 82% health can trigger immediate
boiler failure. Native crown/pressure/crash protection and DV difficulty apply.
Closing the fire after severe damage does not remove stored boiler pressure.

REBUILD
unity_src/Build.ps1 -OutputName <fresh-folder> regenerates and exports, no deployment.
It extracts control frames and original reach-rod key poses from the canonical
Blender snapshot. Later mesh polish/seat removal is derived in the Unity builders;
re-exporting the older Blender model alone does not reproduce the release.
Docs: HANDOFF.md, FEATURES.md, POWER_AND_PHYSICS.md, HYBRID_ELECTRICS.md, docs/.
'''
(ROOT/'README.txt').write_text(readme,encoding='utf-8')

report=ROOT/'docs/5AT_LOCOMOTIVE_REPORT.md'
replace(report,'# PROTO 5AT locomotive report','# Wardale 5AT locomotive report')
replace(report,'10 October 2026. Model 0.1.29 (build candidate; 0.1.28 installed), exterior skins 1.0.1.','10 October 2026. Model 0.2.1, exterior skins 1.0.1. Latest release: build_out/release021_cab_motion; check its installation_receipt.json for deployment state.')
replace(report,'No special high-speed brake stage or separate aerodynamic coasting model has been added.','The main CCL-only pack uses its native low brake stage at every speed. A separate Wardale_Brakes package proposes the high-speed stage but was not installed for the reviewed drive. There is no separate aerodynamic coasting model. See reference/cp43_brake_review/FINDINGS.md.')
replace(report,'Actual return of condensate or exhaust heat to the tender is not credited.','No exhaust-water recovery is credited. The configured 120 C feedwater includes a small assumed exhaust-heat credit; it is not a full hotwell/recovery simulation.')
replace(report,'Seats and their brackets/footrests were moved 396 mm aft under the sliding windows across all three LODs.','In 0.2.1, both operator seats and their brackets/footrests are removed across all three LODs to clear the handbrake and switch panel. Pole seats are deferred. The cylinder-cock lever has a fixed dark enclosure at its base. The reverser reach rod uses continuous rotations preserving the 51 original key poses; the imported Euler branch-crossing flip is removed. F4 regulator opening is 0–100% and reverser travel is −100–100%. This is wheel travel, not the 5–75% steam admission cutoff.')
text=report.read_text(encoding='utf-8');start=text.index('## Validation and remaining work');end=text.index('## Source and limitations')
text=text[:start]+'''## Validation and remaining work

0.2.1: build 1,329/0; exported catalogue 32/0; native HUD/gameplay 71/0; cab/fuel indicators 87/0; linkage/seats/enclosure 6/0. Dense sampling covers 2,001 positions through reverser travel, and all 51 original authoring key rotations agree. Export comparison preserves all texture pixels, formats, color spaces and material settings. Only the joined cab-fittings mesh data changes at the three LODs; the mounting enclosure uses existing primitive geometry. Release evidence: build_out/release021_cab_motion.

James reported easy running at 100 km/h with six passenger cars on 0.2.0, followed by convincing derailment, tumbling and explosion. Player-prev confirms a track-stress derailment at 83.66508 km/h. It lacks brake-pressure or deceleration telemetry, and the optional Wardale brake stage was absent. This is useful user driving evidence, not complete acceptance of every feature or the new 0.2.1 changes.

New cab corrections, all F4 update paths, grade/carryover behavior, Fireman water delivery, door/collider access, coupled charging/lights, enclosed-cab listening, saves, weather and frame time still need continued testing. The reference working mass is about 80.3 t with 900 sand; the original 80 t calibration used 600 sand. No mass or performance tuning changed in 0.2.1.

Optional global bogie interpolation is compiled and staged independently, not installed or validated on a moving train. It targets vanilla/CCL locomotives and tenders. Native bogies use discrete physics updates without interpolation while the body interpolates; this may explain visible truck jitter, but curve sampling and suspension remain alternative causes. See tools/bogie_interpolation/README.md.

'''+text[end:];report.write_text(text,encoding='utf-8')

guide=ROOT/'docs/5AT_OPERATING_GUIDE.md'
replace(guide,'# PROTO 5AT operating guide','# Wardale 5AT operating guide')
replace(guide,'Model 0.1.29.','Model 0.2.1.')
replace(guide,'Numeric speed is km/h and shares the dash speed signal; wheel slip may affect that signal.','Numeric speed is km/h and shares the dash speed signal; wheel slip may affect that signal. Regulator shows 0–100% opening. Cutoff shows −100–100% reverser travel, with negative for reverse; it is not a literal steam-admission percentage. Actual native admission is approximately 5–75%, so 60% wheel travel corresponds to about 47% admission. The two seats are currently removed to clear access under the sliding windows.')
replace(guide,'No special high-speed brake stage compensates for late braking.','The CCL-only pack uses its low-stage braking at every speed. The optional Wardale_Brakes companion was not installed in the reviewed run; do not assume its high-speed stage is available. Player-prev lacks the pressure and speed trace needed to judge the 100 km/h braking response. Test reservoir charge, pipe and cylinder response before an extended run.')

oldRelease=ROOT/'docs/WARDALE_020_RELEASE.md'
replace(oldRelease,"This release is staged separately. The installed PROTO 5AT 0.1.28 package is\nuntouched.","Historical release note: 0.2.0 was installed at checkpoint 42, replacing 0.1.28 with a verified backup. Check HANDOFF.md for the current release. The original staging evidence below belongs to checkpoint 41.")
progress=ROOT/'PROGRESS.md';body=progress.read_text(encoding='utf-8-sig')
progress.write_text(header+'# Current progress\n\nJames returned development to Codex. Seats, linkage, F4 names and cylinder-cock mount corrected; global smoothing remains a separate test. Brake log preserved and reviewed.\n\n## Archived chronology\n\n'+body,encoding='utf-8')

handoff='''# Wardale 5AT — current handover

Updated 10 October 2026. Checkpoint 43: **Wardale 5AT 0.2.1**. Actual deployment is recorded in `build_out/release021_cab_motion/installation_receipt.json`; inspect it and the installed hashes. Exterior skins remain 1.0.1.

James returned development to Codex and requested cab/model corrections. Claude's 0.2.0 power, 120 C feedwater, 1 MJ engine / 3 MJ tender batteries, low-stage brakes and deliberately fragile boiler tuning are retained. No bridge conversation is active. Old ownership/staging statements are history, preserved at `reference/handover_archive/checkpoint42_before_cab_motion`.

## Current release and fixes

- Release: `build_out/release021_cab_motion/Wardale 5AT`.
- Installed location remains `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`. Persistent IDs remain PROTO5AT / PROTO5AT_tender; never install a second duplicate pack.
- Both operator seats, brackets and footrests removed from the joined fittings mesh at all three LODs. Unreferenced vertices and UVs remain; no seat triangles or seat collider faces remain. Pole seats are deferred.
- Reverser reach rod no longer flips through the atan2 +180/-180 branch. Build reads the 51 original Blender key poses, unwraps the X rotation, accounts for the FBX -90-degree basis and writes continuous quaternion curves. Converting the already-baked FBX intermediate rotations did not solve the source crossing. Position curves and the other valve-gear clips remain unchanged.
- Native PercentageControlNamesProxy gives F4 regulator 0–100% and reverser travel −100–100%. Positive values use the native formatter without an explicit plus sign. Wheel travel is not literal cutoff: steam admission still ranges 5–75%. No HUD DLL needed.
- Cylinder-cock control base now has the same fixed dark foot, bearing cheeks and spindle approach as the low damper/blowdown levers.
- All texture data/formats/color spaces, material settings and exterior skins retained. Only the joined cab-fittings mesh data changes at three LODs; enclosure uses existing primitive geometry.

## Evidence and acceptance

Build gates 1,329/0; exported catalogue 32/0; native HUD/gameplay 71/0; cab/fuel 87/0; linkage/seats/enclosure 6/0 (1,525 checks). Reports and export/source audit are sealed in the release directory. `cp43_motion_baseline` reproduces the old flip; final `cp43_motion_final_v4` samples 2,001 positions and checks all 51 original poses. Intermediate failing experiments are diagnostics, not the release result.

James reports that 0.2.0 drove easily at 100 km/h with six passenger cars and that derailment/tumbling/explosion felt convincing. Preserved `reference/cp43_brake_review/Player-prev.log` confirms engine L-089 derailing from track stress at 83.66508 km/h. No pressure/deceleration trace is recorded. The separate Wardale_Brakes DLL was not installed for that session; it cannot have applied the high-speed stage. Full findings: `reference/cp43_brake_review/FINDINGS.md`. Base CCL brakes remain nominally 5.5% of weight at full application.

0.2.1 cab fixes still require in-game inspection. Continued acceptance includes F4 updates, leaning out/access, curve motion, water on grades/carryover, enclosed-cab audio, charging/coupling/lights, save/load, weather and frame time. Do not label all features game-tested.

## Optional global truck smoothing

Source `tools/bogie_interpolation/Main.cs`; build `tools/BuildBogieInterpolation.ps1`; compiled package `build_out/optional_bogie_interpolation/DVLocoBogieInterpolation`. **Not installed; compile/static inspection only.** User asked to investigate a solution usable by all vanilla/CCL locomotives, not just the 5AT.

Native Bogie.SetupPhysics creates a default non-interpolated Rigidbody, whereas the car body interpolates. The proposed Harmony postfix enables native Interpolate for locomotives/tenders and restores live changed bodies when disabled. It adds no forces and changes no suspension/brake/derailment constants. It does not include wagons/coaches. Native runtime initialization cannot be reached by this CCL-only asset pack, hence a separate UMM DLL. Jitter cause and actual improvement require an A/B drive; rerail, pooling, LOD, world shifts and turntables are unverified. Read `tools/bogie_interpolation/README.md`. Installed DVPositionSyncFix repairs CCL providers, not Rigidbody interpolation.

The separate older Wardale brake prototype is at `C:/Users/USER/Desktop/Derail Valley Mods/Wardale_Brakes`. It was inspected read-only; no change or installation in checkpoint 43. Keep these two optional DLLs distinct.

## Source authority and rebuild

- Authoritative C# / shaders: `unity_src/Editor`, `unity_src/Shaders`; project copies under `PROTO 5AT/Assets/5AT` are synchronized.
- Unity 2019.4.40f1, Built-in renderer, Linear color; use windowed execution with hidden helper process. Personal licence rejects batchmode. One Unity writer at a time.
- Base Blender: `renders/finish_v1/5AT_running_gear.blend`. Later mesh fixes are derived in Unity; old Blender/paint-kit snapshots alone do not reproduce current polish. Do not overwrite textured imported FBX with an untextured export.
- `unity_src/Build.ps1 -OutputName <fresh-folder>` extracts control frames and reach poses, refreshes source, generates, validates and exports. It does not deploy. `blender/export_reach_rod_pose.py` is read-only extraction; `blender/build_running_gear.py` also unwraps reach angles for future model regeneration.
- Check scripts: `CheckCabMotion.ps1`, `CheckGameplayPolish.ps1`, `CheckFuelIndicators.ps1`. Export/source comparison: `tools/audit_release021.py`. Deployment: `tools/InstallCabMotion021.ps1`, guarded to the validated release and installed 0.2.0 baseline, with verified backup/rollback.
- Previous baseline: `build_out/release020_wardale_catalogue`, installed through its checkpoint-42 receipt. Older checkpoint-specific installers are historical, not generic latest commands.

## Existing behavior to preserve

Water glasses/F4 span .62–.96; crown threshold .60 below the bottom, outlet .98 above top. Native grade and crown behavior remains. Fireman water thresholds use the new span, but delivery in game is unproven and the installed assistant is not oil-aware. FireMode can repeatedly prime and change damper; do not claim automatic oil firing.

Native crash/body damage reaches the boiler and the explosion anchor/controller. Pressure margin falls with body damage; working pressure is unsafe below roughly 82% body health. This fragility is James's design choice; do not detune it without a request. Native failure difficulty applies. 900 sand contributes to about 80.3 t reference working engine mass.

Seven-position lights select rear full/dip/markers, off, front markers/dip/full; physical forward selects front. Tender lamp-power broadcasts use GENERIC output compatibility. FUEL CUT is MAIN-powered closed/disconnected master warning, not empty-tank detection. AIR/DYNO/LUBE ON are requested-switch indicators, not proof of output.

Pulsed buzzer 0.5 s on/off; lubricator/priming squeak removed while warnings remain. Native cab snapshot follows all six openings, camera location and broken windows; perceived muffling needs listening. No turbine plume; 120 C feedwater supplies an assumed heat credit, with no actual condensate/water recovery.

Deleting DynamoSteam previously left null particle-reader references and broke import. Preserve `Proto5ATParticleImport.cs` cleanup of ordinary/color arrays and OnValidate synchronization, and mandatory ValidateParticleImport / DoFieldReplacing gate. Preserve multi-turn screw ZeroCenterOfMass=false: CCL 3.1.9 otherwise calls the missing non-VR grab handler before initialization.

Reports: `docs/5AT_LOCOMOTIVE_REPORT.md`, `docs/5AT_OPERATING_GUIDE.md`, `docs/CLAUDE_REVIEW_REQUEST.md`, `POWER_AND_PHYSICS.md`, `HYBRID_ELECTRICS.md`. Do not treat archived prose as current installation evidence.
'''
(ROOT/'HANDOFF.md').write_text(handoff,encoding='utf-8')
for name in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md'):
    shutil.copy2(ROOT/name,ROOT/'build_out/release021_cab_motion/Wardale 5AT'/name)
print('Checkpoint 43 documents refreshed; previous versions archived.')
