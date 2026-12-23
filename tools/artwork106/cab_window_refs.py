import sys,json
from pathlib import Path
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
E=UnityPy.load(str(R/'build_out/artwork106_cab_refined_v4/Wardale 5AT/ccl_bundle'));O={x.path_id:x for x in E.objects};t=lambda i:O[i].read_typetree();G={i:t(i)for i,x in O.items()if x.type.name=='GameObject'};T={t(i)['m_GameObject']['m_PathID']:i for i,x in O.items()if x.type.name=='Transform'}
def path(g):
 p=t(T[g])['m_Father']['m_PathID'];return(path(t(p)['m_GameObject']['m_PathID'])+'/'if p else'')+G[g]['m_Name']
for x in t(1941935489712584408)['windowColliders']:print('COLLIDER',x['m_PathID'],path(x['m_PathID']))
