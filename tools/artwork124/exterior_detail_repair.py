"""Approved cp124 exterior details only; no Editor, installation or repaint.

Remove the incomplete mirrored decorative heater unions, retaining the saddle
fasteners. Recut only the lower deflector holes from the frozen pre-cut mesh,
so the old aperture cannot remain as a second opening. Original vertex/UV
records are retained byte-for-byte; new boundaries inherit source attributes.
"""
from pathlib import Path
import copy
import hashlib
import json
import math
import shutil
import sys
import zlib

import numpy as np

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R / 'tools/asset_reader'), str(R / 'tools/artwork106'),
                str(R / 'tools/artwork112')]
from paint_export import extract
from stage_geometry import mesh_tree

SOURCE = R / 'build_out/artwork122_dark_reflectors/Wardale 5AT/ccl_bundle'
SOURCE_SHA = '872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
PRECUT = R / 'build_out/release101_beta/Wardale 5AT/ccl_bundle'
PRECUT_SHA = 'f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08'
OUT = R / 'build_out/artwork124_exterior_details'
REF = R / 'reference/cp124_exterior_details'
DEFLECTORS = [-2699069907709057881, -5009234241205253494, 8410020468760895950]
HARDWARE = [1609018457130987407, -4316493302806881271, 4191460718064362962]
OLD_LOWER = dict(z0=6.640, z1=6.780, y0=2.180, y1=2.430, radius=.012)
LOWER = dict(z0=6.681, z1=6.819, y0=2.120, y1=2.380, radius=.012)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cross2(a, b):
    return float(a[0]*b[1]-a[1]*b[0])


def rounded_outline(bounds):
    z0, z1, y0, y1, radius = (bounds[k] for k in ('z0', 'z1', 'y0', 'y1', 'radius'))
    points = []
    for z, y, angle in [(z1-radius, y0+radius, -90), (z1-radius, y1-radius, 0),
                         (z0+radius, y1-radius, 90), (z0+radius, y0+radius, 180)]:
        for i in range(5):
            a = math.radians(angle + 90*i/4)
            points.append(np.array([z + radius*math.cos(a), y + radius*math.sin(a)]))
    return points


OUTLINE = rounded_outline(LOWER)


def clip(poly, a, b, inside):
    result = []
    direction = b-a
    sign = 1 if inside else -1
    def distance(point):
        q = point[0][[2, 1]]-a
        return sign*(direction[0]*q[1]-direction[1]*q[0])
    for p, q in zip(poly, poly[1:]+poly[:1]):
        dp, dq = distance(p), distance(q)
        ip, iq = dp >= -1e-11, dq >= -1e-11
        if ip:
            result.append(p)
        if ip != iq:
            t = dp/(dp-dq)
            result.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
    return result


def set_indices(tree, parts):
    wide = bool(tree['m_IndexFormat']) or tree['m_VertexData']['m_VertexCount'] > 65535
    tree['m_IndexFormat'] = int(wide)
    data, offset = [], 0
    for sub, part in zip(tree['m_SubMeshes'], parts):
        indices = np.asarray(part, dtype=np.int64).reshape(-1)
        sub.update(firstByte=offset, indexCount=len(indices), baseVertex=0,
                   firstVertex=int(indices.min()) if len(indices) else 0,
                   vertexCount=int(indices.max()-indices.min()+1) if len(indices) else 0)
        block = indices.astype('<u4' if wide else '<u2').tobytes()
        data.append(block)
        offset += len(block)
    tree['m_IndexBuffer'] = b''.join(data)


def append_vertex_records(tree, handler, specs, local_matrix):
    """Retain all original byte records; interpolate only newly appended rows."""
    count = len(handler.m_Vertices)
    raw = bytes(handler.src.m_VertexData.m_DataSize)
    streams = handler.get_streams(handler.src.m_VertexData.m_Channels, count)
    blocks = []
    for stream_index, stream in enumerate(streams):
        if not stream.stride:
            continue
        original = np.frombuffer(raw[stream.offset:stream.offset+stream.stride*count],
                                 np.uint8).reshape(count, stream.stride)
        records = np.zeros((count+len(specs), stream.stride), dtype=np.uint8)
        records[:count] = original
        for channel_index, channel in enumerate(tree['m_VertexData']['m_Channels']):
            dimension = channel['dimension']
            if not dimension or channel['stream'] != stream_index:
                continue
            assert channel['format'] == 0, ('Unexpected non-float deflector channel', channel_index)
            start, end = channel['offset'], channel['offset'] + 4*dimension
            values = np.ascontiguousarray(original[:, start:end]).view('<f4').reshape(count, dimension)
            for index, (abc, weights, root_normal) in enumerate(specs, count):
                value = weights @ values[abc].astype(np.float64)
                if channel_index == 1:
                    if root_normal is not None:
                        value = local_matrix[:3, :3].T @ root_normal
                    value = value / max(np.linalg.norm(value), 1e-30)
                elif channel_index == 2:
                    value[:3] /= max(np.linalg.norm(value[:3]), 1e-30)
                records[index, start:end] = np.asarray(value, dtype='<f4').view(np.uint8)
        assert np.array_equal(records[:count], original)
        block = records.tobytes()
        blocks += [block, bytes((-len(block)) % 16)]
    tree['m_VertexData']['m_VertexCount'] = count + len(specs)
    tree['m_VertexData']['m_DataSize'] = b''.join(blocks)
    tree['m_StreamData'] = dict(offset=0, size=0, path='')
    return count


