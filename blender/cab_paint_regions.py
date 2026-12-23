"""Identify cab-facing shell polygons without changing their geometry or colours."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def interior_shell_faces(ob):
    vertices=[ob.matrix_world@v.co for v in ob.data.vertices]
    tree=BVHTree.FromPolygons(vertices,[p.vertices[:] for p in ob.data.polygons],all_triangles=False)
    # Eye/upper-torso points within the clear cab volume, above wheel covers.
    views=[Vector((x,y,z)) for x in (-.9,0,.9) for y in (-4.65,-3.9,-3.1) for z in (2.4,3.0)]
    result=set()
    for poly in ob.data.polygons:
        centre=ob.matrix_world@poly.center
        normal=(ob.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
        for view in views:
            delta=centre-view;distance=delta.length
            if distance<1e-6 or normal.dot(-delta/distance)<.1:continue
            _,_,index,hit=tree.ray_cast(view,delta.normalized(),distance+.002)
            if index==poly.index and abs(hit-distance)<.002:
                result.add(poly.index);break
    return result
