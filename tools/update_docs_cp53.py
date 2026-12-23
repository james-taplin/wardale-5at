"""Keep current release, operating docs and handover consistent with verified evidence."""
from pathlib import Path
import hashlib,json,re,shutil,sys
R=Path(__file__).resolve().parents[1];release='build_out/release0210_model_panel_paint_final';O=R/release
installed='--installed' in sys.argv;state='installed' if installed else 'staged'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bundle=sha(O/'Wardale 5AT/ccl_bundle')
files=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
patch=f'''0.2.10 {state} on 12 October 2026. The whistle lever now has a fixed backhead flange, bearing supports and spindle at its existing pivot. Both main rods have a gradual lateral offset at the small end, clearing the crosshead/slippers by at least 11 mm across all nine reverser clips, 48 wheel phases and all three LODs. Their big ends retain the original wheel-pin plane. The gunmetal gudgeon pins extend through the small-end eyes. Expansion-link foot pins ended at the same 1.240 m plane as the eccentric-rod eyes; their outer caps/bevels now stand 16 mm proud. Mesh positions change only laterally on those parts. All animated transforms, linkage centres, clips, UV channels, material slots, colliders and simulation data are retained.

The yellow domed nose retains its exact shape and texture layout. Analytic normals for its existing 300 x 725 mm ellipse replace uneven averaged normals around the tiny pole, reducing the radial pucker. This is distinct from the earlier straight shed-shadow line that James confirmed disappeared with different light. Before/after renders: renders/cp53_bearings_baseline_final and cp53_bearings_final_v3. The first two geometry candidates caught unextended reduced-LOD gudgeon caps, including one decimated cap just outside the initial radius selector. Their failed checks are retained at cp53_bearings_final and cp53_bearings_final_v2; the second bundle is preserved under reference/cp53_geometry_notes/rc2. They are not the release result. James confirmed the previously suspected disconnected running gear was a false alarm; no connection/animation repair was made.

Paint: DVRT = very dirty black; DVRT New (DVRT_New) = clean blue. The original material is now dirty DVRT, with a pristine blue substitute using the same canonical material name. Skin Manager 4.4.1 indexes original-material names, treats them as DVRT defaults and uses DVRT_New as its pristine alternative. The previous black substitute's _DVRT name was absent from that lookup, leaving black texture instances stale when panels repainted to blue. This was reproduced with the installed Skin Manager CarMaterialData and TextureUtility against exported 0.2.9 (35 checks). Repeated material and actual-renderer repaint checks cover both vehicles' moving panels and their LODs. Existing albedo, metallic/smoothness and normal-map bytes are unchanged. The precise reason a particular live external-interactable panel missed its initial native material pass was not established; correcting the standard fallback contract resolves the reproduced stale-material path. No runtime helper, repaint-command change or additional dependency is added.

The previous 0.2.9 editor checks applied native substitutions directly and did not test Skin Manager's fallback; their success did not prove the live transition worked. Preserve this regression check in later releases. Keep one canonical vehicle variant per engine/tender, native paints and the existing four-K artwork. Do not revive the rejected radio/catalogue DLL approach.

Release: {release}/Wardale 5AT; bundle SHA256 {bundle}. Installer: tools/InstallModelPaint0210.ps1, guarded to the verified ten-file 0.2.9 install, with backup/rollback. Build.ps1 builds only. Archive, audit and receipts are in the release directory. Rear-door collision, cab controls, fire window, brakes/heat, water glass, ancillary simulation, career licence/prices/spawning and separate skin packages are retained. The game was closed before deployment if an installation receipt is present. Latest in-game appearance, repaint transitions and door operation remain next-drive acceptance; do not describe editor checks as a driving test.
'''
for name in files:
 p=R/name;t=p.read_text(encoding='utf-8-sig')
 marker='\n## Patch 0.2.10\n'
 if marker in t:t=t[:t.index(marker)]
 if name=='README.txt':
  lines=t.splitlines();lines[0]=f'Wardale 5AT 0.2.10 — checkpoints 52–53; {state} 12 October 2026';t='\n'.join(lines)+'\n'
  a=t.index('INSTALLATION / SOURCE');b=t.index('Source texture provenance:',a)
  t=t[:a]+f'INSTALLATION / SOURCE\nCurrent release: {release}/Wardale 5AT.\nState: {state}. Deployment and rollback hashes are recorded on installation.\nInstaller: tools/InstallModelPaint0210.ps1; guarded to verified installed 0.2.9.\nBuild.ps1 builds only.\n'+t[b:]
 elif name=='HANDOFF.md':
  a=t.index('Updated ');b=t.index('\n\n',a)
  t=t[:a]+f'Updated 12 October 2026. Checkpoints 52–53: **Wardale 5AT 0.2.10 {state}**. Fixed standard Skin Manager paint fallback for movable panels, added whistle mounting support, cleared main rods from crossheads, separated expansion-link pin faces and smoothed nose normals at all LODs. The apparent disconnected linkage was a false alarm. Release `{release}`; bundle SHA256 `{bundle}`. All UVs, texture bytes, animation pivots/clips and simulation/career data retained. Latest live acceptance pending.'+t[b:]
  a=t.index('- Current ',t.index('## Current release and fixes'));b=t.index('\n',a)
  t=t[:a]+f'- Current {state} release: `{release}/Wardale 5AT`; receipt: `{release}/installation_receipt.json` (created on installation). Previous verified 0.2.9 receipt: `build_out/release029_tender_sides_paints/installation_receipt.json`.'+t[b:]
  t=t.replace('Current export/source comparison: `tools/audit_release029.py`','Current export/source comparison: `tools/audit_release0210.py`')
 elif name in ('FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md'):
  lines=t.splitlines();lines[0]=f'Checkpoints 52–53 — 12 October 2026. Wardale 5AT 0.2.10 {state}.';t='\n'.join(lines)+'\n'
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  a=t.index('\n\n')+2;b=t.index('\n\n',a)
  t=t[:a]+f'12 October 2026. Model 0.2.10 {state}; release: {release}. Separate skin packages unchanged by this pass. Read with the operating guide and HANDOFF.md. This report describes the serialized CCL implementation and separates implemented behavior, editor tests and pending driving acceptance.'+t[b:]
 elif name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.9 installed on 12 October 2026',f'Model 0.2.10 {state} on 12 October 2026',1).replace('Model 0.2.10 staged on 12 October 2026',f'Model 0.2.10 {state} on 12 October 2026',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  a=t.index('Please independently review');b=t.index('\n\n',a)
  t=t[:a]+f'Please independently review Wardale 5AT 0.2.10 {state}: standard Skin Manager repaint fallback and the focused bearing/whistle/nose corrections. Begin read-only and return evidence before changes. Review actual fallback transitions, all LODs and preservation of UVs, pivots and native simulation. Keep one canonical variant per vehicle. Agree ownership before concurrent edits.'+t[b:]
  t=t.replace('build_out/release029_tender_sides_paints/Wardale 5AT/ccl_bundle',release+'/Wardale 5AT/ccl_bundle',1)
  t=re.sub(r'Bundle SHA256: [^\n]+',f'Bundle SHA256: {bundle}.',t,count=1)
  if installed:t=t.replace('Mods/PROTO 5AT (0.2.9)','Mods/PROTO 5AT (0.2.10)',1)
 t+=marker+'\n'+patch;p.write_text(t,encoding='utf-8')
for name in files[:4]:shutil.copy2(R/name,O/'Wardale 5AT'/name)
if installed:
 receipt=json.loads((O/'installation_receipt.json').read_text(encoding='utf-8-sig'));receipt.setdefault('originalInstalledHashes',dict(receipt['installedHashes']))
 for name in files[:4]:
  shutil.copy2(R/name,Path(receipt['destination'])/name);receipt['installedHashes'][name]=sha(O/'Wardale 5AT'/name)
 (O/'installation_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 manifest=json.loads((O/'release_manifest.json').read_text())
 for row in manifest['files']:row['sha256']=sha(O/'Wardale 5AT'/row['name'])
 (O/'release_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Current docs and handover updated: 0.2.10 '+state)
