"""Record tender surface correction and two supported native paints without inventing live acceptance."""
from pathlib import Path
import hashlib,shutil,json,sys
ROOT=Path(__file__).resolve().parents[1];release='build_out/release029_tender_sides_paints';OUT=ROOT/release
installed='--installed' in sys.argv;state='installed' if installed else 'staged'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();bundle=sha(OUT/'Wardale 5AT/ccl_bundle')
names=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md','docs/CLAUDE_REVIEW_REQUEST.md']
patch=('0.2.9 '+state+' on 12 October 2026. Three unwanted raised blue beads per tender side are removed at all LODs. '
 'The physically flat side panels now use planar normals with tangent vectors kept perpendicular, eliminating the false panel divisions from uneven smooth shading. '
 'Vertex positions/counts and every UV channel remain unchanged; unused bead vertices/atlas cells are retained. Gold lining, radiused corners, roof, access pockets and functional fittings remain. '
 'SOL provided the initial constant-colour/no-shadow diagnostic; checkpoint 51 preserves it and verifies strip removal separately from the normal correction. '
 'See renders/cp51_tender_sides_baseline and cp51_tender_sides_final for both sides at all three LODs, with actual paint and constant-colour shaded surfaces.\n\n'
 'The main CCL pack now supports exactly two native paint themes: DVRT New (DVRT_New) = clean blue, DVRT = very dirty black. '
 '0.2.8 registered only DVRT with self-substitutions to blue; black artwork was present but not selectable as a native theme. '
 '0.2.9 fixes the existing CCL PaintSubstitutions and sets the initial theme to DVRT_New; no new DLL, separate required skin pack or vehicle variant is needed. '
 'The radio/catalogue still list only Wardale 5AT and Wardale 5AT Tender. Both themes retain the existing cab artwork. '
 'A saved vehicle already tagged DVRT will now display the correct black paint after loading; use the ordinary repaint command to select DVRT New for blue. Saves are not edited.\n\n'
 'Existing textures, cab/model corrections including the moving rear-door collider, control positions, animations, simulation, brake force/heat, licence prices and career spawning remain. '
 'The independent SOL/detailed-livery packages belong to their own sessions and are untouched. '
 'Validation: '+release+'/release-validation.json; source/export audit tools/audit_release029.py. '
 'Actual installed-game PaintTheme lookup and TrainCarPaint material replacement are exercised in the editor, without loading Skin Manager. '
 'Live paint-menu/repaint, latest tender appearance and rear-door operation require next-drive confirmation.\n')
