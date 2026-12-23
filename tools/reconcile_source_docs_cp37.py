"""Reconcile current source docs; archive old notes and verify source/install hashes.

Does not rebuild, replace the installed bundle, or edit sealed release manifests.
"""
from pathlib import Path
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
GAME=Path(r'B:\SteamLibrary\steamapps\common\Derail Valley')
RELEASE=ROOT/'build_out/test27_particle_loadfix'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ARCHIVE=ROOT/'reference/handover_archive/checkpoint37_before_doc_reconciliation'
ARCHIVE.mkdir(parents=True,exist_ok=True)
names=('HANDOFF.md','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md','CAB_TEXTURE_SESSION_BRIEF.txt')
for name in names:
    if not (ARCHIVE/name).exists():shutil.copy2(ROOT/name,ARCHIVE/name)
def original(name):return (ARCHIVE/name).read_text(encoding='utf-8-sig')
def save(name,text):(ROOT/name).write_text(text.strip()+'\n',encoding='utf-8')

save('HANDOFF.md','''# PROTO 5AT — current handover

Updated 9 October 2026. Checkpoint 37: **model 0.1.26 and exterior skins 1.0.1 installed**.
This file is the current starting point. Earlier checkpoint instructions are archived
in `reference/handover_archive/checkpoint37_before_doc_reconciliation/` and must be
read as history. Do not infer current installation state from an old checkpoint.

## Installed release and evidence

- Game pack: `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`.
- Latest release: `build_out/test27_particle_loadfix/PROTO 5AT`.
- Installation receipt: `build_out/test27_particle_loadfix/installation_receipt.json`.
  All 29 model/skin files were verified; saves were not edited.
- Previous model/skin backup:
  `build_out/install_backups/gameplay-0.1.25-1.0.1-20261009-222529`.
- Actual game startup successfully loaded **PROTO5AT and PROTO5AT_tender** and
  registered the skins. Evidence: `build_out/test27_particle_loadfix/Player-load-passed.log`.
- Actual game loading is confirmed; full spawned-locomotive gameplay acceptance
  is still pending. Do not call all gameplay features game-tested.

## Current implemented changes

- Door rebates/seals, roof/nose/pin z-fighting corrections, rooted low levers and
  handwheel spindles, backhead/fittings collision and stationary running-gear guards.
- F4 numeric km/h reads the same speed signal as the dash gauge.
- Obsolete firedoor/view hatch and fire-window visuals removed. Oil feed,
  atomiser and ignition are centred on the backhead, with aligned labels.
- Combined seven-position lights; forward physical throw selects front lighting.
  Rear tender lights receive compatible power broadcasts.
- Compressor, generator, lubricator and sander use on/off controls.
- Seats/brackets/footrests moved 396 mm aft; seat centre z=-3.766 m is beneath
  the sliding windows at all three LODs. Sand capacity/default fill: 900, formerly 600.
- FUEL CUT uses an explicit emissive lens shader, MAIN-powered and independent
  of branch fuses. Native electrical truth table and visible on/off renders pass.
- Lower-right AIR ON / DYNO ON / LUBE ON lights show selected control state,
  gated through MAIN. They do not prove production, charging or oil delivery.
- Lubricator and priming-crank squeak audio omitted. Lubrication simulation,
  low-oil and damaged valve-gear warnings retained.
- Warning buzzer: 0.5 s tone / 0.5 s silence while enabled and powered.
- Native enclosed-cab snapshot follows camera location, all doors/windows/hatch
  and broken-window state. Perceived muffling still needs listening in game.
- No turbine steam plume. Native steam consumption/charging remain simulated;
  returned exhaust water and heat are not credited to the tender.
- Native boiler explosion anchor/controller enabled; pressure tolerance falls
  with body damage. About 20.5 bar absolute threshold at 75% health, 27.875 at
  full health. Normal healthy 22-bar operation is safe. Difficulty can disable
  failures. This curve is gameplay balance, not a real vessel strength model.
- Richer 4K cab and Wardale paint retained, matching engine/tender Wardale and
  DVRT skins. UVs/protected instrument artwork retained. No new livery lettering.

## Load-failure fix — do not regress

Deleting the DynamoSteam emitter left a null controller reference. CCL reconstructs
particle readers from private `_goPort` / `_ports` arrays, then calls
`DoFieldReplacing`, which dereferenced the deleted object and aborted engine load.
`Proto5ATParticleImport.cs` now removes ordinary/colour reader references and
calls `OnValidate` to synchronize the arrays before deleting the emitter.
`ValidateParticleImport` is a mandatory build gate. Preserve it when editing VFX.
Baseline reproduction and original game log: `reference/cp37_particle_loadfix/`
and `build_out/cp37_particle_baseline_v2/checks.txt`.

## Source authority and rebuild workflow

- Authoritative C# / shaders: `unity_src/Editor/` and `unity_src/Shaders/`.
  The matching files under `PROTO 5AT/Assets/5AT/` are synchronized project copies.
- Unity project: `PROTO 5AT/`, Unity 2019.4.40f1, Built-in renderer, Linear colour.
- Base model/control frames: `renders/finish_v1/5AT_running_gear.blend` and
  neighbouring metadata. Authoring scripts: `blender/`. Texture/LOD/FBX pipeline:
  `renders/textured_current` -> `renders/lod_current` -> Unity imported models.
- Later mesh fixes, firing relocation and seat shifts are derived by the Unity
  builders. They are not baked into the canonical Blender snapshot or old paint
  kit OBJ. Re-exporting geometry alone does not reproduce the final installed model.
- Cab materials: `tools/cab_materials_v2.py`, `renders/cab_materials_v2`, `textures/`.
  Exterior skins: `tools/exterior_liveries_v2.py`, `renders/exterior_liveries_v2`.
  Skin package: `build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K`.
- Build: `unity_src/Build.ps1 -OutputName <new-folder>`. It refreshes source copies
  and control frames, generates prefabs, validates and exports; it does not install.
  Use one Unity writer at a time; this Personal licence requires windowed execution.
- Focused checks: `CheckParticleImport.ps1`, `CheckFuelIndicators.ps1`,
  `CheckGameplayPolish.ps1`, `CheckModelPolish.ps1`, `CheckLights.ps1` in `unity_src/`.
- `tools/stage_particle_loadfix.py` and `InstallParticleLoadfix.ps1` describe the
  sealed 0.1.26 release. Per-checkpoint staging/install scripts are historical
  release tools, not a generic latest-release command. The installer guards the
  previous version and cannot simply be rerun over 0.1.26. Create a fresh release
  manifest/backup for the next version; preserve sealed receipts and evidence.
- Source-doc audit: `reference/cp37_source_docs_audit.json`. Document reconciliation
  script: `tools/reconcile_source_docs_cp37.py` (fixed checkpoint 37, not future automation).

## Validation and next acceptance work

Latest build: 1,327 checks / 0 failures. Focused CCL particle import: 13 / 0.
Export preservation/reference audit: 387 / 0. Actual game CCL load: passed.
Earlier relevant native checks: ancillary/fuel/seats 87 / 0, gameplay 59 / 0,
model polish 120 / 0, lights/electrics 654 / 0. Their reports are under
`build_out/cp36_ancillary_final`, `cp34_gameplay_final`, `cp34_model_polish` and
`cp34_lights`. Do not treat these isolated checks as complete game acceptance.

Next: test a fresh engine/tender, seat access/leaning out, lamp/control states,
closed-cab audio, door clearances/colliders, crash explosions, sustained driving,
charging/coupling, saves, weather and frame time. Core power calibration is
unchanged; the extra 300 kg of sand adds to current working mass (about 80.3 t at
the reference water/fuel/oil state). Older 80 t calibration figures are baselines.

## Decisions and known limits

Main car pack requires CCL 3.1.9 only; no runtime DLL/patch. Optional skins require
Skin Manager. Preserve separate engine/tender, saved fuse/cup order and combined
light selector. No diesel-assist/MU feature. No forced steam dryness or free
resource recovery. Old fire-window builders remain unused legacy code.
MAIN must be switched on manually after native steam radio startup. The installed
Fireman Assistant fork is not oil-aware and has incompatible water thresholds;
manual oil firing/feedwater operation remains necessary. Evidence:
`reference/cp30_lights_startup/FINDINGS.txt`.
F4 uses inherited labels: Dynamic Brake=oil feed, Gear A=atomiser, Coal=fuel,
Shovel=priming, Bell=buzzer. No runtime relabelling patch is included.
No speed-dependent high-speed brake stage or separate aerodynamic coasting model.
Design inputs and implementation assumptions are separated in POWER_AND_PHYSICS.md
and HYBRID_ELECTRICS.md. Previous texture brief and progress log are historical.
No active bridge or delegated work. Follow AGENTS.md if starting a bridge.
''')

