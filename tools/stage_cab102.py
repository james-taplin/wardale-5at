"""Targeted derivative of the frozen reviewed AO bundle. No installation or ZIP."""
from pathlib import Path
import sys,json,copy,hashlib,zlib,shutil
R=Path(__file__).resolve().parents[1];P=R/'reference/cp102_cab_controls';sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
baseline=R/'build_out/ao100_candidate/Wardale 5AT/ccl_bundle'
assert sha(baseline)=='b779a3c88c0d2a1d2b2216d59c1583f17e2bce755cfad59a7a7670c986797037'
plan=json.loads((P/'patch-plan.json').read_text());assert list(plan['pedalScale'].values())==json.loads((P/'pedal-material-tiling.json').read_text())['scale'];env=UnityPy.load(str(baseline));O={x.path_id:x for x in env.objects};before={i:x.get_raw_data() for i,x in O.items()};cache={};changed=set();added=[]
def tree(i):
 if i not in cache:cache[i]=O[i].read_typetree()
 return cache[i]
def save(i,t):O[i].save_typetree(t);cache[i]=t;changed.add(i)
def pid(label):
 i=int.from_bytes(hashlib.sha256(('5AT/cp102/'+label).encode()).digest()[:8],'little',signed=True);assert i and i not in O;return i
def clone(template,i,t):
 obj=copy.copy(template);obj.path_id=i;obj.data=None;obj.save_typetree(t);obj.assets_file=next(iter(O.values())).assets_file;obj.assets_file.objects[i]=obj;O[i]=obj;cache[i]=t;added.append(i);return i
def ref(i):return dict(m_FileID=0,m_PathID=i)
G={i:tree(i) for i,x in O.items() if x.type.name=='GameObject'};T={tree(i)['m_GameObject']['m_PathID']:(i,tree(i)) for i,x in O.items() if x.type.name=='Transform'}
def path(g):
 if g not in T:return G[g]['m_Name']
 f=T[g][1]['m_Father']['m_PathID'];return (path(tree(f)['m_GameObject']['m_PathID'])+'/' if f else '')+G[g]['m_Name']
def cls(i):return tree(tree(i)['m_Script']['m_PathID']).get('m_ClassName','')
def prop(t,kind,name,value):
 a=t['m_SavedProperties'][kind]
 for k,(n,v) in enumerate(a):
  if n==name:a[k]=(n,value);return
 a.append((name,value))
support=UnityPy.load(str(P/'cab102_support'));S={x.path_id:x for x in support.objects};ST={i:x.read_typetree() for i,x in S.items() if x.type.name in ['GameObject','Transform','MeshRenderer','MeshFilter','Mesh','Material','Texture2D','Shader']}
sg=next(i for i,t in ST.items() if S[i].type.name=='GameObject' and t['m_Name']=='spindle');components=[p['component']['m_PathID'] for p in ST[sg]['m_Component']];strans=next(i for i in components if S[i].type.name=='Transform');smf=next(i for i in components if S[i].type.name=='MeshFilter');smr=next(i for i in components if S[i].type.name=='MeshRenderer');smesh=ST[smf]['m_Mesh']['m_PathID'];smat=ST[smr]['m_Materials'][0]['m_PathID']
localmap={};names={tree(i).get('m_ParsedForm',{}).get('m_Name'):i for i,x in list(O.items()) if x.type.name=='Shader'}
for i,x in S.items():
 if x.type.name=='Shader':localmap[i]=names[x.read_typetree()['m_ParsedForm']['m_Name']]
for i in [smesh,smat]+[i for i,x in S.items() if x.type.name=='Texture2D']:
 localmap[i]=pid('support/'+S[i].type.name+'/'+ST[i].get('m_Name',str(i)))
def remap(v):
 if isinstance(v,dict):
  if set(v)=={'m_FileID','m_PathID'}:
   f,i=v['m_FileID'],v['m_PathID']
   if not i:return dict(v)
   if f:
    external=S[sg].assets_file.externals[f-1];dest=next((k+1 for k,x in enumerate(O[next(iter(O))].assets_file.externals) if x.path==external.path),None)
    if dest is None:raise ValueError('Unmatched support external '+external.path)
    return dict(m_FileID=dest,m_PathID=i)
   return ref(localmap[i])
  return {k:remap(x) for k,x in v.items()}
 if isinstance(v,(tuple,list)):return [remap(x) for x in v]
 return v
for i in list(localmap):
 if S[i].type.name=='Shader':continue
 t=copy.deepcopy(ST[i])
 if S[i].type.name=='Texture2D':
  tex=S[i].read()
  # UnityPy resolves streamed resS bytes; inline exact encoded payload before copying.
  raw=tex.get_image_data();t['image data']=bytes(raw);t['m_StreamData']=dict(offset=0,size=0,path='')
 clone(next(x for x in O.values() if x.type.name==S[i].type.name),localmap[i],remap(t))
