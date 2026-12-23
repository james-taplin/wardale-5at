"""Reconcile current docs after the verified 0.2.2 export; retain separate truck-session prose."""
from pathlib import Path
import hashlib,json,re,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build_out/release022_base_liveries_final'
sha=hashlib.sha256((OUT/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
report=(OUT/'base-livery-checks.txt').read_text(encoding='utf-8')
match=re.search(r'Checks: (\d+); exit code: 0',report);assert match,'Native livery validation incomplete'
count=int(match[1]);installed=(OUT/'installation_receipt.json').exists()
state='installed' if installed else 'validated release candidate; check receipt for installation'
banner=f'''Checkpoint 44 — 10 October 2026. Wardale 5AT 0.2.2; separate exterior skins 1.0.1 unchanged.
Release: build_out/release022_base_liveries_final; installation state and backup are recorded in installation_receipt.json.
Native CCL finishes: Wardale New (blue) and DVRT (grimy black), matching engine/tender variants with complete 4K maps.
Wardale Brakes 0.1.1 is installed: 55–65 km/h force blend, nominal high stage 13.6% versus 5.5%; native heat unchanged.
All 0.2.1 geometry/cab/animation/simulation settings are retained. Separate truck smoothing belongs to its other session.
Skin Manager pack files remain unchanged; the two base finishes require only CCL.
Full reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md.

'''
def read(name):return (ROOT/name).read_text(encoding='utf-8')
def write(name,text):(ROOT/name).write_text(text,encoding='utf-8')
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
    text=read(name);text=re.sub(r'\ACheckpoint (43|44).*?\n\n',banner,text,count=1,flags=re.S)
    write(name,text)
text=read('FEATURES.md').replace('Optional liveries preserve UVs and the main bundle\'s original atlas files.','Both native finishes preserve UVs and use the existing current livery artwork. The separate skin pack is unchanged.')
text=text.replace('Richer 4K cab and Wardale colours retained; matching 4K Wardale and DVRT skins.','Richer 4K cab retained; Wardale New and DVRT are now complete native CCL base variants. The separate skins remain available unchanged.')
text=text.replace('The CCL-only pack uses the documented low-speed brake stage. The separate\nWardale_Brakes package exists but was not installed in the reviewed run.','The CCL-only pack retains its documented low-speed brake stage. Installed Wardale_Brakes 0.1.1 adds the high-speed stage to both native finishes, without changing heat. It was absent from the earlier reviewed run.')
write('FEATURES.md',text)
text=read('POWER_AND_PHYSICS.md').replace('definitions and ports. No runtime DLL or extra patch is supplied. This is a','definitions and ports. The car pack contains no DLL; the separately installed Wardale_Brakes 0.1.1 adds only speed-dependent brake force. This is a')
text=text.replace('**Known limitation:** Wardale\'s Kss proposal increases rail brake force to 13.6%\nabove 60 km/h. CCL\'s custom brake curves map handle position, not speed, and do\nnot implement that speed-sensitive pressure regulator. This pack uses the low\nstage throughout. It will not reproduce the design\'s high-speed stopping distance.',
'''**Installed speed stage:** Wardale_Brakes 0.1.1 scales the cached native force coefficient before Bogie.FixedUpdate, only for the engine/tender parent IDs PROTO5AT / PROTO5AT_tender. Below 55 km/h it uses 1.0; above 65 km/h, 13.6/5.5 = 2.472727; between them, a smoothstep blend centred on 60 km/h. At 60 km/h the factor is 1.736364 (nominal 9.55% of weight). Actual Rigidbody speed magnitude supplies the speed, including reverse; wheel spin does not trigger the stage. Both paints use the same force behavior. Coaches/wagons and vanilla locos remain unchanged.

CCL brake curves have a handle input but no speed input, so this needs the separate helper DLL. It changes no air-pressure regulation or heat equations. Native Bogie applies brake-system brakingFactor, adhesion/wheel slide and fade after the force coefficient is set. Released brakes still produce no added force. Native heating is driven by speed and brake application, not the modified force: extra high-stage heat is deliberately not modelled at James's request. Disabling restores original coefficients immediately and removes the helper's own Harmony patch. 27 checks pass against the installed game and UMM/Harmony assemblies; stopping distance at 100 km/h remains a driving test. The car pack without the helper remains low-stage only.''')
text=text.replace('braking force and unimplemented speed-sensitive Kss stage are unchanged.','braking force remains in the CCL pack; the installed companion now supplies the speed-sensitive force stage described above.')
write('POWER_AND_PHYSICS.md',text)
text=read('HYBRID_ELECTRICS.md').replace('No runtime DLL, companion mod or patch is included.','No electrical/audio runtime DLL is included. The separate installed brake companion changes braking force only.')
write('HYBRID_ELECTRICS.md',text)
text=read('PROGRESS.md').replace('James returned development to Codex. Seats, linkage, F4 names and cylinder-cock mount corrected; global smoothing remains a separate test. Brake log preserved and reviewed.',
f'''James returned development to Codex. Wardale Brakes 0.1.1 is installed after 27 native force/lifecycle checks. The current 4K livery artwork is promoted into 0.2.2 as native Wardale New and DVRT engine/tender variants. Metallic imports use the exact matching linear masters because Skin Manager delivery maps are gamma encoded. Separate skin pack hashes are unchanged. Build 1,329/0, catalogue 32/0 and native livery export checks {count}/0 pass; geometry/cab/simulation regression audit and installation receipts are in the current release folder. Truck smoothing remains owned by its separate session.''')
write('PROGRESS.md',text)
readme='''Wardale 5AT 0.2.2 — checkpoint 44 (10 October 2026)
Main pack requires Custom Car Loader 3.1.9 only.

NATIVE BASE FINISHES
Wardale New: the current richer blue/yellow/orange finish.
DVRT: the current heavily weathered black finish.
Select the matching native engine/tender variant in CCL's vehicle selection.
Each uses complete 4096x4096 colour, metallic/smoothness and normal maps.
The older blue variant IDs remain PROTO5AT / PROTO5AT_tender for saves/skins.
The matching black IDs are PROTO5AT_DVRT / PROTO5AT_tender_DVRT.
The separate Skin Manager pack is unchanged and still uses its existing names.
Native CCL applies each variant's own base finish; these are native vehicle
variants, not newly registered paint-can themes.

BRAKES
Installed separately: Wardale Brakes 0.1.1. Only the 5AT engine/tender receive
the speed stage. Up to 55 km/h: original coefficient. Above 65 km/h: about
2.47 times that coefficient, nominal 13.6% of weight versus 5.5% low stage.
Between 55 and 65 km/h it blends smoothly. Actual body speed is used in both
directions. Native handles, air pressure, wheel slide and fade remain active.
Heat is unchanged; extra high-stage heat is not modelled. UMM disable restores
original force immediately. 27 native force/Harmony/lifecycle checks pass.
The earlier reviewed 100 km/h run did not have this helper installed.

MODEL AND CAB
All 0.2.1 meshes, UVs, textures outside the exterior atlases, animations,
controls, power, batteries, feedwater and fragile boiler tuning are retained.
Seats/supports remain removed. F4 regulator is 0–100% opening; cutoff is
-100–100% reverser travel, not literal 5–75% admission. Reach rod remains fixed.
Truck smoothing is a separate mod/session; this pack changes no suspension.

OPERATING NOTES
Couple matching engine and tender. Open tender oil master, use cab oil feed
and atomiser, prime once and ignite separately. Fire/feed by hand; the installed
Fireman Assistant is not oil-aware. MAIN must be switched on manually.
Run generator when steam permits: batteries are finite (1 MJ engine / 3 MJ
tender). Feedwater is 120 C with an assumed heat credit, no water recovery.
Seven light positions: rear full/dip/markers, OFF, front markers/dip/full.
Forward throw selects forward lighting; the opposite end shows red.
Braking force remains adhesion/pressure limited: test brakes before a long run.
At working pressure, severe body damage can cause immediate boiler failure.

INSTALLATION / SOURCE
Release: build_out/release022_base_liveries_final/Wardale 5AT.
Check installation_receipt.json for actual installed hashes and the 0.2.1 backup.
Never install a second pack with the same IDs. Close the game before replacing.
unity_src/Build.ps1 builds only; tools/InstallBaseLiveries022.ps1 deploys the
sealed release with backup/hash checks. Existing skin files and saves untouched.
Source texture provenance: textures/base_liveries/provenance.json. Native
metallic maps use linear authoring masters; Skin Manager delivery R is encoded
for its sRGB loader and must not be imported directly as a linear data map.
Full operating guide, report, review request and handover are under docs/ and
HANDOFF.md. New livery appearance and high-speed stopping behavior need a drive.
'''
write('README.txt',readme)
text=read('HANDOFF.md')
text=re.sub(r'Updated 10 October 2026\. Checkpoint (43|44):.*?(?=\n\nJames returned)',f'''Updated 10 October 2026. Checkpoint 44: **Wardale 5AT 0.2.2 {state}**; **Wardale Brakes 0.1.1 installed**. Native Wardale New and DVRT finishes use the current skin artwork as complete 4K engine/tender variants, with no Skin Manager requirement for the base pack. The installed skin pack and both source skin packages remain unchanged; saves are not edited. Release/receipt: `build_out/release022_base_liveries_final`. Brake receipt: `../Wardale_Brakes/installation_receipt.json`. Previous 0.2.1 remains sealed in its own release folder; the new receipt records its backup.''',text,count=1,flags=re.S)
text=text.replace('- Release: `build_out/release021_cab_motion/Wardale 5AT`.','- Release: `build_out/release022_base_liveries_final/Wardale 5AT`; bundle SHA256 `'+sha+'`.')
text=text.replace('- All texture data/formats/color spaces, material settings and exterior skins retained. Only the joined cab-fittings mesh data changes at three LODs; enclosure uses existing primitive geometry.',
'''- 0.2.2 retains every unique 0.2.1 mesh dataset/UV layout, animation, native simulation definition, cab/instrument/native-donor texture and cab material. Existing primary variant IDs now display Wardale New; new variants PROTO5AT_DVRT / PROTO5AT_tender_DVRT use the matching grimy black atlases. Matching engine trainset arrays prevent a blue/black tender mismatch. All renderer/LOD slots and native MaterialSet originals are updated for the black copies.
- Base maps are in textures/base_liveries/{WardaleNew,DVRT}. Albedo/normal match the installed skin PNGs exactly. Metallic maps use their verified matching linear authoring masters (identical smoothness); the delivery red channel was gamma encoded for Skin Manager. Both paints remain native variants whose DVRT base-theme refresh preserves their own original finish; no custom paint-can theme is registered.
- Separate Skin Manager folders, metadata and names are unchanged. Source/project code is synchronized; provenance and three full skin inventories are recorded at reference/cp44_before_base_paints and textures/base_liveries/provenance.json.''')
text=text.replace('Build gates 1,329/0; exported catalogue 32/0; native HUD/gameplay 71/0; cab/fuel 87/0; linkage/seats/enclosure 6/0 (1,525 checks). Reports and export/source audit are sealed in the release directory.',f'''0.2.2 build gates 1,329/0; exported catalogue 32/0; native livery/paint/4K/LOD reload {count}/0; actual brake helper force/lifecycle 27/0. Export/source regression audit is sealed in the new release directory. Earlier 0.2.1 HUD/gameplay 71/0, cab/fuel 87/0 and linkage/seats/enclosure 6/0 remain applicable to the unchanged geometry/controls.''')
text=text.replace('The separate older Wardale brake prototype is at `C:/Users/USER/Desktop/Derail Valley Mods/Wardale_Brakes`. It was inspected read-only; no change or installation in checkpoint 43. Keep these two optional DLLs distinct.',
'''Wardale Brakes source is at `C:/Users/USER/Desktop/Derail Valley Mods/Wardale_Brakes`. Version 0.1.1 is now installed separately under Mods/Wardale_Brakes, with three hashes verified. It applies only to the two existing parent type IDs, covering both paints; never to coaches or vanilla locos. Native body speed controls a smooth 55–65 km/h blend from factor 1 to 13.6/5.5. Cached baseline prevents accumulation; immediate disable restoration/unpatch and re-enable are verified using the actual game/UMM/Harmony assemblies. Heat is deliberately unchanged; no claim of full high-speed stopping-distance acceptance yet. Keep the brake and interpolation DLLs distinct.''')
text=text.replace('Export/source comparison: `tools/audit_release021.py`. Deployment: `tools/InstallCabMotion021.ps1`, guarded to the validated release and installed 0.2.0 baseline, with verified backup/rollback.',
'''Export/source comparison: `tools/audit_release022.py`; native finish generation: `Proto5ATBaseLiveries.cs`; staging current textures: `tools/stage_base_liveries_022.py`. Deployment: `tools/InstallBaseLiveries022.ps1`, guarded to the sealed 0.2.2 release and verified installed 0.2.1 baseline with backup/rollback. Brake build/install scripts are in ../Wardale_Brakes; native helper check: unity_src/CheckWardaleBrakes.ps1.''')
write('HANDOFF.md',text)
text=read('docs/5AT_LOCOMOTIVE_REPORT.md')
text=text.replace('Model 0.2.1, exterior skins 1.0.1. Latest release: build_out/release021_cab_motion','Model 0.2.2, separate exterior skins 1.0.1 unchanged. Latest release: build_out/release022_base_liveries_final')
text=text.replace('Optional Wardale Service and DVRT Workhorse liveries require Skin Manager.','Wardale New and DVRT are now native CCL base variants using the current 4K artwork. The separate unchanged Wardale Service / DVRT Workhorse skins still use Skin Manager. Wardale Brakes 0.1.1 is installed as an independent companion.')
text=text.replace('A separate Wardale_Brakes package proposes the high-speed stage but was not installed for the reviewed drive.','Installed Wardale_Brakes 0.1.1 now adds a smooth force stage between 55 and 65 km/h, reaching nominal 13.6% versus 5.5% base braking. It changes only engine/tender force; native pressure, heat, fade and wheel slide remain. It was absent during the earlier reviewed drive, and its new stopping response still needs testing.')
if '0.2.2: build 1,329/0' not in text:
    text=text.replace('## Validation and remaining work\n','## Validation and remaining work\n\n'+f'''0.2.2: build 1,329/0, exported catalogue 32/0, native livery reload {count}/0 and actual game-assembly brake bench 27/0. The release audit compares unique geometry, UVs, animations and native simulation definitions against 0.2.1 and protects all non-exterior textures. Albedo/normal bytes match the current installed skin files; native metallic maps are their matching linear authoring masters with identical smoothness. Three separate skin-pack inventories remain unchanged. New native livery appearance and high-speed braking need an in-game drive.\n\n''')
write('docs/5AT_LOCOMOTIVE_REPORT.md',text)
text=read('docs/5AT_OPERATING_GUIDE.md').replace('Model 0.2.1.','Model 0.2.2, with separate Wardale Brakes 0.1.1 installed.')
text=text.replace('The optional Wardale_Brakes companion was not installed in the reviewed run; do not assume its high-speed stage is available.',
'''Wardale_Brakes 0.1.1 is now installed. At or below 55 km/h braking uses the base coefficient; at or above 65 km/h it uses about 2.47 times that coefficient, blending smoothly between. Both paints and reverse travel have the same stage; coaches keep normal braking. As you slow through the blend, expect the extra force to diminish. Native heat behavior remains unchanged. It was absent from the earlier reviewed run; validate the new stopping response before relying on it.''')
text=text.replace('Seats now sit beneath the sliding windows for leaning out.','Seats and supports are currently removed; stand beneath the sliding windows for leaning out.')
if '## Native finishes' not in text:text=text.replace('## Braking and reversing\n','''## Native finishes

Choose Wardale New for the richer blue design finish or DVRT for the heavily weathered black finish through CCL's native vehicle/livery selection. Each engine variant selects its matching tender in the trainset. These base finishes do not require Skin Manager; the separate old skin pack is still installed unchanged with its existing names. Existing saved blue IDs are preserved. A manually selected Skin Manager skin can override the base artwork until reset; native CCL variants do not add new paint-can themes.

## Braking and reversing
''')
write('docs/5AT_OPERATING_GUIDE.md',text)
text=read('docs/CLAUDE_REVIEW_REQUEST.md').replace('review Wardale 5AT 0.2.1','review Wardale 5AT 0.2.2').replace('latest cab/motion corrections','native base livery integration, Wardale brake helper and retained cab/motion corrections')
text=text.replace('build_out/release021_cab_motion/Wardale 5AT/ccl_bundle','build_out/release022_base_liveries_final/Wardale 5AT/ccl_bundle').replace('c6f099524566485d78577b0f366a8944806ac6d43afe3d2a6679d3582cf10b24',sha).replace('Model 0.2.1; exterior skins 1.0.1.','Model 0.2.2; separate skins 1.0.1 unchanged; companion Wardale Brakes 0.1.1 installed.')
text=re.sub(r'Current checks:.*?(?=\n\nReview these areas:)',f'''Current 0.2.2 checks: build 1,329/0; exported catalogue 32/0; native livery/4K/LOD/paint reload {count}/0; actual game/UMM/Harmony brake bench 27/0. Export/source audit compares all unique meshes, UVs, animation clips, native simulation definitions and protected textures with 0.2.1. Reports are sealed in the release directory. James's earlier driving report is useful 0.2.0 evidence; it cannot establish acceptance of these new finishes or the brake helper.''',text,count=1,flags=re.S)
text=text.replace('The separate source at C:/Users/USER/Desktop/Derail Valley Mods/Wardale_Brakes may be inspected read-only; propose installation/fixes separately. Main pack retains native low-stage calibration.',
'''Wardale_Brakes 0.1.1 is now installed, with source at C:/Users/USER/Desktop/Derail Valley Mods/Wardale_Brakes. Review its cached native force coefficient, actual Rigidbody speed magnitude, 55–65 km/h smoothstep and 13.6/5.5 upper ratio. It targets parent type IDs for both native paints. 27 checks use actual game/UMM/Harmony types, including repeated calls and immediate disable/restore/re-enable. Confirm brake-factor/pressure/adhesion/fade interactions, rerail/spawn and conflicts. James explicitly requests unchanged heat; do not add heat tuning. Main CCL pack retains low-stage calibration.''')
text=text.replace('7. **Indicators/audio/electrics/materials/docs.**','''7. **Native base finishes.** Both engine/tender types now have Wardale New (existing IDs) and DVRT (new _DVRT IDs). Check matching trainset arrays, all LOD/prefab material slots, MaterialSet originals, native DVRT theme self-substitutions, 4K data maps, serialization and saved primary identities. Colour/normal files match the current installed skins; metallic uses the matching linear master because the Skin Manager delivery R is gamma encoded. The separate skin pack remains unchanged, including names/metadata. Confirm no placeholders and no cab/instrument/native donor art regression. These are native variants, not custom paint-can themes.
8. **Indicators/audio/electrics/materials/docs.**''')
write('docs/CLAUDE_REVIEW_REQUEST.md',text)
release=f'''# Wardale 5AT 0.2.2

The current richer blue and heavily weathered black 4K artwork is now built into native CCL engine/tender variants named Wardale New and DVRT. Both complete finishes include albedo, metallic/smoothness and normal maps at 4096x4096. Existing Wardale New IDs are preserved; the black IDs append _DVRT. Each engine's trainset selects the matching tender. All renderers, LODs and native paint-set originals follow the selected variant. These are native vehicle variants, not new paint-can theme registrations.

The separate Skin Manager pack is unchanged, including source copies, names and metadata. Colour/normal bytes match the current installed skins. Native metallic imports use the verified matching linear authoring masters with identical smoothness, avoiding Skin Manager delivery gamma compensation in a linear data map. Texture provenance is recorded at textures/base_liveries/provenance.json.

All unique 0.2.1 mesh/UV datasets, animation clips, native simulation definitions and non-exterior texture data are retained. Cab art/instruments/native donor oilcups and info boards remain protected. No suspension or heat change is part of this release.

Wardale Brakes 0.1.1 is installed separately, targeting only the existing engine/tender parent types. A smoothstep blend over 55–65 km/h scales cached native braking force from factor 1 to 13.6/5.5 = 2.472727, using actual body speed in either direction. Air-brake controls, pressure, fade and wheel slide remain native. Heat remains unchanged by explicit request. Disable restores base force immediately and removes the helper patch; re-enable does not compound it. 27 checks pass using actual installed game, UMM and Harmony assemblies. The old reviewed 100 km/h drive did not have the helper.

Validation: 1,329 build gates, 32 catalogue reload checks, {count} native variant/paint/4K/LOD checks and 27 native brake tests; export/source regression audit is release-validation.json. New appearance and high-speed stopping behavior remain subject to driving acceptance. Truck smoothing belongs to its other session and is not modified here.

Release: build_out/release022_base_liveries_final/Wardale 5AT. Bundle SHA256: {sha}. Sealed manifest and installation receipt in the parent folder. Guarded deployment replaces the verified installed 0.2.1 pack only after a verified backup; nine replacement hashes and unchanged skin files are checked. Saves are untouched.
'''
write('docs/WARDALE_022_RELEASE.md',release)
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
print(f'Updated current docs and handover for 0.2.2; preserved separate truck-session detail. Native livery checks {count}; bundle {sha}.')
