"""Package/install the validated data-only 0.9.4 update after game-closure check."""
from pathlib import Path
import datetime, hashlib, json, shutil, zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release094_builtin_panels';PACK=OUT/'Wardale 5AT'
MODS=Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods');DEST=MODS/'PROTO 5AT'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
audit=json.loads((OUT/'checks/preservation-and-data.json').read_text())
assert audit['failures']==0
assert 'Checks: 46; failures: 0' in (ROOT/'reference/cp61_native_panel_paint/fixture/checks.txt').read_text()
assert 'TOTAL 1799 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
assert sha(PACK/'ccl_bundle')==audit['candidate_sha256']
assert json.loads((DEST/'Info.json').read_text())['Version']=='0.9.3'
assert sha(DEST/'ccl_bundle')==audit['baseline_sha256']
previous={p.relative_to(DEST).as_posix():sha(p) for p in DEST.rglob('*') if p.is_file()}
protected={}
for folder in ['5AT_SOL_Liveries_4K','5AT_Wardale_Liveries','Wardale_Brakes']:
 for p in (MODS/folder).rglob('*'):
  if p.is_file():protected[p.relative_to(MODS).as_posix()]=sha(p)

readme=ROOT/'README.txt';text=readme.read_text(encoding='utf-8-sig')
text=text.replace(text.splitlines()[0],'Wardale 5AT 0.9.4 — checkpoint 61 built-in moving-panel paint correction; installed 14 October 2026',1)
text=text.replace('0.9.3 is installed.','0.9.4 is installed.',1).replace('docs/RELEASE_ACCEPTANCE_093.md','docs/RELEASE_ACCEPTANCE_094.md')
text=text.replace('0.9.3 CORRECTIONS','RETAINED 0.9.3 CORRECTIONS',1)
text=text.replace('RETAINED 0.9.3 CORRECTIONS',
 '0.9.4 PAINT CORRECTION\nOptional standard Skin Manager data supplies the existing DVRT, DVRT_New and\nNull themes for both vehicles. Moving doors/hatches now have explicit 2K atlas\nmaps after Skin Manager removes their native paint controllers. No extra theme,\nvehicle registration or required dependency is added. Native CCL paint remains.\n\nRETAINED 0.9.3 CORRECTIONS',1)
readme.write_text(text,encoding='utf-8')
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','docs/5AT_OPERATING_GUIDE.md','docs/5AT_LOCOMOTIVE_REPORT.md']:
 p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
 first=text.splitlines()[0]
 text=text.replace(first,'Checkpoint 61 — 14 October 2026. Wardale 5AT 0.9.4 installed; built-in moving-panel paint acceptance pending.',1)
 text=text.replace('build_out/release093_casings_cold_lights','build_out/release094_builtin_panels',1)
 text=text.replace('Installed model is 0.9.3, verified on 14 October 2026.','Installed model is 0.9.4, verified on 14 October 2026.',1)
 text=text.replace('14 October 2026. Model 0.9.3 is installed from the validated package at the path above.','14 October 2026. Model 0.9.4 is installed from the validated package at the path above.',1)
 text=text.replace('This correction changes static valve casings, the new-tender master default and native cab-light gates.','The 0.9.4 correction adds optional standard Skin Manager data for the built-in themes; the 0.9.3 casing and cold-light fixes remain.',1)
 text=text.replace('docs/RELEASE_ACCEPTANCE_093.md','docs/RELEASE_ACCEPTANCE_094.md')
 text=text.split('\n',1)[0]+'\nStandard optional Skin Manager definitions now cover DVRT, DVRT_New and Null on moving doors/hatches, using exact existing 2K source maps. No required dependency or catalogue entry is added. Bundle geometry, textures, animations, controls and simulation remain unchanged from 0.9.3.\n'+text.split('\n',1)[1]
 p.write_text(text,encoding='utf-8')

