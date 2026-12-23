"""Stage verified 0.9.5; install only after the caller verifies the game is closed."""
from pathlib import Path
import argparse, datetime, hashlib, json, shutil, zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build_out/release095_physical_primer';PACK=OUT/'Wardale 5AT'
MODS=Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods');DEST=MODS/'PROTO 5AT'
arg=argparse.ArgumentParser();arg.add_argument('--install',action='store_true');args=arg.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
audit=json.loads((OUT/'checks/preservation.json').read_text());assert audit['failures']==0
assert 'TOTAL 1852 checks; 0 failures' in (OUT/'validation.txt').read_text()
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
assert 'Checks: 270; failures: 0' in (OUT/'checks/primer-checks.txt').read_text()
assert sha(PACK/'ccl_bundle')==audit['candidate_sha256']
status='installed' if args.install else 'candidate built; 0.9.4 remains installed'
header=(f'Checkpoint 62 — 14 October 2026. Wardale 5AT 0.9.5 {status}.\n'
 'Combined physical prime/ignite fills or tops up the existing 3.643 L burner buffer using tender fuel. MAIN and stored charge are required. With the tender master shut/disconnected, a powered press draws electrical energy but adds no fuel and does not ignite, even with fuel already in the buffer. Generator operation does not bypass this interlock or remove the primer load.\n'
 'Verified package: build_out/release095_physical_primer. Native CCL configuration only; all model, UV, texture, animation, existing continuous-firing and auxiliary calibrations are retained.\n'
 '0.9.4 built-in skin data retained byte-for-byte; moving-panel paint/cold-light corrections remain.\n'
 'Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.\n'
 'Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.\n'
 'Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_095.md.\n\n')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig');start=t.find('\n\n')
 t=header+t[start+2:]
 t=t.replace('and atomiser, prime once and ignite separately. Fire/feed by hand; the installed\nFireman Assistant is not oil-aware. MAIN must be switched on manually.',
 'and atomiser, turn MAIN on and press the backhead prime/ignite button once.\nF4 Light Fire uses the same combined request. Fire/feed by hand; the installed\nFireman Assistant is not oil-aware. MAIN must be switched on manually.')
 t=t.replace('- Shovel action supplies priming oil; ignition button lights it. They are separate\n  actions. Native Light Fire remains available.',
 '- The physical backhead button and F4 Light Fire fill/top up the existing burner\n  buffer and ignite in one request, gated by MAIN, charge and tender oil master.\n  F4 Shovel retains its inherited separate 0.6 L manual charge; it is not needed\n  for the combined start.')
 p.write_text(t,encoding='utf-8')
p=ROOT/'docs/5AT_OPERATING_GUIDE.md';t=p.read_text(encoding='utf-8-sig')
t=header+t[t.find('\n\n')+2:]
t=t.replace('| Ignition | Light the primed burner |','| Backhead prime/ignite button / F4 Light Fire | Fill/top up the burner buffer and ignite in one request; MAIN, charge and tender supply required |')
t=t.replace('4. Open the tender oil master. Set atomiser fully open for the first test, admit a modest oil feed and open the damper.',
 '4. Turn MAIN on and confirm charge/voltage. Open the tender oil master. Set atomiser fully open for the first test, admit a modest oil feed and open the damper.')
t=t.replace('5. Prime once with the Shovel action, then use ignition. These are separate actions. If ignition fails, inspect supply and control settings before repeating priming.',
 '5. Press the existing backhead prime/ignite button once (or use F4 Light Fire). It fills/top ups the existing buffer, up to 3.643 L, from actual tender fuel and ignites. No separate Shovel action is needed. The tender master must be open. With MAIN on but master closed/disconnected, the press only draws electrical energy; it cannot add fuel or ignite, even with residual fuel. MAIN off or a flat battery disables it. The dynamo may replenish charge but does not bypass the load or interlock. If it fails, inspect supply and settings before repeating. F4 Shovel remains the inherited separate 0.6 L manual charge, not this combined electrical operation.')
