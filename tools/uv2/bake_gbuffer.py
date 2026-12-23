"""Blender: bake UV-layout-2 geometry buffers for the three 5AT atlases.

blender -b --factory-startup -P bake_gbuffer.py -- <dump.bin> <uv2_map.bin> <out_dir> [size]

Per atlas writes float32 .npy (H,W,C), row 0 = top of the PNG:
  pos    car-space position (Unity axes x lateral, y up, z forward), metres
  nrm    smooth shading normal (Unity axes)
  aux    R,G = layout-1 UV, B = mesh id (+1), A = coverage
  ao     broad ambient occlusion (0.6 m), cav = local cavity occlusion (0.06 m)
  edge   convex/concave edge strength from a 4 mm bevel
  bevel  tangent-space normal of the 4 mm bevel (rounded edges), RGB 0..1
"""
import sys, json
from pathlib import Path
import numpy as np
import bpy, mathutils

argv = sys.argv[sys.argv.index('--') + 1:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from uv2lib import read_dump, is_lod0, ATLASES

dump, mapfile, out = argv[0], argv[1], Path(argv[2]); out.mkdir(parents=True, exist_ok=True)
SIZE = int(argv[3]) if len(argv) > 3 else 4096
ONLY = argv[4].split(',') if len(argv) > 4 else None

meshes = read_dump(dump)
newuv = {}
import struct
data = Path(mapfile).read_bytes(); o = 0
def rstr():
    global o
    n = sh = 0
    while True:
        b = data[o]; o += 1; n |= (b & 0x7F) << sh; sh += 7
        if b < 0x80: break
    s = data[o:o + n].decode(); o += n; return s
assert rstr() == '5ATUV2M1'
cnt = struct.unpack_from('<i', data, o)[0]; o += 4
for _ in range(cnt):
    k = rstr(); vc = struct.unpack_from('<i', data, o)[0]; o += 4
    newuv[k] = np.frombuffer(data, '<f4', vc * 2, o).reshape(vc, 2); o += vc * 8

# ---------------------------------------------------------------- scene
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
scene.cycles.device = 'GPU'
world = bpy.data.worlds.new('w'); scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0

def to_blender(a):            # Unity (x, y up, z fwd) -> Blender (x, y fwd, z up): a reflection
    return a[:, [0, 2, 1]]

images = {}
def image(name, channels=4):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=True, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'; return img

mats = {}
for name in list(ATLASES) + ['other']:
    m = bpy.data.materials.new('m_' + name); m.use_nodes = True; mats[name] = m

objects = {a: [] for a in ATLASES}
mid_names = []
for mi, m in enumerate(meshes):
    if not is_lod0(m['inst']) or m['key'] not in newuv: continue
    tris = []; mat_idx = []
    for atlas, t in m['subs']:
        tris.append(t); mat_idx.append(np.full(len(t), atlas if atlas >= 0 else 3))
    tris = np.concatenate(tris)[:, ::-1]; mat_idx = np.concatenate(mat_idx)   # axis reflection flips winding
    inst = next(i for i in m['inst'] if 'Visual LOD' not in i['path'])
    M = inst['matrix']
    v = m['v'] @ M[:3, :3].T + M[:3, 3]
    n = m['n'] @ np.linalg.inv(M[:3, :3]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    me = bpy.data.meshes.new(m['name'])
    me.vertices.add(len(v)); me.vertices.foreach_set('co', to_blender(v).astype(np.float32).ravel())
    me.loops.add(len(tris) * 3); me.loops.foreach_set('vertex_index', tris.astype(np.int32).ravel())
    me.polygons.add(len(tris))
    me.polygons.foreach_set('loop_start', np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(tris), 3, np.int32))
    me.polygons.foreach_set('material_index', mat_idx.astype(np.int32))
    uv_new = me.uv_layers.new(name='uv2'); uv_old = me.uv_layers.new(name='uv1')
    li = tris.ravel()
    uv_new.data.foreach_set('uv', newuv[m['key']][li].astype(np.float32).ravel())
    uv_old.data.foreach_set('uv', m['uv'][li].astype(np.float32).ravel())
    me.uv_layers.active = uv_new
    attr = me.attributes.new('mid', 'FLOAT', 'FACE'); attr.data.foreach_set('value', np.full(len(tris), len(mid_names) + 1, np.float32))
    mid_names.append(m['name'])
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices([tuple(x) for x in to_blender(n)])
    for name in list(ATLASES) + ['other']: me.materials.append(mats[name])
    ob = bpy.data.objects.new(m['name'], me); scene.collection.objects.link(ob)
    for a in range(3):
        if (mat_idx == a).any(): objects[ATLASES[a]].append(ob)
    # Further placements of the same mesh only occlude (never baked twice).
    for extra in m['inst']:
        if extra is inst or 'Visual LOD' in extra['path']: continue
        ob2 = bpy.data.objects.new(m['name'] + '_occ', me); scene.collection.objects.link(ob2)
        E = extra['matrix'] @ np.linalg.inv(M); R = np.diag([1, 1, 1, 1.0])[[0, 2, 1, 3]]
        ob2.matrix_world = mathutils.Matrix([list(r) for r in (R @ E @ R)])
(out / 'mesh_ids.json').write_text(json.dumps(mid_names))
print('objects', {k: len(v) for k, v in objects.items()}, flush=True)

# ---------------------------------------------------------------- node setups
def setup(mat, target, mode):
    nt = mat.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = target; nt.nodes.active = tex
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    if mode in ('pos', 'nrm', 'aux', 'edge'):
        em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], o_.inputs[0])
        if mode == 'pos': nt.links.new(geo.outputs['Position'], em.inputs[0])
        elif mode == 'nrm': nt.links.new(geo.outputs['Normal'], em.inputs[0])
        elif mode == 'aux':
            uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'uv1'
            sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs[0], sep.inputs[0])
            at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'mid'
            comb = nt.nodes.new('ShaderNodeCombineXYZ')
            nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
            nt.links.new(at.outputs['Fac'], comb.inputs[2])
            nt.links.new(comb.outputs[0], em.inputs[0])
        else:
            bev = nt.nodes.new('ShaderNodeBevel'); bev.inputs['Radius'].default_value = 0.004; bev.samples = 16
            dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
            nt.links.new(bev.outputs[0], dot.inputs[0]); nt.links.new(geo.outputs['Normal'], dot.inputs[1])
            inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            nt.links.new(dot.outputs['Value'], inv.inputs[1])
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 4.0
            nt.links.new(inv.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], em.inputs[0])
    else:  # ao / bevel normal: diffuse BSDF (bevel normal for the normal pass)
        bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(bs.outputs[0], o_.inputs[0])
        if mode == 'bevel':
            bev = nt.nodes.new('ShaderNodeBevel'); bev.inputs['Radius'].default_value = 0.004; bev.samples = 16
            nt.links.new(bev.outputs[0], bs.inputs['Normal'])

