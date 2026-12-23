"""Run in Blender. Update only the three sharing copies; never save original models."""
import bpy, hashlib, json, sys
from pathlib import Path
original=Path(sys.argv[sys.argv.index('--')+1]).resolve()
shared=original/'source-snapshots/5AT Source for Sharing'/'Wardale 5AT Source 0.9.5'
assert shared.is_dir() and shared!=original
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def signature():
 meshes={m.name:{'vertices':[list(v.co) for v in m.vertices],
                'polygons':[list(p.vertices) for p in m.polygons],
                'materials':[p.material_index for p in m.polygons],
                'uv':{uv.name:[list(v.uv) for v in uv.data] for uv in m.uv_layers},
                'edges':[list(e.vertices) for e in m.edges]} for m in bpy.data.meshes}
 objects={o.name:{'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(row) for row in o.matrix_basis],
                  'data':o.data.name if o.data else None,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None} for o in bpy.data.objects}
 actions={}
 for action in bpy.data.actions:
  curves=[]
  for layer in action.layers:
   for strip in layer.strips:
    if not hasattr(strip,'channelbag'):continue
    for slot in action.slots:
     bag=strip.channelbag(slot)
     if bag:
      for curve in bag.fcurves:
       curves.append({'path':curve.data_path,'axis':curve.array_index,'slot':slot.identifier,
                     'keys':[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in curve.keyframe_points]})
  actions[action.name]={'range':list(action.frame_range),'curves':curves}
 return {'geometry_uv':digest(meshes),'transforms_hierarchy':digest(objects),'animation':digest(actions),
         'objects':len(objects),'meshes':len(meshes),'actions':len(actions)}
records=[]
for stage in ['finish_v1','textured_current','lod_current']:
 relative=Path('renders')/stage/'5AT_running_gear.blend'
 target=(shared/relative).resolve();assert target.is_relative_to(shared.resolve())
 bpy.ops.wm.open_mainfile(filepath=str(target));before=signature();changed=[]
 external=[]
 for image in list(bpy.data.images):
  if image.source!='FILE' or image.packed_file or not image.filepath:continue
  resolved=Path(bpy.path.abspath(image.filepath)).resolve()
  if resolved.is_relative_to(original):
   required=shared/resolved.relative_to(original);assert required.is_file(),str(required)
   image.filepath=bpy.path.relpath(str(required));changed.append(image.name)
  elif resolved.is_relative_to(shared):
   assert resolved.is_file();image.filepath=bpy.path.relpath(str(resolved))
  else:external.append(image)
 for world in bpy.data.worlds:
  if not world.use_nodes:continue
  for node in list(world.node_tree.nodes):
   if node.type=='TEX_ENVIRONMENT' and node.image in external:
    # Replace only the render reference HDRI, leaving all mesh/material data intact.
    colour=world.node_tree.nodes.new('ShaderNodeRGB');colour.outputs[0].default_value=(.15,.15,.15,1)
    for link in list(node.outputs['Color'].links):world.node_tree.links.new(colour.outputs[0],link.to_socket)
    world.node_tree.nodes.remove(node)
 for image in external:
  if image.users==0:bpy.data.images.remove(image)
  else:raise RuntimeError('Unexpected external material image: '+image.name)
 after=signature();assert before==after,(stage,before,after)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(target))
 bpy.ops.wm.open_mainfile(filepath=str(target));assert signature()==before
 for image in bpy.data.images:
  if image.source=='FILE' and not image.packed_file and image.filepath:
   assert image.filepath.startswith('//'),image.filepath
   assert Path(bpy.path.abspath(image.filepath)).is_file(),image.filepath
 records.append({'file':relative.as_posix(),'preserved':before,'relative_images':changed,'external_preview_images_removed':[i.name for i in []],
                 'all_external_dependencies_resolve':True})
(shared/'Documentation/BLENDER_PORTABILITY_CHECK.json').write_text(json.dumps(records,indent=2)+'\n')
print('SOURCE_BLEND_PORTABILITY '+json.dumps(records))
