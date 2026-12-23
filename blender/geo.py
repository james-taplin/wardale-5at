"""Mesh helpers. Everything is built in MILLIMETRES into a bmesh, then scaled
to metres when the object is created. Blender axes: X lateral (+ = right),
Y along the loco (+ = forward), Z up (0 = rail top)."""
import bpy
import bmesh
from math import sin, cos, pi, radians
from mathutils import Matrix, Vector

MATS = {}          # name -> bpy material
SEG_CAPS = [(30, 8), (60, 12), (120, 16), (250, 24), (500, 32), (1e9, 48)]   # (max radius mm, segments)


def seg_for(r, seg):
    """game-budget segment count: never more than the size-based cap"""
    for rmax, cap in SEG_CAPS:
        if r <= rmax:
            return max(6, min(seg, cap))
    return seg
MAT_ORDER = []     # global index -> name


def mat(name):
    """global material index for name"""
    if name not in MAT_ORDER:
        MAT_ORDER.append(name)
    return MAT_ORDER.index(name)


class Part:
    """A bmesh being assembled for one object."""

    def __init__(self):
        self.bm = bmesh.new()

    # -- low level -------------------------------------------------------
    def _faces(self, faces, m, M=None, verts=None):
        for f in faces:
            f.material_index = m
        if M is not None and verts:
            bmesh.ops.transform(self.bm, matrix=M, verts=list(verts))
        return faces

    def ring(self, pts3):
        return [self.bm.verts.new(p) for p in pts3]

    def bridge(self, a, b):
        n = len(a)
        out = []
        for i in range(n):
            j = (i + 1) % n
            out.append(self.bm.faces.new((a[i], a[j], b[j], b[i])))
        return out

    # -- primitives ------------------------------------------------------
    def lathe(self, prof, m, axis='X', seg=48, closed=True, M=None, phase=0.0, nocap=False):
        """Revolve profile [(a, r)...] where a = position along axis.
        axis 'X' (lateral) or 'Y' (longitudinal). closed: profile is a loop;
        otherwise ends are capped with n-gons."""
        if not nocap:
            seg = seg_for(max(r for a, r in prof), seg)
        rings = []
        for a, r in prof:
            pts = []
            for i in range(seg):
                t = phase + 2 * pi * i / seg
                c, s = r * cos(t), r * sin(t)
                pts.append((a, c, s) if axis == 'X' else (c, a, s) if axis == 'Y' else (c, s, a))
            rings.append(self.ring(pts))
        faces = []
        n = len(rings)
        for k in range(n - 1 if not closed else n):
            faces += self.bridge(rings[k], rings[(k + 1) % n])
        if not closed:
            faces.append(self.bm.faces.new(rings[0]))
            faces.append(self.bm.faces.new(list(reversed(rings[-1]))))
        verts = [v for r_ in rings for v in r_]
        return self._faces(faces, m, M, verts)

    def cyl(self, a0, a1, r, m, axis='X', seg=32, M=None):
        return self.lathe([(a0, r), (a1, r)], m, axis=axis, seg=seg, closed=False, M=M)

    def prism(self, pts, x0, x1, m, M=None):
        """2D outline [(y, z)...] in the side plane, extruded along X."""
        a = self.ring([(x0, y, z) for y, z in pts])
        b = self.ring([(x1, y, z) for y, z in pts])
        faces = self.bridge(a, b)
        faces.append(self.bm.faces.new(list(reversed(a))))
        faces.append(self.bm.faces.new(b))
        return self._faces(faces, m, M, a + b)

    def box(self, x0, x1, y0, y1, z0, z1, m, M=None):
        return self.prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, m, M)

    def loft(self, sections, m, M=None, cap=True, axis='Y'):
        """sections: list of (t, [(a, b) ...]) closed outlines along axis.
        axis 'Y': outline (x, z) at y=t.  axis 'Z': outline (x, y) at z=t."""
        if axis == 'Y':
            rings = [self.ring([(x, y, z) for x, z in pts]) for y, pts in sections]
        else:
            rings = [self.ring([(x, y, z) for x, y in pts]) for z, pts in sections]
        faces = []
        for k in range(len(rings) - 1):
            faces += self.bridge(rings[k], rings[k + 1])
        if cap:
            faces.append(self.bm.faces.new(list(reversed(rings[0]))))
            faces.append(self.bm.faces.new(rings[-1]))
        return self._faces(faces, m, M, [v for r_ in rings for v in r_])

    def merge_mesh(self, me, M=None, m=None):
        """append an existing mesh datablock (e.g. boolean result, in mm)."""
        tmp = bmesh.new()
        tmp.from_mesh(me)
        if M is not None:
            bmesh.ops.transform(tmp, matrix=M, verts=tmp.verts)
        if m is not None:
            for f in tmp.faces:
                f.material_index = m
        me2 = bpy.data.meshes.new('tmp')
        tmp.to_mesh(me2)
        tmp.free()
        self.bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)


