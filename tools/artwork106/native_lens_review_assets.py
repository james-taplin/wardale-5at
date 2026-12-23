"""Local inspection fixture from the installed game. NEVER put in mod payload."""
from pathlib import Path
import copy, hashlib, json, sys
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
from UnityPy.helpers.ResourceReader import get_resource_data

def main():
 directory=R/'reference/cp106_artwork/native_lenses';directory.mkdir(exist_ok=True)
 E=UnityPy.load(str(R/'reference/cp100_geometry_ao/support/ao100_native_review_only'))
 O={x.path_id:x for x in E.objects};F=next(iter(O.values())).assets_file
 native=UnityPy.load(r'B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\resources.assets');N={x.path_id:x for x in native.objects}
 base=UnityPy.load(str(R/'build_out/release101_beta/Wardale 5AT/ccl_bundle'))
 templates={}
 for x in base.objects:
  if x.type.name in ['Material','Texture2D','Mesh'] and x.type.name not in templates:templates[x.type.name]=x
 shader=next(i for i,x in O.items()if x.type.name=='Shader' and x.read_typetree()['m_ParsedForm']['m_Name']=='Standard')
 material_ids=[408,409,410,411];texture_ids=set()
 for i in material_ids:
  for name,v in N[i].read_typetree()['m_SavedProperties']['m_TexEnvs']:
   if v['m_Texture']['m_PathID']:assert v['m_Texture']['m_FileID']==0;texture_ids.add(v['m_Texture']['m_PathID'])
 ids=material_ids+sorted(texture_ids)+[4649]
 mapping={i:int.from_bytes(hashlib.sha256(('5AT/native-inspection-only/'+str(i)).encode()).digest()[:8],'little',signed=True)for i in ids}
 ref=lambda i:dict(m_FileID=0,m_PathID=i)
 records=[]
 for i in ids:
  source=N[i];v=copy.deepcopy(source.read_typetree())
  if source.type.name=='Material':
   v['m_Shader']=ref(shader)
   for _,tex in v['m_SavedProperties']['m_TexEnvs']:
    if tex['m_Texture']['m_PathID']:tex['m_Texture']=ref(mapping[tex['m_Texture']['m_PathID']])
  elif source.type.name=='Texture2D':
   stream=v['m_StreamData']
   if stream['size']:
    v['image data']=get_resource_data(stream['path'],source.assets_file,stream['offset'],stream['size']);assert len(v['image data'])==stream['size']
    v['m_StreamData']=dict(offset=0,size=0,path='')
  elif source.type.name=='Mesh':
   stream=v['m_StreamData']
   if stream['size']:
    h=MeshHandler(source.read());h.process();v['m_VertexData']['m_DataSize']=bytes(h.src.m_VertexData.m_DataSize);assert len(v['m_VertexData']['m_DataSize'])==stream['size'];v['m_StreamData']=dict(offset=0,size=0,path='')
  template=templates[source.type.name];kind=template.serialized_type
  assert set(v)==set(template.read_typetree()),('Native/source serialization field mismatch',source.type.name)
  ti=next((j for j,x in enumerate(F.types)if (x.class_id,x.old_type_hash,x.script_id)==(kind.class_id,kind.old_type_hash,kind.script_id)),None)
  if ti is None:
   assert kind.script_type_index<0
   added_type=copy.copy(kind)
   F.types.append(added_type);ti=len(F.types)-1
  x=copy.copy(template);x.path_id=mapping[i];x.data=None;x.type_id=ti;x.serialized_type=F.types[ti];x.assets_file=F;x.save_typetree(v);F.objects[x.path_id]=x;O[x.path_id]=x
  records.append(dict(type=source.type.name,name=v.get('m_Name'),original_id=i,fixture_id=x.path_id,original_sha256=hashlib.sha256(source.get_raw_data()).hexdigest()))
 ab=next(x for x in O.values()if x.type.name=='AssetBundle');v=ab.read_typetree();container=copy.deepcopy(v['m_Container'][0][1]);v['m_PreloadTable'].extend(ref(i)for i in mapping.values())
 for rec in records:
  cc=copy.deepcopy(container);cc['asset']=ref(rec['fixture_id']);v['m_Container'].append(('assets/native-inspection/'+rec['name'],cc))
 for _,c in v['m_Container']:c['preloadIndex']=0;c['preloadSize']=len(v['m_PreloadTable'])
 ab.save_typetree(v);output=directory/'native_DM3_inspection_only';output.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 (directory/'native-assets-receipt.json').write_text(json.dumps(dict(scope='Installed game inspection fixture only, never redistribute or install',fixture=str(output),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),assets=records),indent=2)+'\n')
 print('Native DM3 review fixture:',len(records),'assets',output.stat().st_size,'bytes')

if __name__=='__main__':main()
