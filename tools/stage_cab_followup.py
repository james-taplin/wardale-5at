"""Seal checkpoint 35 with the existing guarded, backed-up installer."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/test25_cab_followup'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'cab_followup_audit.json').read_text())
assert audit['failures']==0 and audit['bundle_sha256']==sha(OUT/'PROTO 5AT/ccl_bundle')
notes='''CHECKPOINT 35 — model 0.1.24; skins remain 1.0.1
Both seats, backrests, wall brackets and footrests moved 396 mm rearward.
Seat centre now z=-3.766 m, beneath the sliding windows, at all three LODs.
Sand capacity/default fill increased from 600 to 900; consumption unchanged.
Fuel-cut lamp now uses 5AT/Warning Lens, with always-compiled emission driven by
the native IndicatorEmission property block. CCL replaces opaque Standard with
its locomotive shader; the explicit shader avoids that conversion. Native MAIN/
fuel/battery truth-table checks pass; red-on and dark-off renders verified.
The original game-only failure has not been reproduced in a live game session;
this fixes the identified shader-conversion risk. In-game acceptance pending.
Build 1298/0; native fuel/sand/seat checks 49/0; export audit in output folder.
Textures are unchanged from 0.1.23; the richer cab and Wardale finish are retained.
Earlier washout: pale material colours, high broad smoothness and limited detail;
stock oil cups/boards use independent materials. Authoring Gamma/game Linear
mismatch reduced preview reliability but is not proven as the sole cause.
Candidate: build_out/test25_cab_followup. Check installation_receipt.json there
for deployment status. Installer: tools/InstallCabFollowup.ps1. Saves untouched.
Spawn a fresh locomotive for new default sand fill. Test leaning out and lamp.
'''
for name in ('README.txt','FEATURES.md','HANDOFF.md'):
    p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
    if not text.startswith('CHECKPOINT 35'):p.write_text(notes+'\nEarlier checkpoint records (historical):\n\n'+text,encoding='utf-8')
for name in ('README.txt','FEATURES.md'):(OUT/'PROTO 5AT'/name).write_bytes((ROOT/name).read_bytes())
old=json.loads((ROOT/'build_out/test24_gameplay_polish/release_manifest.json').read_text())
files=[]
for row in old['files']:
    source=row['source'].replace('test24_gameplay_polish','test25_cab_followup')
    p=ROOT/source
    if '5AT_Exterior_Liveries' in source:assert sha(p)==row['sha256']
    files.append(dict(source=source,target=row['target'],sha256=sha(p)))
(OUT/'release_manifest.json').write_text(json.dumps(dict(model_version='0.1.24',skin_version='1.0.1',files=files,game_acceptance='Pending'),indent=2))
s=(ROOT/'tools/InstallGameplayPolish.ps1').read_text()
s=s.replace('test24_gameplay_polish','test25_cab_followup').replace('0.1.23','0.1.24').replace('0.1.21','0.1.23').replace('1.0.0','1.0.1')
(ROOT/'tools/InstallCabFollowup.ps1').write_text(s)
print('Sealed',len(files),'files.')
