from pathlib import Path
import sys,json,collections
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
e=UnityPy.load('B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT/ccl_bundle')
out=[]
for o in e.objects:
 if o.type.name!='MonoBehaviour':continue
 fields={c.m_Name for c in o.serialized_type.node.m_Children}
 if not fields.intersection({'masterVolume','json','Json','serializedData','data','passiveExhaust','_masterVolume','portReferenceConnectionsJson','serialized' }):continue
 try:t=o.read_typetree()
 except:continue
 s=json.dumps(t)
 if ('fiveATCombustionAir' in s or 'masterVolume' in s or '_masterVolume' in s or 'Single bell' in s or 'Original 5AT' in s or 'fiveATCombustionAir' in s or '"ID": "exhaust"' in s or 'passiveExhaust' in s):out.append(dict(id=o.path_id,data=t))
(R/'reference/cp131_firing/selected-definitions.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('selected',len(out))
for x in out: print(x['id'],str(x['data'])[:2200])
log=Path('C:/Users/USER/AppData/LocalLow/Altfuture/Derail Valley/Player.log').read_text(encoding='utf-8',errors='replace').splitlines()
counts=collections.Counter(x.strip() for x in log if ('[Error]' in x or 'Exception:' in x or 'Warning]' in x))
(R/'reference/cp131_firing/log-issues.json').write_text(json.dumps(counts.most_common(),indent=2),encoding='utf-8')
print('ISSUES',json.dumps(counts.most_common(15),indent=2))
