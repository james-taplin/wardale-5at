"""Export evaluated control axes for Unity; inspect the blend without saving it."""
import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector

root = Path(sys.argv[sys.argv.index('--') + 1])
bpy.context.scene.frame_set(1050)
items = []
for filename in ('controls.json', 'tender.json'):
    data = json.loads((Path(bpy.data.filepath).parent / filename).read_text())
    for group in ('controls', 'indicators', 'animated'):
        for entry in data.get(group, []):
            for record in (entry, entry.get('proxy')):
                if not record or record.get('object') not in bpy.data.objects:
                    continue
                ob = bpy.data.objects[record['object']]
                a = record.get('axis', '').replace('scale', '')
                if a not in ('X', 'Y', 'Z'):
                    continue
                axis = ob.matrix_world.to_3x3() @ Vector(tuple(float(a == c) for c in 'XYZ'))
                axis.normalize()
                p = ob.matrix_world.translation
                if record is entry.get('proxy'):
                    # These generated helper meshes have baked coordinates and an origin at zero.
                    # The authored pivot is explicitly recorded in the metadata.
                    p = Vector(record['pivot_mm']) / 1000.0
                # Swapping Y/Z changes handedness: negate the axis for equal signed rotation.
                items.append(dict(name=ob.name, parent=ob.parent.name if ob.parent else '', position=[p.x, p.z, p.y],
                                  linearAxis=[axis.x, axis.z, axis.y],
                                  axis=[-axis.x, -axis.z, -axis.y]))
(root / 'export/control_frames.json').write_text(json.dumps(dict(frames=items), indent=2))
print('CONTROL_FRAMES', len(items))
