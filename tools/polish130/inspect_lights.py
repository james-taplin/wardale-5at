from pathlib import Path
import sys,numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/asset_reader')];from paint_export import extract
from UnityPy.helpers.MeshHelper import MeshHandler
E,O,T,tr,world,filters,extract_mesh=extract(R/'build_out/polish129_ao_final/Wardale 5AT/ccl_bundle')
for rid,o in O.items():
 if o.type.name!='MeshRenderer':continue
 rt=T(rid);go=rt['m_GameObject']['m_PathID'];name=T(go).get('m_Name','')
 if not name.startswith(('lamp_T_','5AT dark silver reflector')):continue
 ft,mid=filters[go]
 tid=tr[go];mat=world(tid);h=MeshHandler(O[mid].read());h.process();v=np.array(h.m_Vertices);n=np.array(h.m_Normals);wv=v@mat[:3,:3].T+mat[:3,3];wn=n@np.linalg.inv(mat[:3,:3]);print(name,'rid',rid,'go',go,'mid',mid,'vertices',len(v),'faces',len(h.get_triangles()[0])//3,'world',wv.min(0),wv.max(0),'normal',np.mean(wn,axis=0),'materials',[(p['m_PathID'],T(p['m_PathID']).get('m_Name'))for p in rt['m_Materials']])

