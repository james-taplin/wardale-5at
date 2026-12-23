"""Blender preview of actual skin PNGs on the actual 5AT meshes (Unity dump).

blender -b --factory-startup -P preview.py -- <dump.bin> <uv1|map.bin> <engine_dir> <tender_dir> <cab_dir> <out_dir> [views] [res]

uv1 = layout-1 UVs as dumped; otherwise the UV2 map file is applied. Each texture dir holds
5AT_<atlas>_albedo/_metallic/_normal.png (metallic R gamma-encoded as delivered, A smoothness).
Optional detail maps: <engine_dir>/../detail/5AT_detail_albedo.png etc. with tiling file.
"""
import sys, struct, math, json
from pathlib import Path
import numpy as np
import bpy, mathutils

argv = sys.argv[sys.argv.index('--') + 1:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from uv2lib import read_dump, is_lod0, ATLASES

dump, uvsrc, tdirs, out = argv[0], argv[1], argv[2:5], Path(argv[5]); out.mkdir(parents=True, exist_ok=True)
VIEWS = argv[6].split(',') if len(argv) > 6 and argv[6] != 'all' else None
RES = argv[7].split('x') if len(argv) > 7 else ('1600', '900')
DETAIL = argv[8] if len(argv) > 8 else None

meshes = read_dump(dump)
newuv = None
if uvsrc != 'uv1':
    data = Path(uvsrc).read_bytes(); o = [0]
    def rstr():
        n = sh = 0
        while True:
            b = data[o[0]]; o[0] += 1; n |= (b & 0x7F) << sh; sh += 7
            if b < 0x80: break
        s = data[o[0]:o[0] + n].decode(); o[0] += n; return s
    assert rstr() == '5ATUV2M1'; newuv = {}
    cnt = struct.unpack_from('<i', data, o[0])[0]; o[0] += 4
    for _ in range(cnt):
        k = rstr(); vc = struct.unpack_from('<i', data, o[0])[0]; o[0] += 4
        newuv[k] = np.frombuffer(data, '<f4', vc * 2, o[0]).reshape(vc, 2); o[0] += vc * 8

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for dev in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = dev; prefs.get_devices()
        if any(d.type == dev for d in prefs.devices): break
    except Exception: pass
for d in prefs.devices: d.use = d.type != 'CPU'
scene.cycles.device = 'GPU'; scene.cycles.samples = 128; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = int(RES[0]), int(RES[1])
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = -0.8

world = bpy.data.worlds.new('sky'); scene.world = world; world.use_nodes = True
nt = world.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try:
    sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(215)
except Exception: pass
nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(1.5)
so = bpy.data.objects.new('sun', sun); scene.collection.objects.link(so)
so.rotation_euler = (math.radians(58), 0, math.radians(215))

def load(path, colour):
    img = bpy.data.images.load(str(path)); img.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return img

def atlas_material(atlas, tdir):
    m = bpy.data.materials.new('5AT_' + atlas); m.use_nodes = True
    if not (Path(tdir) / f'5AT_{atlas}_albedo.png').exists():
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.3, .3, .3, 1); return m
    t = m.node_tree; t.nodes.clear()
    outn = t.nodes.new('ShaderNodeOutputMaterial'); bs = t.nodes.new('ShaderNodeBsdfPrincipled')
    t.links.new(bs.outputs[0], outn.inputs[0])
    uv = t.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'uv'
    alb = t.nodes.new('ShaderNodeTexImage'); alb.image = load(Path(tdir) / f'5AT_{atlas}_albedo.png', True)
    met = t.nodes.new('ShaderNodeTexImage'); met.image = load(Path(tdir) / f'5AT_{atlas}_metallic.png', True)  # R sRGB-encoded
    nor = t.nodes.new('ShaderNodeTexImage'); nor.image = load(Path(tdir) / f'5AT_{atlas}_normal.png', False)
    for n in (alb, met, nor): n.interpolation = 'Cubic' if False else 'Linear'; t.links.new(uv.outputs[0], n.inputs[0])
    sep = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(met.outputs['Color'], sep.inputs[0])
    t.links.new(sep.outputs[0], bs.inputs['Metallic'])
    inv = t.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    t.links.new(met.outputs['Alpha'], inv.inputs[1]); t.links.new(inv.outputs[0], bs.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'uv'; t.links.new(nor.outputs['Color'], nm.inputs['Color'])
    base_col = alb.outputs['Color']; normal_out = nm.outputs[0]
    if DETAIL and atlas in ('engine', 'tender') and (Path(DETAIL) / f'5AT_{atlas}_detailmask.png').exists():
        tile = float((Path(DETAIL) / f'detail_tiling_{atlas}.txt').read_text())
        mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (tile, tile, 1)
        t.links.new(uv.outputs[0], mp.inputs[0])
        da = t.nodes.new('ShaderNodeTexImage'); da.image = load(Path(DETAIL) / '5AT_detail_albedo.png', True)
        dn = t.nodes.new('ShaderNodeTexImage'); dn.image = load(Path(DETAIL) / '5AT_detail_normal.png', False)
        dm = t.nodes.new('ShaderNodeTexImage'); dm.image = load(Path(DETAIL) / f'5AT_{atlas}_detailmask.png', False)
        t.links.new(uv.outputs[0], dm.inputs[0])
        for n in (da, dn): t.links.new(mp.outputs[0], n.inputs[0])
        # Unity _DETAIL_MULX2 in linear space: albedo *= lerp(1, detail*4.59, mask)
        mul = t.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs['Scale'].default_value = 4.59
        t.links.new(da.outputs['Color'], mul.inputs[0])
        mix = t.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        t.links.new(dm.outputs['Alpha'], mix.inputs['Factor']); mix.inputs['A'].default_value = (1, 1, 1, 1)
        t.links.new(mul.outputs[0], mix.inputs['B'])
        prod = t.nodes.new('ShaderNodeMix'); prod.data_type = 'RGBA'; prod.blend_type = 'MULTIPLY'; prod.inputs['Factor'].default_value = 1
        t.links.new(alb.outputs['Color'], prod.inputs['A']); t.links.new(mix.outputs['Result'], prod.inputs['B'])
        base_col = prod.outputs['Result']
        dnm = t.nodes.new('ShaderNodeNormalMap'); dnm.uv_map = 'uv'; t.links.new(dn.outputs['Color'], dnm.inputs['Color'])
        t.links.new(dm.outputs['Alpha'], dnm.inputs['Strength'])
        # Approximate whiteout blend: average the two perturbed normals.
        add = t.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
        t.links.new(nm.outputs[0], add.inputs[0]); t.links.new(dnm.outputs[0], add.inputs[1])
        nrm = t.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; t.links.new(add.outputs[0], nrm.inputs[0])
        normal_out = nrm.outputs[0]
    t.links.new(base_col, bs.inputs['Base Color']); t.links.new(normal_out, bs.inputs['Normal'])
    return m

mats = [atlas_material(a, d) for a, d in zip(ATLASES, tdirs)]
other = bpy.data.materials.new('other'); other.use_nodes = True
other.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.033, 0.035, 1)
mats.append(other)

