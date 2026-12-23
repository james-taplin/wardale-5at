"""Document the staged standard CCL career integration, without claiming deployment."""
from pathlib import Path
import hashlib,re,shutil
ROOT=Path(__file__).resolve().parents[1]
release='build_out/release026_career_integration_final';OUT=ROOT/release
bundle=hashlib.sha256((OUT/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
patch=('0.2.6 is staged, not installed. The game was running during preparation; the installed main pack remains 0.2.5. '
       'The pack now requires Custom Car Loader (DVCustomCarLoader) and Custom Licenses (DVCustomLicenses). No runtime DLL is added.\n\n'
       'The Wardale 5AT operating licence costs 75,000, with no additional prerequisites, copay increase or bonus-time penalty. '
       'Loco Ownership catalogue pricing gives 160,000 for the engine plus 40,000 for the tender: 200,000 for the complete coupled set. '
       'Both catalogue price rows are enabled; both pages also state the complete-set and licence costs. '
       'Native damage component prices supply these values, so repairs now have a monetary cost rather than the previous zero prices. '
       'Health, resistance, boiler fragility, brake force and heat are unchanged.\n\n'
       'Career availability uses standard CCL locomotive spawn groups at City South (LocoSpawnerCS) and City West (LocoSpawnerCW1). '
       'Each engine group includes PROTO5AT_tender; the tender has no independent spawn group. Native spawn-pool selection governs availability; '
       'a 5AT is not guaranteed at every visit and no custom spawn probability is added. '
       'Passenger platforms and storage tracks are excluded: installed Passenger Jobs 5.3.0 reserves those for coach/job generation, '
       'and the checked CCL/PJ configuration does not expose a safe idle-locomotive placement feature. Passenger configs, jobs and car types are unchanged.\n\n'
       'Installed Loco Ownership is 1.6.1, not the maintainer\'s current 1.7.0. Its actual native unit-price calculation passed at 160,000/40,000. '
       'Fetched 1.7.0 source uses the same four-price sum; its new radio-spawn purchase feature was not exercised or installed. '
       'The current global setting uses catalogue prices, which ignore the 2x licence multiplier. If catalogue pricing is disabled, '
       'the current legacy licence mode would instead price this set at 75,000 x 2 = 150,000. Global settings were not changed. '
       'Normal ownership requirements still apply: Manual Service licence, operating licence, cleared fees and a valid coupled trainset.\n\n'
       'The rejected licence preview is omitted. No icon.png is shipped and no replacement artwork is generated; Custom Licenses\' optional-icon loader returns null when absent. '
       'Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; exported career data 16/0; '
       'actual Custom Licenses parser/conversion and installed Loco Ownership pricing 9/0. These do not establish live career spawn, licence-screen, '
       'purchase-transaction or booklet acceptance. After installation and a fresh launch, test those plus the two radio entries and retained repaint command.\n')
pointer=('Checkpoint 48 — 11 October 2026. Wardale 5AT 0.2.6 staged; installed main pack remains 0.2.5.\n'
         'Candidate: '+release+'; see release-validation.json and release_manifest.json. No 0.2.6 installation receipt exists yet.\n'
         'Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set; prices appear on both catalogue pages.\n'
         'Standard City South/West locomotive spawns include the tender; passenger platforms/storage are excluded.\n'
         'Only Wardale 5AT / Wardale 5AT Tender vehicle entries; existing repaint route, meshes, textures and simulation are retained.\n'
         'Main dependencies: DVCustomCarLoader + DVCustomLicenses. No new runtime DLL or licence artwork.\n'
         'Separate brake/truck helpers and skin work remain owned by their respective sessions.\n'
         'Reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, HANDOFF.md.\n\n')
names=['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','HANDOFF.md','PROGRESS.md','docs/5AT_LOCOMOTIVE_REPORT.md','docs/5AT_OPERATING_GUIDE.md']
for name in names:
 p=ROOT/name;t=p.read_text(encoding='utf-8-sig')
 if name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:
  t=pointer+t[t.index('\n# ')+1:]
  t=t.replace('CCL 3.1.9 only; all changes are serialized','Steam/physics uses CCL 3.1.9; the career licence additionally requires Custom Licenses. All changes are serialized',1)
  t=t.replace('CCL 3.1.9 only. Latest cab/control/material changes and evidence:', 'CCL 3.1.9 for auxiliaries; Custom Licenses additionally supplies the career licence. Latest cab/control/material changes and evidence:',1)
  t=t.replace('blue Wardale 5AT and black DVRT finishes are complete native CCL base variants.', 'the blue base and black DVRT atlas resources are retained; one canonical variant per vehicle uses the existing repaint route.',1)
 if name=='PROGRESS.md':
  t=pointer+'# Current progress\n\n'+patch+'\n'+t[t.index('## Archived chronology'):]
 if name=='README.txt':
  t=t.replace('Wardale 5AT 0.2.5 — checkpoint 47 (11 October 2026)\nMain pack requires Custom Car Loader 3.1.9 only.', 'Wardale 5AT 0.2.6 — checkpoint 48 (11 October 2026), STAGED\nMain pack requires Custom Car Loader 3.1.9 and Custom Licenses.',1)
  start=t.index('INSTALLATION / SOURCE');end=t.index('\nSource texture provenance:',start)
  t=t[:start]+('INSTALLATION / SOURCE\nCandidate: '+release+'/Wardale 5AT.\nNot installed: the game is running and installed model remains 0.2.5.\nClose the game before tools/InstallCareer026.ps1; it verifies the sealed ten-file\ncandidate and backs up the nine installed 0.2.5 files before replacement.\nDo not install another pack with the same IDs. unity_src/Build.ps1 builds only.\n')+t[end:]
 if name=='HANDOFF.md':
  first=t.index('Updated ');last=t.index('\n\n',first)
  t=t[:first]+('Updated 11 October 2026. Checkpoint 48: **Wardale 5AT 0.2.6 staged, NOT installed**. Game running; installed 0.2.5 remains unchanged. '
    'Career licence 75,000 and complete ownership price 200,000 (engine 160,000/tender 40,000) use standard Custom Licenses/CCL data. '
    'City South/West standard locomotive spawns include the tender; passenger tracks are excluded. No new runtime DLL or licence artwork. '
    'Candidate: `'+release+'`; sealed 0.2.5 is the installation/rollback baseline. Existing two entries, repaint route, control positions, fire window and simulation are preserved. '
    'Separate helper/skin sessions remain untouched. Native checks pass; live career acceptance is pending.')+t[last:]
  old='- Release: `build_out/release025_single_vehicle_entries/Wardale 5AT`; bundle SHA256 `970f1d094f16c2b99cac34f16400add0ff12c9581c26cf96d11466ea0c0687fb`.'
  t=t.replace(old,'- Staged candidate: `'+release+'/Wardale 5AT`; bundle SHA256 `'+bundle+'`. Installed 0.2.5 receipt: `build_out/release025_single_vehicle_entries/installation_receipt.json`. No 0.2.6 deployment has occurred.\n- '+patch.replace('\n\n','\n\n  '),1)
  t=t.replace('Current export/source comparison: `tools/audit_release025.py`;', 'Current export/source comparison: `tools/audit_release026.py`; previous single-entry audit: `tools/audit_release025.py`;',1)
  t=t.replace('Current deployment: `tools/InstallSingleVehicle025.ps1`, guarded to sealed 0.2.5 and verified installed 0.2.4 with backup/rollback.', 'Prepared deployment: `tools/InstallCareer026.ps1`, guarded to sealed 0.2.6 and verified installed 0.2.5 with backup/rollback. Do not run while the game is open. `InstallSingleVehicle025.ps1` is historical.',1)
 if name.endswith('5AT_LOCOMOTIVE_REPORT.md'):
  t=t.replace('Model 0.2.5;', 'Model 0.2.6 staged (installed 0.2.5);',1)
  t=t.replace('Latest release: build_out/release025_single_vehicle_entries; check its installation_receipt.json for deployment state.', 'Latest candidate: '+release+'; no deployment yet. Installed 0.2.5 receipt remains in release025_single_vehicle_entries.',1)
  t=t.replace('The main pack uses CCL 3.1.9 without a runtime patch DLL.', 'The main pack uses CCL 3.1.9 and Custom Licenses, without a runtime patch DLL.',1)
  t=t.replace('| Driving wheels |', '| Operating licence | 75,000 |\n| Ownership catalogue price | Engine 160,000 + tender 40,000 = complete set 200,000 |\n| Career availability | City South/West normal locomotive spawn pools |\n| Driving wheels |',1)
 if name.endswith('5AT_OPERATING_GUIDE.md'):
  t=t.replace('Model 0.2.5,', 'Model 0.2.6 staged; installed main model remains 0.2.5,',1)
  t=t.replace('## Know the controls', ('## Career licence and ownership\n\nAfter 0.2.6 is installed and the game restarted, purchase the Wardale 5AT operating licence for 75,000. '
   'The complete coupled locomotive/tender costs 200,000 in Loco Ownership catalogue mode: 160,000 engine and 40,000 tender. '
   'Both catalogue pages show their unit price and list the complete-set/licence costs. '
   'Have Manual Service and the operating licence, clear locomotive fees, and use the normal ownership purchase flow on the complete coupled set. '
   'City South/West normal locomotive spawn pools may provide a matching pair; no guarantee on each visit. Passenger platforms/storage are not used. '
   'Service and repair bills are separate from purchase.\n\nInstalled Loco Ownership 1.6.1 supports the normal purchase flow. '
   'The maintainer\'s 1.7.0 adds radio-spawn purchases; it has not been installed or exercised here. '
   'Keep catalogue pricing enabled for the stated 200,000 price. Legacy licence pricing with the current 2x multiplier would charge 150,000 instead.\n\n## Know the controls'),1)
 if name!='PROGRESS.md' and '\n## Patch 0.2.6\n' not in t:t+='\n## Patch 0.2.6\n\n'+patch
 p.write_text(t,encoding='utf-8')
review='''# Request to Claude

Please independently review the staged Wardale 5AT 0.2.6 career integration. Begin read-only; return evidence and findings before changes. The game was running throughout preparation and installed 0.2.5 has not been replaced. Agree file ownership before any parallel editing. Do not add a runtime DLL for functionality exposed by standard CCL data.

Project: B:/GitHub repo/ccl_5AT.
Candidate: RELEASE/Wardale 5AT/ccl_bundle.
Bundle SHA256: SHA.
Installed: B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT (0.2.5).
Canonical source: unity_src/Editor, unity_src/Shaders, career/License/license.json. See HANDOFF.md, docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, release-validation.json and release_manifest.json. Historical requests are preserved in reference/cp48_before_career_integration/docs.

Check:

1. Standard licence registration: WARDALE5AT, General, price 75,000, no extra prerequisites/copay/bonus penalties, engine requirement and stable dependency ID DVCustomLicenses. License/license.json ships beside the pack; no icon.png or replacement artwork is wanted. Confirm missing-icon presentation is acceptable in the licence screen/booklet.
2. Ownership prices: engine body 120,000 + wheels 20,000 + mechanical 20,000 = 160,000; tender body 35,000 + wheels 5,000 = 40,000. Complete set 200,000. Native catalogue price rows enabled and both pages state complete-set/licence costs. Price fields also govern repairs; all HP/resistance/boiler fragility and brake force/heat must remain unchanged.
3. Installed Loco Ownership 1.6.1 catalogue-price method was executed against native TrainCar types. Its full transaction was not tested. Fetched maintainer 1.7.0 source uses the same sum and adds radio-spawn purchasing, but 1.7.0 is not installed. Current settings use catalogue prices; the legacy 2x licence mode would instead charge 150,000. Global settings are untouched. Verify Manual Service/operating licence/fee/coupled-set requirements and no orphan-tender loophole.
4. CCL CitySouth and CityWest spawn groups map to LocoSpawnerCS and LocoSpawnerCW1, each with PROTO5AT_tender; tender groups empty. Availability is normal pool selection, not guaranteed or a custom percentage. Passenger Jobs 5.3.0 reserves city platform/storage tracks for its coach/job generation; they are excluded. No passenger config/cargo/job changes. Verify actual native city spawning and coupling on a fresh launch without blocking passenger activity.
5. Exactly two canonical variant IDs (PROTO5AT, PROTO5AT_tender), two catalogue/radio entries, retained original names/trainset and existing repaint command. No new runtime assembly or patch. Compare exported bundle with sealed 0.2.5: meshes/textures/clips/control and sealed-fire-window transforms, native simulation definitions/JSON/connections, indicators, health/resistance and brake/thermal parameters unchanged.
6. Preserve the 0.2.4 sealed window below arm-height controls and MAIN-gated FUEL CUT correction; their live acceptance remains pending. Do not infer acceptance from an unchanged dataset. Separate Wardale_Brakes, DVLocoBogieVisuals and skin work belong to other sessions. Do not modify them, saved games or global settings.

Evidence: build 1,359/0; catalogue 32/0; exterior/livery resources 45/0; exported career 16/0; actual Custom Licenses JSON/conversion + installed ownership pricing 9/0. Offline native fixtures do not validate live licence screens, ownership transaction, booklet rendering, track placement or save/load. Review tools/audit_release026.py and prepared tools/InstallCareer026.ps1; installation requires a closed game and the verified 0.2.5 baseline. No 0.2.6 installation receipt exists yet.

Return prioritized findings with file/line or exported-object evidence, trigger, consequence and remedy. Distinguish confirmed issues, inference and game-test requirements. Propose a short next-launch test covering licence purchase, catalogue prices/two entries, complete-set ownership, both-city spawns, continued passenger job/coach generation, repaint and save/load. Read retained physics/operating docs for wider context; do not rebalance the loco.
'''.replace('RELEASE',release).replace('SHA.',bundle+'.')
(ROOT/'docs/CLAUDE_REVIEW_REQUEST.md').write_text(review,encoding='utf-8')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
print('Source docs, guide, handover and review request updated; four pack docs staged. Not installed.')