albedo=next(localmap[i] for i,x in S.items() if x.type.name=='Texture2D' and ST[i]['m_Name']=='5AT_sander_worn_stripes_albedo');metal=next(localmap[i] for i,x in S.items() if x.type.name=='Texture2D' and ST[i]['m_Name']=='5AT_sander_worn_stripes_metal')
def entity(label,parent,position,rotation=None,spacer=False,burnt=False,proxy=False):
 ids={sg:pid(label+'/go'),strans:pid(label+'/transform')}
 if spacer:ids.update({smf:pid(label+'/filter'),smr:pid(label+'/renderer')})
 oldmap=dict(localmap);localmap.update(ids)
 for source,i in ids.items():
  t=copy.deepcopy(ST[source]);typ=S[source].type.name
  if typ=='GameObject' and not spacer:t['m_Component']=[x for x in t['m_Component'] if x['component']['m_PathID']==strans]
  t=remap(t)
  if typ=='GameObject':t['m_Name']='Train brake spindle spacer 102' if spacer else 'Grip point 102';t['m_Component']=[x for x in t['m_Component'] if x['component']['m_PathID'] in ids.values()];t['m_IsActive']=1
  if typ=='Transform':t['m_Father']=ref(parent);t['m_LocalPosition']=position;t['m_LocalRotation']=rotation or dict(x=0.,y=0.,z=0.,w=1.);t['m_Children']=[]
  if typ=='MeshRenderer':
   t['m_CastShadows']=0 if proxy else 1
   if burnt:t['m_Materials']=[ref(next(j for j,x in O.items() if x.type.name=='Material' and tree(j)['m_Name']=='SOL_Exploded_Polish_steel_dark'))]
  clone(next(x for x in O.values() if x.type.name==typ),i,t)
 parenttree=copy.deepcopy(tree(parent));parenttree['m_Children'].append(ref(ids[strans]));save(parent,parenttree);cache[parent]=parenttree;localmap.clear();localmap.update(oldmap);return ids[strans]
control_count=0;box_count=0;proxy_spacers=[]
for gid,(tid,t) in list(T.items()):
 name=G[gid]['m_Name'];where=path(gid)
 if name not in ['Control train_brake','Control independent_brake']:continue
 item=next(x for x in plan['brakes'] if name=='Control '+x['name']);parent=t['m_Father']['m_PathID'];isproxy='/[interior LOD]/' in where;burnt='exploded' in where.lower()
 if name=='Control train_brake':
  spacer_id=entity(where+'/spacer',parent,copy.deepcopy(t['m_LocalPosition']),spacer=True,burnt=burnt,proxy=isproxy)
  if isproxy and not burnt:proxy_spacers.append(tree(spacer_id)['m_GameObject']['m_PathID'])
  t=copy.deepcopy(t);t['m_LocalPosition']['y']+=plan['trainLift'];save(tid,t)
 children={G[tree(x['m_PathID'])['m_GameObject']['m_PathID']]['m_Name']:x['m_PathID'] for x in t['m_Children']}
 if 'collider' in children and any(O[c['component']['m_PathID']].type.name=='MonoBehaviour' and cls(c['component']['m_PathID'])=='LeverProxy' for c in G[gid]['m_Component']):
  grip=entity(where+'/grip',tid,item['grip']);lev=next(c['component']['m_PathID'] for c in G[gid]['m_Component'] if O[c['component']['m_PathID']].type.name=='MonoBehaviour' and cls(c['component']['m_PathID'])=='LeverProxy');l=copy.deepcopy(tree(lev));l['interactionPoint']=ref(grip);save(lev,l)
  for child in ['collider','Interaction '+item['name']]:
   ct=children[child];d=copy.deepcopy(tree(ct));d['m_LocalPosition']=item['centre'];save(ct,d);cg=d['m_GameObject']['m_PathID'];box=next(c['component']['m_PathID'] for c in G[cg]['m_Component'] if O[c['component']['m_PathID']].type.name=='BoxCollider');d=copy.deepcopy(tree(box));d['m_Center']=dict(x=0.,y=0.,z=0.);d['m_Size']=item['size'];save(box,d);box_count+=1
 control_count+=1