def to_b(a): return a[:, [0, 2, 1]]
# Tender sits behind the engine: offset its car space.
def car_of(inst): return 'tender' if 'tender' in inst['prefab'].lower() else 'engine'
zmin = {'engine': 1e9, 'tender': -1e9}
for m in meshes:
    for i in m['inst']:
        if 'Visual LOD' in i['path']: continue
        v = m['v'] @ i['matrix'][:3, :3].T + i['matrix'][:3, 3]
        if car_of(i) == 'engine': zmin['engine'] = min(zmin['engine'], v[:, 2].min())
        else: zmin['tender'] = max(zmin['tender'], v[:, 2].max())
TOFF = zmin['engine'] - zmin['tender'] - 0.15

for m in meshes:
    if not is_lod0(m['inst']): continue
    uvs = m['uv'] if newuv is None else newuv[m['key']]
    tris = []; mi = []
    for atlas, t in m['subs']:
        tris.append(t); mi.append(np.full(len(t), atlas if atlas >= 0 else 3))
    tris = np.concatenate(tris)[:, ::-1]; mi = np.concatenate(mi)
    me = bpy.data.meshes.new(m['name'])
    me.vertices.add(m['vc']); me.vertices.foreach_set('co', to_b(m['v']).astype(np.float32).ravel())
    me.loops.add(len(tris) * 3); me.loops.foreach_set('vertex_index', tris.astype(np.int32).ravel())
    me.polygons.add(len(tris))
    me.polygons.foreach_set('loop_start', np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(tris), 3, np.int32))
    me.polygons.foreach_set('material_index', mi.astype(np.int32))
    uvl = me.uv_layers.new(name='uv'); uvl.data.foreach_set('uv', uvs[tris.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices([tuple(x) for x in to_b(m['n'])])
    for mt in mats: me.materials.append(mt)
    R = np.diag([1, 1, 1, 1.0])[[0, 2, 1, 3]]
    for i in m['inst']:
        if 'Visual LOD' in i['path']: continue
        ob = bpy.data.objects.new(m['name'], me); scene.collection.objects.link(ob)
        M = i['matrix'].copy()
        if car_of(i) == 'tender': M = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, TOFF], [0, 0, 0, 1.0]]) @ M
        ob.matrix_world = mathutils.Matrix([list(r) for r in (R @ M @ R)])

