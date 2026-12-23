"""Check a fresh game-startup log against the exact installed candidate."""
from pathlib import Path
import argparse,hashlib,json,re
R=Path(__file__).resolve().parents[2];P=R/'reference/cp129_polish';D=R/'build_out/polish129_ao_final'
ap=argparse.ArgumentParser();ap.add_argument('log',type=Path);args=ap.parse_args()
receipt=json.loads((D/'installation-receipt.json').read_text(encoding='utf-8-sig'))
assert hashlib.sha256(Path(receipt['installed_bundle']).read_bytes()).hexdigest()==receipt['candidate_sha256']
lines=args.log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
matches=[]
for vehicle in ['PROTO5AT','PROTO5AT_tender']:
 for prefix in ['Finalized prefab for ','Successfully loaded car type ']:
  found=[dict(line=i+1,text=s)for i,s in enumerate(lines)if s.strip()=='[DVCustomCarLoader] '+prefix+vehicle]
  assert found,('Missing actual runtime registration',prefix,vehicle)
  matches.extend(found)
assert any("[PROTO5AT] Version '1.0.3-test129-strong'. Loading." in s for s in lines),'Not a fresh test129 startup'
errors=[dict(line=i+1,text=s)for i,s in enumerate(lines)if re.search(r'Error loading car from PROTO5AT|Unknown livery id: PROTO5AT|ExplosionModelHandlerProxy\.AfterImport|SerializationUtility\.DeserializeJaggedArray',s)]
assert not errors,errors
result=dict(status='passed_live_CCL_startup_registration',candidate_sha256=receipt['candidate_sha256'],log=str(args.log),log_sha256=hashlib.sha256(args.log.read_bytes()).hexdigest(),evidence=matches,prior_explosion_import_and_unknown_livery_errors_absent=True,scope='Fresh actual game startup and both CCL registrations; no driving session, spawned-vehicle control, save migration, continuous-motion, VR or performance acceptance.')
(P/'runtime-startup-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
