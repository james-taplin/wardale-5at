"""Export preservation and rendered warning-lamp verification for checkpoint 35."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
from PIL import Image
OUT=ROOT/'build_out/test25_cab_followup'
checks=[]
def check(ok,label):
    checks.append(dict(passed=bool(ok),check=label))
    if not ok:print('FAIL',label)
def assets(path,kind):
    result={}
    for o in UnityPy.load(str(path)).objects:
        if o.type.name==kind:result.setdefault(o.read_typetree()['m_Name'],[]).append(o)
    return result
before=ROOT/'build_out/test24_gameplay_polish/PROTO 5AT/ccl_bundle'
after=OUT/'PROTO 5AT/ccl_bundle'
for kind in ('Mesh','Texture2D'):
    a,b=assets(before,kind),assets(after,kind)
    check(set(a)==set(b),kind+' inventory preserved')
    changed={'cab_fittings_model_polish','cab_fittings_LOD1_model_polish','cab_fittings_LOD2_model_polish'}
    for name in a:
        if kind=='Mesh' and name in changed:continue
        def signature(group):
            values=[]
            for o in group:
                if kind=='Texture2D':data=o.read().image.tobytes()
                else:
                    d=o.read_typetree()
                    data=json.dumps({k:d.get(k) for k in ('m_VertexData','m_IndexBuffer','m_SubMeshes','m_LocalAABB')},sort_keys=True,default=lambda x:list(x)).encode()
                values.append(hashlib.sha256(data).hexdigest())
            return sorted(values)
        check(signature(a[name])==signature(b[name]),'Preserved '+kind+': '+name)
review=ROOT/'build_out/cp35_fuel_seats_final'
on=Image.open(review/'fuel_cut.png').convert('RGB');off=Image.open(review/'full_feed.png').convert('RGB')
# Centre of the rendered warning lens, recorded in the fixed native capture.
on_red=on.getpixel((575,510))[0];off_red=off.getpixel((575,510))[0]
check(on_red>220 and off_red<80 and on_red-off_red>150,'Rendered warning lens visibly red when on and dark when off')
native=(review/'checks.txt').read_text()
check('exit code: 0' in native and 'FAIL ' not in native and 'seat aligns beneath sliding-window centre' in native,'Native fuel/sand/seat checks passed')
check('TOTAL 1298 checks; 0 failures' in (OUT/'validation.txt').read_text(),'Build checks 1298/0')
report=dict(checks=checks,failures=sum(not x['passed'] for x in checks),bundle_sha256=hashlib.sha256(after.read_bytes()).hexdigest(),native_report=native.splitlines()[-1],lamp_red_on=on_red,lamp_red_off=off_red,game_acceptance='Pending')
(OUT/'cab_followup_audit.json').write_text(json.dumps(report,indent=2))
print(len(checks),'checks;',report['failures'],'failures')
sys.exit(bool(report['failures']))