# ground
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-60, -60, -0.02), (60, -60, -0.02), (60, 60, -0.02), (-60, 60, -0.02)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('ground', gm); scene.collection.objects.link(g)
gmat = bpy.data.materials.new('ballast'); gmat.use_nodes = True
gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.085, 0.075, 1)
gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
gm.materials.append(gmat)

# Cab interior fill (roof lamp) so interior textures can be judged.
lamp = bpy.data.lights.new('cablamp', 'AREA'); lamp.energy = 140; lamp.size = 1.2; lamp.color = (1, .95, .88)
lo_ = bpy.data.objects.new('cablamp', lamp); scene.collection.objects.link(lo_); lo_.location = (0, -3.7, 3.45)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
def U(x, y, z): return mathutils.Vector((x, z, y))     # Unity car coords -> Blender
VIEWS_DEF = {
  # name: (camera pos, target, lens mm) in Unity engine car space (x lateral, y up, z forward)
  'three_quarter': ((7.5, 3.2, 13.0), (0, 1.8, 1.5), 40),
  'side':          ((14.0, 2.2, -2.5), (0, 1.9, -2.5), 32),
  'rear_three_q':  ((-8.0, 3.4, -22.0), (0, 1.8, -10.0), 40),
  'front':         ((1.2, 2.3, 13.5), (0, 1.9, 6.0), 45),
  'close_cabside': ((3.6, 2.6, -1.4), (1.25, 2.2, -3.2), 35),
  'close_smokebox':((2.8, 2.6, 9.5), (0.6, 2.4, 6.4), 35),
  'close_gear':    ((3.0, 1.0, 2.5), (1.1, 0.9, 0.5), 35),
  'close_tender':  ((3.6, 2.4, -11.0), (1.35, 2.2, -13.5), 35),
  'cab_backhead':  ((0.0, 3.05, -4.75), (0.0, 2.75, -2.7), 26),
  'cab_left':      ((0.5, 2.9, -3.7), (-1.3, 2.3, -4.3), 24),
  'cab_right':     ((-0.5, 2.9, -3.7), (1.3, 2.3, -4.3), 24),
  'cab_floor':     ((0.0, 3.1, -3.0), (0.0, 1.45, -4.6), 22),
  'cab_rear':      ((0.0, 2.9, -3.0), (0.0, 2.3, -5.4), 24),
  'side_train':    ((20.0, 2.3, -5.0), (0, 2.0, -5.0), 26),
  'macro_cabside': ((2.15, 1.75, -2.2), (1.32, 1.68, -2.75), 50),
  'macro_tender':  ((2.2, 1.9, -12.2), (1.38, 1.75, -12.9), 50),
  'macro_wheel':   ((1.9, 0.75, 0.55), (1.15, 0.7, 0.0), 50),
  'macro_backhead':((0.25, 2.75, -3.45), (0.1, 2.65, -2.8), 45),
}
for name, (p, tgt, lens) in VIEWS_DEF.items():
    if VIEWS and name not in VIEWS: continue
    cam.location = U(*p); d = U(*tgt) - U(*p)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    cam.data.clip_start = 0.02
    scene.render.filepath = str(out / f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered', name, flush=True)
