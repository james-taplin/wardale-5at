exec(open(r'B:\GitHub repo\ccl_5AT\tools\polish130\inspect_lights.py').read().split('for rid,o in O.items():')[0])
import UnityPy
native=UnityPy.load(str(R/'reference/cp106_artwork/native_lenses/native_DM3_inspection_only'));glass=next(o for o in native.objects if o.type.name=='Mesh'and o.read_typetree()['m_Name']=='dm3_headlights_glass_red_F');h=MeshHandler(glass.read());h.process();v=np.array(h.m_Vertices);n=np.array(h.m_Normals);print('native',glass.path_id,len(v),v.min(0),v.max(0),n.mean(0))
for rid,o in O.items():
 if o.type.name!='MeshRenderer':continue
 rt=T(rid);go=rt['m_GameObject']['m_PathID'];name=T(go).get('m_Name','')
 if not name.startswith('lamp_T_'):continue
 m=world(tr[go]);w=v@m[:3,:3].T+m[:3,3];wn=n@np.linalg.inv(m[:3,:3]);print(name,'worldnative',w.min(0),w.max(0),'normal',wn.mean(0),'active',T(go)['m_IsActive'],rt['m_Enabled'])
