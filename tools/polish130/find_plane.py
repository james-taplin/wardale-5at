from pathlib import Path
import sys,collections,numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'));from author_core import *
s=Stage(R/'build_out/polish129_ao_final/Wardale 5AT');seen=set()
for row in s.rows:
 if '/engine/' not in row['path'] or row['mesh_file_id']:continue
 mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID']
 if mid in seen:continue
 seen.add(mid);_,h,a,parts=s.decode(mid);m=np.array(row['matrix']);v=a[0]@m[:3,:3].T+m[:3,3];f=np.concatenate(parts);q=v[f]
 mask=(np.max(abs(q[:,:,2]+2.73),axis=1)<3e-6)&(q[:,:,1].max(1)>2.45)&(q[:,:,1].min(1)<3.01)&(q[:,:,0].max(1)>-.5)&(q[:,:,0].min(1)<.5)
 if mask.any():print(row['path'],mid,'coplanar faces',int(mask.sum()),'bounds',q[mask].min((0,1)),q[mask].max((0,1)))
