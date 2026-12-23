from pathlib import Path
import sys,json,collections
import numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';sys.path.insert(0,str(Path('C:/Users/USER/Desktop/Derail Valley Mods/Class25NC/reports/ao_082/bake')))
from uv_authoring import overlaps
d=json.loads((P/'geometry-inventory.json').read_text());m=json.loads((P/'material-uv-inventory.json').read_text());mats={x['id']:x for x in m['materials']};out=[]
for atlas in ['5AT_engine_surface','5AT_cab_surface','5AT_tender_surface']:
 uv=[];owners=[];groups=[];uvless=[];count=0
 for r in d['renderers']:
  if r['lod']!=0:continue
  z=np.load(d['meshes'][str(r['mesh_id'])]['file']);eligible=np.repeat([mats[i]['name']==atlas for i in r['materials']],z['counts']);tri=z['triangles'][eligible]
  if not len(tri):continue
  count+=len(tri)
  if len(z['uv0'])!=len(z['vertices']):uvless.append(r['path']);continue
  uv.extend(z['uv0'][tri]);owners.extend([r['path']]*len(tri));groups.extend([r['rigid_group']]*len(tri))
 pairs=overlaps(np.asarray(uv));cross=[(int(a),int(b)) for a,b in pairs if groups[a]!=groups[b]]
 row=dict(atlas=atlas,triangles=count,uv_intersection_pairs=len(pairs),different_motion_context_pairs=len(cross),uvless=uvless,examples=[(owners[a],owners[b]) for a,b in cross[:12]],note='Strict positive-area triangle SAT; shared edges excluded. Intersection alone does not prove different AO, but equivalence is unproved. No AO sharing accepted on this evidence.')
 out.append(row);print(atlas,len(pairs),'different groups',len(cross),flush=True)
(P/'uv0-global-gap.json').write_text(json.dumps(out,indent=2))
