"""Offline bevel of control visuals only; existing UV layers interpolate unchanged."""
import bpy,bmesh,json,sys,math
from pathlib import Path
src,dst=map(Path,sys.argv[sys.argv.index('--')+1:]);data=json.loads(src.read_text());result={}
for key,d in data.items():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 s=d['scale'];a=d['attrs'];verts=[[p[k]*s[k]for k in range(3)]for p in a['0']];faces=[];mats=[]
 for n,part in enumerate(d['parts']):
  faces.extend(part);mats.extend([n]*len(part))
 me=bpy.data.meshes.new(key);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(key,me);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
 for p,m in zip(me.polygons,mats):p.material_index=m;p.use_smooth=True
 uvkeys=[k for k in a if 4<=int(k)<=11]
 for k in uvkeys:
  layer=me.uv_layers.new(name='native'+k)
  for p in me.polygons:
   for loop in p.loop_indices:layer.data[loop].uv=a[k][me.loops[loop].vertex_index][:2]
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7);bm.to_mesh(me);bm.free();me.update()
 # One millimetre eased casting edges; angle threshold also rounds coarse rims.
 bevel=ob.modifiers.new('Cab visual edge easing','BEVEL');bevel.width=.0015;bevel.segments=3;bevel.limit_method='ANGLE';bevel.angle_limit=math.radians(13);bevel.use_clamp_overlap=True;bevel.harden_normals=True
 norm=ob.modifiers.new('Area weighted casting normals','WEIGHTED_NORMAL');norm.keep_sharp=True;norm.weight=50
 deps=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(deps);out=ev.to_mesh(preserve_all_data_layers=True,depsgraph=deps);out.calc_loop_triangles()
 try:out.calc_tangents(uvmap='native4')
 except Exception:pass
 attrs={k:[]for k in a};parts=[[]for p in d['parts']];idx=0
 for tr in out.loop_triangles:
  face=[]
  for li in tr.loops:
   l=out.loops[li];v=out.vertices[l.vertex_index];attrs['0'].append([v.co[k]/s[k]for k in range(3)])
   nn=[l.normal[k]*s[k]for k in range(3)];ln=math.sqrt(sum(x*x for x in nn));attrs['1'].append([x/ln for x in nn])
   if '2'in attrs:
    tangent=[l.tangent[k]/s[k]for k in range(3)];ln=math.sqrt(sum(x*x for x in tangent))or 1;attrs['2'].append([x/ln for x in tangent]+[l.bitangent_sign])
   for k in a:
    if k in ['0','1','2']:continue
    if k in uvkeys:attrs[k].append(list(out.uv_layers['native'+k].data[li].uv)+a[k][0][2:])
    else:
     # Current visual control meshes carry no varying vertex colours.
     assert all(vv==a[k][0]for vv in a[k]),('unhandled varying channel',key,k)
     attrs[k].append(a[k][0])
   face.append(idx);idx+=1
  parts[tr.material_index].append(face)
 result[key]={'attrs':attrs,'parts':parts,'source_vertices':len(a['0']),'vertices':idx}
 ev.to_mesh_clear();print('CAB_BEVEL',key,len(a['0']),idx,flush=True)
dst.write_text(json.dumps(result,separators=(',',':')))
