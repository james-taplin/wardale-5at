"""Audit and seal checkpoint 36; deployment remains a separate guarded step."""
from pathlib import Path
import hashlib,json,sys,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
from PIL import Image
OUT=ROOT/'build_out/test26_ancillary_indicators'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def assets(path,kind):
    r=collections.defaultdict(list)
    for o in UnityPy.load(str(path)).objects:
        if o.type.name==kind:r[o.read_typetree()['m_Name']].append(o)
    return r
checks=[]
def check(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok:raise AssertionError(label)
before=ROOT/'build_out/test25_cab_followup/PROTO 5AT/ccl_bundle'
after=OUT/'PROTO 5AT/ccl_bundle'
for kind in ('Mesh','Texture2D'):
    a,b=assets(before,kind),assets(after,kind)
    check(set(a)<=set(b),'All previous '+kind+' assets retained')
    def sig(group):
        r=[]
        for o in group:
            if kind=='Texture2D':data=o.read().image.tobytes()
            else:
                d=o.read_typetree();data=json.dumps({k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')},sort_keys=True,default=lambda x:list(x)).encode()
            r.append(hashlib.sha256(data).hexdigest())
        return sorted(r)
    for name in a:check(sig(a[name])==sig(b[name]),'Previous '+kind+' preserved: '+name)
review=ROOT/'build_out/cp36_ancillary_final'
report=(review/'checks.txt').read_text()
check('Checks: 87; exit code: 0' in report and 'FAIL ' not in report,'87 native checks passed')
build=(OUT/'validation.txt').read_text()
check('0 failures' in build.splitlines()[-1],'Build checks passed')
on=Image.open(review/'ancillaries_on.png').convert('RGB');off=Image.open(review/'ancillaries_off.png').convert('RGB')
for x in (460,800,1140):check(on.getpixel((x,460))[1]>220 and off.getpixel((x,460))[1]<80,'Rendered green on / dark off at x='+str(x))
(OUT/'ancillary_audit.json').write_text(json.dumps(dict(checks=checks,failures=0,bundle_sha256=sha(after),game_acceptance='Pending'),indent=2))
notes='''CHECKPOINT 36 — model 0.1.25; skins unchanged at 1.0.1
Three labelled green lights on the lower-right backhead: AIR ON, DYNO ON,
LUBE ON. They report selected on/off state, not instantaneous output or proof
of lubrication/charging. All are gated through MAIN and go dark without power.
Dedicated emissive shader avoids CCL's opaque Standard shader conversion.
Lubricator (3017) and priming-crank (3018) audio aliases omitted. Lubrication
simulation, low-oil valve-gear warning and damaged valve-gear sound retained.
All eight switch combinations and MAIN-off checked with native game classes;
87 native checks pass. On/off renders reviewed. Full in-game acceptance pending.
All prior mesh and texture data retained; only small indicator hardware added.
Candidate: build_out/test26_ancillary_indicators. Read installation_receipt.json
there for deployment status. Guarded installer: tools/InstallAncillaryIndicators.ps1.
'''
for name in ('README.txt','FEATURES.md','HANDOFF.md'):
    p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
    if not text.startswith('CHECKPOINT 36'):p.write_text(notes+'\nEarlier checkpoint records (historical):\n\n'+text,encoding='utf-8')
for name in ('README.txt','FEATURES.md'):(OUT/'PROTO 5AT'/name).write_bytes((ROOT/name).read_bytes())
old=json.loads((ROOT/'build_out/test25_cab_followup/release_manifest.json').read_text());files=[]
for row in old['files']:
    source=row['source'].replace('test25_cab_followup','test26_ancillary_indicators');p=ROOT/source
    if '5AT_Exterior_Liveries' in source:assert sha(p)==row['sha256']
    files.append(dict(source=source,target=row['target'],sha256=sha(p)))
(OUT/'release_manifest.json').write_text(json.dumps(dict(model_version='0.1.25',skin_version='1.0.1',files=files,game_acceptance='Pending'),indent=2))
s=(ROOT/'tools/InstallCabFollowup.ps1').read_text().replace('test25_cab_followup','test26_ancillary_indicators').replace('0.1.24','0.1.25').replace('0.1.23','0.1.24')
(ROOT/'tools/InstallAncillaryIndicators.ps1').write_text(s)
print(len(checks),'audit checks passed; sealed',len(files),'files.')
