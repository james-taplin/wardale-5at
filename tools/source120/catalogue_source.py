from pathlib import Path
import sys,re
R=Path(__file__).resolve().parents[2];F=Path('B:/GitHub repo/ccl_5AT/source-release-1.2/Wardale 5AT Source 1.2')
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
e=UnityPy.load(str(R/'build_out/release120/Wardale 5AT/ccl_bundle'));o={x.path_id:x for x in e.objects};t={i:x.read_typetree() for i,x in o.items() if x.type.name in {'MonoBehaviour','GameObject','MonoScript','RectTransform'}}
for root in ['PROTO5AT-diagram','PROTO5AT_tender-diagram']:
 file=F/'UnityProject/Assets/Wardale5AT/Content/Prefabs'/(root+'.prefab');text=file.read_text()
 blocks=re.split(r'(?=^--- !u!)',text,flags=re.M);gos={}
 for block in blocks:
  m=re.match(r'--- !u!1 &(-?\d+)',block)
  if m:gos[int(m[1])]=re.search(r'^  m_Name: (.*)$',block,re.M)[1]
 rows={}
 rootgo=next(i for i,x in o.items() if x.type.name=='GameObject' and t[i]['m_Name']==root)
 roottr=next(i for i,x in o.items() if x.type.name=='RectTransform' and t[i]['m_GameObject']['m_PathID']==rootgo)
 childgos={t[p['m_PathID']]['m_GameObject']['m_PathID'] for p in t[roottr]['m_Children']}
 for i,x in o.items():
  if x.type.name!='MonoBehaviour':continue
  v=t[i]
  if v.get('m_GameObject',{}).get('m_PathID') not in childgos:continue
  if 'AutoAlign' in v:rows[t[v['m_GameObject']['m_PathID']]['m_Name']]=v
 changed=0
 for k,block in enumerate(blocks):
  if not block.startswith('--- !u!114') or '  AutoAlign:' not in block:continue
  gid=int(re.search(r'^  m_GameObject: \{fileID: (-?\d+)\}',block,re.M)[1]);name=gos[gid];v=rows[name]
  for field in ['AutoAlign','Icon','Flip','Pivots']:
   if field in v:block=re.sub(r'^  '+field+r': .*$',f'  {field}: {int(v[field])}',block,flags=re.M)
  if 'Wheels' in v:block=re.sub(r'^  Wheels: .*$',r'  Wheels: '+''.join(f'{int(a):02x}' for a in v['Wheels']),block,flags=re.M)
  blocks[k]=block;changed+=1
 file.write_text(''.join(blocks),encoding='utf-8');print(root,changed,'catalogue items preserved')