save('README.txt','''PROTO 5AT 0.1.26 — installed release, checkpoint 37 (9 October 2026)
Exterior skins: 1.0.1. Main car pack requires Custom Car Loader 3.1.9 only.
Optional Wardale Service / DVRT Workhorse 4K skins also require Skin Manager.

Both engine and tender successfully loaded in the actual game after the
particle-reference repair. Installation/backup receipt and load evidence:
build_out/test27_particle_loadfix/installation_receipt.json
build_out/test27_particle_loadfix/Player-load-passed.log

Current source: unity_src/Editor and unity_src/Shaders.
Unity project: PROTO 5AT. Full current handover: HANDOFF.md.
Feature list: FEATURES.md. Engineering assumptions/limits: POWER_AND_PHYSICS.md
and HYBRID_ELECTRICS.md. Older checkpoint notes are archived under
reference/handover_archive/checkpoint37_before_doc_reconciliation.

FIRST TEST
Spawn a fresh engine and tender and select matching skins. Operate the tender
master oil shutoff and cab oil feed/atomiser; prime with Shovel, ignite separately.
Switch MAIN on manually after radio startup. Use manual oil/feedwater operation;
the installed Fireman Assistant fork is not compatible with this oil-fired model.
The seven light positions run rear full/dip/markers, OFF, front markers/dip/full.
Opposite end displays red. Forward switch throw selects forward lighting.

RECENT FEATURES
Central oil/atomiser/ignition controls; old firedoor/view hatch removed.
Seats beneath sliding windows; sand increased from 600 to 900.
On/off generator, air, lube and sander; MAIN-powered AIR ON / DYNO ON / LUBE ON.
Indicators show selected state. FUEL CUT warns of closed/disconnected tender
fuel supply with MAIN on. F4 numerical km/h shares the dash speed signal.
Lubricator squeaks removed; lubrication and fault sounds remain active.
Buzzer pulses half a second on/off. Native closed-cab muffling follows openings.
No turbine plume; no exhaust water/heat recovery credit. Damage-sensitive native
boiler explosions respect difficulty. Richer 4K cab and Wardale finish retained.

VALIDATION
Build 1327/0; particle import 13/0; bundle audit 387/0; actual CCL loading passed.
Full driving, crash effects, perceived muffling and spawned-cab acceptance remain
pending. Test door gaps/z-fighting/colliders, control lamps, leaning out, resource
trends, charging, save/load and performance. See HANDOFF.md for evidence paths.

REBUILD
unity_src/Build.ps1 -OutputName <fresh-folder> regenerates and exports; no deployment.
Close the game before replacing bundles. Preserve UVs and run relevant checks.
Build-time mesh/seat corrections live in the Unity builders; the older Blender
and paint-kit snapshots do not include every later derived correction.
''')