draft=ROOT/'docs/NEXUS_RELEASE_DRAFT.md';text=draft.read_text()
text=text.replace('Current local test version: 0.9.3','Current local test version: 0.9.4',1).replace('RELEASE_ACCEPTANCE_093.md','RELEASE_ACCEPTANCE_094.md')
text=text.replace('## Changes in 0.9.3','## Changes in 0.9.4\n\nAdded optional standard Skin Manager definitions for the same built-in paint themes, so doors and hatches follow dirty, clean and primer repainting when Skin Manager is enabled. The data uses the existing 2K exterior maps and adds no required dependency or vehicle entry.\n\n## Changes in 0.9.3',1)
draft.write_text(text,encoding='utf-8')
accept=(ROOT/'docs/RELEASE_ACCEPTANCE_093.md').read_text()
accept=accept.replace('Wardale 5AT 0.9.3 release acceptance','Wardale 5AT 0.9.4 release acceptance',1)
accept=accept.replace('## First session','## Paint correction first\n\nWith Skin Manager enabled, start with a fresh DVRT pair. Switch DVRT → DVRT New → DVRT → DVRT New. Inspect both cab doors, rear door, roof hatch and tender service doors, including open positions and lower LODs. All exterior panels must match the selected finish while cab artwork stays unchanged. Repeat after walking away/returning and save/reload. Check the sand can and switching from an optional skin back to both built-in finishes. The spawn catalogue must still have just the engine and tender.\n\nWith Skin Manager disabled on a separate fresh game launch, verify native CCL dirty/clean repainting still covers those panels. This checks the pack without the optional integration.\n\n## First session',1)
(ROOT/'docs/RELEASE_ACCEPTANCE_094.md').write_text(accept,encoding='utf-8')

now=datetime.datetime.now(datetime.timezone.utc).isoformat()
handoff=ROOT/'HANDOFF.md';text=handoff.read_text(encoding='utf-8-sig');heading='# Wardale 5AT — current handover\n\n'
assert text.startswith(heading)
entry=('## Checkpoint 61 — 14 October 2026. 0.9.4 built-in paint correction installed\n\n'
 'James reported DVRT New left moving doors/hatches dirty while external skin packs worked, with Skin Manager enabled. Installed 0.9.4 after the successful build/audits, with the game closed. All package files are verified against stage/archive; separate skins/brakes remain unchanged. No game acceptance or publication performed. Current installed version is **0.9.4**; earlier status entries below are historical.\n\n'
 'Confirmed mechanism: installed Skin Manager 4.4.1 `TrainCarPatches.BeforeInitializePaint` removes native paint controllers from separate interior/openable objects. Built-in CCL substitutions cover the body; `CustomPaintTheme.Apply` has no explicit skin for these CCL built-ins. Existing external packs work because their skin data supplies textures directly. Earlier panel tests manually supplied fallback alternatives and did not execute controller removal; they did not validate this integration lifecycle. Native/plain CCL material registration was already complete.\n\n'
 'Small data-only correction: `Proto5ATBuiltinSkinData.cs`, called after Export, copies exact current 2K albedo/metallic/normal source PNGs into six standard `skin.json` definitions: DVRT, DVRT_New and Null, each for PROTO5AT/PROTO5AT_tender. Standard Skin Manager discovery reads them from the existing no-EntryMethod CCL mod when enabled; disabled/absent Skin Manager ignores them. Same theme names and IDs, unchanged dependencies, no DLL or new variant. Cab maps/instruments excluded. Runtime configuration and geometry remain unchanged; pack version and generated damage-mesh GUID labels differ.\n\n'
 'Validation: build 1,799/0, exported states 324/0, base paints 54/0, catalogue 32/0, career 16/0, zero build warnings. Isolated Play Mode fixture **46/0** executes installed native paint, actual Skin Manager removal prefix and CustomPaintTheme.Apply; reproduces dirty panels before adding explicit skins, then updates all 12 engine/21 tender external slots, including LODs, through repeated dirty/clean/primer changes while retaining cab art. Theme/skin registration is supplied explicitly: full game bootstrap/disk discovery and streaming remain acceptance checks. Failed fixture attempts (pack lookup, optional constructor, settings property and parent metadata) are preserved under `reference/cp61_native_panel_paint/fixture`; none establish a game fault.\n\n'
 f'Independent export/data audit: **{audit["checks"]}/0**, `build_out/release094_builtin_panels/checks/preservation-and-data.json`. It compares complete normalized meshes, texture data, animation, transforms/renderers, materials, colliders, lights and MonoBehaviours against the explicit 0.9.3 bundle, excluding CustomCarPack.Version and the six generated damage-mesh GUID labels. Their full geometry/channel data and referenced geometry identity are still compared. The first strict audit exposed only these random labels, produced by existing Guid.NewGuid authoring; its report is retained. All six definitions and 18 PNGs are checked against exact native source files and 2K dimensions. Bundle SHA256 `{audit["candidate_sha256"]}`. Archive/installation hashes and receipts are alongside the package. No new rollback copy; validated 0.9.3 archive retained.\n\n'
 'Next check: same DVRT→New→DVRT cycle in game with Skin Manager enabled, open/closed doors/hatches, both vehicles and LODs, distance/streaming, save/reload, sand can and return from an external skin. Also native CCL with Skin Manager disabled. Updated docs: `docs/RELEASE_ACCEPTANCE_094.md`, `docs/NEXUS_RELEASE_DRAFT.md`. Prior cold-light, damage/repair, career and final public-package acceptance remains pending where not yet reported.\n\n')
