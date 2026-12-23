from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
t=(ROOT/'tools/InstallRearDoor028.ps1').read_text(encoding='utf-8-sig')
t=t.replace('release028_rear_door','release029_tender_sides_paints').replace('release027_cab_joints','release028_rear_door').replace('cp50_before_rear_door','cp51_before_tender_sides')
t=t.replace('0.2.8','NEW_VERSION').replace('0.2.7','0.2.8').replace('NEW_VERSION','0.2.9').replace('wardale028-from','wardale029-from')
t=t.replace('build-ne 1365','build-ne 1375').replace('nativeLiveries-ne 45','nativeLiveries-ne 51').replace('rearDoor-ne 15','tenderSides-ne 107').replace('baseline-ne 4','baseline-ne 72')
t=t.replace('native rear-door collision patch','tender mesh/native paint patch').replace('authorized rear-door collision scope','authorized tender mesh/native paint scope')
t=t.replace("if(-not $wardaleAudit.playerCollisionAdded){throw 'Missing requested player collision correction.'}","if(-not $wardaleAudit.tenderMeshChanged-or $wardaleAudit.nativePaints.Count-ne 2-or (Compare-Object ($wardaleAudit.nativePaints|Sort-Object) (@('DVRT','DVRT_New')|Sort-Object))){throw 'Missing tender correction or requested native paints.'}")
t=t.replace('playerCollisionAdded=$true','playerCollisionAdded=$false;rearDoorColliderRetained=$true;tenderMeshChanged=$true;nativePaints=$wardaleAudit.nativePaints')
t=t.replace('native moving rear-door player collider.','smooth tender sides and native blue DVRT New/black DVRT paints.')
(ROOT/'tools/InstallTenderPaints029.ps1').write_text(t,encoding='utf-8')
t=(ROOT/'tools/package_release028.py').read_text().replace('release028_rear_door','release029_tender_sides_paints').replace('0.2.8','0.2.9')
(ROOT/'tools/package_release029.py').write_text(t,encoding='utf-8')
print('Prepared guarded 0.2.8 to 0.2.9 installation and archive verification.')