def cut_lower(precut_obj, current_obj, matrix):
    tree, handler = mesh_tree(precut_obj)
    current_tree = current_obj.read_typetree()
    tree['m_Name'] = current_tree['m_Name']
    v = np.asarray(handler.m_Vertices, dtype=np.float64)[:, :3]
    root = v @ matrix[:3, :3].T + matrix[:3, 3]
    original = [np.asarray(part).reshape(-1, 3).astype(np.int64) for part in handler.get_triangles()]
    specs, output, cuts = [], [[] for _ in original], 0
    split_parameters = {(side, edge): {0., 1.} for side in (-1, 1) for edge in range(len(OUTLINE))}

    def vertex(point, abc, normal=None):
        if normal is None and point[1].max() > 1-1e-10:
            return int(abc[int(point[1].argmax())])
        specs.append((abc.copy(), point[1].copy(), normal))
        return len(v)+len(specs)-1

    for sub, faces in enumerate(original):
        for abc in faces:
            points = root[abc]
            normal = np.cross(points[1]-points[0], points[2]-points[0])
            normal /= max(np.linalg.norm(normal), 1e-30)
            if (abs(normal[0]) < .85 or points[:, 2].max() < LOWER['z0']
                    or points[:, 2].min() > LOWER['z1'] or points[:, 1].max() < LOWER['y0']
                    or points[:, 1].min() > LOWER['y1'] or (np.abs(points[:, 0]) < 1.15).any()):
                output[sub].append(abc.tolist())
                continue
            inner = [(p.copy(), weight.copy()) for p, weight in zip(points, np.eye(3))]
            kept = []
            for a, b in zip(OUTLINE, OUTLINE[1:]+OUTLINE[:1]):
                if not inner:
                    break
                outside = clip(inner, a, b, False)
                if len(outside) >= 3:
                    kept.append(outside)
                inner = clip(inner, a, b, True)
            if len(inner) < 3:
                output[sub].append(abc.tolist())
                continue
            cuts += 1
            side = -1 if points[:, 0].mean() < 0 else 1
            for poly in kept:
                for point in poly:
                    q = point[0][[2, 1]]
                    for edge, (a, b) in enumerate(zip(OUTLINE, OUTLINE[1:]+OUTLINE[:1])):
                        t = np.dot(q-a, b-a)/np.dot(b-a, b-a)
                        if -1e-8 <= t <= 1+1e-8 and np.linalg.norm(q-(a+t*(b-a))) < 2e-8:
                            split_parameters[side, edge].add(float(np.clip(t, 0, 1)))
                for i in range(1, len(poly)-1):
                    a, b, c = poly[0], poly[i], poly[i+1]
                    if np.linalg.norm(np.cross(b[0]-a[0], c[0]-a[0])) < 1e-12:
                        continue
                    output[sub].append([vertex(a, abc), vertex(b, abc), vertex(c, abc)])
    assert cuts >= 4, cuts

    def wall(point, side, outer, normal):
        target_x = side*(1.188 if outer else 1.168)
        for faces in original:
            for abc in faces:
                p = root[abc]
                if (np.abs(p[:, 0]-target_x) > .003).any():
                    continue
                a, b, c = p[:, [2, 1]]
                determinant = cross2(b-a, c-a)
                if abs(determinant) < 1e-13:
                    continue
                wb = cross2(point-a, c-a)/determinant
                wc = cross2(b-a, point-a)/determinant
                weights = np.array([1-wb-wc, wb, wc])
                if weights.min() < -1e-6:
                    continue
                return vertex((weights @ p, weights), abc, normal)
        raise AssertionError(('New cut wall missed original face', point.tolist(), side, outer))

    wall_triangles = 0
    for side in (-1, 1):
        for edge, (a, b) in enumerate(zip(OUTLINE, OUTLINE[1:]+OUTLINE[:1])):
            normal = np.array([0., b[0]-a[0], a[1]-b[1]])
            normal /= np.linalg.norm(normal)
            ts = sorted({round(t, 10) for t in split_parameters[side, edge]})
            for t0, t1 in zip(ts, ts[1:]):
                if t1-t0 < 1e-8:
                    continue
                p, q = a+t0*(b-a), a+t1*(b-a)
                oa, ob = wall(p, side, True, normal), wall(q, side, True, normal)
                ia, ib = wall(p, side, False, normal), wall(q, side, False, normal)
                output[0] += [[oa, ib, ob], [oa, ia, ib]] if side > 0 else [[oa, ob, ib], [oa, ib, ia]]
                wall_triangles += 2
    append_vertex_records(tree, handler, specs, matrix)
    set_indices(tree, output)
    return tree, dict(source_vertices=len(v), new_boundary_vertices=len(specs),
                      source_triangles=sum(map(len, original)), output_triangles=sum(map(len, output)),
                      cut_source_triangles=cuts, new_cut_wall_triangles=wall_triangles,
                      original_vertex_records_byte_exact=True, new_attributes='barycentric inheritance, hard cut-wall normals')


