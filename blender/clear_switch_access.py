"""One-time cp18 canonical correction: switch strip clears seat and doorway."""
import bpy,json
from pathlib import Path
ob=bpy.data.objects['cab_fittings'];moved=[]
for v in ob.data.vertices:
    x,y,z=v.co
    if min(abs(x+1.275),abs(x+1.255))<.00001 and min(abs(y+3.810),abs(y+3.300))<.00001 and min(abs(z-2.250),abs(z-2.450))<.00001:
        moved.append(v)
if len(moved)!=8:raise RuntimeError('Expected original switch panel eight corners, got '+str(len(moved)))
for v in moved:v.co.y-=.300
names=['ctl_'+n for n in ('headlight_front','headlight_rear','cab_light','warning_buzzer','wipers','compressor')]
datafile=Path(bpy.data.filepath).parent/'controls.json';data=json.loads(datafile.read_text())
for name in names:
    control=bpy.data.objects[name];control.location.y-=.300
    record=next(c for c in data['controls'] if c['object']==name);record['pivot_mm'][1]-=300
datafile.write_text(json.dumps(data,indent=2));bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('SWITCH_ACCESS: panel -4110..-3600 mm; doorway ends -4130; seat starts -3560; six pivots moved equally.')
