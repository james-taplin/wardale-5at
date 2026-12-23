from pathlib import Path
import sys,json,collections,numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/polish129'));from author_core import *
s=Stage(R/'build_out/polish129_ao_final/Wardale 5AT')
for row in s.rows:
 if not ('backhead' in row['path'].lower() or ('/cab_shell/native' in row['path'])):continue
 mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID'];_,h,a,parts=s.decode(mid);m=np.array(row['matrix']);v=a[0]@m[:3,:3].T+m[:3,3];f=np.concatenate(parts);q=v[f]
 print('\n',row['path'],mid)
 if 'cab_shell' in row['path']:
  mask=(np.ptp(q[:,:,1],axis=1)<2e-6)&(q[:,:,1].mean(1)>1.397)&(q[:,:,1].mean(1)<1.403)
  for t in q[mask][:70]: print(np.round(t,6).tolist())
 else:
  mask=(np.ptp(q[:,:,2],axis=1)<2e-6);print(collections.Counter(np.round(q[mask,0,2],6)).most_common(15))