def projected_surface_triangles(data, side):
    p = data['vertices'][data['triangles']]
    return p[np.all(p[:, :, 0]*side > 1., axis=1)]


def ray_hits(prepared, y, z):
    a, b, c = prepared[:, 0], prepared[:, 1], prepared[:, 2]
    den = (b[:, 1]-c[:, 1])*(a[:, 2]-c[:, 2]) + (c[:, 2]-b[:, 2])*(a[:, 1]-c[:, 1])
    valid = np.abs(den) > 1e-13
    den = np.where(valid, den, 1)
    u = ((b[:, 1]-c[:, 1])*(z-c[:, 2])+(c[:, 2]-b[:, 2])*(y-c[:, 1]))/den
    v = ((c[:, 1]-a[:, 1])*(z-c[:, 2])+(a[:, 2]-c[:, 2])*(y-c[:, 1]))/den
    return bool(np.any(valid & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9)))


def measure_opening(data, centre_y, centre_z):
    rows = []
    for side in (-1, 1):
        prepared = projected_surface_triangles(data, side)
        def edge(center, step, fn):
            a = b = center
            while not fn(b):
                b += step
                assert abs(b-center) < 1
            for _ in range(38):
                m = (a+b)/2
                if fn(m): b = m
                else: a = m
            return (a+b)/2
        z0 = edge(centre_z, -.001, lambda z: ray_hits(prepared, centre_y, z))
        z1 = edge(centre_z, .001, lambda z: ray_hits(prepared, centre_y, z))
        y0 = edge(centre_y, -.001, lambda y: ray_hits(prepared, y, centre_z))
        y1 = edge(centre_y, .001, lambda y: ray_hits(prepared, y, centre_z))
        rows.append(dict(side=side, z0=z0, z1=z1, y0=y0, y1=y1,
                         width_mm=(z1-z0)*1000, height_mm=(y1-y0)*1000))
    return rows


def measure_upper(data):
    return measure_opening(data, 2.815, 6.7)


def convex_hull(points):
    points = sorted(set(map(tuple, np.round(points, 7))))
    def cross(a, b, c): return cross2(np.subtract(b, a), np.subtract(c, a))
    lower, upper = [], []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0: lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0: upper.pop()
        upper.append(p)
    return np.array(lower[:-1]+upper[:-1])


def edge_metal_mm(original):
    v = original['vertices']
    hull = convex_hull(v[np.abs(v[:, 0]) > 1.0][:, [2, 1]])
    minimum = math.inf
    for p in OUTLINE:
        for a, b in zip(hull, np.roll(hull, -1, axis=0)):
            t = np.clip(np.dot(p-a, b-a)/np.dot(b-a, b-a), 0, 1)
            minimum = min(minimum, np.linalg.norm(p-(a+t*(b-a))))
    return minimum*1000


