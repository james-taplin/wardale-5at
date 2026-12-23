"""Audit retained assets plus serialized CCL particle references; seal 0.1.26."""
from pathlib import Path
import hashlib,json,sys,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
OUT=ROOT/'build_out/test27_particle_loadfix'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def grouped(env,kind):
    r=collections.defaultdict(list)
    for o in env.objects:
        if o.type.name==kind:r[o.read_typetree()['m_Name']].append(o)
    return r
before=ROOT/'build_out/test26_ancillary_indicators/PROTO 5AT/ccl_bundle'
after=OUT/'PROTO 5AT/ccl_bundle'
old,new=UnityPy.load(str(before)),UnityPy.load(str(after))
checks=[]
def check(ok,msg):
    checks.append(dict(passed=bool(ok),check=msg))
    if not ok:raise AssertionError(msg)
for kind in ('Mesh','Texture2D'):
    a,b=grouped(old,kind),grouped(new,kind)
    check(set(a)==set(b),kind+' inventory unchanged')
    def sig(group):
        r=[]
        for o in group:
            if kind=='Texture2D':data=o.read().image.tobytes()
            else:
                d=o.read_typetree();data=json.dumps({k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')},sort_keys=True,default=lambda x:list(x)).encode()
            r.append(hashlib.sha256(data).hexdigest())
        return sorted(r)
    for name in a:check(sig(a[name])==sig(b[name]),kind+' preserved: '+name)
controllers=0
for o in new.objects:
    if o.type.name!='MonoBehaviour':continue
    try:name=o.read().m_Script.read().m_ClassName
    except Exception:continue
    if name!='ParticlesPortReadersControllerProxy':continue
    controllers+=1;d=o.read_typetree()
    for refs,payload in (('_goPort','_ports'),('_goColorPort','_colorPorts')):
        check(len(d[refs])==len(d[payload]),refs+' payload count matches')
        for link in d[refs]:
            check(link['m_PathID']!=0,'No deleted-emitter reference in '+refs)
            target=o.assets_file.objects.get(link['m_PathID']);check(target is not None and 'Dynamo' not in target.read().m_Name,'Retained particle parent resolves and is not turbine')
check(controllers>0,'Exported particle controller inspected')
check('TOTAL 1327 checks; 0 failures' in (OUT/'validation.txt').read_text(),'Mandatory build and CCL replacement checks 1327/0')
native=(ROOT/'build_out/cp37_particle_final/checks.txt').read_text()
check('exit code: 0' in native and 'FAIL ' not in native,'Focused CCL particle import test passes')
(OUT/'particle_loadfix_audit.json').write_text(json.dumps(dict(checks=checks,failures=0,bundle_sha256=sha(after)),indent=2))
notes='''CHECKPOINT 37 — model 0.1.26; particle load-failure repair
Player.log identified engine load failure in ParticlesPortReadersControllerProxy.
Deleting DynamoSteam left a null entry in the controller's saved _goPort array.
CCL AfterImport reconstructs that entry; DoFieldReplacing dereferenced it.
Emitter removal now prunes ordinary/colour readers and calls OnValidate to sync
CCL's private serialized arrays before deleting the object. Turbine plume stays
absent; generator simulation and all prior features retained.
The same CCL reconstruction/replacement method reproduced the broken baseline.
It now passes, including as a mandatory build gate. Build 1327/0. Bundle audit
checks no null particle references and exact preservation of mesh/texture data.
Candidate: build_out/test27_particle_loadfix. Check installation_receipt.json
for deployment status. Installer: tools/InstallParticleLoadfix.ps1.
Failure evidence/source snapshot: reference/cp37_particle_loadfix.
'''
for name in ('README.txt','FEATURES.md','HANDOFF.md'):
    p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
    if not text.startswith('CHECKPOINT 37'):p.write_text(notes+'\nEarlier checkpoint records (historical):\n\n'+text,encoding='utf-8')
for name in ('README.txt','FEATURES.md'):(OUT/'PROTO 5AT'/name).write_bytes((ROOT/name).read_bytes())
old_manifest=json.loads((ROOT/'build_out/test26_ancillary_indicators/release_manifest.json').read_text());files=[]
for row in old_manifest['files']:
    source=row['source'].replace('test26_ancillary_indicators','test27_particle_loadfix');p=ROOT/source
    if '5AT_Exterior_Liveries' in source:assert sha(p)==row['sha256']
    files.append(dict(source=source,target=row['target'],sha256=sha(p)))
(OUT/'release_manifest.json').write_text(json.dumps(dict(model_version='0.1.26',skin_version='1.0.1',files=files,game_acceptance='Pending'),indent=2))
s=(ROOT/'tools/InstallAncillaryIndicators.ps1').read_text().replace('test26_ancillary_indicators','test27_particle_loadfix').replace('0.1.25','0.1.26').replace('0.1.24','0.1.25')
(ROOT/'tools/InstallParticleLoadfix.ps1').write_text(s)
print(len(checks),'audit checks passed; sealed',len(files),'files.')