text=text.replace('## Checkpoint 60 —','## Historical checkpoint 60 —',1)
handoff.write_text(heading+entry+text[len(heading):],encoding='utf-8')

for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,PACK/name)
for p in sorted(PACK.rglob('*')):
 if p.is_file():
  target=DEST/p.relative_to(PACK);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);assert sha(p)==sha(target)
for relative,expected in protected.items():assert sha(MODS/relative)==expected
files=sorted(p for p in PACK.rglob('*') if p.is_file());assert len(files)==34
records=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
archive=OUT/'PROTO5AT-0.9.4-candidate.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
 assert len(z.infolist())==34
 for row in records:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
save(OUT/'candidate_sha256.json',{'timestamp_utc':now,'version':'0.9.4','package':'Wardale 5AT','files':records,'archive':{'path':archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive)},'archive_entries_verified':34})
save(OUT/'installation_receipt.json',{'timestamp_utc':now,'version':'0.9.4','previous_version':'0.9.3','destination':str(DEST),'bundle_sha256':sha(DEST/'ccl_bundle'),'files_verified':records,'previous_installed_hashes':previous,'optional_mods_unchanged':protected,'no_new_backup_created':True,'existing_previous_package':'build_out/release093_casings_cold_lights/PROTO5AT-0.9.3-candidate.zip','game_launch_performed':False,'game_acceptance_pending':True})
save(OUT/'release-validation.json',{'timestamp_utc':now,'version':'0.9.4','status':'Installed and hash verified; live acceptance pending','checks':{'build':1799,'exported_states':324,'base_paints':54,'catalogue':32,'career':16,'native_skin_manager_reproduction_and_repaint':46,'preservation_and_data':audit['checks']},'failures':0,'build_warnings':0,'bundle_sha256':sha(PACK/'ccl_bundle'),'archive_sha256':sha(archive),'fixture_scope':'Installed native and Skin Manager methods in isolated Play Mode; explicit theme/skin registrations. Full mod discovery/streaming/save and game visual acceptance pending.','installation_receipt':'installation_receipt.json'})
shutil.copy2(ROOT/'reference/cp61_native_panel_paint/fixture/checks.txt',OUT/'checks/native-panel-fixture.txt')
for name in ['NEXUS_RELEASE_DRAFT.md','RELEASE_ACCEPTANCE_094.md','5AT_OPERATING_GUIDE.md','5AT_LOCOMOTIVE_REPORT.md']:shutil.copy2(ROOT/'docs'/name,OUT/name)
shutil.copy2(handoff,OUT/'HANDOFF.md')
print(f'Installed 0.9.4: {len(records)} files verified; {len(protected)} optional-pack files unchanged. Archive verified.')
