import bpy,json,math,sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
ob=bpy.data.objects['reach_rod']
rows=[]
for frame in range(1000,1101,2):
    bpy.context.scene.frame_set(frame)
    rows.append(dict(frame=frame,angle=math.degrees(ob.rotation_euler.x),position=list(ob.location)))
(root/'export/reach_rod_pose.json').write_text(json.dumps(dict(poses=rows),indent=2))
print('REACH_ROD',rows[0],rows[25],rows[-1])
