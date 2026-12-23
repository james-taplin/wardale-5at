from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_reader'))
import UnityPy
for pack in ['BR86']:
 env=UnityPy.load(str(Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods')/pack/'ccl_bundle'))
 rows=[]
 for o in env.objects:
  if o.type.name!='MonoBehaviour':continue
  b=o.read()
  if b.m_Script.read().m_ClassName!='InteriorNonStandardLayerProxy':continue
  g=b.m_GameObject.read(); t=g.m_Components[0].read(); names=[g.m_Name]
  while t.m_Father.path_id:
   t=t.m_Father.read();names.append(t.m_GameObject.read().m_Name)
  if 'Door_' not in '/'.join(names):continue
  rows.append(dict(path='/'.join(reversed(names)),layer=o.read_typetree().get('Layer'),includeChildren=o.read_typetree().get('includeChildren'),components=[c.read().m_Script.read().m_ClassName if c.type==114 else c.type for c in g.m_Components],box=[dict(trigger=c.read().m_IsTrigger,enabled=c.read().m_Enabled) for c in g.m_Components if c.type==65]))
 print(pack,json.dumps(rows[:30]))
