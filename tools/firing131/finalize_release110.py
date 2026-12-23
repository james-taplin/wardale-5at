from pathlib import Path
import json,zipfile,hashlib
R=Path(__file__).resolve().parents[2];S=R/'build_out/release110_and_artwork100';D=Path('B:/GitHub repo/ccl_5AT/deliveries/5AT Nexus Release 1.1')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=S/'Wardale 5AT/README.txt';text=p.read_text(encoding='utf-8');p.write_text('WARDALE 5AT 1.1\n'+text.split('\n',1)[1],encoding='utf-8')
report=json.loads((S/'package-verification.json').read_text(encoding='utf-8'))
for item,folder in zip(report['archives'],[S/'Wardale 5AT',S/'5AT_Artwork_Concept_Liveries_4K']):
 if item['version']=='1.1':
  with zipfile.ZipFile(item['zip'],'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
   for f in sorted(folder.rglob('*')):
    if f.is_file():z.write(f,folder.name+'/'+f.relative_to(folder).as_posix())
  item.update(sha256=sha(Path(item['zip'])),bytes=Path(item['zip']).stat().st_size)
  for row in item['files']:
   f=folder/row['path'];row.update(sha256=sha(f),bytes=f.stat().st_size)
 with zipfile.ZipFile(item['zip']) as z:
  assert z.testzip() is None
  info=json.loads(z.read(folder.name+'/Info.json'));assert info['Version']==item['version']
  assert item['version'] in z.read(folder.name+'/README.txt').decode('utf-8').splitlines()[0]
  for row in item['files']:assert hashlib.sha256(z.read(folder.name+'/'+row['path'])).hexdigest()==row['sha256']
for p in [S/'package-verification.json',D/'PACKAGE_VERIFICATION.json']:p.write_text(json.dumps(report,indent=2),encoding='utf-8')
(D/'SHA256SUMS.txt').write_text(''.join(x['sha256']+'  '+Path(x['zip']).name+'\n' for x in report['archives']),encoding='utf-8')
print(json.dumps([dict(zip=x['zip'],version=x['version'],bytes=x['bytes'],sha256=x['sha256'],files=len(x['files'])) for x in report['archives']],indent=2))
