"""Bounded chart-owned AO visibility repair for Blender background CPU.

No scene, source geometry, chart, raw bake or transport PNG is edited.  A
calibrated BVH sampler supplies missing receiver centres and failing bilinear
edge footprints.  Padding takes values only from that connected UV chart.
"""
from pathlib import Path
import argparse, hashlib, json, math, sys, time
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).parent))
from audit128 import BARY, sample
from audit_full import P, D, sha

class UnionFind:
    def __init__(self,n): self.parent=list(range(n))
    def root(self,a):
        while self.parent[a]!=a:
            self.parent[a]=self.parent[self.parent[a]];a=self.parent[a]
        return a
    def join(self,a,b):
        a=self.root(a);b=self.root(b)
        if a!=b:self.parent[b]=a

def components(uv):
    uf=UnionFind(len(uv));edges={}
    for i,tri in enumerate(uv):
        for a,b in [(0,1),(1,2),(2,0)]:
            x=tri[a].tobytes();y=tri[b].tobytes();key=(x,y)if x<y else(y,x)
            if key in edges:uf.join(i,edges[key])
            else:edges[key]=i
    roots={};out=[]
    for i in range(len(uv)):
        root=uf.root(i)
        if root not in roots:roots[root]=len(roots)
        out.append(roots[root])
    return np.asarray(out,dtype=np.int32),len(roots)

def raster(q,n):
    lo=np.maximum(np.ceil(q.min(0)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(0)-.5).astype(int),n-1)
    if np.any(hi<lo):return
    ab=q[1]-q[0];ac=q[2]-q[0];det=ab[0]*ac[1]-ab[1]*ac[0]
    if abs(det)<1e-20:raise ValueError('Unapproved collapsed face')
    xx=np.arange(lo[0],hi[0]+1,dtype=np.float64)[None,:]+.5-q[0,0]
    for start in range(lo[1],hi[1]+1,64):
        yy=np.arange(start,min(start+64,hi[1]+1),dtype=np.float64)[:,None]+.5-q[0,1]
        b1=(xx*ac[1]-yy*ac[0])/det;b2=(ab[0]*yy-ab[1]*xx)/det
        hit=(b1>=-1e-8)&(b2>=-1e-8)&(b1+b2<=1+1e-8)
        y,x=np.where(hit)
        if len(x):yield x+lo[0],y+start,np.stack([1-b1[y,x]-b2[y,x],b1[y,x],b2[y,x]],axis=1)

def closest_bary(q,p):
    a=q[1]-q[0];b=q[2]-q[0];c=p-q[0];det=a[0]*b[1]-a[1]*b[0]
    b1=(c[0]*b[1]-c[1]*b[0])/det;b2=(a[0]*c[1]-a[1]*c[0])/det
    if min(1-b1-b2,b1,b2)>=0:return np.array([1-b1-b2,b1,b2])
    best=None
    for i,j in [(0,1),(1,2),(2,0)]:
        edge=q[j]-q[i];t=float(np.clip(np.dot(p-q[i],edge)/np.dot(edge,edge),0,1));pt=q[i]+t*edge;d=float(np.dot(pt-p,pt-p))
        if best is None or d<best[0]:
            bary=np.zeros(3);bary[i]=1-t;bary[j]=t;best=(d,bary)
    return best[1]

