from pathlib import Path
import sys,json,collections
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/polish129')]
from author_core import *
s=Stage(R/'build_out/polish129_ao_final/Wardale 5AT')
for row in s.rows:
 if not any(k in row['path'] for k in ['/Water glass enclosure ','/cab_shell/','/backhead/']):continue
 mid=s.o[row['mesh_filter_id']].read_typetree()['m_Mesh']['m_PathID'];obj,h,a,parts=s.decode(mid);m=np.array(row['matrix']);v=a[0]@m[:3,:3].T+m[:3,3];f=np.concatenate(parts);q=v[f];d=q.max(1)-q.min(1)
 print('\n',row['path'],mid,'bounds',v.min(0),v.max(0))
 for axis in [1,2]:
  mask=d[:,axis]<2e-6
  if 'cab_shell' in row['path']:mask&=(q.mean(1)[:,1]<1.42)
  cnt=collections.Counter(np.round(q[mask,0,axis],6));print('planar',axis,cnt.most_common(25))
np.savez_compressed(R/'reference/cp130_zfight/placeholder.npz',a=np.array([1]))
