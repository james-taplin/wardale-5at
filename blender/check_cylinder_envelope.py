"""Read-only clearance diagnosis against the specified 450 mm cylinder bore."""
import bpy,sys,os,math,json
from mathutils import Matrix,Vector
sys.path.insert(0,os.path.dirname(__file__))
import kin
from geo import axis_matrix
bpy.context.scene.frame_set(0)
ob=bpy.data.objects['bogie_wheelset_2']
base=ob.matrix_world.copy()
pivot=Vector((0,4.763,0))
inverse=axis_matrix(0,940,kin.G['alpha']).inverted()
report=[]
for yaw in (0,2,4,6,8):
    pose=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(-pivot)@base
    coords=[inverse@(pose@v.co*1000) for v in ob.data.vertices]
    points=[v for v in coords if 3830+kin.G['cylinder_offset']<v.y<4905+kin.G['cylinder_offset'] and v.x>0]
    closest=min(points,key=lambda v: math.hypot(v.x-1000,v.z))
    radius=math.hypot(closest.x-1000,closest.z)
    report.append(dict(yaw=yaw,min_radius_mm=radius,clearance_to_bore_mm=radius-225,at_mm=list(closest)))
print(json.dumps(report,indent=2))
