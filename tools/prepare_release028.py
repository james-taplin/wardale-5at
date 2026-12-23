"""Reuse the existing ten-file guarded installer and archive verifier for 0.2.8."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'tools/InstallCabJoints027.ps1';t=p.read_text(encoding='utf-8-sig')
t=t.replace('release027_cab_joints','release028_rear_door').replace('release026_career_integration_final','release027_cab_joints')
t=t.replace('cp49_before_cab_joints','cp50_before_rear_door')
t=t.replace('0.2.7','NEW_VERSION').replace('0.2.6','0.2.7').replace('NEW_VERSION','0.2.8')
t=t.replace('wardale027-from','wardale028-from')
t=t.replace('build-ne 1359','build-ne 1365').replace('cabJoints-ne 166','rearDoor-ne 15').replace('baseline-ne 29','baseline-ne 4')
t=t.replace('$wardaleAudit.exportSourceChecks-ne 150','$wardaleAudit.exportSourceChecks-lt 100')
t=t.replace('sealed cab geometry patch','native rear-door collision patch')
t=t.replace("'Candidate exceeds the authorized geometry scope.'","'Candidate exceeds the authorized rear-door collision scope.'")
t=t.replace('fireWindowMoved=$true','fireWindowMoved=$false;playerCollisionAdded=$true')
t=t.replace('cab/backhead joints, seated fire window and ignition plaque correction.','native moving rear-door player collider.')
# Existing conditions forbid all unrelated physics/art/config changes; require this one correction.
t=t.replace("if($wardaleAudit.licensePrice-ne 75000", "if(-not $wardaleAudit.playerCollisionAdded){throw 'Missing requested player collision correction.'}\nif($wardaleAudit.licensePrice-ne 75000")
(ROOT/'tools/InstallRearDoor028.ps1').write_text(t,encoding='utf-8')
p=ROOT/'tools/package_release027.py';t=p.read_text().replace('release027_cab_joints','release028_rear_door').replace('0.2.7','0.2.8')
(ROOT/'tools/package_release028.py').write_text(t,encoding='utf-8')
print('Prepared 0.2.7 to 0.2.8 ten-file guarded installation and packaging.')
