"""Prepare validated gameplay release; does not deploy."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/test24_gameplay_polish'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'gameplay_export_audit.json').read_text())
assert audit['failures']==0 and audit['bundle_sha256']==sha(OUT/'PROTO 5AT/ccl_bundle')
notes='''CHECKPOINT 34 - model 0.1.23, skins 1.0.1
F4 numerical km/h speedometer now reads the same signal as the cab dial.
Old firedoor/viewing hatch removed; oil feed, atomiser and ignition are centred.
Headlight selector physical direction corrected. Generator and sander latch on/off.
Dynamo steam emitter removed; generator steam consumption remains simulated.
Buzzer pulses 0.5 seconds on / 0.5 seconds off while enabled and powered.
Native enclosed-cab audio follows all doors, windows and roof hatch; opening any
or breaking windows restores exterior sound. Uses the game's native cab mix.
Native boiler explosion anchor/controller retained and armed for full-car blast.
Pressure tolerance now falls sharply with body damage: at 75% body health the
threshold is about 20.5 bar absolute. Healthy normal service remains safe;
native difficulty settings can disable failures. This is gameplay balancing.
Includes the richer 4K cab and Wardale material revision from checkpoint 33.
No new runtime dependency; main pack requires CCL, optional skins Skin Manager.
Checks: build 1298/0, native gameplay 59/0, model polish 120/0, lights/electrics
654/0, exported preservation audit 352/0. Studio/native isolated tests passed.
Full in-game crash effects, perceived muffling, lighting and control feel still
need acceptance. Spawn a fresh engine/tender and select matching updated skins.
Guarded installer: tools/InstallGameplayPolish.ps1. Saves are not edited.
'''
readme=ROOT/'README.txt'
text=readme.read_text(encoding='utf-8-sig')
if not text.startswith('CHECKPOINT 34'):
    readme.write_text(notes+'\nPrevious material release notes (historical):\n'+text,encoding='utf-8')
features=ROOT/'FEATURES.md'
text=features.read_text(encoding='utf-8-sig')
if '## Checkpoint 34' not in text:
    text=text.replace('Current candidate: 0.1.22, checkpoint 33, build_out/test23_cab_materials.','Previous candidate: 0.1.22, checkpoint 33, build_out/test23_cab_materials.')
    text=text.replace('- Raised, fully opening burner sight cover; atomiser label above its wheel.','- Obsolete burner sight cover removed; central firing controls and aligned labels.')
    features.write_text('# PROTO 5AT — current features\n\n## Checkpoint 34\n\n'+notes+'\n## Earlier checkpoints (historical)\n\n'+text,encoding='utf-8')
handoff=ROOT/'HANDOFF.md'
try:text=handoff.read_text(encoding='utf-8-sig')
except UnicodeDecodeError:text=handoff.read_text(encoding='cp1252')
if not text.startswith('# Checkpoint 34'):
    handoff.write_text('# Checkpoint 34 — gameplay polish\n\n'+notes+'\nCandidate: build_out/test24_gameplay_polish. Deployment status is recorded in\nthat directory’s installation_receipt.json; check it before assuming installed.\nAuthority: unity_src/Editor/Proto5ATGameplayPolish.cs and associated cab/oil/\naccessory/model-polish changes. Native bench: Proto5ATGameplayChecks.cs.\nPre-edit source snapshot: reference/cp34_gameplay/unity_src.\n\nHistorical handoff follows:\n\n'+text,encoding='utf-8')
for name in ('README.txt','FEATURES.md'):(OUT/'PROTO 5AT'/name).write_bytes((ROOT/name).read_bytes())
skins=ROOT/'build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K'
skin_report=json.loads((ROOT/'renders/exterior_liveries_v2/package_validation.json').read_text())
assert skin_report['failures']==0
for name,digest in skin_report['files'].items():assert sha(skins/name)==digest
files=[]
for folder in (OUT/'PROTO 5AT',skins):
    for p in sorted(folder.rglob('*')):
        if p.is_file():files.append(dict(source=str(p.relative_to(ROOT)),target=str(Path(folder.name)/p.relative_to(folder)),sha256=sha(p)))
(OUT/'release_manifest.json').write_text(json.dumps(dict(model_version='0.1.23',skin_version='1.0.1',files=files,game_acceptance='Pending',validation=dict(build=1298,gameplay=59,model_polish=120,lights=654,export=len(audit['checks']))),indent=2))
installer=(ROOT/'tools/InstallMaterialsV2.ps1').read_text()
installer=installer.replace('test23_cab_materials','test24_gameplay_polish').replace('0.1.22','0.1.23').replace('material update','gameplay and material update').replace('materials-0.1.21','gameplay-0.1.21')
(ROOT/'tools/InstallGameplayPolish.ps1').write_text(installer)
print('Sealed',len(files),'files; installer ready.')