features=original('FEATURES.md')
features=features[features.index('## Locomotive and tender'):]
start=features.index('- Small sealed backhead fire-viewing window')
end=features.index('- Native superheated-steam',start)
features=features[:start]+features[end:]
features=features.replace('The supplied base\n  is registered as DVRT; alternative theme artwork is not part of this UV stage.','The optional Wardale/DVRT skins are registered separately from the base maps.')
features=features.replace('- Nineteen cab labels; all five electrical switches clear the driver\'s seat.','- Labelled cab controls; ancillary status plaques and seats beneath sliding windows.')
features=features.replace('F4 shows sand, Whistle, tender water and Bell (the buzzer).','F4 shows numerical km/h, sand, Whistle, tender water and Bell (the buzzer).')
save('FEATURES.md','''# PROTO 5AT — current features

Installed: model **0.1.26**, skins **1.0.1**, checkpoint 37, 9 October 2026.
Actual CCL loading passed for both engine and tender. Full driving acceptance
remains pending. Current evidence and source authority: HANDOFF.md.

## Latest cab/gameplay additions

- Numeric F4 km/h shares the dash gauge signal.
- Old firedoor/view hatch removed; firing/ignition controls centred.
- Forward throw selects forward lights. Generator/sander latch on/off.
- Seats/brackets/footrests moved 396 mm back, beneath sliding windows.
- Sand capacity and fresh fill increased 600 -> 900; consumption unchanged.
- MAIN-powered AIR ON, DYNO ON and LUBE ON lights show selected switch state.
- Dedicated emissive FUEL CUT lens; closed/disconnected fuel warning is MAIN-gated.
- Lubricator/priming squeaks omitted; lubrication and fault sounds retained.
- Buzzer pulses 0.5 s on/off. Native enclosed-cab audio follows doors/windows/hatch.
- Turbine plume removed, including controller references that previously broke load.
- Native boiler explosion pressure margin falls with damage; difficulty applies.
- Richer 4K cab and Wardale colours retained; matching 4K Wardale and DVRT skins.

'''+features)

