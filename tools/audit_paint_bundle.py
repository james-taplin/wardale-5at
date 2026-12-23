"""Read the final CCL bundle, checking actual paint targets, slots and texture sizes."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
OUT=ROOT/'build_out/test19_paint_uv';bundle=OUT/'PROTO 5AT/ccl_bundle';env=UnityPy.load(str(bundle))
records=[];checks=[]
def check(ok,msg):checks.append({'passed':bool(ok),'check':msg})
expected_maps={f'5AT_{group}_{mode}' for group in ('engine','tender','cab') for mode in ('albedo','metallic','normal')}
found_maps=set()
for obj in env.objects:
    if obj.type.name=='MonoBehaviour':
        try:class_name=obj.read().m_Script.read().m_ClassName
        except Exception:continue
        records.append((class_name,obj.read_typetree(),obj))
def ref(obj,p):return obj.assets_file.objects[p['m_PathID']]
painted=[]
for name,data,obj in records:
    if name!='TrainCarPaintProxy':continue
    check(data['CurrentTheme']=='DVRT','Valid native base paint ID')
    check(data['targetArea'] in (0,1),'Paint area is exterior or interior')
    for link in data['Sets']:
        target=ref(obj,link);s=target.read_typetree();mat=ref(target,s['OriginalMaterial']).read()
        check(len(s['_renderers'])==len(s['_indexes']),'CCL paint serialization arrays match')
        for renderer,slot in zip(s['_renderers'],s['_indexes']):
            r=ref(target,renderer).read_typetree();check(0<=slot<len(r['m_Materials']),'Serialized renderer material slot exists')
            check(r['m_Materials'][slot]==s['OriginalMaterial'],'Serialized replacement points at its original material')
        check(('cab' in mat.m_Name)==(data['targetArea']==1),'Cab atlas uses interior target, body atlas uses exterior target')
        painted.append(mat.m_Name)
check(set(painted)=={'5AT_engine_surface','5AT_tender_surface','5AT_cab_surface'},'All three atlases registered')
paints=[(d,o) for n,d,o in records if n=='PaintSubstitutions']
check(len(paints)==1,'One supplied native base paint substitution asset')
for d,o in paints:
    check(d['Paint']=='DVRT' and len(d['_originals'])==3 and d['_originals']==d['_substitutes'],'Base paint registration preserves supplied artwork')
for obj in env.objects:
    if obj.type.name!='Texture2D':continue
    d=obj.read()
    if d.m_Name in expected_maps:
        found_maps.add(d.m_Name)
        check(d.m_Width==4096 and d.m_Height==4096,d.m_Name+' remains 4K in the exported bundle')
check(found_maps==expected_maps,'All nine 4K base maps are present in the exported bundle')
result={'bundle_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'checks':checks,'failures':sum(not c['passed'] for c in checks)}
(OUT/'paint_export_audit.json').write_text(json.dumps(result,indent=2));print(len(checks),'paint bundle checks;',result['failures'],'failures')
for c in checks:
    if not c['passed']:print('FAIL',c['check'])
sys.exit(bool(result['failures']))
