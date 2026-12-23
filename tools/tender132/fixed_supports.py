"""Append bounded fixed tender supports to an in-memory Stage; never writes a bundle.

Uses existing tender-root LODGroup, chassis material and underframe destruction
group. New AO coordinates deliberately sample the verified neutral clamp edge.
This is a geometry pilot, not a new AO bake or changed suspension simulation.
"""
import copy,hashlib
import numpy as np
from author_core import Geometry
from UnityPy.streams import EndianBinaryReader

MATERIAL=5858763827115531117
ROOT_TRANSFORM=-8842143728390760211
ROOT_LODGROUP=2185265067860698949
EXPLOSION=4976741297468838917
BOGIE_GO=-3661214813776516022
BODY_RENDERER=-6191042409798367338
BODY_GO=1863096931593716641
BODY_TRANSFORM=8886028922786186256
BODY_FILTER=None
MESH_TEMPLATE=-3900633039743008174

def ref(i):return dict(m_FileID=0,m_PathID=i)

def geometry(lod):
    g=Geometry();seg=[32,20,12][lod]
    for z in [-2.6965,2.6965]:
        # Short longitudinal body supports tucked against the tank underside;
        # the two sides remain clear of the moving side-bearers at x±.86.
        for s in [-1,1]:
            x=s*.62
            g.box((x-.045,1.120,z-.52),(x+.045,1.165,z+.52))
            if lod<2:
                g.box((x-.059,1.114,z-.54),(x+.059,1.124,z+.54))
        # Shallow body-fixed saddle above the existing central rotating cap.
        # There is no new transverse member down in the original .66..82 bolster.
        g.box((-.62,1.120,z-.14),(.62,1.155,z+.14))
        g.lathe((0,0,z),(0,1,0),[(1.025,.235),(1.035,.265),(1.135,.295),(1.153,.300)],seg)
        # Small locating pin nests in the original centre pivot; it is fixed
        # to the body, concentric with native yaw and does not change physics.
        g.lathe((0,0,z),(0,1,0),[(.980,.105),(.990,.110),(1.030,.110)],seg)
        if lod==0:
            for s in [-1,1]:
                for dz in [-.34,.34]:g.bolt((s*.62,1.109,z+dz),(0,-1,0),.012,.007)
    return g