power=original('POWER_AND_PHYSICS.md')
start=power.index('Current release/candidate');end=power.index('CCL 3.1.9 only;',start)
power=power[:start]+'''Installed model 0.1.26, checkpoint 37, 9 October 2026. Actual CCL engine/tender
loading passed; full driving and crash acceptance remains pending. Core power,
fuel heat and auxiliary calibration remains based on checkpoint 24. See HANDOFF.md
for current release evidence and latest cab/material/control changes.
'''+power[end:]
power=power.replace('Current\npackage build checks are recorded in build_out/test17_firing_water/validation.txt.','Current\npackage build checks: build_out/test27_particle_loadfix/validation.txt (1327/0).')
power=power.replace('- 600 kg sand and 100 L lubricating oil (90 kg), retained as service assumptions;','- 900 kg sand (increased from the 600 kg calibration baseline) and 100 L lubricating oil (90 kg);')
power=power.replace('This totals 80,000 kg nominally. The firebox initially has no fuel, so a fresh\nengine is about 4 kg lighter.','The unchanged dry configuration plus the increased sand totals 80,300 kg at\nthis reference state. The previous 80,000 kg figures remain the calibration\nbaseline. With the same reference water/oil supplies and no burner fuel, the\nengine is about 4 kg lighter; actual spawn water and subsequent supplies change mass.')
marker='## Evidence and targets'
power=power.replace(marker,'''## Current crash/boiler gameplay balance

The native boiler.IS_BROKEN explosion signal has a Boiler prefab anchor and full-car
explosion enabled. Body damage lowers the permitted pressure via a piecewise-linear
multiplier of the 22.3 bar absolute safety opening: health 0/.25/.50/.75/.90/1
maps to .08/.30/.60/.92/1.10/1.25. At 75% health the limit is about 20.5 bar
absolute; at full health it is 27.875. Healthy normal 22-bar operation is below
that limit. Crown-sheet damage remains active. Difficulty can disable failures.
Native simulation checks passed; actual crash effects still need game acceptance.
This is a gameplay drawback, not a recovered pressure-vessel strength calculation.

'''+marker)
save('POWER_AND_PHYSICS.md',power)

