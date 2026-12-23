"""4K interior-pixel overlap audit. Shared edges are excluded by 0.2 px.
This raster check cannot detect overlaps smaller than a texel; it is not an
exact continuous-domain proof. Finite/range/tangent checks are separate.
"""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];SIZE=4096
triangles=json.loads((ROOT/'renders/textured_current/paint_triangles.json').read_text())
for f in json.loads((ROOT/'build_out/test19_paint_uv/fitting_uv_layout.json').read_text())['faces']:
    p=[[v['x'],v['y']] for v in f['uv']]
    for inds in ((0,1,2),(0,2,3)):triangles[f['group']].append({'object':f['part'],'uv':[p[i] for i in inds]})
report={'resolution':SIZE,'edge_exclusion_px':.2,'method':'Interior texel overlap; subtexel overlaps are below detection','atlases':[]}
for group,tris in triangles.items():
    occupied=np.zeros((SIZE,SIZE),dtype=np.int32);bad=[];count=0
    for i,tri in enumerate(tris):
        p=np.array(tri['uv'])*SIZE
        cross=np.cross(p[1]-p[0],p[2]-p[0]).item()
        if abs(cross)<1e-10:continue
        if cross<0:p=p[[0,2,1]]
        lo=np.maximum(0,np.floor(p.min(axis=0)).astype(int));hi=np.minimum(SIZE-1,np.ceil(p.max(axis=0)).astype(int))
        if np.any(hi<lo):continue
        x=np.arange(lo[0],hi[0]+1)[None,:]+.5;y=np.arange(lo[1],hi[1]+1)[:,None]+.5
        inside=np.ones((hi[1]-lo[1]+1,hi[0]-lo[0]+1),dtype=bool)
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            edge=b-a;inside&=(edge[0]*(y-a[1])-edge[1]*(x-a[0]))>.2*np.linalg.norm(edge)
        view=occupied[lo[1]:hi[1]+1,lo[0]:hi[0]+1];overlap=inside&(view>0)
        n=int(overlap.sum());count+=n
        if n and len(bad)<30:bad.append({'part':tri['object'],'other_part':tris[int(view[overlap][0])-1]['object'],'pixels':n})
        view[inside]=i+1
    row={'atlas':group,'triangles':len(tris),'painted_interior_texels':int((occupied>0).sum()),'overlap_texels':count,'examples':bad}
    report['atlases'].append(row);print(row,flush=True)
report['passed']=all(r['overlap_texels']==0 for r in report['atlases'])
(ROOT/'renders/textured_current/paint_overlap_audit.json').write_text(json.dumps(report,indent=2))
sys.exit(not report['passed'])
