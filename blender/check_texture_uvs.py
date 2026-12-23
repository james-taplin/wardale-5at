"""Audit exported UV channels and tangent bases before handing off a texture build."""
import bpy, bmesh, json, math, sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1]);report={'meshes':[],'errors':[]}
for ob in bpy.data.objects:
    if ob.type!='MESH' or not any(m and m.name.startswith('5AT_') for m in ob.data.materials):continue
    mesh=ob.data;uv=mesh.uv_layers.active
    row={'name':ob.name,'uv_channels':[u.name for u in mesh.uv_layers],'vertices':len(mesh.vertices),'triangles':sum(len(p.vertices)-2 for p in mesh.polygons)}
    if not uv:report['errors'].append(ob.name+': missing UV');continue
    if mesh.uv_layers[0]!=uv:report['errors'].append(ob.name+': first/export UV is not active atlas')
    bad=sum(not all(math.isfinite(v) and -.0001<=v<=1.0001 for v in d.uv) for d in uv.data)
    if bad:report['errors'].append(ob.name+': invalid/outside UV '+str(bad))
    # Export/Unity triangulate n-gons. Audit a temporary triangulated copy, never the authoring mesh.
    tri=mesh.copy();bm=bmesh.new();bm.from_mesh(tri);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(tri);bm.free()
    try:
        tri.calc_tangents(uvmap=uv.name)
        if any(not all(math.isfinite(v) for v in loop.tangent) for loop in tri.loops):report['errors'].append(ob.name+': nonfinite tangents')
    except Exception as e:report['errors'].append(ob.name+': tangent generation '+str(e))
    bpy.data.meshes.remove(tri)
    row['uv_loops']=len(uv.data);report['meshes'].append(row)
out=root/'renders/textured_current/uv_validation.json';out.write_text(json.dumps(report,indent=2))
print('UV_VALIDATION',len(report['meshes']),'meshes;',report['errors'])
if report['errors']:raise RuntimeError('UV validation failed')