def save(img, path, channels):
    a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a)
    a = a.reshape(SIZE, SIZE, 4)[::-1, :, :channels]          # Blender row 0 = bottom
    if Path(path).stem.endswith(('_pos', '_nrm')): a = a[..., [0, 2, 1]]   # back to Unity axes
    np.save(path, np.ascontiguousarray(a, np.float32))

dummy = bpy.data.images.new('dummy', 8, 8)
for atlas in ATLASES:
    if ONLY and atlas not in ONLY: continue
    obs = objects[atlas]
    for o2 in scene.objects: o2.select_set(False)
    for o2 in obs: o2.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    passes = [('pos', 'EMIT', 3, 1), ('nrm', 'EMIT', 3, 1), ('aux', 'EMIT', 3, 1), ('edge', 'EMIT', 1, 16),
              ('bevel', 'NORMAL', 3, 16), ('ao', 'AO', 1, 96), ('cav', 'AO', 1, 64)]
    for name, kind, ch, samples in passes:
        target = image(f'{atlas}_{name}')
        for mname, mat in mats.items():
            setup(mat, target if mname == atlas else dummy, name)
        scene.cycles.samples = samples
        world.light_settings.distance = 0.6 if name == 'ao' else 0.06
        bk = scene.render.bake
        bk.margin = 0 if name == 'aux' else 8; bk.margin_type = 'EXTEND'
        bk.use_clear = True
        bk.normal_space = 'TANGENT'
        import time; t0 = time.time()
        bpy.ops.object.bake(type=kind, save_mode='INTERNAL', uv_layer='uv2', margin=bk.margin)
        save(target, out / f'{atlas}_{name}.npy', ch)
        print('baked', atlas, name, round(time.time() - t0, 1), 's', flush=True)
        bpy.data.images.remove(target)
