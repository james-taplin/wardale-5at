"""Pin the established AO pipeline to a fresh final geometry receipt/cache."""
from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2];receipt=json.loads(Path(sys.argv[1]).read_text());bundle=Path(receipt['candidate']);pin=hashlib.sha256(bundle.read_bytes()).hexdigest();assert pin==receipt['candidate_sha256']
dest=R/'tools/ao129';dest.mkdir(exist_ok=True);out=R/'reference/cp129_polish/ao';out.mkdir(exist_ok=True)
rows=json.loads((R/'reference/cp129_polish/baseline.json').read_text())['renderers'];mapping={r.get('archived_mesh_id'):r['mesh_id'] for r in rows}
for path in (R/'tools/ao128').glob('*.py'):
    s=path.read_text();s=s.replace("reference/cp128_ao","reference/cp129_polish/ao")
    s=s.replace("build_out/artwork127_tender_only_charging/Wardale 5AT/ccl_bundle",bundle.relative_to(R).as_posix())
    s=s.replace('5cfa2b91d296584026e0ba5782deabcd730e7c8f43d187a1cf351b87fd64a666',pin)
    s=s.replace('build_out/artwork128_dvrt_dirty_front/Wardale 5AT',bundle.parent.relative_to(R).as_posix())
    s=s.replace('6a19a85d90109a3b1f53b0314a576783024895e111a318d4312a1850d5962f3d',pin)
    s=s.replace('5AT/AO128/','5AT/AO129/')
    for old in [-6197623814222402262,-7653387732132638742]:
        assert old in mapping,old;s=s.replace(str(old),str(mapping[old]))
    target=dest/path.name
    if target.exists():assert target.read_text()==s,('Refuse changing active pipeline',target)
    else:target.write_text(s)
(out/'source-pin.json').write_text(json.dumps(dict(candidate=str(bundle),sha256=pin,source_receipt=str(Path(sys.argv[1]).resolve()),exception_id_mapping={str(k):mapping[k] for k in [-6197623814222402262,-7653387732132638742]}),indent=2))
print(dest,pin)