p.write_text(t,encoding='utf-8')
p=ROOT/'docs/NEXUS_RELEASE_DRAFT.md';t=p.read_text(encoding='utf-8-sig').replace('0.9.4, installed 14 October 2026',f'0.9.5, {status} on 14 October 2026').replace('RELEASE_ACCEPTANCE_094.md','RELEASE_ACCEPTANCE_095.md')
lines=t.splitlines();lines[2]=f'Draft for a public beta. Current local test version: 0.9.5, {status} on 14 October 2026. Publish after the acceptance results in `RELEASE_ACCEPTANCE_095.md` are recorded and the final package version is chosen.';t='\n'.join(lines)+'\n'
t=t.replace('with separate priming and ignition','with a physical combined prime/ignite button')
t=t.replace('prime once with the Shovel action and use ignition separately','turn MAIN on and press the backhead prime/ignite button once (F4 Light Fire also works)')
if '## Changes in 0.9.5' not in t:t=t.replace('## Changes in 0.9.4','## Changes in 0.9.5\n\nThe existing backhead button now fills/top ups the burner buffer and ignites with one press. It uses actual tender fuel and requires MAIN and battery charge. A closed/disconnected tender shutoff blocks fuel and ignition but retains a momentary powered electrical load, regardless of dynamo state. Model, paints and normal firing calibration are unchanged.\n\n## Changes in 0.9.4')
p.write_text(t,encoding='utf-8')
p=ROOT/'docs/5AT_LOCOMOTIVE_REPORT.md';t=p.read_text(encoding='utf-8-sig');t=header+t[t.find('\n\n')+2:]
t=t.replace('Model 0.9.4 is installed from the validated package at the path above.',f'Model 0.9.5 is {status} from the validated package at the path above.')
t=t.replace('The Shovel action supplies a small priming charge; ignition is separate.',
 'The physical backhead button/F4 Light Fire fill/top up the existing 3.643 L burner buffer and ignite together, gated by MAIN, stored charge and tender master. A powered blocked press still has an electrical load. F4 Shovel retains its separate inherited 0.6 L manual charge and is not needed for the combined start.')
p.write_text(t,encoding='utf-8')
accept=ROOT/'docs/RELEASE_ACCEPTANCE_095.md'
if not accept.exists():
 t=(ROOT/'docs/RELEASE_ACCEPTANCE_094.md').read_text().replace('0.9.4','0.9.5').replace('Installed 14 October 2026.', '0.9.5 built 14 October 2026; installation status is recorded in HANDOFF.md.')
 t=t.replace('## Test setup','## Targeted 0.9.5 checks\n\n- Cold pair, MAIN on, tender master open: one physical button press fills the buffer and lights the fire. No F4 Shovel action. Repeat using F4 Light Fire.\n- MAIN on, tender master shut: press with generator off, then on. No fuel transfer or ignition; an electrical demand occurs in both cases. A running generator can offset it, so the charge gauge need not visibly fall.\n- Repeat with fuel already in the buffer but fire extinguished: a shut master still blocks ignition. Open it and press to top up/light.\n- MAIN off, then empty batteries: the button cannot transfer fuel or ignite.\n- Confirm no continued priming/load after release, normal oil feed/atomiser/startup remain usable, and fuel/water/air behavior remains as previously tested.\n\nAll five targeted live checks remain pending.\n\n## Test setup')
 accept.write_text(t,encoding='utf-8')
