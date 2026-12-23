"""Unique UV atlases and baked surface maps, derived from the canonical model.
blender -b finish_v1/5AT_running_gear.blend -P texture_model.py -- <project root>
No geometry, object transforms or animation channels are changed.
"""
import bpy, sys, math, json, shutil, hashlib, numpy as np
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cab_paint_regions import interior_shell_faces
root=Path(sys.argv[sys.argv.index('--')+1]);out=root/'renders/textured_current'
out.mkdir(parents=True,exist_ok=True);tex=root/'textures';tex.mkdir(exist_ok=True)
(tex/'fitting_uv_stamp.json').unlink(missing_ok=True) # a fresh bake needs its reserved fitting cells filled once
source=Path(bpy.data.filepath);sc=bpy.context.scene;sc.frame_set(1050)
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=4
sc.render.threads_mode='FIXED';sc.render.threads=8
sc.render.bake.use_clear=True;sc.render.bake.margin=8
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='Standard'
PRESERVE={'glass','water','glow','lamp_lens','lamp_red'}
shell_inside=interior_shell_faces(bpy.data.objects['cab_shell'])
report={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'atlases':[],
        'cab_visible_shell_faces':sorted(shell_inside)}
def category(ob, material, polygon):
    if material.name in PRESERVE:return None
    names={c.name for c in ob.users_collection}
    parent=ob
    while parent.parent:parent=parent.parent
    if any(c.name=='tender' for c in parent.users_collection):return 'tender'
    if 'cab' not in names:return 'engine'
    # The shell contains both the weather-exposed skin and the interior liner.
    if ob.name=='cab_shell':return 'cab' if material.name=='cab_interior' or polygon.index in shell_inside else 'engine'
    # Doors and roof hatch have distinct inner faces: retain the dry interior
    # shader and independent cab paint there, even though the mesh animates as one.
    if ob.name in ('cab_door_L','cab_door_R'):
        side=1 if ob.name.endswith('_R') else -1
        return 'cab' if polygon.normal.x*side < -.5 else 'engine'
    if ob.name=='cab_rear_door':return 'cab' if polygon.normal.y > .5 else 'engine'
    if ob.name=='roof_hatch':return 'cab' if polygon.normal.z < -.4 else 'engine'
    if ob.name.startswith(('roof_hatch_hinges', 'wiper_')):return 'engine'
    return 'cab'
objects=[o for o in bpy.data.objects if o.type=='MESH' and not any(c.name in ('ground','proxies','lod1','lod_meshes') for c in o.users_collection) and not o.name.startswith('proxy_')]

def overlap_faces(mesh,size=4096):
    """Locate folded/projected face islands using interior texels, not shared edges."""
    mesh.calc_loop_triangles();occupied=np.zeros((size,size),dtype=np.int32);bad=set();hits=0
    for tri in mesh.loop_triangles:
        p=np.array([mesh.uv_layers.active.data[i].uv[:] for i in tri.loops])*size
        a=p[1]-p[0];b=p[2]-p[0];cross=a[0]*b[1]-a[1]*b[0]
        if abs(cross)<1e-10:continue
        if cross<0:p=p[[0,2,1]]
        lo=np.maximum(0,np.floor(p.min(axis=0)).astype(int));hi=np.minimum(size-1,np.ceil(p.max(axis=0)).astype(int))
        if np.any(hi<lo):continue
        x=np.arange(lo[0],hi[0]+1)[None,:]+.5;y=np.arange(lo[1],hi[1]+1)[:,None]+.5
        inside=np.ones((hi[1]-lo[1]+1,hi[0]-lo[0]+1),dtype=bool)
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            edge=b-a;inside&=(edge[0]*(y-a[1])-edge[1]*(x-a[0]))>.2*np.linalg.norm(edge)
        view=occupied[lo[1]:hi[1]+1,lo[0]:hi[0]+1];overlap=inside&(view>0)
        if overlap.any():
            bad.add(tri.polygon_index);bad.update(int(i)-1 for i in np.unique(view[overlap]));hits+=int(overlap.sum())
        view[inside]=tri.polygon_index+1
    return bad,hits

def separate_folded_faces(mesh,polygons):
    # A Smart Project island can fold around a non-convex model junction.
    # Give only those polygons their own planar island, retaining their density.
    uv=mesh.uv_layers.active.data
    for index in sorted(polygons):
        poly=mesh.polygons[index];normal=poly.normal.normalized()
        tangent=normal.cross(Vector((0,0,1)) if abs(normal.z)<.9 else Vector((0,1,0))).normalized()
        bitangent=normal.cross(tangent).normalized()
        points=[mesh.vertices[i].co for i in poly.vertices]
        flat=np.array([[v.dot(tangent),v.dot(bitangent)] for v in points])
        old=np.array([uv[i].uv[:] for i in poly.loop_indices])
        def area(p):return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]))*.5
        scale=math.sqrt(max(area(old),1e-12)/max(area(flat),1e-12))
        flat=(flat-flat.mean(axis=0))*scale+np.array([2+index*.001,2+index*.001])
        for li,p in zip(poly.loop_indices,flat):uv[li].uv=p

