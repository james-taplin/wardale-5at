from pathlib import Path
import sys
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
E=UnityPy.load(str(R/'build_out/release101_beta/Wardale 5AT/ccl_bundle'));O={x.path_id:x for x in E.objects}
for x in O.values():
 if x.type.name=='MonoBehaviour':
  t=x.read_typetree();p=t.get('m_Script',{}).get('m_PathID',0)
  if p and O[p].read_typetree().get('m_ClassName')=='CarLightsOptimizerProxy':print(x.path_id,t.keys())
