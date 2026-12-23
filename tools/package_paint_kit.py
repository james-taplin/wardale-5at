"""Seal the verified UV kit and staged candidate; never deploy to the game."""
from pathlib import Path
import json,hashlib,shutil,zipfile,datetime
ROOT=Path(__file__).resolve().parents[1];KIT=ROOT/'Paint Kit';BUILD=ROOT/'build_out/test19_paint_uv'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
validation=KIT/'Validation';validation.mkdir(exist_ok=True)
for p in [ROOT/'renders/textured_current'/n for n in ('uv_validation.json','paint_geometry_audit.json','paint_overlap_audit.json')]+[
    ROOT/'renders/cp28_paint_uv/paint_checks.txt',BUILD/'paint_export_audit.json',BUILD/'fuel_indicators_export_audit.json',BUILD/'validation.txt']:
    shutil.copy2(p,validation/p.name)
previews=KIT/'Previews';previews.mkdir(exist_ok=True)
for p in (ROOT/'renders/cp28_paint_uv').glob('*.png'):shutil.copy2(p,previews/p.name)
locked=[ROOT/'renders/finish_v1/5AT_running_gear.blend',ROOT/'renders/textured_current/5AT_running_gear.blend',
        ROOT/'renders/textured_current/paint_layout.json',ROOT/'textures/fitting_uv_stamp.json',ROOT/'export/5AT_loco.fbx',ROOT/'export/5AT_tender.fbx']
lock={'layout_version':1,'candidate_version':'0.1.18','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'instruction':'Keep these normalized UVs for all skins. Reunwrap only with explicit intent to publish a replacement layout.',
      'authoring_inputs':{str(p.relative_to(ROOT)):sha(p) for p in locked}}
(KIT/'layout_lock.json').write_text(json.dumps(lock,indent=2))
(KIT/'file_sha256.json').write_text(json.dumps({str(p.relative_to(KIT)):sha(p) for p in sorted(KIT.rglob('*')) if p.is_file() and p.name!='file_sha256.json'},indent=2))
def archive(destination,files,base):
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files:z.write(p,p.relative_to(base))
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None:raise RuntimeError('Archive integrity check failed')
    print(destination.name,destination.stat().st_size,'bytes',flush=True)
archive(ROOT/'PROTO_5AT_Paint_Kit_UV1.zip',[p for p in sorted(KIT.rglob('*')) if p.is_file()],ROOT)
archive(BUILD/'PROTO_5AT_0.1.18.zip',[p for p in sorted((BUILD/'PROTO 5AT').rglob('*')) if p.is_file()],BUILD)
sources=list((ROOT/'blender').glob('*.py'))+list((ROOT/'tools').glob('*.py'))
sources += [p for p in (ROOT/'unity_src').rglob('*') if p.suffix in ('.cs','.ps1','.shader')]
sources += [ROOT/n for n in ('HANDOFF.md','README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md')]
sources += [ROOT/'renders/textured_current/5AT_running_gear.blend',ROOT/'renders/lod_current/5AT_running_gear.blend',ROOT/'renders/textured_current/controls.json',ROOT/'renders/textured_current/tender.json',ROOT/'textures/fitting_uv_stamp.json']
archive(BUILD/'checkpoint28_authoring_source.zip',sorted(set(sources)),ROOT)
receipt={'version':'0.1.18','status':'staged_not_installed','kit':str(ROOT/'PROTO_5AT_Paint_Kit_UV1.zip'),
         'kit_sha256':sha(ROOT/'PROTO_5AT_Paint_Kit_UV1.zip'),
         'package_files':{str(p.relative_to(BUILD/'PROTO 5AT')):sha(p) for p in (BUILD/'PROTO 5AT').rglob('*') if p.is_file()},
         'authoring_source_sha256':sha(BUILD/'checkpoint28_authoring_source.zip'),
         'validation':{'build_checks':1338,'build_failures':0,'native_paint_checks':616,'paint_export_checks':759,'kit_checks':103,
                       'fuel_instrument_export_checks':18,'uv_overlap_resolution':4096,'detected_uv_overlap_texels':0,
                       'game_repaint_test':'pending'}}
(BUILD/'candidate_receipt.json').write_text(json.dumps(receipt,indent=2))
print('Published paint kit; game installation untouched.')
