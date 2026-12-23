"""Quick look at new shapes without Unity: blender -b -P preview.py -- EXCHANGE PARTS out.png 'x,y,z' 'tx,ty,tz' fov [text a path must contain ...]"""
import bpy, sys, os, json, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchange import *; from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; m = Model(A[0]); new = {e['guid']: read(f"{A[1]}/{e['file']}") for e in json.load(open(A[1] + '/parts.json'))['meshes']}; eye, aim, fov, keep = [float(x) for x in A[3].split(',')], [float(x) for x in A[4].split(',')], float(A[5]), A[6:]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; F = lambda v: np.asarray(v)[..., [0, 2, 1]]                                        # Unity's Y up to Blender's Z up; swapping two axes also undoes the change of handedness
for i, p in enumerate(m.path):
    n = m.nodes[i]; g = n['mesh']
    if not g or n['lod'] or not n['render'] or g.startswith('builtin') or not p.startswith('PROTO5AT_te') or not m.shown(i) or (keep and not any(k in p for k in keep)): continue
    q = new.get(g) or m.mesh(i); v = F(q.v @ m.world[i][:3, :3].T + m.world[i][:3, 3] + ([0, 0, -9.8] if 'tender_template' in p else 0)); me = bpy.data.meshes.new('a'); me.from_pydata(v.tolist(), [], q.tris[:, ::-1].tolist()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(F(q.n @ m.world[i][:3, :3].T).tolist()); o = bpy.data.objects.new('a', me); s.collection.objects.link(o); c = (.75, .75, .78, 1) if g in new else (.45, .5, .55, 1)
    if g in new and 2 in q.uv: a = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.repeat(q.uv[2][:, :1], 3, 1) * c[:3], np.ones(len(q.v))].reshape(-1))
    else: a = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile(c, (len(q.v), 1)).reshape(-1))
for e in json.load(open(A[1] + '/parts.json')).get('fresh', []):
    if e['lod']: continue
    q = read(f"{A[1]}/{e['file']}"); me = bpy.data.meshes.new('a'); me.from_pydata(F(q.v).tolist(), [], q.tris[:, ::-1].tolist()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(F(q.n).tolist()); o = bpy.data.objects.new('a', me); s.collection.objects.link(o); c = dict(brass=(.8, .6, .2), copper=(.8, .4, .25)).get(e['stuff'], (.7, .7, .72)); a = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile([*c, 1], (len(q.v), 1)).reshape(-1))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.location = F(eye); cam.rotation_euler = (Vector(F(aim)) - Vector(F(eye))).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov); cam.data.clip_start = .02
s.render.engine = 'BLENDER_WORKBENCH'; h = s.display.shading; h.light = 'STUDIO'; h.color_type = 'VERTEX'; h.show_cavity = True; h.show_shadows = False; s.render.resolution_x, s.render.resolution_y = 1500, 900; s.render.filepath = os.path.abspath(A[2]); s.display.render_aa = '8'; bpy.ops.render.render(write_still=True)
