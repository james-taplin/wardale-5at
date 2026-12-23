"""Geometry-only cab completion helpers; reuse existing label/paint materials."""
import copy,json,struct,math,hashlib,subprocess
import numpy as np
from PIL import Image
from UnityPy.helpers.MeshHelper import MeshHandler

# These original lever visuals were explicitly recovered after the generic
# bevel/weighted-normal pass introduced unwanted finish and tiny frame defects.
# Keep this policy for future builds; handwheel rims use their separate method.
ORIGINAL_LEVER_VISUALS=frozenset({'regulator','train_brake','independent_brake','whistle','cylinder_cocks','damper','blowdown'})

def apply(R,O,t,save,fresh,node,component,G,T,ref,refine_controls=True):
    info=dict(door_meshes=[],control_meshes=[],labels=[],glass=[])
    G.update({i:t(i)for i,o in O.items()if o.type.name=='GameObject'})
    T.update({t(i)['m_GameObject']['m_PathID']:i for i,o in O.items()if o.type.name=='Transform'})
    def path(g):
        p=t(T[g])['m_Father']['m_PathID'];return (path(t(p)['m_GameObject']['m_PathID'])+'/' if p else '')+G[g]['m_Name']
    def matrix(g):
        v=t(T[g]);q=v['m_LocalRotation'];x,y,z,w=[q[k] for k in 'xyzw'];m=np.eye(4)
        m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag([v['m_LocalScale'][k] for k in 'xyz']);m[:3,3]=[v['m_LocalPosition'][k]for k in 'xyz'];p=v['m_Father']['m_PathID'];return matrix(t(p)['m_GameObject']['m_PathID'])@m if p else m
    mats={t(i)['m_Name']:i for i,o in O.items() if o.type.name=='Material'}
    labelmat=mats['cab_label_plates'];steel=mats.get('098_satin_steel_fittings',mats['cast_iron'])
    template_mesh=next(i for i,o in O.items() if o.type.name=='Mesh' and t(i)['m_Name'].startswith('cab_label_'))
    template_mf=next(i for i,o in O.items() if o.type.name=='MeshFilter')
    template_mr=next(i for i,o in O.items() if o.type.name=='MeshRenderer')
    rubber=copy.deepcopy(t(mats['cast_iron']));rubber['m_Name']='Cab106 window rubber'
    for name,value in [('_Color',dict(r=.018,g=.020,b=.022,a=1.))]:
        rubber['m_SavedProperties']['m_Colors']=[(k,value if k==name else v)for k,v in rubber['m_SavedProperties']['m_Colors']]
    for name,value in [('_Metallic',0.),('_Glossiness',.25)]:
        rubber['m_SavedProperties']['m_Floats']=[(k,value if k==name else v)for k,v in rubber['m_SavedProperties']['m_Floats']]
    rubberid=fresh('window rubber',mats['cast_iron'],rubber)
    def decode(mid):
        h=MeshHandler(O[mid].read());h.process();attrs={0:np.asarray(h.m_Vertices,float),1:np.asarray(h.m_Normals,float)}
        for c,name in [(2,'m_Tangents'),(3,'m_Colors')]+[(4+k,'m_UV'+str(k))for k in range(8)]:
            a=getattr(h,name,None)
            if a:attrs[c]=np.asarray(a,float)
        return attrs,[np.asarray(p,dtype=int).reshape(-1,3)for p in h.get_triangles()]
    def mesh(label,attrs,parts,template=template_mesh):
        # Index equal complete attribute records; seams/hard normals remain split.
        if label.startswith('eased control'):
            keys=sorted(attrs);record=np.concatenate([np.asarray(attrs[k],dtype='<f4')for k in keys],axis=1)
            unique,first,inverse=np.unique(record,axis=0,return_index=True,return_inverse=True)
            attrs={k:np.asarray(attrs[k])[first]for k in keys};parts=[inverse[np.asarray(p,dtype=int)]for p in parts]
        v=copy.deepcopy(t(template));v['m_Name']='Cab106 '+label;count=len(attrs[0]);channels=[dict(stream=0,offset=0,format=0,dimension=0)for _ in range(14)];offset=0;arrays=[]
        for c,a in sorted(attrs.items()):
            a=np.asarray(a,dtype='<f4');assert a.shape[0]==count and np.isfinite(a).all();channels[c]=dict(stream=0,offset=offset,format=0,dimension=a.shape[1]);offset+=4*a.shape[1];arrays.append(a)
        raw=np.concatenate(arrays,axis=1).astype('<f4').tobytes();v['m_VertexData']=dict(m_VertexCount=count,m_Channels=channels,m_DataSize=raw)
        v['m_StreamData']=dict(offset=0,size=0,path='');v['m_MeshCompression']=0;v['m_IsReadable']=True;v['m_IndexFormat']=int(count>65535);dtype='<u4'if count>65535 else'<u2';v['m_IndexBuffer']=np.concatenate(parts).astype(dtype).tobytes()
        lo=attrs[0].min(0);hi=attrs[0].max(0);bounds=dict(m_Center=dict(zip('xyz',((lo+hi)/2).tolist())),m_Extent=dict(zip('xyz',((hi-lo)/2).tolist())))
        v['m_LocalAABB']=bounds;proto=copy.deepcopy(v['m_SubMeshes'][0]);subs=[];off=0
        for p in parts:
            s=copy.deepcopy(proto);flat=np.asarray(p).reshape(-1);s.update(firstByte=off,indexCount=len(flat),topology=0,baseVertex=0,firstVertex=int(flat.min())if len(flat)else 0,vertexCount=int(flat.max()-flat.min()+1)if len(flat)else 0,localAABB=bounds);subs.append(s);off+=len(flat)*(4 if count>65535 else 2)
        v['m_SubMeshes']=subs;return fresh('mesh/'+label,template,v)
    def render(label,parent,mid,mat,pos=(0.,0.,0.)):
        g,tr=node('visual/'+label,parent,'Cab106 '+label,pos);component('filter/'+label,g,template_mf,m_Mesh=ref(mid));rid=component('renderer/'+label,g,template_mr,m_Materials=[ref(mat)]);return g,tr,rid
    # Glyph rectangles are sampled from the existing atlas, never regenerated.
    atlas=np.asarray(Image.open(R/'textures/cab_labels/5AT_cab_labels.png').convert('RGB'));glyph={}
    for row in (R/'textures/cab_labels/5AT_cab_labels.txt').read_text().splitlines():
        name,x,y,w,h=row.split('|');x,y,w,h=map(int,(x,y,w,h))
        if name.startswith('__'):continue
        mask=atlas[y+16:y+h-16,x+10:x+w-10].min(2)>180;cols=np.flatnonzero(mask.any(0));runs=np.split(cols,np.where(np.diff(cols)>1)[0]+1)
        letters=name.replace(' ','')
        if len(runs)!=len(letters):continue
        for ch,run in zip(letters,runs):
            ys=np.flatnonzero(mask[:,run].any(1));glyph.setdefault(ch,(x+10+run[0]-2,y+16+ys[0]-2,len(run)+4,int(ys[-1]-ys[0]+5)))
    def quad(v,n,uv,tri,a,b,c,d,tex,normal=(0,0,1)):
        k=len(v);v.extend([a,b,c,d]);n.extend([normal]*4);uv.extend(tex)
        flip=np.dot(np.cross(np.asarray(b)-a,np.asarray(c)-a),normal)<0
        tri.extend([[k,k+2,k+1],[k,k+3,k+2]]if flip else[[k,k+1,k+2],[k,k+2,k+3]])
    def textmesh(word):
        scale=.00048;advance=[(glyph[c][2]-2)*scale for c in word];width=sum(advance)+.008;v=[];n=[];uv=[];tri=[];plain=[(20/2048,1-30/512)]*4
        quad(v,n,uv,tri,(-width/2,-.011,0),(width/2,-.011,0),(width/2,.011,0),(-width/2,.011,0),plain)
        # Rear-facing labels are viewed along -Z: screen-right is local -X.
        # Reversing the geometric baseline, not atlas pixels, keeps type legible.
        at=sum(advance)/2
        for ch,step in zip(word,advance):
            x,y,w,h=glyph[ch];hh=h*scale;ww=w*scale;coords=[(x/2048,1-(y+h)/512),((x+w)/2048,1-(y+h)/512),((x+w)/2048,1-y/512),(x/2048,1-y/512)]
            quad(v,n,uv,tri,(at,-hh/2,.0005),(at-ww,-hh/2,.0005),(at-ww,hh/2,.0005),(at,hh/2,.0005),coords);at-=step
        return mesh('label '+word,{0:np.asarray(v),1:np.asarray(n),4:np.asarray(uv)},[np.asarray(tri)])
    loco_interior=next(g for g,v in G.items()if v['m_Name']=='PROTO5AT_interior');tender=next(g for g,v in G.items()if v['m_Name']=='PROTO5AT_tender_template')
    for word,parent,pos in [('CUBBY',T[loco_interior],(.48,2.27,-4.943)),('WATER',T[tender],(0,2.575,3.430)),('HANDBRAKE',T[tender],(.22,2.44,3.430)),('FUEL',T[tender],(-.26,2.315,3.430))]:
        render('label '+word,parent,textmesh(word),labelmat,pos);info['labels'].append(word)
    # Reuse the existing percentage instrument artwork, masking only its FUEL
    # caption with an exposed cream texel. WATER is clearly labelled below.
    verts=[[0,0,0]];coords=[(768/2048,1-768/2048)];tris=[]
    for k in range(97):
        a=2*math.pi*k/96;x=.101*math.cos(a);y=.101*math.sin(a)
        verts.append([x,y,0]);coords.append(((768-x/.101*245)/2048,1-(768-y/.101*245)/2048))
        if k:tris.append([0,k,k+1])
    face=mesh('WATER percent dial',{0:np.asarray(verts),1:np.tile([0,0,1],(len(verts),1)),4:np.asarray(coords)},[np.asarray(tris)])
    render('WATER 0 to 100 dial',T[tender],face,mats['5AT_instruments'],(0,2.75,3.432))
    vv=[];nn=[];uu=[];tt=[]
    quad(vv,nn,uu,tt,(-.037,-.029,0),(.037,-.029,0),(.037,-.012,0),(-.037,-.012,0),[(1900/2048,.05)]*4)
    face=mesh('WATER dial caption mask',{0:np.asarray(vv),1:np.asarray(nn),4:np.asarray(uu)},[np.asarray(tt)])
    render('WATER dial caption mask',T[tender],face,mats['5AT_instruments'],(0,2.75,3.4325))
    # A rounded metal bezel replaces the coarse silhouette without moving the
    # old fitting or touching any tender service/control collision.
    vv=[];nn=[];uu=[];tt=[]
    for k in range(96):
        a=2*math.pi*k/96;b=2*math.pi*(k+1)/96
        for j in range(8):
            c=2*math.pi*j/8;d=2*math.pi*(j+1)/8
            def p(th,ph):
                r=.114+.011*math.cos(ph);return [r*math.cos(th),r*math.sin(th),.011*math.sin(ph)]
            points=[p(a,c),p(b,c),p(b,d),p(a,d)];n=[math.cos((a+b)/2)*math.cos((c+d)/2),math.sin((a+b)/2)*math.cos((c+d)/2),math.sin((c+d)/2)]
            quad(vv,nn,uu,tt,*points,[(0,0)]*4,n)
    bezel=mesh('WATER rounded bezel',{0:np.asarray(vv),1:np.asarray(nn),4:np.asarray(uu)},[np.asarray(tt)])
    render('WATER rounded bezel',T[tender],bezel,steel,(0,2.75,3.445))
    # The native IndicatorGauge overwrites root rotation on value changes.
    # Make its visual zero explicitly +X, then calibrate 0/50/100 to the reused
    # dial's lower-left/top/lower-right marks.
    gaugego=next(g for g,v in G.items()if v['m_Name']=='Artwork106 tender WATER needle')
    gt=T[gaugego];v=copy.deepcopy(t(gt));v.update(m_LocalPosition=dict(x=0.,y=2.75,z=3.437),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.));save(gt,v)
    gauge=next(q['component']['m_PathID']for q in G[gaugego]['m_Component']if O[q['component']['m_PathID']].type.name=='MonoBehaviour' and 'minAngle'in t(q['component']['m_PathID']))
    v=copy.deepcopy(t(gauge));v.update(minAngle=45.,maxAngle=-225.);save(gauge,v)
    child=t(gt)['m_Children'][0]['m_PathID'];cg=t(child)['m_GameObject']['m_PathID'];v=copy.deepcopy(t(child));v.update(m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.));save(child,v)
    vv=np.array([[-.012,-.003,0],[.080,-.0014,0],[.086,0,0],[.080,.0014,0],[-.012,.003,0]])
    needle=mesh('WATER pointer',{0:vv,1:np.tile([0,0,1],(5,1)),4:np.zeros((5,2))},[np.array([[0,1,2],[0,2,3],[0,3,4]])])
    for q in t(cg)['m_Component']:
        cid=q['component']['m_PathID'];v=copy.deepcopy(t(cid))
        if O[cid].type.name=='MeshFilter':v['m_Mesh']=ref(needle);save(cid,v)
        if O[cid].type.name=='MeshRenderer':v['m_Materials']=[ref(mats['fuel_flow_needle'])];save(cid,v)
    info['water_gauge']=dict(face=face,gauge=gauge,needle=needle,values=[0,.5,1],native_angles=[45,-90,-225],source='existing 0-100 percentage instrument atlas')
    # Smooth only control visual meshes. The collision/grab geometry, pivots,
    # native components and all source assets remain byte-for-byte protected.
    inputs={};targets=[];wheelkeys=set()
    for fid,obj in list(O.items()):
        if not refine_controls:break
        if obj.type.name!='MeshFilter':continue
        ft=t(fid);g=ft['m_GameObject']['m_PathID']
        if g not in G or '/Control 'not in path(g):continue
        if any('/Control '+name+'/'in path(g)for name in ORIGINAL_LEVER_VISUALS):continue
        mid=ft['m_Mesh']['m_PathID']
        if ft['m_Mesh']['m_FileID']or mid not in O:continue # already rounded Unity primitive
        M=matrix(g);scale=np.linalg.norm(M[:3,:3],axis=0);key=str(mid)+'_'+','.join(str(round(float(x),6))for x in scale)
        if key not in inputs:
            attrs,parts=decode(mid);inputs[key]=dict(attrs={str(k):a.tolist()for k,a in attrs.items()},parts=[a.tolist()for a in parts],scale=scale.tolist())
        if any('/Control '+name+'/'in path(g)for name in ['oil_burner','atomiser','atomizer','blower','feed_pump','lubricator','dynamo','compressor','reverser','tender_handbrake','oil_master']):wheelkeys.add(key)
        targets.append((fid,mid,key))
    if inputs:
        work=R/'reference/cp106_artwork/cab/control_bevel';work.mkdir(exist_ok=True)
        raw=json.dumps(inputs,separators=(',',':'));digest=hashlib.sha256(raw.encode()).hexdigest()[:16];src=work/(digest+'-input.json');dst=work/(digest+'-output.json');src.write_text(raw)
        if not dst.exists():
            with (work/(digest+'.log')).open('w')as log:
                subprocess.run([r'B:\SteamLibrary\steamapps\common\Blender\blender.exe','--background','--factory-startup','--python',str(R/'tools/artwork106/cab_control_bevel.py'),'--',str(src),str(dst)],stdout=log,stderr=subprocess.STDOUT,check=True)
        result=json.loads(dst.read_text());mapped={}
        for key,d in result.items():
            old=inputs[key];attrs={int(k):np.asarray(a)for k,a in d['attrs'].items()};parts=[np.asarray(p,dtype=int).reshape(-1,3)for p in d['parts']];mid=int(key.split('_')[0]);bound=np.asarray(old['attrs']['0'])
            rim=None
            if key in wheelkeys:
                import cab_rims
                try:attrs,parts,rim=cab_rims.refine({int(k):np.asarray(a)for k,a in old['attrs'].items()},[np.asarray(p,dtype=int)for p in old['parts']])
                except ValueError as e:raise ValueError('Analytic wheel detection '+key+': '+str(e))from e
            if rim:
                axis=rim['axis'];plane=[k for k in range(3)if k!=axis]
                assert np.linalg.norm(attrs[0][:,plane],axis=1).max()<=np.linalg.norm(bound[:,plane],axis=1).max()+.0001
                assert attrs[0][:,axis].min()>=bound[:,axis].min()-.0001 and attrs[0][:,axis].max()<=bound[:,axis].max()+.0001
                rim['within_original_cylindrical_envelope']=True
                rim['maximum_aabb_extension_m']=float(max(np.max(attrs[0].max(0)-bound.max(0)),np.max(bound.min(0)-attrs[0].min(0))))
            else:assert ((attrs[0].min(0)-bound.min(0))*old['scale']>=-.0001).all()and((attrs[0].max(0)-bound.max(0))*old['scale']<=.0001).all(),('refinement escaped bounded source silhouette',key)
            mapped[key]=mesh('eased control '+key,attrs,parts,mid);info['control_meshes'].append(dict(source=mid,target=mapped[key],source_vertices=d['source_vertices'],vertices=len(attrs[0]),physical_bevel_mm=0 if rim else 1.5,analytic_rim=rim,uv_layers_reused=True))
        for fid,mid,key in targets:
            v=copy.deepcopy(t(fid));v['m_Mesh']=ref(mapped[key]);save(fid,v)
    # Real aperture in every existing rear-door visual and collision mesh use.
    corners=[]
    for cx,cy,start in [(.175,3.025,0),(-.175,3.025,90),(-.175,2.475,180),(.175,2.475,270)]:
        for a in np.linspace(start,start+90,6):corners.append(np.array([cx+.045*math.cos(math.radians(a)),cy+.045*math.sin(math.radians(a))]))
    planes=[]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        edge=b-a;normal=np.array([-edge[1],edge[0]]);planes.append((normal,float(normal@a)))
    door_roots={};mapping={}
    for fid,obj in list(O.items()):
        if obj.type.name not in ['MeshFilter','MeshCollider']:continue
        ft=t(fid);g=ft['m_GameObject']['m_PathID']
        if g not in G or 'rear_door' not in path(g):continue
        mid=ft['m_Mesh']['m_PathID']
        if not mid:continue
        key=(mid,tuple(matrix(g).reshape(-1)))
        if key not in mapping:
            attrs,parts=decode(mid);values={k:list(a)for k,a in attrs.items()};M=matrix(g);old=len(attrs[0]);out=[]
            def point(ix):return {k:np.asarray(values[k][ix])for k in values}
            def cut(poly,normal,bound):
                inside=[];outside=[]
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    pa=M@np.r_[a[0],1];pb=M@np.r_[b[0],1];da=normal@pa[:2]-bound;db=normal@pb[:2]-bound
                    (inside if da>=-1e-9 else outside).append(a)
                    if (da>=0)!=(db>=0):
                        f=da/(da-db);q={k:a[k]+f*(b[k]-a[k])for k in a};inside.append(q);outside.append(q)
                return inside,outside
            def emit(poly,tris):
                if len(poly)<3:return
                indexes=[]
                for p in poly:
                    ix=len(values[0]);indexes.append(ix)
                    for k in values:values[k].append(p[k])
                tris.extend([[indexes[0],indexes[k],indexes[k+1]]for k in range(1,len(indexes)-1)])
            for part in parts:
                tris=[]
                for face in part:
                    world=(M@np.c_[attrs[0][face],np.ones(3)].T).T
                    if world[:,0].max()<-.22 or world[:,0].min()>.22 or world[:,1].max()<2.43 or world[:,1].min()>3.07:tris.append(face.tolist());continue
                    remaining=[point(int(i))for i in face]
                    for normal,bound in planes:
                        remaining,outside=cut(remaining,normal,bound);emit(outside,tris)
                        if not remaining:break
                out.append(np.asarray(tris,dtype=int).reshape(-1,3))
            newattrs={k:np.asarray(v)for k,v in values.items()};newid=mesh('rear door '+str(mid),newattrs,out,mid);mapping[key]=newid;info['door_meshes'].append(dict(source=mid,target=newid,source_vertices=old,triangles=sum(len(p)for p in out),paint_attributes_original_prefix_exact=True))
        ft=copy.deepcopy(ft);ft['m_Mesh']=ref(mapping[key]);save(fid,ft)
        current=g
        while current in G:
            if G[current]['m_Name']=='cab_rear_door':door_roots[current]=matrix(current);break
            p=t(T[current])['m_Father']['m_PathID'];current=t(p)['m_GameObject']['m_PathID']if p else 0
    # Fitted seals and glazing follow the existing moving door parent.
    glassmat=t(-1715990736878257267)['m_Materials'][0]['m_PathID'];normalroot=None
    for dg,M in door_roots.items():
        inv=np.linalg.inv(M);verts=[];normals=[];uv=[];tris=[]
        def local(x,y,z):return (inv@np.array([x,y,z,1]))[:3].tolist()
        for a,b in zip(corners,corners[1:]+corners[:1]):
            ca=np.array([0,2.75]);aa=ca+(a-ca)*1.045;bb=ca+(b-ca)*1.045
            aa0,bb0=local(*a,-4.973),local(*b,-4.973);cc0,dd0=local(*bb,-4.973),local(*aa,-4.973)
            normal=M[:3,:3].T@np.array([0.,0.,1.]);normal/=np.linalg.norm(normal)
            quad(verts,normals,uv,tris,aa0,bb0,cc0,dd0,[(0,0)]*4,normal.tolist())
            quad(verts,normals,uv,tris,local(*a,-5.001),local(*b,-5.001),local(*bb,-5.001),local(*aa,-5.001),[(0,0)]*4,(-normal).tolist())
            inward=np.array([-(a[0]+b[0])/2,2.75-(a[1]+b[1])/2,0.]);inward=M[:3,:3].T@inward;inward/=np.linalg.norm(inward)
            quad(verts,normals,uv,tris,local(*a,-4.973),local(*b,-4.973),local(*b,-5.001),local(*a,-5.001),[(0,0)]*4,inward.tolist())
        mid=mesh('seal '+str(dg),{0:np.asarray(verts),1:np.asarray(normals),4:np.asarray(uv)},[np.asarray(tris)]);render('rear window seal '+str(dg),T[dg],mid,rubberid)
        if 'exploded' in path(dg):continue
        verts=[local(x,y,-4.987)for x,y in corners];normal=M[:3,:3].T@np.array([0.,0.,1.]);normal/=np.linalg.norm(normal);nn=[normal.tolist()]*len(verts);coords=[((x+.22)/.44,(y-2.43)/.64)for x,y in corners];tris=[[0,k,k+1]for k in range(1,len(verts)-1)]
        mid=mesh('rear window glass',{0:np.asarray(verts),1:np.asarray(nn),4:np.asarray(coords)},[np.asarray(tris)]);gg,gt,rr=render('rear door glass',T[dg],mid,glassmat)
        bc=next(i for i,o in O.items()if o.type.name=='BoxCollider');vv=np.asarray(verts);thick=np.abs(inv[:3,:3]@np.array([0,0,.004]));lo=vv.min(0)-thick/2;hi=vv.max(0)+thick/2
        component('rear glass collider',gg,bc,m_Center=dict(zip('xyz',((lo+hi)/2).tolist())),m_Size=dict(zip('xyz',(hi-lo).tolist())))
        edges=[]
        for k,(x,y)in enumerate([(.22,3.07),(.22,2.43),(-.22,2.43),(-.22,3.07)]):
            eg,et=node('rear glass weather corner '+str(k),gt,'Rear window weather corner '+str(k),local(x,y,-4.987));edges.append(ref(et))
        component('rear door native window weather',gg,-3312595213330898297,visuals=[ref(rr)],wipers=[],duplicates=[],windowEdges=edges,sizeInMeters=dict(x=.44,y=.64),useBakedUVs=False,mirrorX=False,mirrorY=False)
        # Native global window breaking references only its own car prefab.
        # This moving door lives in external-interactables; cross-prefab links
        # would target an asset instead of the spawned pane. Keep native weather
        # without introducing that invalid lifetime or a custom runtime patch.
        info['glass'].append(dict(go=gg,renderer=rr,mesh=mid,native_weather=True,native_global_break_repair=False,limitation='Moving external-interactables pane remains intact on routine window break; exploded door variant omits glass'))
    return info
