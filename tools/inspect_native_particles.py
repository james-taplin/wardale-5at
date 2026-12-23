from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent/'asset_reader'))
import UnityPy
r=Path(__file__).resolve().parents[1]
e=UnityPy.load(r'B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\resources.assets')
gos={o.path_id:o.read_typetree() for o in e.objects if o.type.name=='GameObject'}
tfs={o.path_id:o.read_typetree() for o in e.objects if o.type.name=='Transform'}
gt={v['m_GameObject']['m_PathID']:v for v in tfs.values()}
def path(gid):
 names=[]
 while gid:
  names.append(gos[gid]['m_Name']);t=gt.get(gid);pid=t['m_Father']['m_PathID'] if t else 0
  gid=tfs[pid]['m_GameObject']['m_PathID'] if pid else 0
 return '/'.join(reversed(names))
rows=[]
for o in e.objects:
 if o.type.name!='ParticleSystem':continue
 d=o.read_typetree();gid=d['m_GameObject']['m_PathID'];p=path(gid)
 if 'CylCock' in p and ('282' in p):
  chain=[];t=gt[gid]
  while t:
   chain.append({k:v for k,v in t.items() if k in ('m_LocalPosition','m_LocalRotation','m_LocalScale')})
   t=tfs.get(t['m_Father']['m_PathID'])
  rows.append({'path':p,'transforms':chain,'particle':d})
(r/'reference/cp21_report/native-particles.json').write_text(json.dumps(rows,indent=2))
for row in rows:
 d=row['particle'];print(row['path'])
 print('SHAPE',json.dumps(d.get('ShapeModule')))
 print('VELOCITY',json.dumps(d.get('VelocityModule')))
 print('TRANSFORMS',json.dumps(row['transforms'][:4]))
