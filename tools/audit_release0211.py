"""Pin completed undercarriage checks to one staged bundle; never deploys."""
from pathlib import Path
import hashlib,json,re,sys
R=Path(__file__).resolve().parents[1]
O=R/'build_out/release0211_undercarriage_final'; P=O/'Wardale 5AT'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bundle=sha(P/'ccl_bundle')
audit=json.loads((R/'reference/cp54_undercarriage/preservation_final/report.json').read_text())
assert audit['failures']==0 and audit['candidateBundleSHA256']==bundle
assert json.loads((P/'Info.json').read_text())['Version']=='0.2.11'
paths={
 'build':(O/'validation.txt',r'TOTAL (\d+) checks; 0 failures'),
 'catalogue':(O/'catalogue-checks.txt',r'Checks: (\d+); exit code: 0'),
 'nativeLiveries':(O/'base-livery-checks.txt',r'Checks: (\d+); exit code: 0'),
 'career':(O/'career-checks.txt',r'Checks: (\d+); exit code: 0'),
 'nativeBrakes':(R/'renders/cp54_native_final/native_brake_presentation_checks.txt',r'Checks: (\d+); exit code: 0'),
 'geometry':(R/'renders/cp54_geometry_final/undercarriage_checks.txt',r'Checks: (\d+); failures: 0'),
 'panelPaint':(R/'renders/cp54_paint_final/checks.txt',r'Checks: (\d+); failures: 0'),
}
counts={}
for key,(path,pattern) in paths.items():
 text=path.read_text(encoding='utf-8-sig');match=re.search(pattern,text)
 assert match,key+' incomplete or failed: '+str(path)
 counts[key]=int(match.group(1))
 if key in ('nativeBrakes','geometry','panelPaint'):assert 'BundleSHA256: '+bundle in text,key+' wrong bundle'
counts['exportSourceChecks']=audit['checkCount']
tyre_path=R/'reference/cp54_undercarriage/tyre_fit_final/report.json'
tyre=json.loads(tyre_path.read_text())
assert tyre['bundleSHA256']==bundle and tyre['failures']==0 and len(tyre['shoeResults'])==34
counts['tyreFit']=tyre['checks']
wheel_lod_path=R/'reference/cp54_undercarriage/tyre_fit_final/wheel_lod_envelope.json'
wheel_lod=json.loads(wheel_lod_path.read_text())
assert wheel_lod['bundleSHA256']==bundle and wheel_lod['failures']==0 and len(wheel_lod['rows'])==36
counts['wheelLodFit']=wheel_lod['checks']
for source in (R/'unity_src/Editor').glob('*.cs'):
 assert source.read_bytes()==(R/'PROTO 5AT/Assets/5AT/Editor'/source.name).read_bytes(),source.name+' unsynced'
for source in (R/'unity_src/Shaders').glob('*.shader'):
 assert source.read_bytes()==(R/'PROTO 5AT/Assets/5AT/Shaders'/source.name).read_bytes(),source.name+' unsynced'
state='staged, installed 0.2.10 untouched'
evidence={key:str(path.relative_to(R)).replace('\\','/') for key,(path,_) in paths.items() if key in ('nativeBrakes','geometry','panelPaint')}
evidence['preservationAudit']='reference/cp54_undercarriage/preservation_final/report.json'
evidence['tyreFit']=str(tyre_path.relative_to(R)).replace('\\','/')
evidence['wheelLodFit']=str(wheel_lod_path.relative_to(R)).replace('\\','/')
validation=dict(version='0.2.11',previousVersion='0.2.10',deploymentState=state,failures=0,bundleSha256=bundle,
 **counts,evidencePaths=evidence,existingTexturesChanged=False,physicsChanged=False,brakeForceChanged=False,brakeHeatChanged=False,
 runtimeDllAdded=False,newUvChannels=False,nativePaints=['DVRT','DVRT_New'],wheelContactGeometryRetainedAtAllLods=True,distantWheelTriangleBudgetIncreased=True,runtimeFrameTimeTested=False,
 liveAcceptance='Final export, native installed-code air-pressure/heat fixtures, sampled rod and conservative bogie sweeps, all LODs, and actual Skin Manager repaint fallback pass offline. In-game appearance, sustained heating/cooling, live bogie-copy presentation, spawn/save/load and frame time await the next drive. Pure handbrake-only shoe motion is not provided by the native cylinder reader.')
(O/'release-validation.json').write_text(json.dumps(validation,indent=2),encoding='utf-8')
print(json.dumps(validation,indent=2))
