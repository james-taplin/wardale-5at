from author_core import *
from pathlib import Path
root=R/'reference/cp129_polish';e=UnityPy.load(str(R/'build_out/polish129_geometry_clearance_v2/Wardale 5AT/ccl_bundle'));o={x.path_id:x for x in e.objects};scripts={i:x.read_typetree().get('m_ClassName')for i,x in o.items()if x.type.name=='MonoScript'}
for i,x in o.items():
 if x.type.name!='MonoBehaviour':continue
 t=x.read_typetree()
 if scripts.get(t['m_Script']['m_PathID'])=='ExplosionModelHandlerProxy':
  name=o[t['m_GameObject']['m_PathID']].read_typetree()['m_Name'];print(i,name,{k:(len(v)if isinstance(v,list)else v)for k,v in t.items()if k not in ['m_Script','m_GameObject']});(root/('explosion-raw-'+name+'.json')).write_text(json.dumps(t,indent=2))
