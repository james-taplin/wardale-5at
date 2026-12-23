"""Fit instrument artwork to the derived textured model; preserve moving parents."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);layout=json.loads((root/'textures/instrument_layout.json').read_text())
for ob in list(bpy.data.objects):
    if ob.type=='MESH' and (ob.name.startswith(('dial_','label_')) or ob.name in ('cab_instrument_art','cabinet_door_art')):
        bpy.data.objects.remove(ob,do_unlink=True)
mat=bpy.data.materials.get('5AT_instruments') or bpy.data.materials.new('5AT_instruments');mat.use_nodes=True
image=bpy.data.images.load(str(root/'textures/5AT_instruments.png'))
node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=image
mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.65
coll=bpy.data.collections['cab']
def plate(name,centre,right,up,width,height,rect,circle=False,parent=None):
    centre=Vector(centre);right=Vector(right);up=Vector(up)
    points=[(math.cos(2*math.pi*i/48)*.5,math.sin(2*math.pi*i/48)*.5) for i in range(48)] if circle else [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
    verts=[centre+right*(u*width)+up*(v*height) for u,v in points]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],[tuple(range(len(verts)))]);mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='5AT_UV');x,y,w,h=rect;size=layout['size']
    for loop in mesh.loops:
        u,v=points[loop.vertex_index];uv.data[loop.index].uv=((x+(u+.5)*w)/size,1-(y+(.5-v)*h)/size)
    ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob)
    if parent:ob.parent=parent
    return ob
gauges=[('boiler_pressure',0,3.130,.175),('steam_chest',-.300,3.200,.105),('speedometer',-.650,3.100,.120),
        ('brake_duplex',-.650,2.720,.105),('brake_cylinder',-.650,2.440,.085),('oil_level',.260,3.200,.090),('steam_temp',.700,3.200,.080)]
for name,x,z,r in gauges:
    plate('dial_'+name,(x,-2.7935,z),(1,0,0),(0,0,1),r*1.78,r*1.78,layout['gauges'][name],True)
# The cabinet is viewed from the opposite side; artwork and needle both use that view.
door=bpy.data.objects['cab_electrical_door']
plate('dial_battery_volts',(.460,.0164,2.440),(-1,0,0),(0,0,1),.103,.103,layout['gauges']['battery_volts'],True,door)
bpy.data.objects['needle_battery_volts'].rotation_euler.y=math.radians(60)
for name,x,z in [('OIL FEED',.430,1.900),('ATOMISER',.700,1.900),('IGNITION',.215,1.900),('FEED PUMP',.650,2.580),('BLOWER',.470,2.940),('GENERATOR',.260,3.650),('LUBRICATOR',0,3.650)]:
    plate('label_'+name,(x,-2.747,z),(1,0,0),(0,0,1),.155,.035,layout['labels'][name])
plate('label_brake_cutout',(-.380,-3.011,1.910),(1,0,0),(0,0,1),.130,.026,layout['labels']['BRAKE CUTOUT'])
for i,name in enumerate(['R-OFF-F','CAB','BUZZER','WIPERS','AIR']):
    plate('label_switch_'+name,(-1.253,-4.060+i*.080,2.405),(0,1,0),(0,0,1),.074,.023,layout['labels'][name])
plate('label_electrical_services',(.310,.004,2.205),(-1,0,0),(0,0,1),.360,.042,layout['labels']['ELECTRICAL SERVICES'],parent=door)
plate('label_aux_system',(-.985,-4.962,3.040),(-1,0,0),(0,0,1),.325,.035,layout['labels']['72 V AUXILIARY SYSTEM'])
plate('label_main',(-.680,-4.940,2.740),(-1,0,0),(0,0,1),.120,.030,layout['labels']['MAIN'])
for i,name in enumerate(['LIGHTS','AUX','BUZZ']):
    plate('label_fuse_'+name,(-1.130+.046*i,-4.909,2.923),(-1,0,0),(0,0,1),.042,.014,layout['labels'][name])
# One render mesh per motion parent: the static cab artwork and moving door
# artwork share the same atlas but must not be welded across the door hinge.
for parent,name in ((None,'cab_instrument_art'),(door,'cabinet_door_art')):
    parts=[o for o in list(coll.objects) if o.type=='MESH' and o.parent==parent and o.name.startswith(('dial_','label_'))]
    bpy.ops.object.select_all(action='DESELECT')
    for ob in parts:ob.select_set(True)
    bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();bpy.context.object.name=name
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('INSTRUMENT_GEOMETRY 8 dials; 19 label plates combined into 2 render meshes; no new controls or colliders')

