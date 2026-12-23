"""Sample geometry at steering/relative-yaw poses; does not save the blend."""
import bpy, bmesh, json, os
from math import radians
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

def tree(ob):
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.verts.ensure_lookup_table()
    verts=[v.co.copy() for v in bm.verts]
    faces=[tuple(v.index for v in f.verts) for f in bm.faces]
    centres=[sum((verts[i] for i in f),Vector())/len(f) for f in faces]
    result=BVHTree.FromPolygons(verts,faces); bm.free()
    return result,centres

bpy.context.scene.frame_set(0)
report=[]
parts=[o for o in bpy.data.objects if o.name.startswith(('leading_bogie_','bogie_wheelset_'))]
fixed=[bpy.data.objects[n] for n in ('fairing_valance','boiler','chassis_L','chassis_R','cab_shell')]
fixed_trees={o.name:tree(o) for o in fixed}
rest={o.name:o.matrix_world.copy() for o in parts}
pivot=Vector((0,4.763,0))
for deg in (-8,-6,-4,-2,0,2,4,6,8):
    tr=Matrix.Translation(pivot)@Matrix.Rotation(radians(deg),4,'Z')@Matrix.Translation(-pivot)
    hits=[]
    for ob in parts:
        ob.matrix_world=tr@rest[ob.name]
        t,c=tree(ob)
        for name,(other,fc) in fixed_trees.items():
            contacts=t.overlap(other)
            # The centre casting's kingpin intentionally seats in the chassis.
            unexpected=[i for i,j in contacts if not (ob.name=='leading_bogie_centre' and abs(c[i].y-4.763)<.3)]
            if unexpected: hits.append((ob.name,name,len(unexpected)))
            if unexpected and deg in (0,8):
                print('CONTACT SAMPLE',deg,ob.name,name,[(tuple(round(a,3) for a in c[i]),tuple(round(a,3) for a in fc[j])) for i,j in contacts[:4]])
    report.append(dict(kind='leading_bogie',yaw=deg,contacts=hits))
for ob in parts: ob.matrix_world=rest[ob.name]

tender=bpy.data.objects['tender_body']; original=tender.matrix_world.copy()
cab=tree(bpy.data.objects['cab_shell'])[0]; pivot=Vector((0,-5.116,0))
for deg in (-8,-6,-4,-2,0,2,4,6,8):
    tender.matrix_world=Matrix.Translation(pivot)@Matrix.Rotation(radians(deg),4,'Z')@Matrix.Translation(-pivot)@original
    t,c=tree(tender)
    contacts=[i for i,j in t.overlap(cab) if abs(c[i].x)>.45]
    if contacts and deg in (-6,6,8): print('TENDER SAMPLE',deg,[tuple(round(a,3) for a in c[i]) for i in contacts[:6]])
    report.append(dict(kind='cab_tender_body',yaw=deg,contacts=len(contacts)))
tender.matrix_world=original
path=os.path.join(os.path.dirname(bpy.data.filepath),'articulation_checks.json')
with open(path,'w') as f: json.dump(report,f,indent=2)
for row in report: print(row)
if any(r['contacts'] for r in report): print('REVIEW ARTICULATION CONTACTS')
else: print('PASS all sampled articulation poses')
