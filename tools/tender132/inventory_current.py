from pathlib import Path
import sys,json,numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/artwork112')]
from paint_export import extract
e,o,t,tr,w,filters,mesh=extract(R/'build_out/firing131_candidate/Wardale 5AT/ccl_bundle')
def path(go):
 tid=tr[go];p=t(tid)['m_Father']['m_PathID'];return (path(t(p)['m_GameObject']['m_PathID'])+'/' if p else '')+t(go)['m_Name']
rows=[]
for i,x in o.items():
 if x.type.name!='MeshRenderer':continue
 d=t(i);go=d['m_GameObject']['m_PathID'];p=path(go)
 if not p.startswith('PROTO5AT_tender'):continue
 if not any(s in p.lower() for s in ['under','bogie','chassis','frame','beam','tender_body','tender_fittings']):continue
 fid,mid=filters[go];m=w(tr[go]);data=mesh(mid,m);v=data['vertices'];f=data['triangles'];used=v[np.unique(f)]
 row=dict(renderer_id=i,path=p,mesh_id=mid,mesh_filter_id=fid,matrix=m.tolist(),materials=[a['m_PathID'] for a in d['m_Materials']],material_names=[t(a['m_PathID'])['m_Name'] for a in d['m_Materials']],bounds=[used.min(0).tolist(),used.max(0).tolist()],triangles=len(f),vertices=len(v),local_bounds=[np.asarray(__import__('UnityPy').helpers.MeshHelper.MeshHandler(o[mid].read()).src.m_LocalAABB.m_Center).__str__()] if False else None)
 rows.append(row)
 if ('tender_body/' in p or 'tender_bogie_' in p) and 'Visual LOD' not in p: print(json.dumps(row))
P=R/'reference/cp132_tender';P.mkdir(exist_ok=True);(P/'current-structure.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('renderers',len(rows))
