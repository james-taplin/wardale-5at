import sys,json
from pathlib import Path
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
E=UnityPy.load(str(R/'build_out/release101_beta/Wardale 5AT/ccl_bundle'));O={x.path_id:x for x in E.objects}
for i,x in O.items():
 if x.type.name=='MonoBehaviour':
  v=x.read_typetree()
  if v.get('ID')=='fiveATLampLoad':print(i,json.dumps(v,indent=2))
for i in [-5487086021471009689,-3312595213330898297,1941935489712584408]:
 v=O[i].read_typetree();print(i,json.dumps({k:v[k] for k in v if k not in ['executionOrder','portReferenceConnections','connectionsJson','portReferenceConnectionsJson']},indent=2))
