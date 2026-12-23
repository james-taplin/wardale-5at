from author_core import *
import re
src=(R/'unity_src/Editor/Proto5ATAuxiliaryChecks.cs').read_text(encoding='utf-8-sig');selected=set(re.findall(r'"([^"]+)"',src.split('AuxiliaryNodes=')[1].split(';')[0]));e=UnityPy.load(str(R/'build_out/polish129_geometry_final/Wardale 5AT/ccl_bundle'));objs={x.path_id:x for x in e.objects}
for o in e.objects:
 if o.type.name!='MonoBehaviour':continue
 t=o.read_typetree()
 if 'executionOrder'not in t:continue
 definitions={objs[x['m_PathID']].read_typetree().get('ID'):x['m_PathID']for x in t['executionOrder']if x['m_PathID']in objs}
 if 'fiveATPowerSum'not in definitions:continue
 print('Definitions',list(definitions));rows=t['portReferenceConnections'];print('External references',[(x['portReferenceId'],x['portId'])for x in rows if x['portReferenceId'].split('.')[0]in selected and x['portId'].split('.')[0]not in selected]);print('Cubby refs',[x for x in rows if 'Cubby'in str(x)])
