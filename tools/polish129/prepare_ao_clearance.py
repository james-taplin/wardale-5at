from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2];receipt=json.loads(Path(sys.argv[1]).read_text());bundle=Path(receipt['candidate']);pin=hashlib.sha256(bundle.read_bytes()).hexdigest();assert pin==receipt['candidate_sha256']
dest=R/'tools/ao129_clearance';out=R/'reference/cp129_polish/ao_clearance_v2';assert not dest.exists() and not out.exists();dest.mkdir();out.mkdir()
for p in (R/'tools/ao129').glob('*.py'):
 s=p.read_text().replace('reference/cp129_polish/ao','reference/cp129_polish/ao_clearance_v2').replace('build_out/polish129_geometry_final/Wardale 5AT',bundle.parent.relative_to(R).as_posix()).replace('035be6822a6302f8909ac59776535a2ba1884674f3f25cdfa8d9a98eb6ea2102',pin)
 (dest/p.name).write_text(s)
(out/'source-pin.json').write_text(json.dumps(dict(candidate=str(bundle),sha256=pin,source_receipt=str(Path(sys.argv[1]).resolve()),reason='User identified exposed drain/control interference. Superseded initial bake retained as rejected evidence; fresh charts and bakes on corrected routes.'),indent=2))
print(str(dest),pin,flush=True)
