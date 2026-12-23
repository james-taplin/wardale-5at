import sys,json,numpy as np
from pathlib import Path
R=Path(r'B:\GitHub repo\ccl_5AT');sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
E=UnityPy.load(str(R/'build_out/release101_beta/Wardale 5AT/ccl_bundle'));O={x.path_id:x for x in E.objects};t=lambda i:O[i].read_typetree();G={i:t(i)for i,x in O.items()if x.type.name=='GameObject'};T={t(i)['m_GameObject']['m_PathID']:i for i,x in O.items()if x.type.name=='Transform'}
def path(g):
 p=t(T[g])['m_Father']['m_PathID'];return(path(t(p)['m_GameObject']['m_PathID'])+'/'if p else'')+G[g]['m_Name']
for i,x in O.items():
 if x.type.name=='MeshFilter':
  v=t(i);g=v['m_GameObject']['m_PathID'];p=path(g)
  if any(a in p for a in ['gauge_fuel','gauge_oil','vestibule_fittings','needle_oil']):
   h=MeshHandler(O[v['m_Mesh']['m_PathID']].read());h.process();a=np.asarray(h.m_Vertices);mr=next((t(q['component']['m_PathID'])for q in G[g]['m_Component']if O[q['component']['m_PathID']].type.name=='MeshRenderer'),{})
   print(i,p,'mesh',v['m_Mesh']['m_PathID'],'bounds',a.min(0).round(4),a.max(0).round(4),'tr',t(T[g])['m_LocalPosition'],'mats',[t(q['m_PathID'])['m_Name'] for q in mr.get('m_Materials',[])])
