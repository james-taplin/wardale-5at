from pathlib import Path
import json,numpy as np
R=Path(r'B:\GitHub repo\ccl_5AT');a=json.loads((R/'reference/cp128_ao/geometry-inventory.json').read_text());b=json.loads((R/'reference/cp129_polish/ao_clearance_v2/geometry-inventory.json').read_text())
# AO inventory covers normal receiver/occluder renderers, excluding fallback and damage states.
def costs(j,lod):
 rows=[r for r in j['renderers']if lod in r['lod_levels']];count=0;verts=0;mats=set()
 for r in rows:
  z=np.load(j['meshes'][str(r['mesh_id'])]['file']);count+=len(z['triangles']);verts+=len(z['vertices']);mats.update(r['materials'])
 return dict(renderers=len(rows),triangles=count,vertices=verts,materials=len(mats))
rows=[]
for lod in range(3):
 x=costs(a,lod);y=costs(b,lod);rows.append(dict(lod=lod,baseline=x,geometry_candidate=y,delta={k:y[k]-x[k]for k in x}))
report=dict(status='normal_AO_inventory_geometry_costs',rows=rows,scope='Normal active AO receiver/occluder renderer instances; not every transparent or excluded renderer. Vertices are submitted renderer instances before new AO seam duplication. Full serialized totals are in geometry-audit.json. No measured performance claim.')
(R/'build_out/polish129_geometry_clearance_v2/normal-lod-costs.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

