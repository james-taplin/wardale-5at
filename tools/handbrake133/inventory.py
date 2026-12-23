from pathlib import Path
import json,sys,hashlib
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
P=R/'reference/cp133_handbrake';P.mkdir(exist_ok=True)
def scan(path):
 e=UnityPy.load(str(path));o={x.path_id:x for x in e.objects};cache={}
 def t(i):
  if i not in cache:cache[i]=o[i].read_typetree()
  return cache[i]
 tr={i:t(i) for i,x in o.items() if x.type.name=='Transform'};go_tr={v['m_GameObject']['m_PathID']:i for i,v in tr.items()}
 def location(go):
  result=[];node=go_tr[go]
  while node:result.append(t(tr[node]['m_GameObject']['m_PathID'])['m_Name']);node=tr[node]['m_Father']['m_PathID']
  return '/'.join(reversed(result))
 rows=[];wheels=[]
 for i,x in o.items():
  if x.type.name!='MonoBehaviour':continue
  v=t(i);sid=v['m_Script']['m_PathID'];cls=t(sid).get('m_ClassName')
  if cls=='WheelProxy':wheels.append(dict(id=i,path=location(v['m_GameObject']['m_PathID']),data=v))
  if cls!='HandbrakeFeederProxy':continue
  go=v['m_GameObject']['m_PathID'];components=[p['component']['m_PathID'] for p in t(go)['m_Component']]
  for c in components:
   if o[c].type.name!='MonoBehaviour':continue
   cv=t(c);cs=t(cv['m_Script']['m_PathID']).get('m_ClassName')
   if cs in {'LeverProxy','WheelProxy','Screw'}:rows.append(dict(feeder=i,control=c,class_name=cs,path=location(go),data=cv))
 return dict(bundle=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),handbrakes=rows,wheels=wheels)
if __name__=='__main__':
 result={}
 for label,path in [('release11',R/'build_out/release110_and_artwork100/Wardale 5AT/ccl_bundle'),('release12',R/'build_out/release120/Wardale 5AT/ccl_bundle'),('llw_g29',Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods/LLW G-29/ccl_bundle'))]:
  row=scan(path);result[label]=row;print(label,'handbrakes',[(r['class_name'],r['path'],r['data'].get('notches')) for r in row['handbrakes']],'wheel proxies',len(row['wheels']),flush=True)
 (P/'baseline.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