def hemisphere(count):
    out=[]
    for i in range(count):
        k=i;v=0.;f=.5
        while k:
            v+=f*(k&1);k>>=1;f*=.5
        u=(i+.5)/count;r=math.sqrt(u);a=2*math.pi*v
        out.append((r*math.cos(a),r*math.sin(a),math.sqrt(1-u)))
    return np.asarray(out)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--region',default='engine0');ap.add_argument('--rays',type=int,default=1024);ap.add_argument('--epsilon',type=float,default=1e-5);ap.add_argument('--subpixel-samples',type=int,default=1);ap.add_argument('--native-cycles',action='store_true');ap.add_argument('--native-device',choices=['CPU','GPU'],default='CPU');ap.add_argument('--native-original-pixels',action='store_true');ap.add_argument('--calibrate-only',action='store_true');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[])
    started=time.time();dest=D/args.region
    inv=json.loads((P/'geometry-inventory.json').read_text(encoding='utf-8'));charts=json.loads((dest/'charts.json').read_text(encoding='utf-8'));bake=json.loads((dest/'bake.json').read_text(encoding='utf-8'));n=charts['width']
    originals={str(p):sha(p)for p in [dest/'ao_linear.npy',dest/'actual_dilated_coverage.npy',dest/'ao_linear.png',dest/'bake.json',dest/'charts.json',P/'geometry-inventory.json']}
    assert sha(inv['baseline'])==inv['sha256'],'Pinned source bundle changed'
    paths={path for group in bake['groups']for path in group['occluders']};mesh_ids={str(r['mesh_id'])for r in inv['renderers']if r['path']in paths};geometry_files={inv['meshes'][mesh]['file']:sha(inv['meshes'][mesh]['file'])for mesh in mesh_ids}
    expected=hashlib.sha256((json.dumps(charts,sort_keys=True)+json.dumps(inv,sort_keys=True)+'.45/.25/64/64/v128_actual_dilation').encode()).hexdigest();assert expected==bake['input_sha256'],'Stale input bake'
    raw=np.load(dest/'ao_linear.npy',mmap_mode='r');valid=np.load(dest/'actual_dilated_coverage.npy');labels=np.zeros((n,n),dtype=np.int32);rows=[];targets={};candidate=[];next_id=1
    for ri,row in enumerate(charts['rows']):
        source=np.load(inv['meshes'][str(row['mesh_id'])]['file']);payload=np.load(row['chart_file']);source_faces=np.flatnonzero(payload['mask']);uv=payload['corner_uv'][payload['mask']];cid,count=components(uv);cid+=next_id;next_id+=count
        mx=np.asarray(row['matrix']);world=source['vertices']@mx[:3,:3].T+mx[:3,3];normals=source['normals']@np.linalg.inv(mx[:3,:3]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-20)
        data=dict(row=row,faces=source['triangles'],world=world,normals=normals,source_faces=source_faces,uv=uv,cid=cid);rows.append(data)
        weights=sample(valid,np.einsum('bc,fcd->fbd',BARY,uv));bad_faces=set(np.flatnonzero(weights.min(1)<.99).tolist());bad_charts=set(cid[list(bad_faces)].tolist())
        for fi,(sf,triangle,chart_id)in enumerate(zip(source_faces,uv,cid)):
            local_missing=[];local_covered=[]
            for x,y,bar in raster(triangle.astype(np.float64)*n,n):
                previous=labels[y,x];conflict=(previous!=0)&(previous!=chart_id)
                if conflict.any():raise ValueError('Receiver core ownership conflict')
                labels[y,x]=chart_id;missing=~valid[y,x]
                for xx,yy,bb in zip(x[missing],y[missing],bar[missing]):
                    key=int(yy)*n+int(xx)
                    targets.setdefault(key,dict(row=ri,face=int(sf),chart=int(chart_id),bary=bb,kind='unbaked_receiver_centre'))
                    local_missing.append((int(xx),int(yy)))
                if fi in bad_faces or(row['receiver_mode']=='rigid'and(chart_id in bad_charts or(bad_faces and fi%8==0))):
                    pixel_tri=triangle.astype(np.float64)*n;ab=pixel_tri[1]-pixel_tri[0];ac=pixel_tri[2]-pixel_tri[0];twice_area=abs(ab[0]*ac[1]-ab[1]*ac[0]);edge_lengths=np.linalg.norm(pixel_tri[[2,0,1]]-pixel_tri[[1,2,0]],axis=1);clearance=(bar*(twice_area/edge_lengths)[None,:]).min(1);safe=(~missing)&(clearance>=1.0)
                    for xx,yy,bb in zip(x[safe],y[safe],bar[safe]):local_covered.append((int(xx),int(yy),bb))
            if local_covered and(local_missing or row['receiver_mode']=='rigid'):
                centre=np.mean(local_missing,axis=0)if local_missing else triangle.mean(0)*n;local_covered.sort(key=lambda x:(x[0]-centre[0])**2+(x[1]-centre[1])**2)
                for xx,yy,bb in local_covered[:2]:candidate.append(dict(row=ri,face=int(sf),chart=int(chart_id),bary=bb,x=xx,y=yy))
    actual_core_count=len(targets);footprint_conflicts=[]
    # Exact probe footprints also seed subpixel chart tips that contain no centre.
    for ri,data in enumerate(rows):
        uv=data['uv'];probes=np.einsum('bc,fcd->fbd',BARY,uv);w=sample(valid,probes)
        for fi,bi in np.argwhere(w<.99):
            q=probes[fi,bi]*n-.5;lo=np.floor(q).astype(int);frac=q-lo
            for ox,oy in [(0,0),(1,0),(0,1),(1,1)]:
                influence=(frac[0]if ox else 1-frac[0])*(frac[1]if oy else 1-frac[1])
                if influence<=1e-9:continue
                x=int(np.clip(lo[0]+ox,0,n-1));y=int(np.clip(lo[1]+oy,0,n-1));chart=int(data['cid'][fi])
                if valid[y,x]:continue
                if labels[y,x]not in [0,chart]:footprint_conflicts.append(dict(row=ri,face=int(data['source_faces'][fi]),x=x,y=y,chart=chart,other=int(labels[y,x])));continue
                key=y*n+x;bary=closest_bary(uv[fi].astype(np.float64)*n,np.array([x+.5,y+.5]))
                targets.setdefault(key,dict(row=ri,face=int(data['source_faces'][fi]),chart=chart,bary=bary,kind='subpixel_triangle_edge_footprint'))
    if footprint_conflicts:raise ValueError('Other-chart core blocks footprint: '+str(footprint_conflicts[:5]))
    print('LOCAL_REPAIR_TARGETS',args.region,actual_core_count,'centres',len(targets)-actual_core_count,'edge footprint seeds','charts',len(set(t['chart']for t in targets.values())),flush=True)
    # Use the actual immutable bake receipt, not a fresh inferred environment.
    bypath={r['path']:r for r in inv['renderers']};groups={};for_path={}
    for i,group in enumerate(bake['groups']):
        groups[i]=group
        for path in group['receivers']:for_path[path]=i
    bvhs={};effective_normals={};self_indices={};native_objects={};native_image=None;native_materials={};native_probe_log=[];native_sparse_values={};native_sparse_receipts=[]
    if args.native_cycles:
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=64;scene.cycles.seed=0;scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.bake.use_clear=False;scene.render.bake.margin=0;scene.view_settings.view_transform='Raw'
        if args.native_device=='GPU':
            pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.get_devices();devices=[device for device in pref.devices if device.type=='OPTIX']
            if not devices:raise ValueError('OPTIX native probe requested but no device available')
            for device in pref.devices:device.use=device in devices
            scene.cycles.device='GPU';print('NATIVE_PROBE_DEVICE','OPTIX',[device.name for device in devices],flush=True)
        native_image=bpy.data.images.new('AO128_native_CPU_one_pixel',width=1,height=1,alpha=False,float_buffer=True);native_image.colorspace_settings.name='Non-Color'
    C=np.array([[1,0,0],[0,0,1],[0,1,0]],dtype=np.float64)
    def bvh_for(row):
        gid=for_path[row['path']]
        if gid not in bvhs:
            group=groups[gid];verts=[];faces=[];self_indices[gid]={};bake_vertices=[];bake_faces=[];bake_normals=[];segments=[];corner_offset=0
            for path in group['occluders']:
                r=bypath[path];z=np.load(inv['meshes'][str(r['mesh_id'])]['file']);mx=np.asarray(r['matrix']);v=z['vertices']@mx[:3,:3].T+mx[:3,3];mask=np.repeat(r['submesh_occluder'],z['counts']);offset=len(verts);self_map=np.full(len(z['triangles']),-1,dtype=np.int32);self_map[mask]=np.arange(int(mask.sum()))+len(faces);self_indices[gid][path]=self_map;verts.extend(v.tolist());faces.extend((z['triangles'][mask]+offset).tolist())
                tri=z['triangles'].copy();flipped=np.linalg.det(C@mx[:3,:3])<0
                if flipped:tri=tri[:,[0,2,1]]
                ns=z['normals']@np.linalg.inv(mx[:3,:3])@C.T;ns/=np.maximum(np.linalg.norm(ns,axis=1)[:,None],1e-20);bake_vertices.extend((v@C.T).tolist());bake_faces.extend((tri[mask]+offset).tolist());bake_normals.extend(ns[tri[mask]].reshape(-1,3).tolist());segments.append((path,np.flatnonzero(mask),corner_offset,len(z['triangles']),flipped));corner_offset+=int(mask.sum())*3
            mesh=bpy.data.meshes.new('AO128_CPU_exact_effective_normals');mesh.from_pydata(bake_vertices,[],bake_faces);mesh.update()
            for polygon in mesh.polygons:polygon.use_smooth=True
            mesh.normals_split_custom_set(bake_normals);actual=np.empty(len(bake_normals)*3,dtype=np.float32);mesh.corner_normals.foreach_get('vector',actual);actual=actual.reshape(-1,3)@C.T;effective_normals[gid]={}
            for path,indices,start,count,flipped in segments:
                values=actual[start:start+len(indices)*3].reshape(-1,3,3)
                if flipped:values=values[:,[0,2,1]]
                effective=np.zeros((count,3,3));effective[indices]=values;effective_normals[gid][path]=effective
            if args.native_cycles:
                radius=.45 if row['receiver_mode']=='fixed'else .25
                material=bpy.data.materials.new('AO128_native_CPU_'+str(gid));material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear();ao=nodes.new('ShaderNodeAmbientOcclusion');ao.samples=64;ao.only_local=True;ao.inputs['Distance'].default_value=radius;em=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial');material.node_tree.links.new(ao.outputs['Color'],em.inputs['Color']);material.node_tree.links.new(em.outputs['Emission'],out.inputs['Surface']);tex=nodes.new('ShaderNodeTexImage');tex.image=native_image;nodes.active=tex;mesh.materials.append(material);mesh.uv_layers.new(name='NativeProbe');mesh.uv_layers.active.data.foreach_set('uv',np.full(len(mesh.loops)*2,-2,dtype=np.float32));obj=bpy.data.objects.new(groups[gid]['group'],mesh);bpy.context.scene.collection.objects.link(obj);native_objects[gid]=obj
            else:bpy.data.meshes.remove(mesh)
            bvhs[gid]=BVHTree.FromPolygons(verts,faces,all_triangles=True,epsilon=0.0);print('LOCAL_BVH',group['group'],'triangles',len(faces),flush=True)
        return bvhs[gid],(.45 if row['receiver_mode']=='fixed'else .25),gid
    local_dirs=hemisphere(args.rays)
    def visibility_point(item,bary=None,directions=None,angle=0.):
        d=rows[item['row']];bary=item['bary']if bary is None else bary;ids=d['faces'][item['face']];p=bary@d['world'][ids];bvh,radius,gid=bvh_for(d['row']);normal=bary@effective_normals[gid][d['row']['path']][item['face']];normal/=np.linalg.norm(normal);triangle=d['world'][ids];geometric=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0]);geometric*=np.sign(np.linalg.det(np.asarray(d['row']['matrix'])[:3,:3]));normal*=1 if np.dot(normal,geometric)>=0 else -1;N=Vector(normal);axis=Vector((0,0,1))if abs(normal[2])<.99 else Vector((0,1,0));T=N.cross(axis).normalized();B=N.cross(T);point=Vector(p)+N*args.epsilon;hits=0
        # Cosine-weighted deterministic hemisphere, no distance falloff.
        directions=local_dirs if directions is None else directions
        for x,y,z in directions:
            x,y=x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)
            direction=T*float(x)+B*float(y)+N*float(z);hit=bvh.ray_cast(point,direction,radius)
            if hit[0]is not None and hit[2]==int(self_indices[gid][d['row']['path']][item['face']]):
                travel=hit[3]+max(args.epsilon,1e-8);hit=bvh.ray_cast(point+direction*travel,direction,max(0.,radius-travel))
            if hit[0]is not None:hits+=1
        return 1-hits/len(directions),gid
    def prepare_native_sparse(plan):
        # Recreate object/group order from the immutable original bake receipt.
        for group_id,group in sorted(groups.items()):
            receiver=next(data['row']for data in rows if data['row']['path']in group['receivers']);bvh_for(receiver)
        sparse=bpy.data.images.new('AO128_native_original_pixel_sparse',width=n,height=n,alpha=False,float_buffer=True);sparse.colorspace_settings.name='Non-Color'
        by_context={}
        for item in plan:
            row=rows[item['row']]['row'];group_id=for_path[row['path']];by_context.setdefault(group_id,[]).append(item)
        for gid,items in sorted(by_context.items()):
            obj=native_objects[gid];mesh=obj.data;changed=set()
            for item in items:
                data=rows[item['row']];face=int(self_indices[gid][data['row']['path']][item['face']]);triangle=data['uv'][np.searchsorted(data['source_faces'],item['face'])].copy()
                if np.linalg.det(C@np.asarray(data['row']['matrix'])[:3,:3])<0:triangle=triangle[[0,2,1]]
                for corner in range(3):mesh.uv_layers.active.data[face*3+corner].uv=triangle[corner].tolist()
                changed.add(face)
            for material in mesh.materials:
                next(node for node in material.node_tree.nodes if node.type=='TEX_IMAGE').image=sparse
            bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;sparse.pixels.foreach_set(np.full(n*n*4,-1,dtype=np.float32));sparse.update();bpy.ops.object.bake(type='EMIT');pixels=np.empty(n*n*4,dtype=np.float32);sparse.pixels.foreach_get(pixels);pixels=pixels.reshape(n,n,4)
            for item in items:native_sparse_values[(gid,item['y']*n+item['x'])]=float(pixels[item['y'],item['x'],0])
            native_sparse_receipts.append(dict(group=groups[gid]['group'],image_size=n,source_faces=len(changed),requested_pixels=len(set((item['x'],item['y'])for item in items)),geometry_context_faces=len(mesh.polygons),cycles_samples=64,ao_samples=64,seed=0,original_UV_pixel_coordinates=True,original_group_creation_order=True))
            del pixels
            for face in changed:
                for corner in range(3):mesh.uv_layers.active.data[face*3+corner].uv=(-2,-2)
            for material in mesh.materials:next(node for node in material.node_tree.nodes if node.type=='TEX_IMAGE').image=native_image
        bpy.data.images.remove(sparse)
    def native_visibility(item):
        data=rows[item['row']];_,radius,gid=bvh_for(data['row'])
        if args.native_original_pixels:
            existing=native_sparse_values.get((gid,item['y']*n+item['x']),-1.)
            if existing>=0:return existing,gid
            if 'kind'not in item:raise ValueError('Original-coordinate native calibration pixel was not seeded')
        obj=native_objects[gid];mesh=obj.data;face=int(self_indices[gid][data['row']['path']][item['face']]);start=face*3;triangle=data['uv'][np.searchsorted(data['source_faces'],item['face'])].astype(np.float64)*n
        if np.linalg.det(C@np.asarray(data['row']['matrix'])[:3,:3])<0:triangle=triangle[[0,2,1]]
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
        # Native pixel integration for real receiver centres and GPU controls.
        # Outside-triangle padding footprints use a bounded true-surface point
        # probe centred just inside the exact original triangle instead.
        point_mode=args.native_original_pixels or item.get('kind')=='subpixel_triangle_edge_footprint';value=None
        for attempt in range(2):
            if point_mode:
                bary=item['bary']*(1-1e-4)+np.full(3,1e-4/3);clean=np.array([[0.,0.],[4096.,0.],[0.,4096.]]);centre=bary@clean
                if np.linalg.det(C@np.asarray(data['row']['matrix'])[:3,:3])<0:clean=clean[[0,2,1]]
                coordinates=clean-centre+.5
            else:coordinates=triangle-np.array([item['x'],item['y']])
            for corner in range(3):mesh.uv_layers.active.data[start+corner].uv=coordinates[corner].tolist()
            native_image.pixels.foreach_set(np.array([-1,-1,-1,1],dtype=np.float32));native_image.update();bpy.ops.object.bake(type='EMIT');pixel=np.empty(4,dtype=np.float32);native_image.pixels.foreach_get(pixel)
            if pixel[0]>=0:value=float(pixel[0]);break
            point_mode=True
        for corner in range(3):mesh.uv_layers.active.data[start+corner].uv=(-2,-2)
        if value is None or not(0<=value<=1.00001):raise ValueError('Native single-pixel probe failed '+str(item))
        native_probe_log.append(dict(renderer=data['row']['path'],source_face=item['face'],x=item['x'],y=item['y'],point_mode=point_mode,AO=value))
        return value,gid
    def visibility(item):
        if args.native_cycles:return native_visibility(item)
        if args.subpixel_samples==1:return visibility_point(item)
        assert args.rays%args.subpixel_samples==0
        d=rows[item['row']];q=d['uv'][np.searchsorted(d['source_faces'],item['face'])].astype(np.float64)*n;ab=q[1]-q[0];ac=q[2]-q[0];det=ab[0]*ac[1]-ab[1]*ac[0];dirs=hemisphere(args.rays//args.subpixel_samples);values=[]
        for sample_index in range(args.subpixel_samples):
            u=(sample_index+.5)/args.subpixel_samples;k=sample_index;v=0.;factor=.5
            while k:v+=factor*(k&1);k>>=1;factor*=.5
            bary=item['bary']
            for attempt in range(10):
                off=np.array([(u+attempt*.61803398875)%1-.5,(v+attempt*.41421356237)%1-.5]);point=np.array([item['x']+.5,item['y']+.5])+off-q[0];b1=(point[0]*ac[1]-point[1]*ac[0])/det;b2=(ab[0]*point[1]-ab[1]*point[0])/det
                if min(1-b1-b2,b1,b2)>=0:bary=np.array([1-b1-b2,b1,b2]);break
            value,gid=visibility_point(item,bary,dirs,2*math.pi*((sample_index*.61803398875)%1));values.append(value)
        return float(np.mean(values)),gid
    # At most 64 distinct, nearby truly covered face pixels, spread over candidates.
    unique={c['y']*n+c['x']:c for c in candidate};candidates=list(unique.values());bygroup={}
    for c in candidates:bygroup.setdefault(for_path[rows[c['row']]['row']['path']],[]).append(c)
    needed_groups=set(for_path[rows[t['row']]['row']['path']]for t in targets.values());calibration=[];chosen=[]
    for gid in sorted(needed_groups):
        pool=bygroup.get(gid,[]);limit=64 if groups[gid]['mode']=='fixed'else 16
        if len(pool)<8:raise ValueError('Insufficient genuine interior calibration pixels for '+groups[gid]['group'])
        chosen.extend(pool[index]for index in np.unique(np.linspace(0,len(pool)-1,min(limit,len(pool))).astype(int)))
    if args.native_cycles and args.native_original_pixels:
        target_plan=[]
        for key,item in targets.items():
            y,x=divmod(key,n);item['x']=x;item['y']=y;target_plan.append(item)
        prepare_native_sparse(chosen+target_plan)
    for c in chosen:
        value,gid=visibility(c);gpu=float(raw[c['y'],c['x']]);calibration.append(dict(renderer=rows[c['row']]['row']['path'],source_face=c['face'],x=c['x'],y=c['y'],cpu=value,gpu=gpu,absolute_error=abs(value-gpu),group=gid))
    errors=np.array([c['absolute_error']for c in calibration]);mean_error=float(errors.mean())if len(errors)else 0.;p95_error=float(np.percentile(errors,95))if len(errors)else 0.;group_controls=[]
    for gid in sorted(needed_groups):
        e=np.array([c['absolute_error']for c in calibration if c['group']==gid]);group_controls.append(dict(group=groups[gid]['group'],mode=groups[gid]['mode'],samples=len(e),mean_absolute_error=float(e.mean()),p95_absolute_error=float(np.percentile(e,95)),passed=bool(e.mean()<=.03 and np.percentile(e,95)<=.08)))
    calibration_pass=mean_error<=.03 and p95_error<=.08 and all(g['passed']for g in group_controls)
    result=dict(region=args.region,status='calibration_passed_pending_repair'if calibration_pass else'calibration_failed_no_corrected_outputs',sampling_backend=('native_Cycles_'+args.native_device+'_EMIT_probe')if args.native_cycles else'calibrated_CPU_BVH',native_probe_image_size=(n if args.native_original_pixels else 1)if args.native_cycles else None,native_original_pixel_sparse_receipts=native_sparse_receipts,rays_per_sample=4096 if args.native_cycles else args.rays,subpixel_position_samples=64 if args.native_cycles else args.subpixel_samples,rays_per_subpixel=64 if args.native_cycles else args.rays//args.subpixel_samples,normal_epsilon_m=0. if args.native_cycles else args.epsilon,radii_m=dict(fixed=.45,rigid=.25),cosine_weighted_hemisphere=True,source_primitive_self_exclusion=True,shading_normal_faceforward_to_geometric=True,normal_source='Blender effective corner normals after identical mesh.normals_split_custom_set encoding, converted isometrically back to Unity world coordinates',source_bake_input_sha256=bake['input_sha256'],original_files_sha256=originals,source_geometry_files_sha256=geometry_files,pinned_source_bundle_sha256=inv['sha256'],sampler_code_sha256=sha(__file__),calibration_samples=len(calibration),per_context_calibration=group_controls,calibration_requires_uv_triangle_edge_clearance_pixels=1.0,calibration_rationale='Only receiver centres at least one pixel inside their own triangle are compared; EXTEND values at acute tips are not point evaluations of that triangle.',visibility_calibration_required=bool(targets),calibration_mean_absolute_error=mean_error,calibration_p95_absolute_error=p95_error,calibration_mean_limit=.03,calibration_p95_limit=.08,calibration=calibration,unbaked_receiver_centres=actual_core_count,additional_subpixel_edge_footprint_seeds=len(targets)-actual_core_count,affected_chart_count=len(set(t['chart']for t in targets.values())),note='Sampling is independent bounded actual visibility through the exact recorded fixed/rigid occluder context. It does not add frozen moving-neighbour shadows or alter source geometry.')
    print('LOCAL_CALIBRATION',calibration_pass,'mean',mean_error,'p95',p95_error,'required',bool(targets),flush=True)
    if not calibration_pass or args.calibrate_only:
        result['elapsed_seconds']=time.time()-started;(dest/'local_repair.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return
    corrected=np.array(raw);covered=valid.copy();samples=[]
    for i,(key,item)in enumerate(targets.items()):
        y,x=divmod(key,n);item['x']=x;item['y']=y;value,gid=visibility(item);corrected[y,x]=value;covered[y,x]=True;samples.append(dict(x=x,y=y,AO=value,row=item['row'],source_face=item['face'],chart=item['chart'],kind=item['kind'],group=gid))
        if(i+1)%250==0:print('LOCAL_VISIBILITY',i+1,'/',len(targets),flush=True)
    # Existing baked acute tips may have no full EXTEND guard even though
    # their point sample is covered. Add only chart-owned near-mip guards,
    # using genuine core pixels (or the newly visibility-sampled edge seeds).
    near_mips=[covered]
    for level in range(2):
        prev=near_mips[-1];size=len(prev);near_mips.append(prev.reshape(size//2,2,size//2,2).mean((1,3),dtype=np.float32))
    guard_seeds={};unresolved_guards=[]
    new_seed_owner={item['y']*n+item['x']:item['chart']for item in samples}
    for data in rows:
        probes=np.einsum('bc,fcd->fbd',BARY,data['uv']);weak=(sample(near_mips[1],probes)<.99)|(sample(near_mips[2],probes)<.99)
        for fi,bi in np.argwhere(weak):
            point=probes[fi,bi]*n-.5;chart=int(data['cid'][fi]);px,py=np.rint(point).astype(int);x0=max(0,px-8);x1=min(n,px+9);y0=max(0,py-8);y1=min(n,py+9);same=(labels[y0:y1,x0:x1]==chart)&covered[y0:y1,x0:x1];ys,xs=np.where(same);choices=[(int(xx+x0),int(yy+y0))for xx,yy in zip(xs,ys)]
            for yy in range(y0,y1):
                for xx in range(x0,x1):
                    if new_seed_owner.get(yy*n+xx)==chart:choices.append((xx,yy))
            if not choices:
                unresolved_guards.append(dict(renderer=data['row']['path'],source_face=int(data['source_faces'][fi]),probe=int(bi),chart=chart));continue
            xy=min(choices,key=lambda xy:(xy[0]-point[0])**2+(xy[1]-point[1])**2);key=xy[1]*n+xy[0]
            guard_seeds.setdefault(key,dict(x=xy[0],y=xy[1],AO=float(corrected[xy[1],xy[0]]),chart=chart))
    # An eight-pixel nearest-value guard; receiver cores owned by other charts
    # always win. Existing GPU values remain byte-for-byte unchanged.
    offsets=[(dx,dy,dx*dx+dy*dy)for dy in range(-8,9)for dx in range(-8,9)if dx*dx+dy*dy<=64];padding={}
    for seed in samples+list(guard_seeds.values()):
        for dx,dy,dist in offsets:
            x=seed['x']+dx;y=seed['y']+dy
            if not(0<=x<n and 0<=y<n)or covered[y,x]or labels[y,x]not in [0,seed['chart']]:continue
            key=y*n+x;old=padding.get(key)
            if old is None or dist<old[0]:padding[key]=(dist,seed['chart'],seed['AO'])
    for key,(distance,chart,value)in padding.items():
        y,x=divmod(key,n);x0=max(0,x-8);x1=min(n,x+9);y0=max(0,y-8);y1=min(n,y+9);same=(labels[y0:y1,x0:x1]==chart)&covered[y0:y1,x0:x1];ys,xs=np.where(same)
        if len(xs):
            distances=(xs+x0-x)**2+(ys+y0-y)**2;idx=distances.argmin()
            if distances[idx]<distance:value=float(corrected[ys[idx]+y0,xs[idx]+x0])
        corrected[y,x]=value
    for key in padding:y,x=divmod(key,n);covered[y,x]=True
    minima=[];bad=0
    for d in rows:
        weights=sample(covered,np.einsum('bc,fcd->fbd',BARY,d['uv']));minima.append(float(weights.min()));bad+=int((weights<.99).sum())
    assert all(sha(path)==digest for path,digest in originals.items()),'Original evidence changed'
    assert all(sha(path)==digest for path,digest in geometry_files.items()),'Source NPZ changed'
    assert sha(inv['baseline'])==inv['sha256'],'Pinned source bundle changed'
    assert np.isfinite(corrected).all()and corrected.min()>=0 and corrected.max()<=1.00001
    assert np.array_equal(corrected[valid],raw[valid]),'Existing GPU baked values must be immutable'
    result.update(status='passed_calibrated_visibility_and_base_probe_coverage'if bad==0 else'repair_incomplete_no_stage_opt_in',new_actual_visibility_samples=len(samples),chart_owned_padding_pixels=len(padding),near_mip_guard_existing_receiver_seeds=len(guard_seeds),near_mip_guard_unresolved_probes=unresolved_guards,padding_radius_pixels=8,minimum_base_bilinear_coverage=min(minima),base_failed_probe_count=bad,original_gpu_pixels_unchanged=True,original_files_unchanged=True,raw_range=[float(corrected.min()),float(corrected.max())],sample_records=samples,native_probe_records=native_probe_log,native_point_probe_parameterization='Clean disposable barycentric UV triangle at4096units; source barycentric point nudged1e-4towards centroid for native rasterization; geometry and primitive retained',elapsed_seconds=time.time()-started)
    if bad==0:
        np.save(dest/'ao_linear_corrected.npy',corrected);np.save(dest/'corrected_coverage.npy',covered);result['corrected_image_sha256']=sha(dest/'ao_linear_corrected.npy');result['corrected_coverage_sha256']=sha(dest/'corrected_coverage.npy')
    (dest/'local_repair.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('LOCAL_REPAIR',result['status'],'seconds',result['elapsed_seconds'],flush=True)
if __name__=='__main__':main()
