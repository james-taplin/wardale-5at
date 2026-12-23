from pathlib import Path
import sys,json,hashlib,zlib
R=Path(__file__).resolve().parents[2];W=Path('B:/GitHub repo/ccl_5AT/work/source-1.2')
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
b=W/'roundtrip-verified/Wardale 5AT/ccl_bundle';e=UnityPy.load(str(b));o={x.path_id:x for x in e.objects};cache={}
def t(i):
 if i not in cache:cache[i]=o[i].read_typetree()
 return cache[i]
tr={i:t(i) for i,x in o.items() if x.type.name=='Transform'};bygo={v['m_GameObject']['m_PathID']:i for i,v in tr.items()};rows=[]
for i,x in o.items():
 if x.type.name!='MonoBehaviour':continue
 v=t(i)
 if t(v['m_Script']['m_PathID']).get('m_ClassName')!='ExplosionModelHandlerProxy':continue
 root=bygo[v['m_GameObject']['m_PathID']];paths=[]
 for ref in v['affectedGos']:
  node=bygo[ref['m_PathID']];steps=[]
  while node!=root:
   parent=tr[node]['m_Father']['m_PathID'];steps.append([p['m_PathID'] for p in tr[parent]['m_Children']].index(node));node=parent
  paths.append('/'.join(map(str,reversed(steps))))
 assert sum(v['affectedGosLengths'])==len(paths)
 rows.append(dict(root=t(v['m_GameObject']['m_PathID'])['m_Name'],lengths=v['affectedGosLengths'],target_paths=paths))
assert sorted(len(r['target_paths']) for r in rows)==[104,408]
sha=hashlib.sha256(b.read_bytes()).hexdigest();crc=0
for f in next(iter(e.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
receipt=dict(candidate=str(b),candidate_sha256=sha,candidate_crc=crc)
(W/'ccl-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
snap=json.loads((R/'build_out/tender132_candidate/serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;snap['candidate']=dict(rows=rows)
(W/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))
