"""Read-only current127 material/renderer/UV inventory; never reads installed mod."""
from pathlib import Path
import collections, hashlib, json, sys
import numpy as np
R=Path(__file__).resolve().parents[2]
OUT=R/'reference/cp129_polish/ao_clearance_v2'
B=R/'build_out/polish129_geometry_clearance_v2/Wardale 5AT/ccl_bundle'
PIN='118d0ef847e3b568d6529e9d1aaf6b34cc47ffd5f779c6da15419be88bfac2db'
sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler

def load_context():
    assert hashlib.sha256(B.read_bytes()).hexdigest()==PIN
    e=UnityPy.load(str(B));o={x.path_id:x for x in e.objects};cache={}
    def t(i):
        if i not in cache:cache[i]=o[i].read_typetree()
        return cache[i]
    def name(i):
        if not i:return None
        if i not in o:return 'external:'+str(i)
        v=t(i);return v.get('m_Name')or v.get('m_ParsedForm',{}).get('m_Name','')
    return e,o,t,name

def main():
    e,o,t,name=load_context();OUT.mkdir(exist_ok=True,parents=True)
    materials=[]
    for i,x in o.items():
        if x.type.name!='Material':continue
        v=t(i);p=v['m_SavedProperties'];maps={k:dict(texture=name(q['m_Texture']['m_PathID']),texture_id=q['m_Texture']['m_PathID'],texture_file_id=q['m_Texture']['m_FileID'],scale=q['m_Scale'],offset=q['m_Offset'])for k,q in p['m_TexEnvs']}
        existing=maps.get('_GeometryAOMap',{}).get('texture')or''
        category=next((k for k in ['engine','cab','tender','hardware']if '_AO_'+k+'_'in existing),'hardware')
        materials.append(dict(id=i,name=v['m_Name'],shader=name(v['m_Shader']['m_PathID']),shader_pointer=v['m_Shader'],keywords=v['m_ShaderKeywords'],floats=dict(p['m_Floats']),colors=dict(p['m_Colors']),maps=maps,category=category))
    G={i:t(i)for i,x in o.items()if x.type.name=='GameObject'}
    T={i:t(i)for i,x in o.items()if x.type.name=='Transform'};gt={v['m_GameObject']['m_PathID']:i for i,v in T.items()}
    paths={};matrices={}
    def path(g):
        if g not in paths:
            f=T[gt[g]]['m_Father']['m_PathID'];paths[g]=(path(T[f]['m_GameObject']['m_PathID'])+'/'if f else'')+G[g]['m_Name']
        return paths[g]
    def matrix(g):
        if g not in matrices:
            v=T[gt[g]];q=v['m_LocalRotation'];x,y,z,w=[q[k]for k in 'xyzw'];p=v['m_LocalPosition'];s=v['m_LocalScale'];m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag([s[k]for k in 'xyz']);m[:3,3]=[p[k]for k in 'xyz'];f=v['m_Father']['m_PathID'];matrices[g]=matrix(T[f]['m_GameObject']['m_PathID'])@m if f else m
        return matrices[g]
    mf={t(i)['m_GameObject']['m_PathID']:(i,t(i)['m_Mesh'])for i,x in o.items()if x.type.name=='MeshFilter'}
    renderers=[]
    for i,x in o.items():
        if x.type.name!='MeshRenderer':continue
        v=t(i);g=v['m_GameObject']['m_PathID'];f=mf.get(g)
        if f:renderers.append(dict(renderer_id=i,go=g,path=path(g),mesh_filter_id=f[0],mesh_id=f[1]['m_PathID'],mesh_file_id=f[1]['m_FileID'],mesh=name(f[1]['m_PathID']),materials=[q['m_PathID']for q in v['m_Materials']],matrix=matrix(g).tolist(),enabled=bool(v.get('m_Enabled',1)),shadow_casting_mode=v.get('m_CastShadows')))
    used={r['mesh_id']for r in renderers};meshes=[]
    for i in sorted(used):
        if i not in o or o[i].type.name!='Mesh':continue
        h=MeshHandler(o[i].read());h.process();v=np.asarray(h.m_Vertices,dtype=np.float32)[:,:3];parts=[np.asarray(q,dtype=np.int32).reshape(-1,3)for q in h.get_triangles()];f=np.concatenate(parts);area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)*.5;good=area>1e-12
        d=dict(id=i,name=name(i),vertices=len(v),triangles=len(f),area=float(area.sum()),nondegenerate=int(good.sum()),uv_sets=[k for k in range(8)if getattr(h,'m_UV'+str(k))],raw_sha256=hashlib.sha256(o[i].get_raw_data()).hexdigest())
        if h.m_UV2:
            uv=np.asarray(h.m_UV2,dtype=np.float32);q=uv[f];a=q[:,1,:2]-q[:,0,:2];b=q[:,2,:2]-q[:,0,:2];ua=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
            on=(q[:,:,2].min(1)>=.5)&good if uv.shape[1]>=3 else np.zeros(len(f),bool)
            d['private_uv2']=dict(dimensions=uv.shape[1],nonfinite=int((~np.isfinite(uv)).sum()),area_fraction_enabled=float(area[on].sum()/max(area.sum(),1e-20)),enabled_faces=int(on.sum()),collapsed_nondegenerate_faces=int(((ua<1e-16)&good).sum()),selectors=np.unique(uv[:,2]).tolist()if uv.shape[1]>=3 else[],range=[uv.min(0).tolist(),uv.max(0).tolist()])
        else:d['private_uv2']=dict(dimensions=0,area_fraction_enabled=0,enabled_faces=0)
        meshes.append(d)
    result=dict(bundle=str(B),sha256=PIN,schema='ao128-current-material-renderer-inventory-v1',materials=materials,meshes=meshes,renderers=renderers)
    (OUT/'material-uv-inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(materials=len(materials),meshes=len(meshes),renderers=len(renderers),shaders=dict(collections.Counter(m['shader']for m in materials)),source_sha256=PIN)))
if __name__=='__main__':main()