handoff=ROOT/'HANDOFF.md';t=handoff.read_text(encoding='utf-8-sig');heading='# Wardale 5AT — current handover\n\n'
if '## Checkpoint 62 —' in t:t=heading+t[t.index('## Historical checkpoint 61 —'):]
else:t=t.replace('## Checkpoint 61 —','## Historical checkpoint 61 —',1)
entry=(f'## Checkpoint 62 — 14 October 2026. 0.9.5 physical prime/ignite {status}\n\n'
 'James requested a targeted physical-control fix, then specified a full buffer charge and tender-master interlock with electrical consumption even when the generator runs. Existing ignition button geometry/feeder are unchanged. `Proto5ATPrimer.cs` adds ten supported native CCL arithmetic/transfer definitions, ordered before the firebox, plus one input to the existing electrical power sum. The old request port remains EXTERNAL_IN for the physical button and native F4 Light Fire. A request snapshots a MAIN-gated 150 W load, checks charge/master, fills actual remaining buffer space (max 3.643 L), and authorizes ignition. Standard firebox/feeder reset ends the request after one tick; zero admitted availability prevents smoothing tails from adding fuel. No DLL, runtime patch, new dependency or controls. Normal oil feed, atomiser cold-start behavior, draught, thermal/burn-time calibration are unchanged. F4 Shovel remains its separate native 0.6 L manual transfer; combined start does not require it.\n\n'
 '150 W is an explicit gameplay approximation for the momentary electric primer/igniter, not a sourced real-5AT rating. Load is independent of generator state; a running dynamo can offset the draw. Normal resource-consumption difficulty settings apply. Charge gating fully enables above 1 J in the local 1 MJ bank, rejects zero charge, and fades within that final joule. A disconnected tender has zero master/fuel via existing broadcasts. This change fills the established eight-second buffer; it does not enlarge it or claim that a single isolated charge raises a cold boiler to working pressure without normal firing.\n\n'
 'Validation: build 1,852/0, states 324/0, paints 54/0, catalogue 32/0, career 16/0; zero warnings. Native primer fixture 270/0 spans 1 ms to 1 s: open/shut/residual-buffer/master, MAIN off, flat, empty/partial fuel, top-up, and generator-on with closed supply, including actual native feeder/button reset and electrical consumption event. Uses installed native implementations and inactive ButtonNonVR.SetValue event path; not real mouse/VR/HUD interaction or full game boot. Repeated on regenerated serialized source prefabs. First five failed assertions expected FIRE_ON with no fuel; native firebox correctly extinguishes empty fire, so expectation corrected, no implementation change.\n\n'
 f'Protected-data audit {audit["checks"]}/0 compares complete normalized 604 meshes, 42 textures, animation/controllers, all existing transforms/renderers/materials/colliders/lights and MonoBehaviours, allowing only the ten named nodes, references/order additions, PowerSum.P4, pack version and pre-existing randomized damage-mesh GUID labels. All 24 built-in skin definition/maps are byte-identical to 0.9.4. Bundle SHA256 `{audit["candidate_sha256"]}`. Audit development initially missed path hash suffixes and the parallel serialized reference list; both corrected with full diagnostics retained. Stage: `build_out/release095_physical_primer`; checks/receipts alongside it.\n\n'
 'Next: record the five targeted live checks in `docs/RELEASE_ACCEPTANCE_095.md`. No new geometry pass or unrelated fixes. Public Nexus publication remains pending.\n\n')
handoff.write_text(heading+entry+t[len(heading):],encoding='utf-8')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,PACK/name)
protected_file=OUT/'protected_optional_files.json'
if not protected_file.exists():save(protected_file,{p.relative_to(MODS).as_posix():sha(p) for folder in ['5AT_SOL_Liveries_4K','5AT_Wardale_Liveries','Wardale_Brakes'] for p in (MODS/folder).rglob('*') if p.is_file()})
protected=json.loads(protected_file.read_text());assert all(sha(MODS/p)==h for p,h in protected.items())
files=sorted(p for p in PACK.rglob('*') if p.is_file());assert len(files)==34
records=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
archive=OUT/'PROTO5AT-0.9.5-candidate.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
 assert len(z.infolist())==34
 for row in records:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
save(OUT/'candidate_sha256.json',{'timestamp_utc':now,'version':'0.9.5','files':records,'archive_sha256':sha(archive)})
save(OUT/'release-validation.json',{'timestamp_utc':now,'version':'0.9.5','status':status,'checks':{'build':1852,'native_primer':270,'preservation':audit['checks']},'failures':0,'warnings':0,'game_acceptance_pending':True})
if args.install:
 assert json.loads((DEST/'Info.json').read_text())['Version']=='0.9.4'
 assert sha(DEST/'ccl_bundle')==audit['baseline_sha256']
 previous={p.relative_to(DEST).as_posix():sha(p) for p in DEST.rglob('*') if p.is_file()}
 for p in files:
  target=DEST/p.relative_to(PACK);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);assert sha(p)==sha(target)
 assert all(sha(MODS/p)==h for p,h in protected.items())
 save(OUT/'installation_receipt.json',{'timestamp_utc':now,'version':'0.9.5','previous_version':'0.9.4','destination':str(DEST),'files_verified':records,'previous_hashes':previous,'optional_files_unchanged':protected,'game_acceptance_pending':True})
for name in ['NEXUS_RELEASE_DRAFT.md','RELEASE_ACCEPTANCE_095.md','5AT_OPERATING_GUIDE.md','5AT_LOCOMOTIVE_REPORT.md']:shutil.copy2(ROOT/'docs'/name,OUT/name)
shutil.copy2(handoff,OUT/'HANDOFF.md')
print(f'0.9.5 {status}: 34 package/archive files verified; {len(protected)} separate mod/skin files unchanged.')