# ---- section shapes ----------------------------------------------------
def i_section(h, wf, tw, tf, xc=0.0):
    """I-beam outline in (x, z), web vertical. h depth, wf flange width."""
    a, b = wf / 2, h / 2
    t = tw / 2
    pts = [(-a, -b), (a, -b), (a, -b + tf), (t, -b + tf), (t, b - tf), (a, b - tf),
           (a, b), (-a, b), (-a, b - tf), (-t, b - tf), (-t, -b + tf), (-a, -b + tf)]
    return [(x + xc, z) for x, z in pts]


def rect_section(h, w, xc=0.0, r=0.0, n=3):
    """rectangle (x width, z depth), optional corner rounding."""
    a, b = w / 2, h / 2
    if r <= 0:
        return [(xc - a, -b), (xc + a, -b), (xc + a, b), (xc - a, b)]
    pts = []
    for cx, cz, t0 in ((a - r, -b + r, -pi / 2), (a - r, b - r, 0), (-a + r, b - r, pi / 2), (-a + r, -b + r, pi)):
        for i in range(n + 1):
            t = t0 + (pi / 2) * i / n
            pts.append((xc + cx + r * cos(t), cz + r * sin(t)))
    return pts


def arc_pts(cy, cz, r, a0, a1, n):
    return [(cy + r * cos(a0 + (a1 - a0) * i / n), cz + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def axis_matrix(u, v, ang):
    """mm transform: rotate about X by ang then move to (y=u, z=v)."""
    return Matrix.Translation((0, u, v)) @ Matrix.Rotation(ang, 4, 'X')


def mirror_x():
    return Matrix.Scale(-1, 4, (1, 0, 0))


# ---- object creation ---------------------------------------------------
def finish(part, name, loc=(0, 0, 0), bevel=0.0, smooth_angle=35.0, coll=None, mirror=False):
    bm = part.bm
    if mirror:
        bmesh.ops.transform(bm, matrix=mirror_x(), verts=bm.verts)
        for f in bm.faces:
            f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.scale(bm, vec=(0.001, 0.001, 0.001), verts=bm.verts)
    # compact materials
    used = sorted({f.material_index for f in bm.faces})
    remap = {g: i for i, g in enumerate(used)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for g in used:
        me.materials.append(MATS[MAT_ORDER[g]])
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = Vector(loc)
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel * 0.001
        md.segments = 1
        md.limit_method = 'ANGLE'
        md.angle_limit = radians(40)
        md.harden_normals = False
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.remove(md)
        old = ob.data
        ob.data = new
        new.name = name
        bpy.data.meshes.remove(old)
    me = ob.data
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=radians(smooth_angle))
    except AttributeError:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def boolean_diff(part_target, part_cutter, name='bool', operation='DIFFERENCE'):
    """Boolean mesh result (both mm Parts consumed); defaults to difference."""
    def to_obj(p, n):
        me = bpy.data.meshes.new(n)
        bmesh.ops.remove_doubles(p.bm, verts=p.bm.verts, dist=0.01)
        bmesh.ops.recalc_face_normals(p.bm, faces=p.bm.faces)     # booleans need outward normals
        p.bm.to_mesh(me)
        p.bm.free()
        ob = bpy.data.objects.new(n, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob
    t = to_obj(part_target, name + '_t')
    c = to_obj(part_cutter, name + '_c')
    md = t.modifiers.new('b', 'BOOLEAN')
    md.operation = operation
    md.solver = 'EXACT'
    md.object = c
    dg = bpy.context.evaluated_depsgraph_get()
    res = bpy.data.meshes.new_from_object(t.evaluated_get(dg))
    for ob in (t, c):
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    return res
