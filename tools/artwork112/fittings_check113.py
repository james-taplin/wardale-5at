"""Independent actual exported-triangle clearance check, Blender offline only."""
from pathlib import Path
import json,numpy as np,argparse
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];parser=argparse.ArgumentParser();parser.add_argument('--reference',default='cp113_fittings');parser.add_argument('--package',default='artwork113_fittings');args=parser.parse_args(__import__('sys').argv[__import__('sys').argv.index('--')+1:]if'--'in __import__('sys').argv else[]);P=R/'reference'/args.reference
receipt=json.loads((R/'build_out'/args.package/'fittings-receipt.json').read_text());results=[]
for row in receipt['rows']:
 lod=row['lod'];trees=[]
 for kind in ['casing','boiler']:
  d=np.load(P/(kind+'_LOD'+str(lod)+'.npz'));trees.append(BVHTree.FromPolygons([Vector(p)for p in d['vertices']],d['triangles'].tolist(),all_triangles=True))
 d=np.load(P/('hardware_LOD'+str(lod)+'.npz'));v=d['vertices'];tri=d['triangles']
 for feature in row['features']:
  if not(feature['name'].startswith('service cover ')and'fasteners'not in feature['name']or feature['name'].startswith('saddle plate ')or feature['name'].startswith('retaining strap ')):continue
  faces=tri[feature['first']:feature['first']+feature['count']];gaps=[]
  for face in faces:
   p=v[face]
   for weights in [(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)]:
    point=np.asarray(weights)@p;heights=[]
    for tree in trees:
     hit,n,index,dist=tree.ray_cast(Vector((float(point[0]),6.,float(point[2]))),Vector((0,-1,0)),5.)
     if hit is not None:heights.append(hit.y)
    assert heights,('Receiver missed',lod,feature['name']);gaps.append(float(point[1]-max(heights)))
  result=dict(lod=lod,feature=feature['name'],triangles=len(faces),samples=len(gaps),min_vertical_clearance_mm=min(gaps)*1000,max_vertical_clearance_mm=max(gaps)*1000,buried_samples=sum(g<-.0001 for g in gaps));results.append(result)
  print(json.dumps(result),flush=True)
failed=[r for r in results if r['buried_samples']];report=dict(status='failed'if failed else'exported_cover_and_plate_clearance_samples_pass',scope='All three LODs, both sides, real exported triangles,10 samples per triangle; not proof over every continuous point or game weather/VR/performance',rows=results)
(P/'clearance-review.json').write_text(json.dumps(report,indent=2)+'\n');assert not failed,'Visible fitting faces still intersect receiver'
