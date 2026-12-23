from pathlib import Path
R=Path(__file__).resolve().parents[1]
t=(R/'tools/InstallTenderPaints029.ps1').read_text(encoding='utf-8-sig')
t=t.replace('0.2.8','__PREVIOUS__').replace('0.2.9','0.2.10').replace('__PREVIOUS__','0.2.9')
t=t.replace('release029_tender_sides_paints','release0210_model_panel_paint_final').replace('release028_rear_door','release029_tender_sides_paints').replace('wardale029-from-','wardale0210-from-')
t=t.replace('nativeLiveries-ne 51','nativeLiveries-ne 54').replace('tenderSides-ne 107','panelPaint-lt 163').replace('baseline-ne 72','paintBaseline-ne 35-or $wardaleAudit.geometry-lt 24')
t=t.replace('nativePaints.Count-ne 2','nativePaints.Count-ne 2').replace('-not $wardaleAudit.tenderMeshChanged','-not $wardaleAudit.modelMeshChanged-or -not $wardaleAudit.canonicalPaintFallback')
t=t.replace('tenderMeshChanged=$true','tenderMeshChanged=$false;modelMeshChanged=$true;whistleMountAdded=$true;canonicalPaintFallback=$true')
t=t.replace('tender mesh/native paint patch','model/standard repaint patch').replace('authorized tender mesh/native paint scope','authorized model/standard repaint scope').replace('Missing tender correction or requested native paints.','Missing requested model/repaint correction.')
t=t.replace('smooth tender sides and native blue DVRT New/black DVRT paints.','whistle mounting, rod/pin clearance, smooth nose shading and standard blue/black repaint fallback.')
(R/'tools/InstallModelPaint0210.ps1').write_text(t,encoding='utf-8')
t=(R/'tools/package_release029.py').read_text().replace('release029_tender_sides_paints','release0210_model_panel_paint_final').replace('0.2.9','0.2.10')
(R/'tools/package_release0210.py').write_text(t,encoding='utf-8')
print('Prepared guarded 0.2.9 to 0.2.10 installer and archive verification.')
