"""Audit the native livery export against installed 0.2.1, then seal nine pack files."""
from pathlib import Path
import collections, hashlib, json, re, shutil, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release022_base_liveries_final';PACK=OUT/'Wardale 5AT'
BASE=ROOT/'build_out/release021_cab_motion/Wardale 5AT'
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
check(inventory(old,'Mesh')==inventory(new,'Mesh'),'Every unique exported mesh vertex/index/submesh dataset and UV layout is unchanged')
check(definitions(old)==definitions(new),'Every unique native simulation definition is unchanged across the added variants')
check(protected_materials(old)==protected_materials(new),'Cab, instrument and native donor material colors, shader settings and bindings remain unchanged')
anim=lambda env:{o.read().m_Name:digest(o.read_typetree()) for o in env.objects if o.type.name=='AnimationClip'}
check(anim(old)==anim(new),'All valve gear, reverser and opening animation clips are unchanged')
a,b=inventory(old,'Texture2D'),inventory(new,'Texture2D')
external={f'5AT_{g}_{c}' for g in ['engine','tender'] for c in ['albedo','metallic','normal']}
check({k:v for k,v in a.items() if k not in external}=={k:v for k,v in b.items() if k not in external},'Cab, instruments, labels, native donor textures and all non-exterior atlas data remain unchanged')
check(all(len(b.get(f'5AT_{g}_{c}',[]))==2 for g in ['engine','tender'] for c in ['albedo','metallic']),'Both exterior finishes have distinct colour and surface-response data')
check(all(len(b.get(f'5AT_{g}_normal',[]))==1 for g in ['engine','tender']),'Both finishes share the corrected geometric normal data without embossed weathering')
for o in new.objects:
    if o.type.name!='Texture2D':continue
    d=o.read_typetree();name=d['m_Name']
    if name in external:
        check(d['m_Width']==4096 and d['m_Height']==4096,name+' remains 4K with mipmaps in export')
        check(d['m_MipCount']>1,name+' has mipmaps')
        # Unity's TextureColorSpace enum is Linear=0, sRGB=1.
        check(d['m_ColorSpace']==(1 if name.endswith('_albedo') else 0),name+' has the correct colour/data sampling space')
provenance=json.loads((ROOT/'textures/base_liveries/provenance.json').read_text(encoding='utf-8'))
for row in provenance['maps']:
    finish=row['finish'];name=row['name']
    check(sha(ROOT/'textures/base_liveries'/finish/name)==row['sha256'],'Authoritative native map matches source: '+finish+'/'+name)
    asset=ROOT/'PROTO 5AT/Assets/5AT'/('Textures' if finish=='WardaleNew' else 'BaseLiveries/DVRT')/name
    check(sha(asset)==row['sha256'],'Unity input matches native map: '+finish+'/'+name)
    meta=asset.with_suffix('.png.meta').read_text(encoding='utf-8')
    check(re.search(r'(?m)^\s*sRGBTexture: '+('1' if '_albedo' in name else '0')+r'\s*$',meta)!=None,'Native importer colour space: '+finish+'/'+name)
    check(sha(Path(row['delivery']))==row['deliverySha256'],'Installed skin input remains untouched: '+finish+'/'+name)
skin_roots=[(Path(r'B:\SteamLibrary\steamapps\common\Derail Valley\Mods\5AT_Exterior_Liveries_4K'),provenance['skinFilesUnchanged']['installed']),
            (ROOT/'build_out/5AT_Exterior_Liveries_4K/5AT_Exterior_Liveries_4K',provenance['skinFilesUnchanged']['source']),
            (ROOT/'build_out/5AT_Exterior_Liveries_4K_v1.0.1/5AT_Exterior_Liveries_4K',provenance['currentSourceSkinFilesUnchanged'])]
for folder,expected in skin_roots:
    actual={str(p.relative_to(folder)).replace('\\','/'):sha(p) for p in folder.rglob('*') if p.is_file()}
    check(actual==expected,'Whole separate skin pack unchanged: '+str(folder))
for p in (ROOT/'unity_src/Editor').glob('*.cs'):
    check(sha(p)==sha(ROOT/'PROTO 5AT/Assets/5AT/Editor'/p.name),'Authoritative/project source synchronized: '+p.name)
info=json.loads((PACK/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Id']=='PROTO5AT' and info['Version']=='0.2.2' and info['Requirements']==['DVCustomCarLoader'],'Stable CCL-only main pack identity and version')
check(not list(PACK.glob('*.dll')),'Main pack remains an asset-only CCL pack')
check('TOTAL 1329 checks; 0 failures' in (OUT/'validation.txt').read_text(encoding='utf-8'),'Build: 1329 checks / 0 failures')
check('Checks: 32; exit code: 0' in (OUT/'catalogue-checks.txt').read_text(encoding='utf-8'),'Reloaded catalogue: 32 checks / 0 failures')
livery=(OUT/'base-livery-checks.txt').read_text(encoding='utf-8');match=re.search(r'Checks: (\d+); exit code: 0',livery)
check(bool(match) and '\nFAIL ' not in livery,'Reloaded native variant/paint/4K/LOD checks pass')
brakes=ROOT/'build_out/cp44_brake_force/checks.txt';text=brakes.read_text(encoding='utf-8')
check('Checks: 27; exit code: 0' in text and '\nFAIL ' not in text,'Actual native brake helper lifecycle/force checks: 27 / 0')
shutil.copy2(brakes,OUT/'wardale-brake-checks.txt')
brakeRoot=ROOT.parent/'Wardale_Brakes';receipt=json.loads((brakeRoot/'installation_receipt.json').read_text(encoding='utf-8-sig'))
for name,hash in receipt['installedHashes'].items():check(sha(Path(receipt['destination'])/name).upper()==hash,'Installed companion matches reviewed package: '+name)
names=['ccl_bundle','ccl_bundle.manifest','Info.json','Wardale 5AT','Wardale 5AT.manifest','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']
check(sorted(p.name for p in PACK.iterdir())==sorted(names),'Exactly nine main pack files')
result=dict(version='0.2.2',bundleSha256=sha(PACK/'ccl_bundle'),baselineBundleSha256=sha(BASE/'ccl_bundle'),failures=0,checks=checks,build=1329,catalogue=32,nativeLiveries=int(match[1]),nativeBrakes=27,exportSourceChecks=len(checks),inGameAcceptance='New native base finishes and high-speed braking require a drive',geometryChanged=False,heatChanged=False,truckMotionChangedByThisRelease=False)
(OUT/'release-validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
(OUT/'review_identity.json').write_text(json.dumps(dict(version='0.2.2',bundle=str(PACK/'ccl_bundle'),sha256=result['bundleSha256'],installationReceipt=str(OUT/'installation_receipt.json')),indent=2),encoding='utf-8')
(OUT/'release_manifest.json').write_text(json.dumps(dict(version='0.2.2',files=[dict(name=n,sha256=sha(PACK/n)) for n in sorted(names)]),indent=2),encoding='utf-8')
print(f'PASS {len(checks)} export/source checks; native livery checks {match[1]}; unchanged geometry, cab and simulation. Bundle {result["bundleSha256"]}')
