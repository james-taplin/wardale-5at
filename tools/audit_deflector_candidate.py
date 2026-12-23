"""Compare the deflector candidate against the previous 0.9.7 bundle.

Mesh and MeshFilter differences are reported separately: the normal/damaged
state meshes are generated after the targeted authoring change. All other
serialized object types must remain identical after semantic normalization.
"""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'tools/audit_builtin094.py').read_text()
exec(compile(source[:source.index('b=Bundle(a.baseline)')],'bundle_helpers','exec'))
before,after=Bundle(a.baseline),Bundle(a.candidate)
rows=[]
for kind in sorted({o.type.name for o in before.env.objects}|{o.type.name for o in after.env.objects}):
    if kind=='AssetBundle':continue
    left,right=before.inventory(kind),after.inventory(kind)
    rows.append(dict(kind=kind,unchanged=left==right,removed=sum((left-right).values()),added=sum((right-left).values()),expected_geometry_change=kind in ('Mesh','MeshFilter')))
unexpected=[r for r in rows if not r['unchanged'] and not r['expected_geometry_change']]
report=dict(baseline=str(a.baseline),candidate=str(a.candidate),baseline_sha256=sha(a.baseline.read_bytes()),candidate_sha256=sha(a.candidate.read_bytes()),unexpected_changes=unexpected,results=rows,
    limitation='Mesh differences are reported, not independently proven to be only the deflectors. Targeted Editor checks and isolated authoring traversal provide that evidence before native state batching.')
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(unexpected_changes=unexpected,changed=[r for r in rows if not r['unchanged']]),indent=2))
sys.exit(bool(unexpected))
