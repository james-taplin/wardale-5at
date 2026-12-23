from pathlib import Path
import sys,json,re,hashlib
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
out=R/'reference/cp100_geometry_ao'
survey=json.loads((Path('C:/Users/USER/Desktop/Derail Valley Mods/Class25NC/reports/ao_082/compatibility/stock_shader_survey.json')).read_text())
rows=survey.get('candidate_shaders',survey.get('candidates',[]))
if not rows:
 rows=next(v for v in survey.values() if isinstance(v,list) and v and isinstance(v[0],dict))
sel=next(r for r in rows if r['name']=='Standard')
e=UnityPy.load(sel['file']);o=next(o for o in e.objects if o.path_id==sel['path_id']);s=o.read()
text=s.export();(out/'native_Standard_export.txt').write_text(text)
words=sorted(set(re.findall(r'[_A-Za-z][_A-Za-z0-9]{3,}',text)))
report=dict(native_shader=sel,export_bytes=len(text),weather_identifiers=[w for w in words if any(k in w.lower() for k in ['wet','rain','weather','snow'])],sha256=hashlib.sha256(o.get_raw_data()).hexdigest())
(out/'native_shader_contract.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
