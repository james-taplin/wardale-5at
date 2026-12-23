"""Bounded cab1 repair: detach proven folding faces in a fixed original atlas.

Only disposable chart topology changes. Original renderer identity and source
face/corner order remain the contract used by bake/export. No geometry writes.
"""
from pathlib import Path
import collections
import hashlib
import json
import shutil
import sys
import time

import numpy as np

R = Path(__file__).resolve().parents[2]
P = R / 'reference/cp129_polish/ao_clearance_v2'
DEST = P / 'full/cab1'
RID = 6558450275616241480
MID = 8295499518608235342
TARGET = 'PROTO5AT_interactables/Control handbrake/ctl_handbrake/Visual LOD1'
sys.path.insert(0, str(Path(__file__).parent))
from audit_full import audit_region, exception_policy, guide_weight
sys.path.insert(0, str(Path('C:/Users/USER/Desktop/Derail Valley Mods/Class25NC/reports/ao_082/bake')))
from uv_authoring import overlaps


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exact_positive_sat(triangles, tolerance=1e-10):
    """SAT including every noncollapsed chart, unlike area-filtered old helper.

    Shared edges do not count. Width tolerance is stricter than the existing
    2e-7 gate; no positive triangle is omitted by an area-size cutoff.
    """
    tri = np.asarray(triangles, np.float64)
    ab, ac = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    assert np.all(abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) > 2e-20)
    lo, hi = tri.min(1), tri.max(1)
    cells = collections.defaultdict(list)
    for i, (a, b) in enumerate(zip(lo, hi)):
        low = np.clip(np.floor(a * 256).astype(int), 0, 255)
        high = np.clip(np.floor(b * 256).astype(int), 0, 255)
        for x in range(low[0], high[0] + 1):
            for y in range(low[1], high[1] + 1):
                cells[x, y].append(i)
    codes = []
    for members in cells.values():
        if len(members) < 2:
            continue
        ix = np.asarray(members, np.int64)
        a, b = np.triu_indices(len(ix), 1)
        a, b = ix[a], ix[b]
        hit = np.all(np.minimum(hi[a], hi[b]) - np.maximum(lo[a], lo[b]) > tolerance, axis=1)
        if hit.any():
            codes.append(a[hit] * len(tri) + b[hit])
    if not codes:
        return np.empty((0, 2), np.int64)
    codes = np.unique(np.concatenate(codes))
    pairs = np.stack([codes // len(tri), codes % len(tri)], axis=1)
    output = []
    for start in range(0, len(pairs), 20000):
        ix = pairs[start:start + 20000]
        a, b = tri[ix[:, 0]], tri[ix[:, 1]]
        e = np.concatenate([np.roll(a, -1, axis=1) - a,
                            np.roll(b, -1, axis=1) - b], axis=1)
        axes = np.stack([-e[:, :, 1], e[:, :, 0]], axis=-1)
        axes /= np.maximum(np.linalg.norm(axes, axis=-1)[:, :, None], 1e-30)
        pa = np.einsum('mik,mjk->mij', axes, a)
        pb = np.einsum('mik,mjk->mij', axes, b)
        width = np.minimum(pa.max(2), pb.max(2)) - np.maximum(pa.min(2), pb.min(2))
        output.extend(ix[np.all(width > tolerance, axis=1)].tolist())
    return np.asarray(output, np.int64).reshape(-1, 2)






def uv_components(corners):
    """Count edge-connected UV islands for the retained/local chart receipt."""
    parent = np.arange(len(corners))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return int(i)
    edges = {}
    for i, face in enumerate(corners):
        for j in range(3):
            edge = tuple(sorted([tuple(face[j]), tuple(face[(j + 1) % 3])]))
            if edge in edges:
                a, b = root(i), root(edges[edge])
                parent[max(a, b)] = min(a, b)
            else:
                edges[edge] = i
    return len({root(i) for i in range(len(corners))})


def local_fixed_atlas_repair():
    """Retain baseline atlas; place20 planar face guides in measured free space.

    Failed whole-region re-unwrapping is retained only as diagnostic output.
    This path preserves every other original coordinate and never repacks.
    """
    started = time.time()
    assert not (DEST / 'charts.json').exists(), 'Refuse to overwrite accepted charts'
    inv_path, mat_path = P / 'geometry-inventory.json', P / 'material-uv-inventory.json'
    inv = json.loads(inv_path.read_text())
    source_hashes = {str(path): digest(path) for path in (inv_path, mat_path)}
    backup = DEST / 'failed_before_local_repair'
    if not backup.exists():
        backup.mkdir()
        for file in DEST.glob('*.npz'):
            shutil.copy2(file, backup / file.name)
    diagnosis = np.load(backup / 'overlap_diagnosis.npz')
    pairs = diagnosis['owners'][diagnosis['pairs']]
    assert len(pairs) == 27 and np.all(pairs[:, :, 0] == 16)
    seeds = np.unique(pairs[:, :, 1])
    assert len(seeds) == 20
    cfg = dict(category='cab', lod=1, size=4096, atlas_size=4096, x=0, y=0,
               component=0, vertex_layer=2, ppu=230, padding=12,
               guide_weight_revision=4, inventory_sha256=digest(inv_path))
    by_id = {r['renderer_id']: r for r in inv['renderers']}
    row_order = [r['renderer_id'] for r in inv['renderers']
                 if (backup / (str(r['renderer_id']) + '.npz')).exists()]
    targets = []
    reserved = np.zeros((4096, 4096), bool)
    all_baseline_uv = []
    all_baseline_owners = []
    old_chart_count = 0
    for rid in row_order:
        row = by_id[rid]
        mesh_path = Path(inv['meshes'][str(row['mesh_id'])]['file'])
        source_hashes[str(mesh_path)] = digest(mesh_path)
        src = np.load(mesh_path)
        old = np.load(backup / (str(rid) + '.npz'))
        full = old['corner_uv'].copy()
        mask = old['mask'].copy()
        material, exception = old['material_mask'].copy(), old['exception_mask'].copy()
        old_chart_count += uv_components(full[mask])
        retained = mask.copy()
        if rid == RID:
            assert row['mesh_id'] == MID and row['path'] == TARGET
            assert mask[seeds].all()
            retained[seeds] = False
        # AABBs plus12px around every retained triangle conservatively reserve
        # more than its actual footprint. Each new rectangle has12px of its own.
        for q in full[retained].astype(np.float64) * 4096:
            lo = np.maximum(np.floor(q.min(0)).astype(int) - 12, 0)
            hi = np.minimum(np.ceil(q.max(0)).astype(int) + 13, 4096)
            reserved[lo[1]:hi[1], lo[0]:hi[0]] = True
        all_baseline_uv.extend(full[mask])
        all_baseline_owners.extend((rid, int(fi)) for fi in np.flatnonzero(mask))
        targets.append(dict(row=row, source=src, full=full, old_full=old['corner_uv'].copy(),
                            mask=mask, material=material, exception=exception))
    assert len(targets) == 22
    occupancy_before = int(reserved.sum())
    target = next(t for t in targets if t['row']['renderer_id'] == RID)
    row, src = target['row'], target['source']
    mx = np.asarray(row['matrix'])
    world = src['vertices'] @ mx[:3, :3].T + mx[:3, 3]
    placements = []
    for fi in seeds:
        xyz = world[src['triangles'][fi]]
        lengths = np.linalg.norm(np.roll(xyz, -1, axis=0) - xyz, axis=1)
        first = int(np.argmax(lengths))
        second, third = (first + 1) % 3, (first + 2) % 3
        u = (xyz[second] - xyz[first]) / lengths[first]
        delta = xyz[third] - xyz[first]
        x = float(np.dot(delta, u))
        y = float(np.linalg.norm(delta - x * u))
        assert y > 0
        q = np.zeros((3, 2), np.float64)
        q[second] = (lengths[first], 0)
        q[third] = (x, y)
        q *= 230 * guide_weight(row)
        q -= q.min(0)
        # Put the true triangle centroid on a pixel centre. This gives even a
        # thin retained real face one actual interior sample without scaling.
        q += 13 + (.5 - np.mod(q.mean(0), 1))
        width, height = map(int, np.ceil(q.max(0) + 13).astype(int))
        assert 0 < width < 4096 and 0 < height < 4096
        found = None
        for py in range(0, 4096 - height + 1):
            blocked_columns = reserved[py:py + height].any(axis=0)
            counts = np.r_[0, np.cumsum(blocked_columns, dtype=np.int32)]
            free = np.flatnonzero(counts[width:] == counts[:-width])
            if len(free):
                found = (int(free[0]), py)
                break
        assert found is not None, 'No free local chart rectangle; do not repack globally'
        px, py = found
        reserved[py:py + height, px:px + width] = True
        q += (px, py)
        target['full'][fi] = (q / 4096).astype(np.float32)
        placements.append(dict(source_face=int(fi), reserved_rect_pixels=[px, py, width, height],
                               exact_density_px_per_m=230 * guide_weight(row),
                               source_corner_order_preserved=True,
                               centroid_pixel_centre=q.mean(0).tolist()))
    records, alluv, owners = [], [], []
    changed_corners = 0
    added_corner_instances = 0
    chart_count = 0
    for target in targets:
        row, src, full = target['row'], target['source'], target['full']
        mask, material, exception = target['mask'], target['material'], target['exception']
        tri = src['triangles']
        mx = np.asarray(row['matrix'])
        world = src['vertices'] @ mx[:3, :3].T + mx[:3, 3]
        area = np.linalg.norm(np.cross(world[tri[:, 1]] - world[tri[:, 0]],
                                       world[tri[:, 2]] - world[tri[:, 0]]), axis=1) * .5
        selected = material & (area > 1e-12)
        assert np.array_equal(mask | exception, selected)
        policy = exception_policy(row, cfg, area, selected, exception)
        q = full[mask].astype(np.float64)
        ab, ac = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
        ua = abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) * .5
        assert np.all(ua > 1e-20)
        density = 4096 * np.sqrt(ua / area[mask])
        assert np.percentile(density, 10) >= 8
        changed = np.any(full != target['old_full'], axis=(1, 2))
        assert np.array_equal(np.flatnonzero(changed), seeds if row['renderer_id'] == RID else [])
        changed_corners += int(np.any(full != target['old_full'], axis=-1).sum())
        if changed.any():
            old_instances = np.unique(np.c_[tri[mask].ravel(), target['old_full'][mask].reshape(-1, 2)], axis=0)
            new_instances = np.unique(np.c_[tri[mask].ravel(), full[mask].reshape(-1, 2)], axis=0)
            added_corner_instances += len(new_instances) - len(old_instances)
        chart_count += uv_components(full[mask])
        file = DEST / (str(row['renderer_id']) + '.npz')
        np.savez_compressed(file, mask=mask, material_mask=material, exception_mask=exception, corner_uv=full)
        record = dict(row)
        record.update(chart_file=str(file), chart_sha256=digest(file),
                      guide_only_exact_position_seam_copies_welded=0,
                      selected_faces=int(mask.sum()), true_degenerate_faces=int((material & ~selected).sum()),
                      genuinely_subpixel_neutral_faces=int(exception.sum()),
                      neutral_exception_area_m2=policy['area_m2'],
                      maximum_exception_nominal_texel_area=policy['maximum_nominal_texel_area'],
                      area_m2=float(area[selected].sum()), density_px_per_m=np.percentile(density, [0, 10, 50, 90, 100]).tolist(),
                      uv_area=float(ua.sum()), region='cab1')
        records.append(record)
        alluv.extend(full[mask])
        owners.extend((row['renderer_id'], int(f)) for f in np.flatnonzero(mask))
    alluv, owners = np.asarray(alluv), np.asarray(owners)
    standard_pairs = overlaps(alluv, tolerance=2e-7)
    strict_pairs = exact_positive_sat(alluv, tolerance=1e-10)
    assert len(standard_pairs) == 0, 'Existing SAT threshold did not pass'
    assert all(RID not in owners[pair, 0] for pair in strict_pairs), 'Handbrake still overlaps at stricter threshold'
    # Additional threshold finds only pre-existing subpixel float32 slivers in
    # two unrelated rows. Report them; do not claim stricter global zero.
    baseline_uv = np.asarray(all_baseline_uv)
    baseline_owners = np.asarray(all_baseline_owners)
    baseline_pairs = exact_positive_sat(baseline_uv, tolerance=1e-10)
    original_pairs = {tuple(map(tuple, baseline_owners[p])) for p in baseline_pairs}
    numerical = []
    for pair in strict_pairs:
        identity = tuple(map(tuple, owners[pair]))
        assert identity in original_pairs
        a, b = alluv[pair].astype(np.float64)
        e = np.concatenate([np.roll(a, -1, axis=0) - a, np.roll(b, -1, axis=0) - b])
        axes = np.c_[-e[:, 1], e[:, 0]]
        axes /= np.maximum(np.linalg.norm(axes, axis=1)[:, None], 1e-30)
        pa, pb = axes @ a.T, axes @ b.T
        width = np.minimum(pa.max(1), pb.max(1)) - np.maximum(pa.min(1), pb.min(1))
        numerical.append(dict(owners=owners[pair].tolist(), minimum_SAT_width_pixels=float(width.min() * 4096)))
    assert all(digest(path) == h for path, h in source_hashes.items())
    repair = dict(method='Fixed original atlas;20 independent metric planar face guides placed in conservative empty rectangles',
                  original_global_chart_failure_pairs=27, handbrake_source_faces=seeds.tolist(),
                  moved_source_faces=20, changed_UV_corners=changed_corners,
                  added_AO_vertex_corner_instances=added_corner_instances,
                  no_global_repack=True, original_other_chart_coordinates_exact=True,
                  padding_pixels=12, conservative_reserved_pixels_added=int(reserved.sum()) - occupancy_before,
                  texture_size_unchanged=True, placements=placements,
                  original_chart_components=old_chart_count, new_chart_components=chart_count)
    summary = dict(status='passed_chart_preflight_requires_bake_coverage_and_visual', region='cab1', config=cfg,
                   width=4096, height=4096, chart_count=chart_count,
                   chart_count_method='Actual UV edge-connected source-face components',
                   chart_bounding_occupancy=float(reserved.mean()),
                   chart_bounding_occupancy_method='Conservative retained triangle AABBs plus12px and new padded rectangles',
                   real_uv_area=sum(r['uv_area'] for r in records), area_m2=sum(r['area_m2'] for r in records),
                   receiver_count=len(records), nondegenerate_faces=len(alluv), nonfinite=0,
                   collapsed_real_charts=0, non_equivalent_overlaps=0, equivalent_native_duplicate_pairs=[],
                   padding_texels=12, elapsed_seconds=time.time() - started, rows=records,
                   local_handbrake_guide_repair=repair, SAT_tolerance_unchanged=2e-7,
                   extra_SAT=dict(all_positive_chart_faces_included=len(alluv), tolerance=1e-10,
                                  handbrake_overlap_pairs=0, unchanged_preexisting_other_row_pairs=numerical),
                   source_geometry_normals_UV0_corner_order_preserved=True,
                   no_neutral_exception_changes=True, source_hashes_unchanged=source_hashes)
    (DEST / 'charts.json').write_text(json.dumps(summary, indent=2) + '\n')
    coverage = audit_region('cab1')
    result = {k: v for k, v in summary.items() if k not in ('rows', 'source_hashes_unchanged')}
    result['coverage'] = {k: v for k, v in coverage.items() if k != 'rows'}
    (DEST / 'local-guide-repair.json').write_text(json.dumps(result, indent=2) + '\n')
    print('CAB1_FIXED_LOCAL_REPAIR_PASSED', json.dumps(dict(receivers=len(records),
          faces=len(alluv), moved_faces=20, changed_corners=changed_corners,
          extra_vertex_instances=added_corner_instances, neutral_faces=coverage['neutral_exception_faces'],
          neutral_area_m2=coverage['neutral_exception_area_m2'], zero_pixel_area_m2=coverage['zero_pixel_area_m2'],
          unchanged_subthreshold_pairs=len(numerical), elapsed_seconds=time.time() - started)), flush=True)


if __name__ == '__main__':
    local_fixed_atlas_repair()

