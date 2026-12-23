from pathlib import Path
import json,hashlib,zipfile,shutil,os
R=Path(__file__).resolve().parents[2];P=R/'reference/cp133_handbrake';S=R/'build_out/release120/Wardale 5AT';C=R/'build_out/handbrake133_candidate/Wardale 5AT'
MAIN=Path('B:/GitHub repo/ccl_5AT/deliveries/5AT Nexus Release 1.2');SOURCE=Path('B:/GitHub repo/ccl_5AT/source-release-1.2');F=SOURCE/'Wardale 5AT Source 1.2'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def archive(files,base,root,output):
 temporary=output.with_suffix('.zip.new');assert not temporary.exists();manifest=[]
 with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for i,p in enumerate(files):
   rel=p.relative_to(base).as_posix();manifest.append(dict(path=rel,bytes=p.stat().st_size,sha256=sha(p)));z.write(p,root+'/'+rel)
   if i%800==0:print(output.name,i,'/',len(files),flush=True)
 with zipfile.ZipFile(temporary) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(set(p.lower() for p in z.namelist()))==len(files)
  for row in manifest:
   h=hashlib.sha256()
   with z.open(root+'/'+row['path']) as f:
    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   assert h.hexdigest()==row['sha256'],row['path']
 temporary.replace(output)
 return dict(zip=str(output),bytes=output.stat().st_size,sha256=sha(output),files=manifest)
def main():
 receipt=json.loads((R/'build_out/handbrake133_candidate/candidate-receipt.json').read_text())
 checks=(P/'native3/handbrake-checks.txt').read_text();assert sum(l.startswith('PASS ') for l in checks.splitlines())==166 and not any(l.startswith(('FAIL ','System.')) for l in checks.splitlines())
 assert json.loads((P/'serialization/serialization-checks.json').read_text())['status']=='passed_exact_CCL_custom_serialization_with_negative_control'
 assert (P/'source-validation/source-check.txt').read_text().startswith('PASS')
 assert sha(C/'ccl_bundle')==receipt['candidate_sha256']
 oldmain=json.loads((MAIN/'PACKAGE_VERIFICATION.json').read_text());oldsource=json.loads((SOURCE/'SOURCE_PACKAGE_VERIFICATION.json').read_text())
 assert oldmain['bundle_sha256']==receipt['baseline_sha256']
 (P/'previous-package-metadata.json').write_text(json.dumps(dict(main=oldmain,source=oldsource),indent=2),encoding='utf-8')
 shutil.copy2(C/'ccl_bundle',S/'ccl_bundle')
 line='handbrakes turn smoothly in vr without spring loaded ratcheting'
 changelog=(S/'CHANGELOG.txt').read_text(encoding='utf-8-sig');assert line not in changelog;changelog=changelog.replace('changes from 1.1\n','changes from 1.1\n\n'+line+'\n',1);(S/'CHANGELOG.txt').write_text(changelog,encoding='utf-8')
 publicchanges=changelog.split('--- earlier changes ---')[0];(MAIN/'Changelog 1.2.txt').write_text(publicchanges,encoding='utf-8')
 readme=(S/'README.txt').read_text(encoding='utf-8-sig');readme+='''
CONTINUOUS HANDBRAKES IN 1.2
The locomotive and tender handbrakes use native continuous wheel controls,
without the previous 21-position spring detents. Geometry, grab regions,
travel and brake-force settings are unchanged. Native value/feeder checks
passed; real VR controller feel remains subject to headset testing.
''';(S/'README.txt').write_text(readme,encoding='utf-8')
 assert json.loads((S/'Info.json').read_text())['Version']=='1.2'
 files=sorted(S/row['path'] for row in oldmain['files']);assert all(p.is_file() for p in files)
 mainzip=MAIN/'Wardale 5AT 1.2.zip';a=archive(files,S,'Wardale 5AT',mainzip)
 a.update(status='verified_nexus_umm_release',version='1.2',bundle_sha256=receipt['candidate_sha256'],bundle_crc=receipt['candidate_crc'],runtime_sha256=sha(S/'Wardale5ATPaints.dll'),native_handbrake_checks=166,VR_headset_tested=False,installed_game_unchanged=True,skin_pack_unchanged=True)
 (MAIN/'PACKAGE_VERIFICATION.json').write_text(json.dumps(a,indent=2),encoding='utf-8');(R/'build_out/release120/package-verification.json').write_text(json.dumps(a,indent=2),encoding='utf-8');(MAIN/'SHA256SUMS.txt').write_text(a['sha256']+'  '+mainzip.name+'\n',encoding='utf-8')
 print('Main 1.2 ZIP verified',a['sha256'],flush=True)
 # The source's install metadata matches the same current main release.
 shutil.copy2(S/'Info.json',F/'ModData/Info.json')
 note=F/'Documentation/Validation.txt';text=note.read_text();text=text.replace('The original 1.2 release bundle used for comparison has SHA256','The original 1.2 geometry baseline bundle used for comparison has SHA256');text+='\nCurrent corrected Nexus1.2 bundle SHA256\n'+receipt['candidate_sha256']+'\n166 native handbrake contract checks and CCL custom import passed\nUpdated source prefabs reopen and validate in Unity2019.4.40f1\n';note.write_text(text,encoding='utf-8')
 # Use the verified curated manifest, never collect generated Library/Temp files.
 sourcefiles=sorted(F/row['path'] for row in oldsource['files']);sourcezip=SOURCE/'Wardale 5AT 1.2 Full Source.zip';b=archive(sourcefiles,F,'Wardale 5AT Source 1.2',sourcezip)
 b.update(status='verified_contributor_source_archive',version='1.2',file_count=len(sourcefiles),uncompressed_bytes=sum(row['bytes'] for row in b['files']),original_release_bundle_sha256=receipt['candidate_sha256'],runtime_rebuild_exact=True,source_build_and_native_CCL_import_passed=True,blender_open_and_AO_UV_exchange_passed=True,native_handbrake_checks=166,VR_headset_tested=False,game_not_installed=True)
 (SOURCE/'SOURCE_PACKAGE_VERIFICATION.json').write_text(json.dumps(b,indent=2),encoding='utf-8');(SOURCE/'SHA256SUMS.txt').write_text(b['sha256']+'  '+sourcezip.name+'\n',encoding='utf-8')
 result=dict(status='updated_main_and_matching_source_1.2',candidate=receipt['candidate_sha256'],main={k:v for k,v in a.items() if k!='files'},source={k:v for k,v in b.items() if k!='files'})
 (P/'package-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
