"""Tender0 oil-master disposable-guide numerical seam correction.

Run the unchanged chart_full source with one exact path added to its existing
<1e-12 nominal-zero guide rule. No source file, inventory, native geometry,
normal, paint UV, density, padding or SAT tolerance is edited.
"""
from pathlib import Path
import ast
import hashlib
import json
import shutil
import sys
import time

import numpy as np

R = Path(__file__).resolve().parents[2]
P = R / 'reference/cp129_polish/ao_clearance_v2'
DEST = P / 'full/tender0'
PATH = 'PROTO5AT_tender_interactables/Control oil_master/tender_ctl_oil_master'
RID = -2438459444019005295
MID = 2163156281223854127


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    started = time.time()
    assert not (DEST / 'charts.json').exists(), 'Refuse to overwrite accepted charts'
    source = Path(__file__).with_name('chart_full.py')
    inventory = P / 'geometry-inventory.json'
    inv = json.loads(inventory.read_text())
    row = next(r for r in inv['renderers'] if r['renderer_id'] == RID)
    assert row['path'] == PATH and row['mesh_id'] == MID and row['lod'] == 0
    mesh_path = Path(inv['meshes'][str(MID)]['file'])
    z = np.load(mesh_path)
    v = z['vertices']
    guide = v.copy()
    guide[abs(guide) < 1e-12] = 0
    changed = guide != v
    displacement = np.linalg.norm(guide - v, axis=1)
    assert changed.any() and displacement.max() < 1e-12
    mx = np.asarray(row['matrix'])
    world = v @ mx[:3, :3].T + mx[:3, 3]
    fixed = guide @ mx[:3, :3].T + mx[:3, 3]
    hashes = {str(path): digest(path) for path in (source, inventory, mesh_path)}
    backup = DEST / 'numerical_seam_failure'
    assert not backup.exists(), 'Refuse to overwrite original failure evidence'
    backup.mkdir()
    for path in DEST.glob('*.npz'):
        shutil.copy2(path, backup / path.name)
    tree = ast.parse(source.read_text())
    altered = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'seam_paths' for t in node.targets):
            assert isinstance(node.value, ast.List)
            node.value.elts.append(ast.Constant(PATH))
            altered += 1
    assert altered == 1
    ast.fix_missing_locations(tree)
    old_argv = sys.argv
    try:
        sys.argv = [str(source), '--region', 'tender0']
        exec(compile(tree, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source)})
    finally:
        sys.argv = old_argv
    assert all(digest(path) == h for path, h in hashes.items())
    sys.path.insert(0, str(Path(__file__).parent))
    from audit_full import audit_region
    coverage = audit_region('tender0')
    charts = json.loads((DEST / 'charts.json').read_text())
    result = dict(status='passed_original_chart_gate_with_bounded_numeric_guide_seam_requires_bake',
                  renderer_id=RID, mesh_id=MID, path=PATH,
                  previous_positive_area_pairs=5,
                  diagnosed_wrap_source_faces=[1080, 1081, 1082, 1125, 1126, 1127],
                  operation='Exact renderer only: guide coordinates with absolute value below1e-12 become zero',
                  changed_disposable_guide_coordinates=int(changed.sum()),
                  maximum_local_guide_displacement_m=float(displacement.max()),
                  maximum_world_guide_displacement_m=float(np.linalg.norm(fixed - world, axis=1).max()),
                  exact_world_unique_positions_before=len(np.unique(world, axis=0)),
                  exact_world_unique_positions_after=len(np.unique(fixed, axis=0)),
                  source_geometry_normals_UV0_inventory_and_chart_full_byte_exact=True,
                  unchanged_source_hashes=hashes,
                  config=charts['config'], non_equivalent_overlaps=charts['non_equivalent_overlaps'],
                  coverage={k: val for k, val in coverage.items() if k != 'rows'},
                  elapsed_seconds=time.time() - started,
                  limits=['No bake, real GPU coverage, shader, motion or visual acceptance inferred'])
    (DEST / 'numerical-guide-repair.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'maximum_local_guide_displacement_m',
                     'exact_world_unique_positions_before', 'exact_world_unique_positions_after',
                     'non_equivalent_overlaps')}), flush=True)


if __name__ == '__main__':
    main()

