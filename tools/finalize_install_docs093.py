"""Synchronize 0.9.3 installation docs and reverify the package; no asset edits."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build_out/release093_casings_cold_lights'
PACK = OUT / 'Wardale 5AT'
MODS = Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods')
DEST = MODS / 'PROTO 5AT'
HASH = '6be24d2f225f98b534742ed63d9b89b45bf8d8bd61ca5f684e0c00d85e598fa1'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(p, data):
    p.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')

def replace_once(p, before, after):
    text = p.read_text(encoding='utf-8-sig')
    if before not in text and after in text:
        return
    assert before in text, (str(p), before)
    p.write_text(text.replace(before, after, 1), encoding='utf-8')

assert sha(DEST / 'ccl_bundle') == sha(PACK / 'ccl_bundle') == HASH
receipt = json.loads((OUT / 'installation_receipt.json').read_text())
for relative, expected in receipt['optional_mods_unchanged'].items():
    assert sha(MODS / relative) == expected

replace_once(ROOT / 'README.txt', 'correction; candidate staged', 'correction; installed 14 October 2026')
replace_once(ROOT / 'README.txt', '0.9.2 remains installed; 0.9.3 is staged. See HANDOFF.md for current evidence.',
             '0.9.3 is installed. See HANDOFF.md for evidence and docs/RELEASE_ACCEPTANCE_093.md for pending in-game checks.')
replace_once(ROOT / 'FEATURES.md', 'Checkpoint 59 — 13 October 2026. Source candidate 0.9.3; installed 0.9.2. Focused casing/cold-light correction staged.',
             'Checkpoint 60 — 14 October 2026. Model 0.9.3 installed; focused casing/cold-light correction awaiting in-game acceptance.')
for name in ['5AT_OPERATING_GUIDE.md', '5AT_LOCOMOTIVE_REPORT.md']:
    p = ROOT / 'docs' / name
    text = p.read_text(encoding='utf-8-sig')
    if name == '5AT_OPERATING_GUIDE.md':
        text = text.replace('Checkpoint 59 — 13 October 2026. Source candidate 0.9.3; installed 0.9.2. Cold-lighting/casing correction staged.',
                            'Checkpoint 60 — 14 October 2026. Model 0.9.3 installed; cold-lighting/casing acceptance pending.', 1)
        text = text.replace('Installed model is 0.9.2; the 0.9.3 casing and cold-lighting correction is staged.',
                            'Installed model is 0.9.3, verified on 14 October 2026.', 1)
        old = 'The original dark-lamp symptom was not reproduced in isolated native/render tests; no specific root cause is claimed. Next-game acceptance is required.'
        new = 'In 0.9.3, a new tender starts with its master shut; native cold-state and exported-data checks confirm the expected MAIN-only warning. Saved valve positions remain. The last game logs did not record valve state; fresh-pair in-game acceptance is still required.'
        text = text.replace(old, new, 1)
    else:
        text = text.replace('Checkpoint 59 — 13 October 2026. Source candidate 0.9.3 staged; installed 0.9.2.',
                            'Checkpoint 60 — 14 October 2026. Model 0.9.3 installed; release acceptance pending.', 1)
        text = text.replace('13 October 2026. Installed model is 0.9.2; candidate 0.9.3 is staged at the path above.',
                            '14 October 2026. Model 0.9.3 is installed from the validated package at the path above.', 1)
    text = text.replace('Candidate: build_out/release093_casings_cold_lights. This is a pre-1.0 test build; live acceptance pending.',
                        'Installed package: build_out/release093_casings_cold_lights. This is a pre-1.0 test build; live acceptance pending.', 1)
    p.write_text(text, encoding='utf-8')
replace_once(ROOT / 'FEATURES.md', 'Candidate: build_out/release093_casings_cold_lights. This is a pre-1.0 test build; live acceptance pending.',
             'Installed package: build_out/release093_casings_cold_lights. This is a pre-1.0 test build; live acceptance pending.')

for name in ['POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md']:
    p = ROOT / name
    text = p.read_text(encoding='utf-8-sig')
    if text.startswith('Checkpoint 54 —'):
        start = text.index('\n# ')
        text = ('Checkpoint 60 — 14 October 2026. Wardale 5AT 0.9.3 installed.\n'
                'Verified package: build_out/release093_casings_cold_lights; installation_receipt.json records all ten installed files.\n'
                'This correction changes static valve casings, the new-tender master default and native cab-light gates. Power, physics and auxiliary calibration remain unchanged.\n'
                'Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.\n'
                'Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.\n'
                'Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_093.md.\n' + text[start:])
        p.write_text(text, encoding='utf-8')

handoff = ROOT / 'HANDOFF.md'
text = handoff.read_text(encoding='utf-8-sig')
if '## Checkpoint 60 —' not in text:
    heading = '# Wardale 5AT — current handover\n\n'
    assert text.startswith(heading)
    text = text.replace('## Checkpoint 59 —', '## Historical checkpoint 59 —', 1)
    entry = ('## Checkpoint 60 — 14 October 2026. 0.9.3 installed and Nexus draft started\n\n'
             'At James\'s request, installed the validated 0.9.3 into `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`, with the game closed. All ten package files were verified by SHA256. All 101 files in the separate SOL/Wardale livery and Wardale_Brakes packs remain unchanged. No new rollback copy was made; the previous validated 0.9.2 package remains available. No game launch or new in-game acceptance was performed.\n\n'
             'The bundle is unchanged from checkpoint 59: SHA256 `'+HASH+'`. Source/package/installed current docs are synchronized; archive and manifests are refreshed for the documentation update. Receipt: `build_out/release093_casings_cold_lights/installation_receipt.json`. **Current installed version is 0.9.3; older status statements below are historical.**\n\n'
             'Release drafting: `docs/NEXUS_RELEASE_DRAFT.md` contains public beta description, features, dependencies, operation, honest AI credits, limitations and reporting instructions. `docs/RELEASE_ACCEPTANCE_093.md` contains pending manual tests. Nothing was uploaded or published. The “first AI CCL locomotive” claim is not established and is not used in public copy.\n\n'
             'First acceptance uses a fresh cold pair before radio startup: ceiling dark, MAIN-only FUEL CUT lit, master open clears/closed relights, cab light correctly gated through distance/streaming, one casing with clear spindle entry on both sides/all LODs. Then normal controls/drive, save/reload, weather/access, native paint and destructive sandbox explosion/repair. Results must be recorded before release claims are strengthened.\n\n')
    handoff.write_text(heading + entry + text[len(heading):], encoding='utf-8')

for name in ['README.txt', 'FEATURES.md', 'POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md']:
    shutil.copy2(ROOT / name, PACK / name)
    shutil.copy2(PACK / name, DEST / name)
shutil.copy2(handoff, OUT / 'HANDOFF.md')
for name in ['5AT_OPERATING_GUIDE.md', '5AT_LOCOMOTIVE_REPORT.md', 'NEXUS_RELEASE_DRAFT.md', 'RELEASE_ACCEPTANCE_093.md']:
    shutil.copy2(ROOT / 'docs' / name, OUT / name)

files = sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(files) == 10
records = []
for p in files:
    assert sha(p) == sha(DEST / p.relative_to(PACK))
    records.append({'path': p.relative_to(OUT).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)})
archive = OUT / 'PROTO5AT-0.9.3-candidate.zip'
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in files:
        z.write(p, p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist()) == 10
    for record in records:
        assert hashlib.sha256(z.read(record['path'])).hexdigest() == record['sha256']
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
save(OUT / 'candidate_sha256.json', {'timestamp_utc': now, 'version': '0.9.3', 'package': 'Wardale 5AT', 'files': records,
     'archive': {'path': archive.name, 'bytes': archive.stat().st_size, 'sha256': sha(archive)}, 'archive_entries_verified': 10})
receipt.update({'final_verification_timestamp_utc': now, 'files_verified': records, 'archive_sha256': sha(archive),
                'documentation_status': 'Current source/package/installed docs synchronized; Nexus draft and pending acceptance checklist saved outside the mod package.'})
save(OUT / 'installation_receipt.json', receipt)
validation = json.loads((OUT / 'release-validation.json').read_text())
validation.update({'status': '0.9.3 installed and package files verified; in-game release acceptance pending', 'installed_version': '0.9.3',
                   'installed_bundle_sha256': HASH, 'archive_sha256': sha(archive), 'no_installation_performed': False,
                   'installation_receipt': 'installation_receipt.json', 'installation_timestamp_utc': receipt['timestamp_utc'],
                   'documentation_update_timestamp_utc': now})
save(OUT / 'release-validation.json', validation)
print('0.9.3 installed/docs synchronized; 10 installed and archived files verified. Bundle unchanged; release drafts saved.')
