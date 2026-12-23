"""Deterministic two-aperture cheek topology; no UV or texture generation.

The shared split is an internal triangulation seam, welded on both sides.
Each aperture remains a true boundary. Uniform annular rows avoid the old
coarse cheek deformation and give controllable density at each visual LOD.
"""
from pathlib import Path
import json, math
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reference/cp106_artwork/lamp_topology.json'
RX, RY, SPLIT = .390, .370, -.150


def clip(poly, right):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = (a[0]-SPLIT)*(1 if right else -1), (b[0]-SPLIT)*(1 if right else -1)
        ia, ib = da >= -1e-12, db >= -1e-12
        if ia: result.append(a)
        if ia != ib:
            t = da/(da-db)
            result.append((SPLIT, a[1] + t*(b[1]-a[1])))
    # The exact shared line gets the same subdivisions in both domains.
    dense = []
    for a, b in zip(result, result[1:] + result[:1]):
        dense.append(a)
        if abs(a[0]-SPLIT)<1e-10 and abs(b[0]-SPLIT)<1e-10:
            for j in range(1,17):
                t=j/17
                dense.append((SPLIT, a[1]*(1-t)+b[1]*t))
    return dense


def generate(level):
    segments, rows = [(96,8),(64,5),(40,3)][level]
    poly = [(RX*math.cos(i*2*math.pi/segments), RY*math.sin(i*2*math.pi/segments)) for i in range(segments)]
    points, faces, lookup = [], [], {}
    apertures=[]
    def add(p):
        key=tuple(round(v,7) for v in p)
        if key not in lookup:
            lookup[key]=len(points); points.append(tuple(float(v) for v in key))
        return lookup[key]
    for right, cx, cy, hx, hy in [(True,.040,0,.143,.143*.82),(False,-.245,-.015,.050,.050)]:
        outer=clip(poly,right); count=len(outer); rings=[]
        for j in range(rows+1):
            t=j/rows; ring=[]
            for u,v in outer:
                dx,dy=u-cx,v-cy
                scale=1/math.sqrt((dx/hx)**2+(dy/hy)**2)
                inner=(cx+dx*scale,cy+dy*scale)
                ring.append(add((inner[0]*(1-t)+u*t,inner[1]*(1-t)+v*t)))
            rings.append(ring)
        apertures.append(rings[0])
        for j in range(rows):
            for i in range(count):
                a,b,c,d=rings[j][i],rings[j+1][i],rings[j+1][(i+1)%count],rings[j][(i+1)%count]
                faces.extend([(a,b,c),(a,c,d)])
    p=np.asarray(points); f=np.asarray(faces)
    a,b=p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]
    area=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    assert np.min(area)>1e-10, (level,np.min(area))
    edges={}
    for a,b,c in faces:
        for edge in [(a,b),(b,c),(c,a)]:
            key=tuple(sorted(edge)); edges[key]=edges.get(key,0)+1
    assert max(edges.values())==2
    boundaries=[e for e,n in edges.items() if n==1]
    hole_edges={tuple(sorted((loop[i],loop[(i+1)%len(loop)]))) for loop in apertures for i in range(len(loop))}
    outer_edges=[e for e in boundaries if e not in hole_edges]
    assert len(boundaries)==len(hole_edges)+len(outer_edges)
    assert all(abs((p[a,0]/RX)**2+(p[a,1]/RY)**2-1)<.012 and abs((p[b,0]/RX)**2+(p[b,1]/RY)**2-1)<.012 for a,b in outer_edges), [(p[a].tolist(),p[b].tolist()) for a,b in outer_edges if abs((p[a,0]/RX)**2+(p[a,1]/RY)**2-1)>=.012]
    return dict(lod=level,points=[dict(x=u,y=v) for u,v in points],triangles=f.reshape(-1).tolist(),
                aperture_loops=apertures,outer_edges=[list(e) for e in outer_edges],
                boundary_edges=[dict(items=list(e)) for e in boundaries],
                checks=dict(surface_triangles=len(faces),welded_vertices=len(points),max_edge_owners=2,positive_winding=True))


if __name__=='__main__':
    levels=[generate(i) for i in range(3)]
    OUT.write_text(json.dumps(dict(rx=RX,ry=RY,split=SPLIT,levels=levels),indent=2),encoding='utf-8')
    print(OUT)
    print([x['checks'] for x in levels])