for name in names:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name=='README.txt':
  lines=t.splitlines();lines[0]='Wardale 5AT 0.2.9 — checkpoint 51; '+state+' 12 October 2026';t='\n'.join(lines)+'\n'
  a=t.index('SPAWN AND PAINT');b=t.index('\nBRAKES',a)
  t=t[:a]+('SPAWN AND PAINT\nSpawn radio/catalogue have only Wardale 5AT and Wardale 5AT Tender.\nThe main CCL pack supplies two native paints: DVRT New = clean blue;\nDVRT = very dirty black. Select with the ordinary repaint command.\nBoth use their existing 4K maps and retain the cab finish. No extra skin\npack or radio DLL is required; separate repaint packs are untouched.\n')+t[b:]
  a=t.index('INSTALLATION / SOURCE');b=t.index('Source texture provenance:',a)
  t=t[:a]+('INSTALLATION / SOURCE\nCurrent release: '+release+'/Wardale 5AT.\nState: '+state+'. Deployment and rollback hashes are recorded on installation.\nInstaller: tools/InstallTenderPaints029.ps1; guarded to installed 0.2.8.\nBuild.ps1 builds only.\n')+t[b:]
 elif name in ('FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md'):
  lines=t.splitlines();lines[0]='Checkpoint 51 — 12 October 2026. Wardale 5AT 0.2.9 '+state+'.';t='\n'.join(lines)+'\n'
  t=t.replace('Current release: build_out/release028_rear_door;', 'Current release: '+release+';',1)
 elif name=='HANDOFF.md':
  a=t.index('Updated ');b=t.index('\n\n',a)
  t=t[:a]+('Updated 12 October 2026. Checkpoint 51: **Wardale 5AT 0.2.9 '+state+'**. Tender beads removed and flat-panel normals corrected at all LODs, preserving gold lining, all vertex positions and UV allocation. '
   'Native paints corrected: DVRT New = clean blue, DVRT = dirty black, with two vehicle entries. No new textures, runtime DLL or separate skin-pack dependency. '
   'Release `'+release+'`; bundle SHA256 `'+bundle+'`. Rear-door collision and all simulation/career data retained. Next-drive paint/visual/door acceptance pending.')+t[b:]
  a=t.index('\n- ',t.index('## Current release and fixes'))+1;b=t.index('\n',a)
  t=t[:a]+'- Current '+state+' release: `'+release+'/Wardale 5AT`; receipt: `'+release+'/installation_receipt.json` (created on installation). Previous installed 0.2.8 receipt: `build_out/release028_rear_door/installation_receipt.json`.'+t[b:]
  t=t.replace('Current export/source comparison: `tools/audit_release028.py`','Current export/source comparison: `tools/audit_release029.py`',1)
  t=t.replace('Verified rear-door deployment: `tools/InstallRearDoor028.ps1`, guarded to installed 0.2.7 with a ten-file backup/rollback.','Tender/paint deployment: `tools/InstallTenderPaints029.ps1`, guarded to installed 0.2.8 with a ten-file backup/rollback.',1)
 elif name.endswith('5AT_LOCOMOTIVE_REPORT.md') or name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.8 installed on 12 October 2026','Model 0.2.9 '+state+' on 12 October 2026',1)
  t=t.replace('Model 0.2.9 staged on 12 October 2026','Model 0.2.9 '+state+' on 12 October 2026',1)
 elif name.endswith('CLAUDE_REVIEW_REQUEST.md'):
  a=t.index('Please independently review');b=t.index('\n\n',a)
  t=t[:a]+('Please independently review Wardale 5AT 0.2.9 '+state+': tender side mesh/normal correction and two native base paint themes. '
   'Begin read-only and return evidence before changes. Preserve one canonical variant per vehicle and current atlas UVs; use standard CCL PaintSubstitutions, not a custom radio DLL. Agree ownership before concurrent edits.')+t[b:]
  t=t.replace('build_out/release028_rear_door/Wardale 5AT/ccl_bundle',release+'/Wardale 5AT/ccl_bundle',1)
  a=t.index('Bundle SHA256: ');b=t.index('\n',a);t=t[:a]+'Bundle SHA256: '+bundle+'.'+t[b:]
  if installed:t=t.replace('Mods/PROTO 5AT (0.2.8)','Mods/PROTO 5AT (0.2.9)',1)
 marker='\n## Patch 0.2.9\n'
 if marker in t:t=t[:t.index(marker)]
 t+=marker+'\n'+patch;p.write_text(t,encoding='utf-8')
for name in names[:4]:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
if installed:
 receipt=json.loads((OUT/'installation_receipt.json').read_text(encoding='utf-8-sig'));receipt.setdefault('originalInstalledHashes',dict(receipt['installedHashes']))
 for name in names[:4]:
  shutil.copy2(ROOT/name,Path(receipt['destination'])/name);receipt['installedHashes'][name]=sha(OUT/'Wardale 5AT'/name)
 (OUT/'installation_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 manifest=json.loads((OUT/'release_manifest.json').read_text())
 for row in manifest['files']:row['sha256']=sha(OUT/'Wardale 5AT'/row['name'])
 (OUT/'release_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Current docs/handover updated: 0.2.9 '+state+'.')
