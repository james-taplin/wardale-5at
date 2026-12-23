from author_core import *
import sys
sys.path.insert(0,str(R/'tools/artwork124'))
from front_textures import donor_groups
uv,tri,labels=donor_groups()
groups={k:set(tuple(np.rint(q*1e6).astype(int)) for q in uv[np.unique(tri[labels[tri[:,0]]==k])]) for k in [7615,7923,8938,8800]}
inv=json.loads((OUT/'baseline.json').read_text())
for row in inv['renderers']:
    if '/fairing_valance/' not in row['path']:continue
    d=np.load(OUT/'geometry'/('%s.npz'%row['mesh_id']));v=d['vertices'];f=d['triangles'];u=d['uv0'][:,:2];result={}
    for k,us in groups.items():
        hit=np.array([tuple(np.rint(q*1e6).astype(int)) in us for q in u]);mask=np.all(hit[f],axis=1);used=np.unique(f[mask]);result[k]=dict(faces=int(mask.sum()),bounds=[v[used].min(0).tolist(),v[used].max(0).tolist()] if len(used) else [])
    print(row['path'],row['mesh_id'],json.dumps(result))