def surface_material(original):
    m=original.copy();m.name='Bake '+original.name;m.use_nodes=True
    nodes=m.node_tree.nodes;nodes.clear();links=m.node_tree.links
    output=nodes.new('ShaderNodeOutputMaterial');bs=nodes.new('ShaderNodeBsdfPrincipled')
    orig=original.node_tree.nodes.get('Principled BSDF') if original.use_nodes else None
    colour=tuple(original.diffuse_color)
    metallic=orig.inputs['Metallic'].default_value if orig else 0
    rough=orig.inputs['Roughness'].default_value if orig else .5
    bs.inputs['Metallic'].default_value=metallic
    geo=nodes.new('ShaderNodeNewGeometry');noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=70;noise.inputs['Detail'].default_value=2
    links.new(geo.outputs['Position'],noise.inputs['Vector'])
    variation=nodes.new('ShaderNodeMapRange');variation.inputs['From Min'].default_value=0;variation.inputs['From Max'].default_value=1
    variation.inputs['To Min'].default_value=.92 if metallic>.5 else .96
    variation.inputs['To Max'].default_value=1.02
    links.new(noise.outputs['Fac'],variation.inputs['Value'])
    base=nodes.new('ShaderNodeMixRGB');base.blend_type='MULTIPLY';base.inputs[0].default_value=1
    base.inputs[1].default_value=colour;links.new(variation.outputs['Result'],base.inputs[2])
    links.new(base.outputs['Color'],bs.inputs['Base Color'])
    roughness=nodes.new('ShaderNodeMapRange');roughness.inputs['To Min'].default_value=max(.08,rough-.045)
    roughness.inputs['To Max'].default_value=min(1,rough+.045);links.new(noise.outputs['Fac'],roughness.inputs['Value'])
    links.new(roughness.outputs['Result'],bs.inputs['Roughness'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00012 if metallic>.5 else .00006
    bump.inputs['Strength'].default_value=.20;links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    emit=nodes.new('ShaderNodeEmission');combined=nodes.new('ShaderNodeCombineColor');combined.mode='RGB'
    combined.inputs[0].default_value=metallic
    invert=nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1
    links.new(roughness.outputs['Result'],invert.inputs[1]);links.new(invert.outputs[0],combined.inputs[1])
    links.new(base.outputs['Color'],emit.inputs['Color']);links.new(emit.outputs[0],output.inputs['Surface'])
    target=nodes.new('ShaderNodeTexImage');nodes.active=target
    return m,output,bs,emit,base,combined,target

# Freeze assignments before replacing any material slot on mixed-region meshes.
assignments={o.name:[category(o,o.data.materials[p.material_index],p) for p in o.data.polygons] for o in objects}
atlases={}; layouts={}
for group,resolution in [('engine',4096),('tender',4096),('cab',4096)]:
    parts=[o for o in objects if group in assignments[o.name]]
    verts=[];faces=[];face_mats=[];materials=[];mapping=[]
    for ob in parts:
        split_vertices={}
        for polygon in ob.data.polygons:
            if assignments[ob.name][polygon.index]!=group:continue
            mat=ob.data.materials[polygon.material_index]
            if mat not in materials:materials.append(mat)
            face=[]
            for i in polygon.vertices:
                key=(i,polygon.material_index)
                if key not in split_vertices:
                    split_vertices[key]=len(verts);verts.append(ob.matrix_world@ob.data.vertices[i].co)
                face.append(split_vertices[key])
            mapping.append((ob,polygon.index));faces.append(face);face_mats.append(materials.index(mat))
    mesh=bpy.data.meshes.new('UV bake '+group);mesh.from_pydata(verts,[],faces);mesh.update()
    work=bpy.data.objects.new(mesh.name,mesh);sc.collection.objects.link(work)
    mats=[surface_material(m) for m in materials]
    for m in mats:mesh.materials.append(m[0])
    for poly,idx in zip(mesh.polygons,face_mats):poly.material_index=idx
    bpy.ops.object.select_all(action='DESELECT');work.select_set(True);bpy.context.view_layer.objects.active=work
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    # Split material boundaries above, then unwrap together to retain relative
    # surface area. Normalising every palette colour separately over-allocates
    # tiny metal details and starves the large panels a painter actually needs.
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.004,margin_method='FRACTION',area_weight=0,correct_aspect=True,scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    paint_panels={'boiler','fairing_valance','smoke_deflectors','cab_shell','cab_door_L','cab_door_R',
                  'cab_rear_door','roof_hatch','tender_body','cab_electrical_cabinet','cab_electrical_door'}
    for poly,(ob,_) in zip(mesh.polygons,mapping):
        if ob.name in paint_panels:
            for li in poly.loop_indices:mesh.uv_layers.active.data[li].uv*=2.5
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',scale=True,margin_method='FRACTION',margin=.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    # Top eighth is reserved for the final Unity-authored socket housings,
    # window seals and articulated coupling parts. The build assigns their
    # six faces individual cells, then fills those cells in the base maps.
    for item in mesh.uv_layers.active.data:item.uv.y*=.875
    for attempt in range(4):
        bad,hits=overlap_faces(mesh)
        print('UV_OVERLAP',group,attempt,len(bad),'faces',hits,'interior texels',flush=True)
        if not bad:break
        if attempt==3:raise RuntimeError('Unresolved UV overlap in '+group)
        for item in mesh.uv_layers.active.data:item.uv.y/=.875
        separate_folded_faces(mesh,bad)
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',scale=True,margin_method='FRACTION',margin=.004)
        bpy.ops.object.mode_set(mode='OBJECT')
        for item in mesh.uv_layers.active.data:item.uv.y*=.875
    # The merged mesh was constructed in deterministic polygon order. Copy only UVs back.
    layout=[]
    for merged_index,(ob,polygon_index) in enumerate(mapping):
        uv=ob.data.uv_layers.get('5AT_UV') or ob.data.uv_layers.new(name='5AT_UV')
        ob.data.uv_layers.active=uv
        local_poly=ob.data.polygons[polygon_index];merged_poly=mesh.polygons[merged_index]
        for dest,src in zip(local_poly.loop_indices,merged_poly.loop_indices):uv.data[dest].uv=mesh.uv_layers.active.data[src].uv
        layout.append({'object':ob.name,'material':ob.data.materials[local_poly.material_index].name,
                       'polygon':polygon_index,'uv':[[float(x) for x in uv.data[i].uv] for i in local_poly.loop_indices]})
    layouts[group]=layout
    images={}
    for mode in ('albedo','metallic','normal'):
        im=bpy.data.images.new('5AT_'+group+'_'+mode,width=resolution,height=resolution,alpha=True)
        im.colorspace_settings.name='sRGB' if mode=='albedo' else 'Non-Color'
        for m,output,bs,emit,base,combined,target in mats:
            links=m.node_tree.links;target.image=im;m.node_tree.nodes.active=target
            if mode=='normal':links.new(bs.outputs[0],output.inputs['Surface'])
            else:
                links.new(base.outputs[0] if mode=='albedo' else combined.outputs[0],emit.inputs['Color'])
                links.new(emit.outputs[0],output.inputs['Surface'])
        print('BAKE_START',group,mode,resolution,flush=True)
        bpy.ops.object.bake(type='NORMAL' if mode=='normal' else 'EMIT')
        if mode=='metallic':
            # Unity Standard stores metallic in R, smoothness in A (linear data).
            pixels=np.empty(resolution*resolution*4,dtype=np.float32);im.pixels.foreach_get(pixels)
            pixels=pixels.reshape(-1,4);pixels[:,3]=pixels[:,1];pixels[:,1:3]=0
            im.pixels.foreach_set(pixels.ravel());im.update()
        im.filepath_raw=str(tex/(im.name+'.png'));im.file_format='PNG';im.save();images[mode]=im
        print('BAKE_DONE',group,mode,flush=True)
    atlas=bpy.data.materials.new('5AT_'+group+'_surface');atlas.use_nodes=True
    bs=atlas.node_tree.nodes.get('Principled BSDF');links=atlas.node_tree.links
    for mode,im in images.items():
        node=atlas.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
        if mode=='albedo':links.new(node.outputs['Color'],bs.inputs['Base Color'])
        elif mode=='metallic':
            split=atlas.node_tree.nodes.new('ShaderNodeSeparateColor');links.new(node.outputs['Color'],split.inputs[0]);links.new(split.outputs[0],bs.inputs['Metallic'])
            inv=atlas.node_tree.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;links.new(node.outputs['Alpha'],inv.inputs[1]);links.new(inv.outputs[0],bs.inputs['Roughness'])
        else:
            normal=atlas.node_tree.nodes.new('ShaderNodeNormalMap');links.new(node.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    atlases[group]=atlas
    report['atlases'].append(dict(name=group,resolution=resolution,parts=len(parts),faces=len(mapping),maps=[im.filepath_raw for im in images.values()]))
    bpy.data.objects.remove(work,do_unlink=True);bpy.data.meshes.remove(mesh)
    for m in mats:bpy.data.materials.remove(m[0])
for ob in objects:
    old=list(ob.data.materials);new=[];ids=[]
    for poly,group in zip(ob.data.polygons,assignments[ob.name]):
        material=atlases[group] if group else old[poly.material_index]
        if material not in new:new.append(material)
        ids.append(new.index(material))
    ob.data.materials.clear()
    for material in new:ob.data.materials.append(material)
    for poly,idx in zip(ob.data.polygons,ids):poly.material_index=idx
(out/'paint_layout.json').write_text(json.dumps(layouts,separators=(',',':')))
for filename in ('controls.json','tender.json'):shutil.copy2(source.parent/filename,out/filename)
(out/'texture_report.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'5AT_running_gear.blend'))
print('TEXTURE_REPORT',json.dumps(report),flush=True)
