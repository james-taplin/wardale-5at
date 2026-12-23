"""Audit the label/radio correction against sealed 0.2.2, then seal nine pack files."""
from pathlib import Path
import collections, hashlib, json, re, shutil, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release023_nose_labels_names';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release022_base_liveries_final/Wardale 5AT'
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=lambda x:list(x)).encode()).hexdigest()
checks=[]
def check(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok:raise AssertionError(label)
def inventory(env,kind):
    rows=collections.defaultdict(set)
    for obj in env.objects:
        if obj.type.name!=kind:continue
        d=obj.read_typetree()
        if kind=='Texture2D':payload=dict(width=d['m_Width'],height=d['m_Height'],format=d['m_TextureFormat'],color=d.get('m_ColorSpace'),data=hashlib.sha256(obj.read().get_image_data()).hexdigest())
        else:payload={k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')}
        rows[d['m_Name']].add(digest(payload))
    return {k:sorted(v) for k,v in rows.items()}
def normalize(v,obj):
    if isinstance(v,dict):
        if set(v)=={'m_FileID','m_PathID'}:
            target=obj.assets_file.objects.get(v['m_PathID']) if not v['m_FileID'] else None
            return dict(type=target.type.name,name=target.read_typetree().get('m_Name')) if target else dict(external=v['m_FileID'],null=not v['m_PathID'])
        return {k:normalize(x,obj) for k,x in v.items() if k not in ('m_GameObject','m_Script')}
    if isinstance(v,list):return [normalize(x,obj) for x in v]
    return v
def definitions(env):
    rows=collections.defaultdict(set)
    for obj in env.objects:
        if obj.type.name!='MonoBehaviour':continue
        try:name=obj.read().m_Script.read().m_ClassName
        except Exception:continue
        if name.endswith('DefinitionProxy'):rows[name].add(digest(normalize(obj.read_typetree(),obj)))
    return {k:sorted(v) for k,v in rows.items()}
def protected_materials(env):
    rows=collections.defaultdict(set)
    for o in env.objects:
        if o.type.name!='Material':continue
        d=o.read_typetree()
        if d['m_Name'] in {'5AT_engine_surface','5AT_tender_surface','5AT_engine_surface_DVRT','5AT_tender_surface_DVRT'}:continue
        rows[d['m_Name']].add(digest(normalize(d,o)))
    return {k:sorted(v) for k,v in rows.items()}

old=UnityPy.load(str(BASE/'ccl_bundle'));new=UnityPy.load(str(PACK/'ccl_bundle'))
check(inventory(old,'Mesh')==inventory(new,'Mesh'),'Every unique mesh, UV layout, normal and tangent dataset remains unchanged')
check(inventory(old,'Texture2D')==inventory(new,'Texture2D'),'Every unique exported texture including both base finishes and cab artwork is byte-identical')
check(definitions(old)==definitions(new),'Every native simulation definition remains unchanged')
anim=lambda env:{o.read().m_Name:digest(o.read_typetree()) for o in env.objects if o.type.name=='AnimationClip'}
check(anim(old)==anim(new),'All valve gear, reverser and opening animation clips remain unchanged')
a,b=protected_materials(old),protected_materials(new)
check(set(b)-set(a)=={'ancillary_label_depth_tested'},'Only one new label material is added')
check(all(b.get(k)==v for k,v in a.items()),'All existing protected materials remain unchanged')
for folder,row in json.loads((ROOT/'reference/cp45_before_nose_labels_names/untouched_packages.json').read_text()).items():
    path=Path(folder);actual={str(p.relative_to(path)):sha(p) for p in sorted(path.rglob('*')) if p.is_file()}
    check(path.exists()==row['exists'] and actual==row['files'],'Unchanged separate skin/helper package: '+folder)
for src,dst in [(ROOT/'unity_src/Editor',ROOT/'PROTO 5AT/Assets/5AT/Editor'),(ROOT/'unity_src/Shaders',ROOT/'PROTO 5AT/Assets/5AT/Shaders')]:
    for p in src.iterdir():
        if p.suffix in {'.cs','.shader'}:check(sha(p)==sha(dst/p.name),'Authoritative/project source synchronized: '+p.name)
provenance=json.loads((ROOT/'textures/base_liveries/provenance.json').read_text())
for row in provenance['maps']:
    check(sha(ROOT/'textures/base_liveries'/row['finish']/row['name'])==row['sha256'],'Authoritative base atlas preserved: '+row['finish']+'/'+row['name'])
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Id']=='PROTO5AT' and info['Version']=='0.2.3' and info['Requirements']==['DVCustomCarLoader'],'Stable asset-only main pack identity, CCL requirement and patch version')
counts={}
for name,pattern,key in [('validation.txt',r'TOTAL (\d+) checks; 0 failures','build'),('catalogue-checks.txt',r'Checks: (\d+); exit code: 0','catalogue'),('base-livery-checks.txt',r'Checks: (\d+); exit code: 0','nativeLiveries')]:
    t=(OUT/name).read_text();m=re.search(pattern,t);check(bool(m) and '\nFAIL ' not in t,'Passing '+key+' gates');counts[key]=int(m[1])
visual=ROOT/'renders/cp45_visual_patch/checks.txt';t=visual.read_text();m=re.search(r'Checks: (\d+); exit code: 0',t)
check(bool(m) and '\nFAIL ' not in t,'Radio identities, front/back/occlusion and font rebuild checks pass');counts['visual']=int(m[1]);shutil.copy2(visual,OUT/'visual-checks.txt')
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']
check(sorted(p.name for p in PACK.iterdir())==sorted(names),'Exactly nine main pack files')
result=dict(version='0.2.3',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,checks=checks,exportSourceChecks=len(checks),geometryChanged=False,texturesChanged=False,heatChanged=False,truckMotionChangedByThisRelease=False,noseStatus='Not reproduced in isolated renders; possible shed shadow; outdoor confirmation pending',inGameAcceptance='Radio names and cab text occlusion pending next launch',**counts)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2))
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.3',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256'],installationReceipt=str(OUT/'installation_receipt.json')),indent=2))
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.3',files=[dict(name=n,sha256=sha(PACK/n)) for n in sorted(names)]),indent=2))
print(f'PASS {len(checks)} export/source checks; {counts}; unchanged model, textures and simulation. Bundle {result["bundleSha256"]}')
