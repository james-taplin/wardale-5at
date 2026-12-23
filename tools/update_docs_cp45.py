"""Refresh current documentation without touching sealed older releases or truck-session prose."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build_out/release023_nose_labels_names'
bundle=hashlib.sha256((OUT/'Wardale 5AT/ccl_bundle').read_bytes()).hexdigest()
release='build_out/release023_nose_labels_names'
old_release='build_out/release022_base_liveries_final'
old_hash='de8033ab29efdb8bb084ee309920940cd67b85fa6a6520afc626cf52c1a91a88'
summary=('0.2.3 corrects the native radio/selection names to Wardale 5AT and Wardale 5AT Tender; '
         'black variants add (DVRT). AIR ON, DYNO ON and LUBE ON use an independent depth-tested, '
         'back-face-culled text material. The exported labels remain readable from the crew side, '
         'vanish from behind and are blocked by opaque surfaces. All meshes, UVs, normals, tangents, '
         'texture data, animations and native simulation definitions match sealed 0.2.2. '
         'The yellow nose line was not reproduced in isolated renders at any LOD; a shed shadow is '
         'plausible, but an outdoor comparison is still needed. No nose surface change is claimed.')
header=('Checkpoint 45 — 10 October 2026. Wardale 5AT 0.2.3.\n'
        f'Release: {release}; installation state and backup are recorded in installation_receipt.json.\n'
        'Native blue radio names: Wardale 5AT / Wardale 5AT Tender; black names add (DVRT).\n'
        'Both complete 4K finishes retain their artwork. Cab ancillary text now respects body occlusion.\n'
        'Wardale Brakes 0.1.1 and the separate truck interpolation installation are unchanged.\n'
        'Source skin packs are untouched; their separate session owns skin deployment.\n'
        'Full reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md.\n\n')
for name in ['FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md','PROGRESS.md']:
    p=ROOT/name;s=p.read_text(encoding='utf-8');s=header+s.split('\n\n',1)[1]
    if name=='FEATURES.md':
        s=s.replace('- MAIN-powered AIR ON, DYNO ON and LUBE ON lights show selected switch state.',
                    '- MAIN-powered AIR ON, DYNO ON and LUBE ON lights show selected switch state; their labels now respect depth and hide their backs.')
        s=s.replace('The separate skins remain available unchanged.','Separate source skin packages are untouched; deployment is managed by their other session.')
        s=s.replace('Wardale New and DVRT are now complete native CCL base variants.',
                    'blue Wardale 5AT and black DVRT finishes are complete native CCL base variants.')
    if name=='PROGRESS.md':
        a=s.index('James returned development');b=s.index('## Archived chronology',a)
        s=s[:a]+summary+'\n\nBuild 1,329/0; catalogue 32/0; native base-livery reload 71/0; visual label/radio checks 26/0; exported regression audit 85/0. Native helper braking and all truck-session files are unchanged. Driving acceptance remains pending.\n\n'+s[b:]
    p.write_text(s,encoding='utf-8')
p=ROOT/'README.txt';s=p.read_text(encoding='utf-8').replace('0.2.2 — checkpoint 44','0.2.3 — checkpoint 45').replace(old_release,release)
s=s.replace('Wardale New: the current richer blue/yellow/orange finish.',
            'Wardale 5AT / Wardale 5AT Tender: the richer blue/yellow/orange finish.')
s=s.replace('DVRT: the current heavily weathered black finish.',
            'Wardale 5AT (DVRT) / Wardale 5AT Tender (DVRT): the weathered black finish.')
s=s.replace('The separate Skin Manager pack is unchanged and still uses its existing names.',
            'Separate source Skin Manager packages are untouched; their own session manages deployment.')
s=s.replace('the 0.2.1 backup.', 'the 0.2.2 backup.').replace('tools/InstallBaseLiveries022.ps1 deploys', 'tools/InstallVisualPatch023.ps1 deploys')
s=s.replace('MODEL AND CAB\n','MODEL AND CAB\nAncillary labels now respect depth and hide their backs; no outside bleed-through.\n')
s+='\nPATCH 0.2.3 EVIDENCE\n1,329 build, 32 catalogue, 71 base-livery, 26 visual and 85 export/source checks pass.\nThe nose line was not reproduced at any detail level or with maps removed; a shed\nshadow is plausible. Outdoor confirmation is pending; no nose mesh change claimed.\nRadio names and actual cab visibility need confirmation on the next game launch.\n'
p.write_text(s,encoding='utf-8')
p=ROOT/'HANDOFF.md';s=p.read_text(encoding='utf-8');a=s.index('Updated 10 October');b=s.index('\n\nJames returned',a)
s=s[:a]+f'Updated 10 October 2026. Checkpoint 45: **Wardale 5AT 0.2.3 installed** (verify its receipt); **Wardale Brakes 0.1.1 retained**. Native blue engine/tender names now distinguish the vehicles. Cab ancillary labels no longer draw through opaque bodies. Latest release/receipt: `{release}`; sealed 0.2.2 remains the preceding baseline. Separate source skin packs and both helper mods are untouched. The old installed skin-pack folder was already absent at the start of this pass; skin deployment belongs to its separate session.'+s[b:]
s=s.replace(f'- Release: `{old_release}/Wardale 5AT`; bundle SHA256 `{old_hash}`.',f'- Release: `{release}/Wardale 5AT`; bundle SHA256 `{bundle}`.\n- '+summary)
s=s.replace('Existing primary variant IDs now display Wardale New;',
            'In 0.2.2 primary variant IDs displayed Wardale New; 0.2.3 restores distinct vehicle names;')
s=s.replace('Albedo/normal match the installed skin PNGs exactly.','Albedo/normal match the skin PNGs promoted at checkpoint 44 exactly.')
s=s.replace('- Separate Skin Manager folders, metadata and names are unchanged.',
            '- Separate source Skin Manager folders, metadata and names are unchanged by this pass.')
s=s.replace('0.2.2 build gates 1,329/0;',
            '0.2.3 visual radio/front/back/occlusion/font checks 26/0 and exported regression audit 85/0 pass. Current build gates 1,329/0;')
s=s.replace('Export/source regression audit is sealed in the new release directory.',
            'The patch audit compares all mesh/UV/normal/tangent and texture bytes against sealed 0.2.2, plus every native definition and animation. Current evidence is sealed in the release directory. The earlier 27 brake checks were not re-labelled as a new run.')
s=s.replace('Export/source comparison: `tools/audit_release022.py`;',
            'Current export/source comparison: `tools/audit_release023.py`; visual checks: `CheckVisualPatch.ps1`; nose isolation: `ReviewNose.ps1`;')
s=s.replace('Deployment: `tools/InstallBaseLiveries022.ps1`, guarded to the sealed 0.2.2 release and verified installed 0.2.1 baseline with backup/rollback.',
            'Current deployment: `tools/InstallVisualPatch023.ps1`, guarded to sealed 0.2.3 and verified installed 0.2.2 with backup/rollback. `InstallBaseLiveries022.ps1` is historical.')
s=s.replace('- Previous pack: `build_out/release021_cab_motion`,',
            '- Previous pack: `build_out/release022_base_liveries_final` (sealed 0.2.2); 0.2.3 records its verified nine-file backup. Earlier `build_out/release021_cab_motion`,')
p.write_text(s,encoding='utf-8')
for name in ['5AT_LOCOMOTIVE_REPORT.md','5AT_OPERATING_GUIDE.md','CLAUDE_REVIEW_REQUEST.md']:
    p=ROOT/'docs'/name;s=p.read_text(encoding='utf-8').replace(old_release,release).replace(old_hash,bundle)
    s=s.replace('Model 0.2.2','Model 0.2.3').replace('Wardale 5AT 0.2.2 for','Wardale 5AT 0.2.3 for')
    s=s.replace('Model 0.2.3, separate exterior skins 1.0.1 unchanged.', 'Model 0.2.3; source skin packages unchanged by this pass.')
    s=s.replace('Model 0.2.3; separate skins 1.0.1 unchanged;', 'Model 0.2.3; separate source skins untouched;')
    s=s.replace('The separate unchanged Wardale Service / DVRT Workhorse skins still use Skin Manager.',
                'Separate source Wardale Service / DVRT Workhorse skin packages remain untouched; the other session manages deployment.')
    s=s.replace('the separate old skin pack is still installed unchanged with its existing names.',
                'separate source skin packs are untouched and their other session manages deployment.')
    s=s.replace('Choose Wardale New for the richer blue design finish or DVRT for the heavily weathered black finish',
                'Choose Wardale 5AT for the richer blue design finish or Wardale 5AT (DVRT) for the heavily weathered black finish')
    s=s.replace('Wardale New and DVRT are now native CCL base variants',
                'Blue Wardale 5AT and black DVRT finishes are native CCL base variants')
    s=s.replace('Current 0.2.2 checks:', 'Current 0.2.3 checks:')
    s=s.replace('Both engine/tender types now have Wardale New (existing IDs) and DVRT (new _DVRT IDs).',
                'Both engine/tender types have a blue finish (existing IDs) and black DVRT (new _DVRT IDs). Radio names now distinguish Wardale 5AT from Wardale 5AT Tender, with (DVRT) appended for black variants.')
    s=s.replace('Colour/normal files match the current installed skins;', 'Colour/normal files match the skin artwork promoted at checkpoint 44;')
    s=s.replace('The separate skin pack remains unchanged, including names/metadata.', 'Separate source skin packages remain untouched, including names/metadata; their deployment belongs to the other session.')
    if name=='CLAUDE_REVIEW_REQUEST.md':
        s=s.replace('particularly the exported CCL bundle and native base livery integration,',
                    'particularly the ancillary text depth/culling and vehicle naming correction, exported CCL bundle and native base livery integration,')
        s=s.replace('against 0.2.1.', 'against sealed 0.2.2. Visual checks 26/0 include both paints, crew-side readability, far-side culling, opaque occlusion and shared font requests; the 85-check audit verifies unchanged mesh, texture and native physics data. The nose line is unconfirmed: inspect the attached screenshot versus isolated all-LOD renders, and check outdoors before calling it a mesh defect.')
    s+='\n## Patch 0.2.3\n\n'+summary+'\n\nSource: unity_src/Editor/Proto5ATAncillaryIndicators.cs, Proto5ATBaseLiveries.cs and unity_src/Shaders/DepthTestedLabel.shader. Evidence: renders/cp45_visual_patch and the latest release-validation.json. Both helper installations and source skin packages are preserved; new runtime driving acceptance is pending.\n'
    p.write_text(s,encoding='utf-8')
notes=f'''# Wardale 5AT 0.2.3 — labels and vehicle names

10 October 2026. Release: `{release}`. Bundle SHA256 `{bundle}`.

{summary}

## Validation

Build 1,329/0; exported catalogue 32/0; native variant/paint/4K/LOD reload 71/0; radio/front/back/occlusion/font checks 26/0; export/source regression audit 85/0.
All unique mesh, UV, normal, tangent and texture datasets match sealed 0.2.2. Existing native definitions, animations and protected materials are unchanged; one dedicated text material is added. The blue names are Wardale 5AT and Wardale 5AT Tender; black names append (DVRT). Persistent IDs and trainset pairings are unchanged.

The nose investigation renders the original bundle with full maps, no normals, albedo only and plain geometry under two light/view setups. All three exported detail levels render smoothly. A diagnostic shed roof casts a sharp boundary across the nose. That supports a shadow hypothesis, not proof of the photographed condition. No blanket shadow suppression or speculative mesh edit is made.

## Installation and ownership

Guarded deployment verifies the sealed nine-file candidate, passing audit and installed 0.2.2 receipt, creates and verifies its backup, then replaces only those nine files with rollback on error. See installation_receipt.json and package-receipt.json.
Two source skin packages and both installed helper directories match the pre-pass inventory. The old installed 5AT_Exterior_Liveries_4K directory was already absent before this pass and is not recreated. Its separate session owns skin deployment. Truck smoothing and Wardale brake force/heat are untouched.

Radio naming and cab occlusion still require confirmation after launch. Nose report requires an outdoor comparison; do not claim it fixed.
'''
(ROOT/'docs/WARDALE_023_RELEASE.md').write_text(notes,encoding='utf-8')
shutil.copy2(ROOT/'docs/WARDALE_023_RELEASE.md',OUT/'RELEASE_NOTES.md')
for name in ['README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md']:shutil.copy2(ROOT/name,OUT/'Wardale 5AT'/name)
print('Updated current documentation, preserving older sealed releases and truck-session sections.')
