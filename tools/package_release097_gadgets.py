"""Package the combined 0.9.7 test candidate after its targeted checks pass."""
from pathlib import Path
import shutil
import argparse,hashlib,json,zipfile
parser=argparse.ArgumentParser();parser.add_argument('--exterior',action='store_true');parser.add_argument('--cubby',action='store_true');args=parser.parse_args();args.exterior=args.exterior or args.cubby
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/('build_out/release097_cubby' if args.cubby else 'build_out/release097_exterior_gadgets' if args.exterior else 'build_out/release097_gadgets');PACK=OUT/'Wardale 5AT'
assert 'TOTAL 1875 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
fixture=ROOT/('build_out/cp75_cubby_review/checks.txt' if args.cubby else 'build_out/cp74_exterior_gadget_review/checks.txt' if args.exterior else 'build_out/cp72_gadget_review/checks.txt')
assert 'failures: 0' in fixture.read_text()
audit=json.loads((OUT/'preservation-audit.json').read_text());assert audit['failures']==0
if args.cubby:
    bundle_hash=hashlib.sha256((PACK/'ccl_bundle').read_bytes()).hexdigest()
    assert audit['candidate_sha256']==bundle_hash
    assert 'Bundle SHA256: '+bundle_hash in fixture.read_text()
previous=ROOT/'build_out/release097_integrated/Wardale 5AT'
for name in ('UNLICENSE','PERMISSIONS.txt'):shutil.copyfile(previous/name,PACK/name)
for name in ('FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md'):
    file=PACK/name
    if file.exists():file.unlink()
readme=(previous/'README.txt').read_text()
readme=readme.replace('WARDALE 5AT 0.9.7 - EXPERIMENTAL','''WARDALE 5AT 0.9.7 - EXPERIMENTAL

CAB GADGET PLACEMENT
Native gadget mounting is supported on fixed cab side walls, both sides of
the rear wall, exposed wheelwell tops/sides and clear patches of the backhead.
Doors, moving windows, roof hatch, gauges and control travel are excluded.
Mounting follows the visible surface; a large flat gadget still needs a
sufficiently flat, clear area. Follow the normal gadget mounting, fastening
and soldering requirements for the item you are using.

Powered gadgets use the MAIN breaker. Speed, firing fuel, lubricant and sand
standard readings are mapped explicitly. Gadget availability still depends
on each item's native requirements. No MU is added, and diesel-specific
instruments are not given invented readings. Native control gadgets can use
the existing locomotive controls; repurposed HUD/control slots retain their
5AT meaning. Per-gadget electrical consumption is not separately simulated.

MODEL POLISH
Smoke deflectors now curve gently towards the boiler at the top while their
lower sections stay upright. Existing paint layout and textures are retained.
''')
assert 'CAB GADGET PLACEMENT' in readme
if args.exterior:
    readme=readme.replace('MODEL POLISH\n','''FLAT EXTERIOR GADGET PLACEMENT
Fixed exterior mounting areas are also supported on the locomotive and tender.
Only verified flat vertical or horizontal panels are included: suitable cab
and firebox sides, running boards, valance panels, the straight lower parts of
the deflectors, fixed end panels and tender sides/top/deck. Curved shoulders,
the boiler barrel, roof and sloping decks are excluded. Moving doors/hatches,
filler access, ladders, handles and existing fittings have clearance exclusions.
The normal native gadget footprint/vehicle requirements still apply.

Locomotive exterior gadgets use MAIN, like cab gadgets. Powered tender gadgets
use the existing tender lighting supply and follow that circuit; no independent
tender gadget breaker or additional electrical-load simulation is added.

MODEL POLISH
''')
if args.cubby:
    readme=readme.replace('MODEL POLISH\n','''TENDER CUBBY GADGET PLACEMENT
The recessed cubby also has mounting surfaces on its fixed inner side/back
walls and clear chequer-floor edges. The ladder, handbrake, fuel valve and
central gangway path have exclusions. Larger gadgets still need sufficient
clearance, and native cabin-only gadget restrictions still apply to the tender.

MODEL POLISH
''')
(PACK/'README.txt').write_text(readme,encoding='utf-8')
(PACK/'CHANGELOG.txt').write_text('''WARDALE 5AT 0.9.7

- Integrated built-in 2K paint registration in the main download.
- Retained measured cab-floor clearance correction; the reported 40+ km/h
  clipping remains under investigation, not claimed fixed.
- Curved smoke deflectors with the existing paint layout retained.
- Native cab gadget mounting on side/rear walls, exposed wheelwells and
  clear backhead patches; separate surfaces, no safety collider reuse.
- MAIN-powered native gadget connection and explicit standard readings.

This candidate still needs live gadget placement/wiring/save/reload testing.
''',encoding='utf-8')
if args.exterior:
    changelog=PACK/'CHANGELOG.txt';changelog.write_text(changelog.read_text()+'\n- Adds exact flat exterior mounting panels on locomotive and tender.\n- Retains all seven cab mounting regions unchanged. Tender powered gadgets\n  follow its existing lighting supply. No new runtime DLL or dependency.\n')
if args.cubby:
    changelog=PACK/'CHANGELOG.txt';changelog.write_text(changelog.read_text()+'\n- Targeted repair: adds tender cubby inner walls and clear floor edges.\n- All 26 previous mounting meshes and existing simulation are retained.\n')
files=sorted(p for p in PACK.rglob('*') if p.is_file())
assert len(list(PACK.rglob('Info.json')))==1
assert not any(p.suffix.lower()=='.zip' for p in files)
target=OUT/'Wardale 5AT 0.9.7.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for file in files:z.write(file,file.relative_to(OUT).as_posix())
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert all(z.read(file.relative_to(OUT).as_posix())==file.read_bytes() for file in files)
report=dict(zip=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),files=len(files),bundle_sha256=hashlib.sha256((PACK/'ccl_bundle').read_bytes()).hexdigest(),live_acceptance='pending; not installed by this session')
(OUT/'package-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
