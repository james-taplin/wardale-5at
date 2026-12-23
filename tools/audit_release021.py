"""Compare exported assets with installed 0.2.0 and seal the focused cab release."""
from pathlib import Path
import collections, hashlib, json, shutil, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release021_cab_motion'
PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release020_wardale_catalogue/Wardale 5AT'
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True,default=lambda x:list(x)).encode()).hexdigest()
def inventory(env,kind):
    result=collections.defaultdict(list)
    for obj in env.objects:
        if obj.type.name!=kind: continue
        d=obj.read_typetree()
        if kind=='Texture2D':
            payload=dict(width=d['m_Width'],height=d['m_Height'],format=d['m_TextureFormat'],color=d.get('m_ColorSpace'),data=hashlib.sha256(obj.read().get_image_data()).hexdigest())
        else: payload={k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes')}
        result[d['m_Name']].append(digest(payload))
    return {k:sorted(v) for k,v in result.items()}
checks=[]
def check(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok: raise AssertionError(label)

old=UnityPy.load(str(BASE/'ccl_bundle')); new=UnityPy.load(str(PACK/'ccl_bundle'))
check(inventory(old,'Texture2D')==inventory(new,'Texture2D'),'All exported texture pixels/formats/color spaces unchanged')
a,b=inventory(old,'Mesh'),inventory(new,'Mesh')
changed=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
allowed={'cab_fittings_model_polish','cab_fittings_LOD1_model_polish','cab_fittings_LOD2_model_polish'}
check(set(changed)==allowed,'Only joined cab fittings geometry changes at the three LODs')

def materials(env):
    result=collections.defaultdict(list)
    for obj in env.objects:
        if obj.type.name!='Material':continue
        d=obj.read_typetree(); p=d['m_SavedProperties']
        # Resolve texture pointers to names because generated PathIDs change.
        textures={}
        for key,value in p['m_TexEnvs']:
            ref=value['m_Texture']; target=obj.assets_file.objects.get(ref['m_PathID']) if not ref['m_FileID'] else None
            textures[key]=dict(name=target.read().m_Name if target else None,scale=value['m_Scale'],offset=value['m_Offset'])
        result[d['m_Name']].append(digest(dict(floats=p['m_Floats'],colors=p['m_Colors'],textures=textures,keywords=d['m_ShaderKeywords'])))
    return {k:sorted(v) for k,v in result.items()}
check(materials(old)==materials(new),'Material colors, gloss and texture bindings retained')

def normalize_refs(value,obj):
    if isinstance(value,dict):
        if set(value)=={'m_FileID','m_PathID'}:
            target=obj.assets_file.objects.get(value['m_PathID']) if not value['m_FileID'] else None
            return dict(type=target.type.name,name=target.read_typetree().get('m_Name')) if target else dict(external=value['m_FileID'],null=not value['m_PathID'])
        return {k:normalize_refs(v,obj) for k,v in value.items() if k not in ('m_GameObject','m_Script')}
    if isinstance(value,list):return [normalize_refs(v,obj) for v in value]
    return value
def definitions(env):
    rows=collections.defaultdict(list)
    for obj in env.objects:
        if obj.type.name!='MonoBehaviour':continue
        try:name=obj.read().m_Script.read().m_ClassName
        except Exception:continue
        if not name.endswith('DefinitionProxy'):continue
        rows[name].append(digest(normalize_refs(obj.read_typetree(),obj)))
    return {k:sorted(v) for k,v in rows.items()}
check(definitions(old)==definitions(new),'All exported native simulation definitions retained')
def animations(env):
    return {obj.read().m_Name:digest(obj.read_typetree()) for obj in env.objects if obj.type.name=='AnimationClip'}
ca,cb=animations(old),animations(new)
check(sorted(k for k in set(ca)|set(cb) if ca.get(k)!=cb.get(k))==['reverser'],'Only reverser animation clip changes')

names=[]
for obj in new.objects:
    if obj.type.name!='MonoBehaviour':continue
    try:name=obj.read().m_Script.read().m_ClassName
    except Exception:continue
    if name=='PercentageControlNamesProxy':
        d=obj.read_typetree(); names.append(d['minMaxPercentages'])
check(sorted((d['x'],d['y']) for d in names)==[(-100,100),(0,100)],'Exactly two native percentage name holders with the expected ranges')
check('TOTAL 1329 checks; 0 failures' in (OUT/'validation.txt').read_text(),'Build gates: 1329/0')
check('Checks: 32; exit code: 0' in (OUT/'catalogue-checks.txt').read_text(),'Exported catalogue: 32/0')
for folder,count in [('cp43_hud_gameplay_v2',71),('cp43_cab_fuel',87)]:
    report=ROOT/'build_out'/folder/'checks.txt'
    text=report.read_text();check(f'Checks: {count}; exit code: 0' in text and '\nFAIL ' not in text,folder+' native checks pass')
    shutil.copy2(report,OUT/(folder+'-checks.txt'))
motion=ROOT/'build_out/cp43_motion_final_v4/checks.txt'
check('Failures: 0' in motion.read_text() and '\nFAIL ' not in motion.read_text(),'Dense linkage/seat/enclosure tests: 6/0')
shutil.copy2(motion,OUT/'cab-motion-checks.txt')
for source in (ROOT/'unity_src/Editor').glob('*.cs'):
    check(sha(source)==sha(ROOT/'PROTO 5AT/Assets/5AT/Editor'/source.name),'Source/project match: '+source.name)
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']=='0.2.1' and info['Id']=='PROTO5AT' and info['Requirements']==['DVCustomCarLoader'],'Retained persistent pack identity and CCL-only requirement')
result=dict(version='0.2.1',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),checks=checks,failures=0,changedMeshData=changed,build=1329,catalogue=32,nativeHudGameplay=71,cabFuel=87,cabMotion=6,total=1525,gameAcceptance='New cab changes pending in-game acceptance; 0.2.0 drive/crash reported by James',optionalSmoothingInstalled=False)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2))
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.1',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256'],installationReceipt=str(OUT/'installation_receipt.json'),status='Check receipt for deployment state'),indent=2))
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.1',files=[dict(name=p.name,sha256=sha(p)) for p in sorted(PACK.iterdir()) if p.is_file()]),indent=2))
print(len(checks),'export/source audit checks pass;',result['total'],'release checks; bundle',result['bundleSha256'])