hybrid=original('HYBRID_ELECTRICS.md')
start=hybrid.index('Current release/candidate:');end=hybrid.index('No runtime DLL',start)
hybrid=hybrid[:start]+'''Installed model 0.1.26, checkpoint 37, 9 October 2026. Output:
build_out/test27_particle_loadfix. Installation receipt and actual successful CCL
load log are in that folder. Auxiliary calibration remains based on checkpoint 24.
CCL 3.1.9 only. Latest cab/control/material changes and evidence: HANDOFF.md.
'''+hybrid[end:]
hybrid=hybrid.replace('The warning buzzer uses a latching native click/keyboard toggle, exact 0/1.','The warning buzzer uses a latching native click/keyboard toggle, exact 0/1,\nwith a 0.5 s audible / 0.5 s silent loop. While switched on its configured 80 W\nload remains continuous; the sound pulse does not change the electrical ledger.')
hybrid=hybrid.replace('GENERATOR remains at its existing physical valve wheel. Any opening enables the\nnative turbine; fully closed disables it. It is not a proportional power control.','GENERATOR is now a quarter-turn native on/off control (0 or 1), like LUBE.\nAIR and sander are also on/off. The turbine is enabled by the generator switch.')
hybrid=hybrid.replace('## Historical basis and implementation boundaries','''## Current status lights, audio and turbine VFX

Lower-right AIR ON, DYNO ON and LUBE ON lights independently read the respective
control requests through native MAIN fuse gates. They indicate selected state;
compressor governor idle, low steam, empty lubrication or full batteries do not
turn them into production/fault indicators. Their small demand is not separately
itemized in the existing electrical ledger. All eight combinations and MAIN-off
were checked with native classes; emissive on/off renders were reviewed.
FUEL CUT and status lenses use the explicit 5AT/Warning Lens shader to preserve
emission through CCL import. Full spawned-cab lamp acceptance is still pending.
Lubricator and priming-crank sound aliases are omitted. Mechanical lubrication,
low-oil and damaged valve-gear warnings remain simulated. Native cab audio
snapshots respond to all openings/broken windows; perceived quietness is pending.
Turbine exhaust plume is absent. Removing it also removes/synchronizes particle
reader references, as required to avoid a CCL load exception. Steam demand remains;
exhaust-water return, oil separation and heat recovery are not simulated credits.

## Historical basis and implementation boundaries''')
hybrid=hybrid.replace('| Above plus continuous buzzer |','| Above plus buzzer enabled (pulsed audio, continuous electrical load) |')
save('HYBRID_ELECTRICS.md',hybrid)
save('PROGRESS.md','''# 5AT progress — current pointer and chronological history

Current as of 9 October 2026: model 0.1.26 and skins 1.0.1 installed, checkpoint 37.
Actual game startup successfully loaded engine/tender; full gameplay acceptance
remains pending. Read HANDOFF.md for the complete current state, evidence and
source authority. Records below are historical; later accepted decisions supersede them.

## Historical build log

'''+original('PROGRESS.md'))
save('CAB_TEXTURE_SESSION_BRIEF.txt','''HISTORICAL TEXTURE BRIEF — superseded; retained for design context only.
Current state (9 October 2026): model 0.1.26, native 4K cab/exterior materials,
skins 1.0.1. The 2K delivery, old version and fire-view-window instructions below
are obsolete. Current authority: HANDOFF.md and tools/cab_materials_v2.py.

'''+original('CAB_TEXTURE_SESSION_BRIEF.txt'))

checks=[]
def verify(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok:raise AssertionError(label)
for folder,pattern,target in [('Editor','*.cs','Editor'),('Shaders','*.shader','Shaders')]:
    for p in (ROOT/'unity_src'/folder).glob(pattern):
        q=ROOT/'PROTO 5AT/Assets/5AT'/target/p.name
        verify(q.exists() and sha(p)==sha(q),'Authoritative/project source match: '+p.name)
manifest=json.loads((RELEASE/'release_manifest.json').read_text())
verify(manifest['model_version']=='0.1.26','Latest release version')
for row in manifest['files']:
    verify(sha(ROOT/row['source'])==row['sha256'],'Sealed release preserved: '+row['target'])
    verify(sha(GAME/'Mods'/row['target'])==row['sha256'],'Installed release matches seal: '+row['target'])
receipt=json.loads((RELEASE/'installation_receipt.json').read_text(encoding='utf-8-sig'))
verify('PASS:' in receipt['ccl_load_validation'],'Actual game load recorded')
for name in names:verify('0.1.26' in (ROOT/name).read_text(encoding='utf-8'),'Current version or historical supersession stated: '+name)
(ROOT/'reference/cp37_source_docs_audit.json').write_text(json.dumps(dict(checkpoint=37,checks=checks,failures=0,source_docs_updated=list(names),sealed_release_files_modified=False),indent=2))
print(len(checks),'source/documentation/install checks passed; updated',len(names),'docs; old notes archived.')