def add_fixed_supports(stage):
    """Return audit dict with added_ids/changed_ids; root owns export/snapshot."""
    o=stage.o;asset=o[BODY_RENDERER].assets_file;added=[];changed=set();rows=[]
    def tree(i):return o[i].read_typetree()
    def save(i,d):
        b=o[i].save_typetree(d)
        o[i].reader=EndianBinaryReader(b,endian=o[i].reader.endian)
        o[i].byte_start=0;o[i].byte_size=len(b)
    def new(label,template,d):
        i=int.from_bytes(hashlib.sha256(('5AT fixed support132/'+label).encode()).digest()[:8],'little',signed=True)
        assert i not in o,(label,i)
        q=copy.copy(o[template]);q.path_id=i;q.data=None;q.assets_file=asset;o[i]=q;asset.objects[i]=q
        save(i,d);added.append(i);return i
    def mesh(g,lod):
        v,n,f,uv=g.arrays();assert np.isfinite(v).all() and np.isfinite(n).all()
        template=tree(MESH_TEMPLATE);d=copy.deepcopy(template)
        d['m_Name']='5AT132 fixed tender support LOD'+str(lod)
        tangent=np.cross(n,[0,0,1.]);bad=np.linalg.norm(tangent,axis=1)<.1
        tangent[bad]=np.cross(n[bad],[0,1.,0]);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        # Selector mapping is inherited from the same native LOD's bogie mesh
        # by the root after verification; current packed contract is G,R,B.
        selector=[1.,2.,3.][lod]
        a=np.c_[v,n,tangent,np.ones(len(v)),uv].astype('<f4').tobytes()
        ao=np.tile([1.,1.,selector],(len(v),1)).astype('<f4').tobytes()
        raw=a+bytes((-len(a))%16)+ao+bytes((-len(ao))%16)
        d['m_VertexData'].update(m_VertexCount=len(v),m_DataSize=raw)
        d['m_IndexFormat']=int(len(v)>65535);size=4 if d['m_IndexFormat'] else 2
        d['m_IndexBuffer']=f.astype('<u4' if size==4 else '<u2').tobytes()
        lo=v.min(0);hi=v.max(0);bounds=dict(m_Center=dict(zip('xyz',((lo+hi)/2).tolist())),m_Extent=dict(zip('xyz',((hi-lo)/2).tolist())))
        d['m_LocalAABB']=bounds
        sub=copy.deepcopy(d['m_SubMeshes'][0]);sub.update(firstByte=0,indexCount=int(f.size),baseVertex=0,firstVertex=0,vertexCount=len(v),localAABB=bounds)
        d['m_SubMeshes']=[sub];d['m_StreamData']=dict(offset=0,size=0,path='')
        mid=new('mesh'+str(lod),MESH_TEMPLATE,d)
        return mid,v,f
    # A clean root prevents body transform's Blender conversion/scaling from
    # affecting the new Unity-coordinate geometry. Existing children only append.
    rootgo=copy.deepcopy(tree(BODY_GO));rootgo.update(m_Name='5AT132 fixed tender body saddles',m_Component=[],m_IsActive=True)
    gid=new('root go',BODY_GO,rootgo)
    rt=copy.deepcopy(tree(BODY_TRANSFORM));rt.update(m_GameObject=ref(gid),m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.),m_Children=[],m_Father=ref(ROOT_TRANSFORM))
    tid=new('root transform',BODY_TRANSFORM,rt)
    rootgo['m_Component']=[dict(component=ref(tid))];save(gid,rootgo)
    t=copy.deepcopy(tree(ROOT_TRANSFORM));t['m_Children'].append(ref(tid));save(ROOT_TRANSFORM,t);changed.add(ROOT_TRANSFORM)
    bodyfilter=next(x['component']['m_PathID'] for x in tree(BODY_GO)['m_Component'] if o[x['component']['m_PathID']].type.name=='MeshFilter')
    children=[];renderers=[];newgos=[]
    for lod in range(3):
        mid,v,f=mesh(geometry(lod),lod)
        go=copy.deepcopy(rootgo);go.update(m_Name='5AT132 fixed saddle LOD'+str(lod),m_Component=[])
        ng=new('go'+str(lod),BODY_GO,go)
        nt=copy.deepcopy(rt);nt.update(m_GameObject=ref(ng),m_Father=ref(tid),m_Children=[])
        ni=new('transform'+str(lod),BODY_TRANSFORM,nt)
        ft=copy.deepcopy(tree(bodyfilter));ft.update(m_GameObject=ref(ng),m_Mesh=ref(mid));nf=new('filter'+str(lod),bodyfilter,ft)
        rr=copy.deepcopy(tree(BODY_RENDERER));rr.update(m_GameObject=ref(ng),m_Materials=[ref(MATERIAL)],m_Enabled=True,m_AdditionalVertexStreams=ref(0))
        rr['m_StaticBatchRoot']=ref(0);rr['m_StaticBatchInfo']=dict(firstSubMesh=0,subMeshCount=0)
        nr=new('renderer'+str(lod),BODY_RENDERER,rr)
        go['m_Component']=[dict(component=ref(i)) for i in [ni,nf,nr]];save(ng,go)
        children.append(ref(ni));renderers.append(nr);newgos.append(ng)
        rows.append(dict(lod=lod,renderer_id=nr,mesh_id=mid,go=ng,transform=ni,vertices=len(v),triangles=len(f),bounds=[v.min(0).tolist(),v.max(0).tolist()],neutral_AO=[1.,1.,[1.,2.,3.][lod]]))
    rt['m_Children']=children;save(tid,rt)
    group=copy.deepcopy(tree(ROOT_LODGROUP));assert len(group['m_LODs'])==3
    for lod,rid in enumerate(renderers):group['m_LODs'][lod]['renderers'].append(dict(renderer=ref(rid)))
    save(ROOT_LODGROUP,group);changed.add(ROOT_LODGROUP)
    # Update packed AND public representations. Validate their starting agreement
    # instead of silently repairing unrelated pre-existing damage registration.
    damage=copy.deepcopy(tree(EXPLOSION));packed=damage['affectedGos'];lengths=damage['affectedGosLengths'];assert sum(lengths)==len(packed)
    groups=[];cursor=0
    for length in lengths:groups.append(packed[cursor:cursor+length]);cursor+=length
    assert [r['affectedGameObjects'] for r in damage['materialSwaps']]==groups
    assert [r['swapMaterial'] for r in damage['materialSwaps']]==damage['mats']
    matches=[i for i,g in enumerate(groups) if ref(BOGIE_GO) in g];assert len(matches)==1,matches
    index=matches[0];groups[index].extend(ref(i) for i in newgos)
    damage['affectedGosLengths']=[len(g) for g in groups];damage['affectedGos']=[r for g in groups for r in g]
    for row,g in zip(damage['materialSwaps'],groups):row['affectedGameObjects']=g
    save(EXPLOSION,damage);changed.add(EXPLOSION)
    ab=next(i for i,x in o.items() if x.type.name=='AssetBundle');d=copy.deepcopy(tree(ab));d['m_PreloadTable'].extend(ref(i) for i in added);d['m_Container'][0][1]['preloadSize']=len(d['m_PreloadTable']);save(ab,d);changed.add(ab)
    result=dict(added_ids=added,changed_ids=sorted(changed),fixed_parent=ROOT_TRANSFORM,rows=rows,explosion_group=index,explosion_lengths=damage['affectedGosLengths'],material=MATERIAL,new_materials=0,new_textures=0,new_renderers=3,AO='explicit neutral clamp edge white through mip10; far mips soften; no fresh bake',LOD_registration='existing tender root LODGroup')
    stage.fixed_supports132=result
    return result
