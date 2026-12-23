"""Author conforming front glazing; native DM3 material/UV contract only.

Does not copy a native mesh. Our aperture/shoulder geometry defines the glass;
UV coefficients describe the existing grabbed material's coordinate contract.
Run in Blender offline, no final pack or game modification.
"""
from pathlib import Path
import sys,json,math,numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/artwork106'));import front_loft as loft
P=R/'reference/cp116_flush_lenses';P.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);base=loft.generate(0);v=np.array([[p[k]for k in 'xyz']for p in base['positions']]);n=np.array([[p[k]for k in 'xyz']for p in base['normals']]);tri=np.array(base['triangles']).reshape(-1,3);tree=BVHTree.FromPolygons([Vector(p)for p in v],tri.tolist(),all_triangles=True)
mounts=json.loads((R/'reference/cp106_artwork/geometry_v11_final_optics/geometry-manifest.json').read_text())['lamp_mounts'];contract=np.load(R/'reference/cp114_front/native-lens-contract.npz');coef=contract['uv_coeff'];stock=contract['vertices'];center=(stock.min(0)+stock.max(0))/2;radius=(stock.max(0)[0]-stock.min(0)[0])/2
out=[]
for mount in mounts:
 if '_red_'in mount['name']:continue
 c=np.array([mount['surface_centre'][k]for k in 'xyz']);axis=np.array([mount['outward_normal'][k]for k in 'xyz']);u=np.array([mount['horizontal_axis'][k]for k in 'xyz']);w=np.array([mount['vertical_axis'][k]for k in 'xyz']);r=mount['aperture_diameter']['x']/2;around=64 if r>.1 else 32;rings=8 if r>.1 else 4;vv=[];nn=[];uv=[];ff=[]
 def sample(x,y):
  point=c+(u*x+w*y)*r;hit,normal,index,distance=tree.ray_cast(Vector(point+axis*.3),Vector(-axis),.8);assert hit is not None,(mount['name'],x,y)
  face=tri[index];a,b,d=v[face];ab=np.linalg.lstsq(np.stack([b-a,d-a],axis=1),np.array(hit)-a,rcond=None)[0];weights=np.array([1-ab.sum(),*ab]);smooth=weights@n[face];smooth/=np.linalg.norm(smooth);vv.append((np.array(hit)+smooth*.0004).tolist());nn.append(smooth.tolist());uv.append((np.array([center[0]+x*radius,center[1]+y*radius,1.])@coef).tolist())
 sample(0,0)
 for j in range(1,rings+1):
  for i in range(around):
   a=i*2*math.pi/around;sample(j/rings*math.cos(a),j/rings*math.sin(a))
 for i in range(around):ff.append([0,1+i,1+(i+1)%around])
 for j in range(rings-1):
  for i in range(around):
   a=1+j*around+i;b=1+j*around+(i+1)%around;d=a+around;e=b+around;ff.extend([[a,d,e],[a,e,b]])
 out.append(dict(name=mount['name'],positions=vv,normals=nn,uv0=uv,triangles=ff,nominal_surface_offset_mm=.4))
(P/'glass-world.json').write_text(json.dumps(dict(scope='Author-owned conforming front glass, grabbed DM3 materials, no native geometry copied',meshes=out),separators=(',',':')));print(json.dumps([dict(name=x['name'],vertices=len(x['positions']),triangles=len(x['triangles']))for x in out]))