pedal_materials={};label_count=0;lamp_count=0
for i,x in list(O.items()):
 if i in added:continue
 if x.type.name=='Transform':
  g=tree(i)['m_GameObject']['m_PathID'];where=path(g)
  if where.endswith('/Burner control labels/SANDER'):
   t=copy.deepcopy(tree(i));t['m_LocalPosition']=plan['labelPosition'];t['m_LocalRotation']=plan['labelRotation'];save(i,t);label_count+=1
 elif x.type.name=='MonoBehaviour' and cls(i)=='IndicatorEmissionProxy':
  where=path(tree(i)['m_GameObject']['m_PathID'])
  if '/Ancillary status/' in where:
   t=copy.deepcopy(tree(i));t['emissionColor']=plan['green'];save(i,t);lamp_count+=1
 elif x.type.name=='MeshRenderer':
  where=path(tree(i)['m_GameObject']['m_PathID'])
  if '/Control sander/' not in where or 'exploded' in where.lower():continue
  t=copy.deepcopy(tree(i));mats=[]
  for old in t['m_Materials']:
   mid=old['m_PathID']
   if mid not in pedal_materials:
    m=copy.deepcopy(tree(mid));m['m_Name']='5AT_sander_worn_stripes';new=pid('pedal material/'+str(mid))
    for n,tex in [('_MainTex',albedo),('_MetallicGlossMap',metal),('_CabDetailMask',0),('_CabMicrodetail',0),('_OcclusionMap',0)]:prop(m,'m_TexEnvs',n,dict(m_Texture=ref(tex),m_Scale=plan['pedalScale'] if n in ['_MainTex','_MetallicGlossMap'] else dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.)))
    prop(m,'m_Colors','_Color',dict(r=1.,g=1.,b=1.,a=1.));prop(m,'m_Floats','_BumpScale',0.);prop(m,'m_Floats','_SmoothnessLimit',.42);clone(O[mid],new,m);pedal_materials[mid]=new
   mats.append(ref(pedal_materials[mid]))
  t['m_Materials']=mats;save(i,t)
assert control_count==6 and box_count==8 and label_count==3 and lamp_count==3,(control_count,box_count,label_count,lamp_count)
assert len(proxy_spacers)==1
# Native repair caches the actual initial materials at Awake. Register the new
# fallback spindle in its existing burnt-steel group, retaining all old members.
handler=next(i for i,x in O.items() if x.type.name=='MonoBehaviour' and cls(i)=='ExplosionModelHandlerProxy' and tree(tree(i)['m_GameObject']['m_PathID'])['m_Name']=='PROTO5AT_template')
h=copy.deepcopy(tree(handler));burnt_steel=next(i for i,x in O.items() if x.type.name=='Material' and tree(i)['m_Name']=='SOL_Exploded_Polish_steel_dark')
group=next(g for g in h['materialSwaps'] if g['swapMaterial']['m_PathID']==burnt_steel);group['affectedGameObjects'].extend(ref(i) for i in proxy_spacers)
h['mats']=[g['swapMaterial'] for g in h['materialSwaps']];h['affectedGos']=[i for g in h['materialSwaps'] for i in g['affectedGameObjects']];h['affectedGosLengths']=[len(g['affectedGameObjects']) for g in h['materialSwaps']];save(handler,h)
ab=next(i for i,x in O.items() if x.type.name=='AssetBundle');t=copy.deepcopy(tree(ab));t['m_PreloadTable'].extend(ref(i) for i in added);assert len(t['m_Container'])==1;t['m_Container'][0][1]['preloadSize']=len(t['m_PreloadTable']);save(ab,t)
dest=R/'build_out/cab102_candidate';package=dest/'Wardale 5AT';package.mkdir(parents=True,exist_ok=True)
for f in baseline.parent.rglob('*'):
 if f.is_file() and f.name not in ['ccl_bundle','ccl_bundle.manifest','Wardale 5AT','Wardale 5AT.manifest']:
  target=package/f.relative_to(baseline.parent);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)
out=package/'ccl_bundle';out.write_bytes(next(iter(env.files.values())).save(packer=(67,65)))
fresh=UnityPy.load(str(out));F={x.path_id:x for x in fresh.objects};assert set(F)==set(before)|set(added)
for i,raw in before.items():
 if i not in changed:assert F[i].get_raw_data()==raw,('Unrelated object changed',i)
 # All original geometry/UV/AO/shaders/textures/audio/simulation remain byte-identical.
 if O[i].type.name in ['Mesh','Texture2D','Shader','AnimationClip','AnimatorController','MeshCollider','AudioClip']:assert F[i].get_raw_data()==raw,('Protected data changed',i)
 if O[i].type.name=='MonoBehaviour' and i in changed:assert cls(i) in ['LeverProxy','IndicatorEmissionProxy','ExplosionModelHandlerProxy']
crc=0
for f in next(iter(fresh.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader') else f.bytes,crc)
receipt=dict(status='targeted_export_requires_native_control_visual_checks',baseline=str(baseline),baseline_sha256=sha(baseline),candidate=str(out),candidate_sha256=sha(out),candidate_crc=crc,bytes=out.stat().st_size,added_ids=added,changed_ids=sorted(changed),existing_meshes_UVs_AO_textures_shaders_audio_animation_MeshColliders_preserved=True,brake_force_and_control_tuning_preserved=True,control_copies=control_count,brake_boxes=box_count,label_copies=label_count,green_lamps=lamp_count,new_spindle_native_explosion_binding=len(proxy_spacers),runtime_sha256=sha(package/'Wardale5ATPaints.dll'),paint_material_ids=pedal_materials)
(dest/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k not in ['added_ids','changed_ids']},indent=2))
