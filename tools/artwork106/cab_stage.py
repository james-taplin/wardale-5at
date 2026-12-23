"""Targeted native cab refinement stage; caller owns integration/install gates."""
from pathlib import Path
import argparse,copy,hashlib,json,shutil,sys,zlib
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
ref=lambda i:dict(m_FileID=0,m_PathID=i)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--geometry',action='store_true');p.add_argument('--keep-original-control-visuals',action='store_true',help='Stage native cab/window features without optional visual control refinement');a=p.parse_args()
 assert not a.out.exists(),'Refuse to overwrite a staging output'
 E=UnityPy.load(str(a.source/'ccl_bundle'));O={x.path_id:x for x in E.objects};C={};before={i:x.get_raw_data() for i,x in O.items()};changed=set();added=[]
 def t(i):
  if i not in C:C[i]=O[i].read_typetree()
  return C[i]
 def save(i,v):O[i].save_typetree(v);C[i]=v;changed.add(i)
 def cls(i):
  s=t(i).get('m_Script',{}).get('m_PathID');return t(s).get('m_ClassName','') if s else ''
 def fresh(label,template,v):
  i=int.from_bytes(hashlib.sha256(('5AT/Cab106/'+label).encode()).digest()[:8],'little',signed=True);assert i not in O and i
  x=copy.copy(O[template]);x.path_id=i;x.data=None;x.save_typetree(v);x.assets_file.objects[i]=x;O[i]=x;C[i]=v;added.append(i);return i
 G={i:t(i) for i,x in O.items() if x.type.name=='GameObject'}
 T={t(i)['m_GameObject']['m_PathID']:i for i,x in O.items() if x.type.name=='Transform'}
 def attach(parent,child):
  v=copy.deepcopy(t(parent));v['m_Children'].append(ref(child));save(parent,v)
 def node(label,parent,name,pos):
  g=copy.deepcopy(t(-1523340649446410487));g.update(m_Name=name,m_Component=[])
  gid=fresh(label+'/go',-1523340649446410487,g)
  tr=copy.deepcopy(t(-1065686322294098012));tr.update(m_GameObject=ref(gid),m_Father=ref(parent),m_Children=[],m_LocalPosition=dict(zip('xyz',pos)),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
  tid=fresh(label+'/tr',-1065686322294098012,tr);g['m_Component']=[dict(component=ref(tid))];save(gid,g);attach(parent,tid);return gid,tid
 def component(label,gid,template,**fields):
  v=copy.deepcopy(t(template));v['m_GameObject']=ref(gid);v.update(fields);i=fresh(label,template,v)
  g=copy.deepcopy(t(gid));g['m_Component'].append(dict(component=ref(i)));save(gid,g);return i
 def subtree(label,go,parent,exclude=()):
  ids=[]
  def collect(g):
   ids.append(g)
   for c in t(g)['m_Component']:
    i=c['component']['m_PathID']
    if cls(i) not in exclude:ids.append(i)
   for c in t(T[g])['m_Children']:collect(t(c['m_PathID'])['m_GameObject']['m_PathID'])
  collect(go);mapping={old:int.from_bytes(hashlib.sha256(('5AT/Cab106/'+label+'/'+str(old)).encode()).digest()[:8],'little',signed=True) for old in ids}
  def remap(v):
   if isinstance(v,dict):
    if set(v)=={'m_FileID','m_PathID'}:return ref(mapping.get(v['m_PathID'],v['m_PathID'])) if v['m_FileID']==0 else v
    return {k:remap(x) for k,x in v.items()}
   if isinstance(v,(tuple,list)):return [remap(x) for x in v]
   return v
  for old in ids:
   v=copy.deepcopy(t(old))
   if O[old].type.name=='GameObject':v['m_Component']=[x for x in v['m_Component'] if x['component']['m_PathID'] in mapping]
   v=remap(v);i=mapping[old];assert i not in O
   x=copy.copy(O[old]);x.path_id=i;x.data=None;x.save_typetree(v);x.assets_file.objects[i]=x;O[i]=x;C[i]=v;added.append(i)
  rt=mapping[T[go]];v=copy.deepcopy(t(rt));v['m_Father']=ref(parent);save(rt,v);attach(parent,rt)
  return mapping[go],rt,mapping
 loco_sim=T[next(g for g,v in G.items() if v['m_Name']=='[sim]' and t(T[g])['m_Father']['m_PathID']==-1828088806296957674)]
 tender_go=next(g for g,v in G.items() if v['m_Name']=='PROTO5AT_tender_template');tender_tr=T[tender_go]
 tender_sim=T[next(g for g,v in G.items() if v['m_Name']=='[sim]' and t(T[g])['m_Father']['m_PathID']==tender_tr)]
 control_go,control_tr=node('control definition',loco_sim,'fiveATCubby',(0.,0.,0.))
 definition=component('control external',control_go,-1202422768837007739,ID='fiveATCubby',defaultValue=0.,saveState=False)
 component('control broadcast',control_go,-3905574966231498893,providerPortId='fiveATCubby.EXT_IN',connection=1,connectionTag='FIVE_AT_CUBBY')
 sg,st,sm=subtree('physical switch',-1523340649446410487,-1114612223926067344,exclude=('ToggleSwitchUseKeyboardInputProxy',))
 sw=copy.deepcopy(t(sg));sw['m_Name']='Control CUBBY';save(sg,sw)
 sv=copy.deepcopy(t(st));sv['m_LocalPosition']=dict(x=.48,y=2.35,z=-4.945);sv['m_LocalRotation']=dict(x=0.,y=-.7071067811865476,z=0.,w=.7071067811865476);save(st,sv)
 feeder=sm[5431417496366395143];v=copy.deepcopy(t(feeder));v['portId']='fiveATCubby.EXT_IN';save(feeder,v)
 pg,pt=node('tender cubby ports',tender_sim,'fiveATCubby',(0.,0.,0.))
 ports=[dict(Port=dict(type=2,valueType=50,ID='SWITCH'),StartingValue=0.)]
 receive=component('tender ports',pg,3946182504288909744,ID='fiveATCubby',Ports=ports,_json='[{"Port":{"ID":"SWITCH","type":"EXTERNAL_IN","valueType":"CONTROL"},"StartingValue":0}]')
 component('tender consumer',pg,3826666780475780725,consumerPortId='fiveATCubby.SWITCH',connection=0,connectionTag='FIVE_AT_CUBBY',disconnectedValue=0.,propagateConsumerValueChangeBackToProvider=False)
 for conn,newid in [(-5487086021471009689,definition),(6384638571649280849,receive)]:
  v=copy.deepcopy(t(conn));v['executionOrder'].insert(0,ref(newid));save(conn,v)
 gate,gate_tr=node('lamp gate',tender_tr,'Artwork106 cubby light distance gate',(0.,0.,0.))
 def belongs_to_tender(g):
  while g in T:
   if g==tender_go:return True
   p=t(T[g])['m_Father']['m_PathID'];g=t(p)['m_GameObject']['m_PathID']if p else 0
  return False
 optimizer=next(i for i,x in O.items() if x.type.name=='MonoBehaviour' and cls(i)=='CarLightsOptimizerProxy' and belongs_to_tender(t(i)['m_GameObject']['m_PathID']))
 v=copy.deepcopy(t(optimizer));v['cabLights'].append(ref(gate));save(optimizer,v)
 lamp,lamp_tr,lm=subtree('lamp',920306906254777864,gate_tr)
 v=copy.deepcopy(t(lamp));v.update(m_Name='Artwork106 CUBBY downward light',m_IsActive=False);save(lamp,v)
 v=copy.deepcopy(t(lamp_tr));v['m_LocalPosition']=dict(x=0.,y=3.125,z=3.425);v['m_LocalRotation']=dict(x=.7071067811865476,y=0.,z=0.,w=.7071067811865476);save(lamp_tr,v)
 light=lm[3592317222757875180];v=copy.deepcopy(t(light));v.update(m_Type=0,m_Intensity=.8,m_Range=2.0,m_SpotAngle=90.,m_InnerSpotAngle=65.);save(light,v)
 lens_renderers=[]
 for i,x in list(O.items()):
  if x.type.name!='MeshRenderer':continue
  g=t(i)['m_GameObject']['m_PathID']
  if G.get(g,{}).get('m_Name','').endswith('lamp_lens'):
   parent=t(T[g])['m_Father']['m_PathID'];pn=G[t(parent)['m_GameObject']['m_PathID']]['m_Name']
   if pn in ['tender_vestibule_fittings','Visual LOD1','Visual LOD2']:
    # Ensure renderer belongs to the cubby fitting hierarchy, not another lens.
    q=parent;names=[]
    while q:
     qv=t(q);names.append(G[qv['m_GameObject']['m_PathID']]['m_Name']);q=qv['m_Father']['m_PathID']
    if 'tender_vestibule_fittings' in names:lens_renderers.append(ref(i))
 assert len(lens_renderers)==3,lens_renderers
 cg,ct=node('lamp controller',tender_tr,'Artwork106 CUBBY native lighting',(0.,0.,0.))
 controller=component('lamp controller component',cg,1200374945408937268,controlId='fiveATCubby.SWITCH',powerFuseId='fiveATLightFuse.POWER',lights=[ref(lamp)],lightRenderers=lens_renderers)
 # Native CabLightsController keeps an already-off cold state; author its
 # diffuser materials unlit too, rather than waiting for a first on/off cycle.
 for r in lens_renderers:
  v=copy.deepcopy(t(r['m_PathID']));v['m_Materials']=[copy.deepcopy(t(controller)['lightsUnlit'])];save(r['m_PathID'],v)
 # A modest 7 W LED cubby luminaire joins the existing MAIN/battery-gated
 # native lighting load. No separate runtime code or second power model.
 lg,lt=node('cubby electrical load',loco_sim,'fiveATCubbyLoad',(0.,0.,0.))
 load=component('cubby power function',lg,2301264284850710969,ID='fiveATCubbyLoad',multiplier=7.)
 lamp_sum=6602282640698917867;v=copy.deepcopy(t(lamp_sum))
 inp=copy.deepcopy(v['inputs'][0]);inp['ID']='P'+str(len(v['inputs']));v['inputs'].append(inp)
 j=json.loads(v['_jsonIn']);jj=copy.deepcopy(j[0]);jj['ID']=inp['ID'];j.append(jj);v['_jsonIn']=json.dumps(j,separators=(',',':'));save(lamp_sum,v)
 v=copy.deepcopy(t(-5487086021471009689));at=next(k for k,q in enumerate(v['executionOrder'])if q['m_PathID']==lamp_sum);v['executionOrder'].insert(at,ref(load))
 for dest,src in [('fiveATCubbyLoad.IN','fiveATCubby.EXT_IN'),('fiveATLampLoad.'+inp['ID'],'fiveATCubbyLoad.OUT')]:
  v['portReferenceConnections'].append(dict(portReferenceId=dest,portId=src))
 j=json.loads(v['portReferenceConnectionsJson']);j.extend([dict(portReferenceId=dest,portId=src)for dest,src in [('fiveATCubbyLoad.IN','fiveATCubby.EXT_IN'),('fiveATLampLoad.'+inp['ID'],'fiveATCubbyLoad.OUT')]])
 v['portReferenceConnectionsJson']=json.dumps(j,separators=(',',':'));save(-5487086021471009689,v)
 gg,gt,gm=subtree('water needle',-8211542826123355519,tender_tr)
 v=copy.deepcopy(t(gg));v['m_Name']='Artwork106 tender WATER needle';save(gg,v)
 v=copy.deepcopy(t(gt));v['m_LocalPosition']=dict(x=0.,y=2.750,z=3.420);v['m_LocalRotation']=dict(x=0.,y=1.,z=0.,w=0.);v['m_LocalScale']=dict(x=.82,y=.82,z=.82);save(gt,v)
 gauge=gm[-3505346036114860760];v=copy.deepcopy(t(gauge));v.update(minValue=0.,maxValue=1.,minAngle=-120.,maxAngle=120.);save(gauge,v)
 reader=gm[6232058934332624205];v=copy.deepcopy(t(reader));v.update(portId='water.NORMALIZED',fuseId='');save(reader,v)
 geometry=None
 if a.geometry:
  import cab_geometry
  geometry=cab_geometry.apply(R,O,t,save,fresh,node,component,G,T,ref,not a.keep_original_control_visuals)
 ab=next(i for i,x in O.items() if x.type.name=='AssetBundle');v=copy.deepcopy(t(ab));v['m_PreloadTable'].extend(ref(i) for i in added);assert len(v['m_Container'])==1;v['m_Container'][0][1]['preloadSize']=len(v['m_PreloadTable']);save(ab,v)
 pack=a.out/'Wardale 5AT';shutil.copytree(a.source,pack);out=pack/'ccl_bundle';out.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 F=UnityPy.load(str(out));FO={x.path_id:x for x in F.objects}
 protected=json.loads((R/'reference/cp106_artwork/cab/protected-control-baseline.json').read_text())['objects']
 for item in protected:
  assert hashlib.sha256(FO[item['id']].get_raw_data()).hexdigest()==item['sha256'],('Protected control/interaction changed',item)
 for i,b in before.items():
  if i not in changed:assert FO[i].get_raw_data()==b,('Unexpected existing object change',i)
  if O[i].type.name in ['Mesh','BoxCollider','MeshCollider','SphereCollider','CapsuleCollider','AudioClip','AnimationClip','AnimatorController','Material','Texture2D','Shader']:assert FO[i].get_raw_data()==b,('Protected existing asset changed',i)
 crc=0
 for f in next(iter(F.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
 costs=None
 if geometry:
  def meshcost(ids):
   result=dict(meshes=len(ids),vertices=0,triangles=0,vertex_index_buffer_bytes=0)
   for i in ids:
    m=FO[i].read_typetree();ib=len(m['m_IndexBuffer']);vb=len(m['m_VertexData']['m_DataSize'])+m.get('m_StreamData',{}).get('size',0)
    result['vertices']+=m['m_VertexData']['m_VertexCount'];result['triangles']+=ib//(4 if m['m_IndexFormat']else 2)//3;result['vertex_index_buffer_bytes']+=ib+vb
   return result
  originals={x['source']for x in geometry['control_meshes']};new={x['target']for x in geometry['control_meshes']};oldcost=meshcost(originals);newcost=meshcost(new)
  costs=dict(scope='unique control visual variants across all LODs and normal/exploded states; not simultaneous draw count',baseline=oldcost,candidate=newcost,added_triangle_count=newcost['triangles']-oldcost['triangles'],new_buffers_additive_bytes_if_old_meshes_remain_loaded=newcost['vertex_index_buffer_bytes'],readable_cpu_copy_may_add_same_bytes_again=True,compressed_package_delta_bytes=out.stat().st_size-(a.source/'ccl_bundle').stat().st_size,live_performance_measured=False)
 report=dict(status='native_cab_part1_staged_requires_editor_and_integrated_game_acceptance',source=str(a.source),source_sha256=sha(a.source/'ccl_bundle'),candidate=str(out),candidate_sha256=sha(out),candidate_crc=crc,changed_ids=sorted(changed-set(added)),added_ids=added,
  native_light_controller=controller,native_switch=sg,native_water_gauge=gauge,native_water_reader=reader,geometry=geometry,
  existing_control_settings_colliders_meshes_audio_materials_exact=True,protected_interaction_objects_exact=len(protected),cubby_load_watts=7,control_visual_cost=costs,
  remaining=['Run exported-bundle editor/native review on this exact candidate','Integrate onto approved exterior stage','Actual game input/reload/rain/break-repair/continuous-motion acceptance'])
 (a.out/'cab-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','candidate','candidate_sha256','candidate_crc']},indent=2))

if __name__=='__main__':main()