def main():
    assert sha(SOURCE) == SOURCE_SHA and sha(PRECUT) == PRECUT_SHA
    assert OUT.parent == R/'build_out' and not OUT.exists(), 'Never replace an earlier candidate'
    E, O, T, tr, world, filters, mesh = extract(SOURCE)
    B, BO, BT, btr, bworld, bfilters, bmesh = extract(PRECUT)
    before = {i: o.get_raw_data() for i, o in O.items()}
    changed, repairs = set(), []
    plan = json.loads((R/'reference/cp113_fittings_v3/fittings-manifest.json').read_text())
    for lod, mid in enumerate(HARDWARE):
        tree, h = mesh_tree(O[mid])
        parts = [np.asarray(p).reshape(-1, 3) for p in h.get_triangles()]
        assert len(parts) == 1
        old = np.load(R/f'reference/cp113_fittings_v3/hardware_LOD{lod}.npz')
        assert np.array_equal(parts[0], old['triangles'])
        level = next(r for r in plan['hardware_meshes'] if r['lod'] == lod)
        keep = np.ones(len(parts[0]), bool)
        ranges = []
        for feature in level['feature_ranges']:
            if not feature['name'].startswith('casing unions and saddle fasteners '): continue
            first, count = feature['first'], feature['count']
            assert count == 252
            keep[first:first+60] = False
            ranges.append(dict(feature=feature['name'], first_triangle=first, removed=60,
                               preserved_saddle_fastener_triangles=count-60))
        assert len(ranges) == 2 and (~keep).sum() == 120
        set_indices(tree, [parts[0][keep]])
        assert tree['m_VertexData'] == O[mid].read_typetree()['m_VertexData']
        O[mid].save_typetree(tree)
        changed.add(mid)
        repairs.append(dict(kind='decorative_union_removal', lod=lod, mesh=mid,
                            ranges=ranges, all_vertex_uv_records_exact=True,
                            source_triangles=len(parts[0]), output_triangles=int(keep.sum())))
    upper_before, deflector_basis = {}, {}
    for lod, mid in enumerate(DEFLECTORS):
        go = next(g for g, (_, m) in filters.items() if m == mid)
        bgo = next(g for g, (_, m) in bfilters.items() if m == mid)
        matrix = world(tr[go])
        assert np.allclose(matrix, bworld(btr[bgo]), atol=1e-9)
        old, original = mesh(mid, matrix), bmesh(mid, matrix)
        count = len(original['vertices'])
        assert np.array_equal(original['vertices'], old['vertices'][:count])
        assert np.array_equal(original['uv0'], old['uv0'][:count])
        upper_before[mid] = measure_upper(old)
        tree, proof = cut_lower(BO[mid], O[mid], matrix)
        O[mid].save_typetree(tree)
        changed.add(mid)
        deflector_basis[mid] = (original, matrix)
        repairs.append(dict(kind='lower_deflector_recut', lod=lod, mesh=mid,
                            original_upper=upper_before[mid], min_projected_edge_metal_mm=edge_metal_mm(original),
                            **proof))
    package = OUT/'Wardale 5AT'
    shutil.copytree(SOURCE.parent, package)
    candidate = package/'ccl_bundle'
    candidate.write_bytes(next(iter(E.files.values())).save(packer=(67, 65)))
    F, FO, FT, ftr, fw, ffilters, fmesh = extract(candidate)
    assert set(FO) == set(O)
    assert all(FO[i].get_raw_data() == data for i, data in before.items() if i not in changed)
    guards = []
    for lod, mid in enumerate(DEFLECTORS):
        go = next(g for g, (_, m) in ffilters.items() if m == mid)
        current = fmesh(mid, fw(ftr[go]))
        original, matrix = deflector_basis[mid]
        count = len(original['vertices'])
        for attr in ['vertices', 'normals', 'uv0', 'uv1']:
            assert np.array_equal(original[attr], current[attr][:count]), (mid, attr)
        assert measure_upper(current) == upper_before[mid], 'Upper clear aperture changed'
        original_upper = {tuple(t) for t in original['triangles']
                          if original['vertices'][t, 1].min() > 2.65}
        assert original_upper <= set(map(tuple, current['triangles'])), 'Upper topology changed'
        for side in (-1, 1):
            prepared = projected_surface_triangles(current, side)
            open_samples = 0
            for z in np.linspace(LOWER['z0']+.014, LOWER['z1']-.014, 11):
                for y in np.linspace(LOWER['y0']+.014, LOWER['y1']-.014, 15):
                    assert not ray_hits(prepared, y, z), ('Lower aperture blocked', lod, side, y, z)
                    open_samples += 1
            assert ray_hits(prepared, 2.405, 6.710), 'Old upper part of lower hole remains open'
            assert ray_hits(prepared, 2.55, 6.750), 'Bridge to unchanged upper opening missing'
            guards.append(dict(lod=lod, side=side, new_hole_clear_rays=open_samples,
                               old_hole_only_region_closed=True, upper_bridge_solid=True))
    assert sha(SOURCE) == SOURCE_SHA and sha(PRECUT) == PRECUT_SHA
    crc = 0
    for f in next(iter(F.files.values())).files.values():
        crc = zlib.crc32(f.reader.bytes if hasattr(f, 'reader') else f.bytes, crc)
    REF.mkdir(exist_ok=True)
    report = dict(status='staged_requires_native_visual_review', source=str(SOURCE),
                  source_sha256=SOURCE_SHA, precut_source=str(PRECUT), precut_sha256=PRECUT_SHA,
                  candidate=str(candidate), sha256=sha(candidate), crc=crc,
                  changed_ids=sorted(changed), all_other_serialized_objects_byte_exact=True,
                  removed_union_triangles_per_lod=120, old_lower=OLD_LOWER, new_lower=LOWER,
                  new_vs_upper_percent=dict(width=15., height=(260/230-1)*100),
                  lower_centre_delta_mm=dict(forward=40., up=-55.),
                  clear_vertical_bridge_to_upper_mm=320., repairs=repairs, ray_guards=guards,
                  scope='Only six render meshes; materials, paint states, exploded links, controls, simulation, collider objects, textures and AO assets unchanged. New cut-wall attributes inherit original source; no unwrap. No Editor launch, installation or new bake.')
    (OUT/'exterior-details-receipt.json').write_text(json.dumps(report, indent=2)+'\n')
    (REF/'exterior-details-receipt.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ['status', 'candidate', 'sha256', 'crc', 'changed_ids', 'new_lower', 'lower_centre_delta_mm']}, indent=2))
    validate_existing()


def validate_existing():
    """Read saved candidate again; no geometry mutation. Repeat with --validate."""
    candidate = OUT/'Wardale 5AT/ccl_bundle'
    receipt = json.loads((OUT/'exterior-details-receipt.json').read_text())
    assert sha(candidate) == receipt['sha256'] and sha(SOURCE) == SOURCE_SHA
    E, O, T, tr, world, filters, mesh = extract(candidate)
    B, BO, BT, btr, bworld, bfilters, bmesh = extract(PRECUT)
    proof = []
    for lod, mid in enumerate(DEFLECTORS):
        go = next(g for g, (_, m) in filters.items() if m == mid)
        current = mesh(mid, world(tr[go]))
        lower = measure_opening(current, 2.25, 6.75)
        for row in lower:
            assert abs(row['width_mm']-138) < .01 and abs(row['height_mm']-260) < .01
        _, a = mesh_tree(BO[mid])
        _, b = mesh_tree(O[mid])
        attrs = []
        for name in ['m_Vertices', 'm_Normals', 'm_Tangents', 'm_Colors']+[f'm_UV{k}' for k in range(8)]:
            av, bv = getattr(a, name, None), getattr(b, name, None)
            if av is not None and len(av):
                assert np.array_equal(np.asarray(av), np.asarray(bv)[:len(av)]), (mid, name)
                attrs.append(name)
            else:
                assert bv is None or not len(bv), (mid, name, 'Unexpected attribute')
        old_only = []
        for side in (-1, 1):
            prepared = projected_surface_triangles(current, side)
            count = 0
            for z in np.linspace(OLD_LOWER['z0']+.014, OLD_LOWER['z1']-.014, 11):
                for y in np.linspace(OLD_LOWER['y0']+.014, OLD_LOWER['y1']-.014, 15):
                    q = np.array([z, y])
                    inside = all(cross2(b-a, q-a) >= -1e-9 for a, b in zip(OUTLINE, OUTLINE[1:]+OUTLINE[:1]))
                    if inside: continue
                    assert ray_hits(prepared, y, z), ('Old lower hole left open', lod, side, y, z)
                    count += 1
            old_only.append(dict(side=side, closed_samples=count))
        proof.append(dict(lod=lod, mesh=mid, measured_lower=lower,
                          original_attributes_exact=attrs, old_hole_only_region=old_only))
    result = dict(status='saved_candidate_exact_dimensions_and_all_original_channels_pass',
                  candidate_sha256=sha(candidate), proof=proof,
                  scope='Read-only reload verification; native Unity render and appearance remain required.')
    (OUT/'final-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    (REF/'final-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(final_validation=result['status'], lods=len(proof)), indent=2))


if __name__ == '__main__':
    validate_existing() if '--validate' in sys.argv else main()
