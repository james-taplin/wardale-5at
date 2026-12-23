"""Part 1: coherent upper-front cladding geometry, no UVs or textures.

Run with the installed Blender in background mode. The complete clean U-shell
is lofted from the accepted deck station into the vertical nose; old lamp
bosses and their radial patch depths never participate in this construction.
"""
from pathlib import Path
import sys,json,math
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'blender'))
import body
OUT=ROOT/'reference/cp106_artwork/front_loft_blank.json'
WITH_OPTICS='--optics' in sys.argv
BOTTOM=1.200
FRONT=6.754 # Frozen ModelPolish moves the actual front paint skin forward 10 mm.

def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def accepted_top(z):
    old=body.z_top(z*1000)/1000
    if z<=2.2: target=2.215
    elif z>=6.4: target=old
    else:
        t=(z-2.2)/4.2;end=body.z_top(6400)/1000
        slope=(body.z_top(6401)-body.z_top(6399))/2
        target=(2*t**3-3*t*t+1)*2.215+(-2*t**3+3*t*t)*end+(t**3-t*t)*4.2*slope
    return old+.09*math.tanh((target-old)/.09)
Y0=accepted_top(5.900)
SLOPE=(accepted_top(5.901)-accepted_top(5.899))/.002
CONTROLS=[(5.900,Y0),(6.300,Y0+.400*SLOPE),(FRONT,1.650),(FRONT,1.450)]

def crown(t):
    a=1-t;return tuple(a*a*a*CONTROLS[0][k]+3*a*a*t*CONTROLS[1][k]+3*a*t*t*CONTROLS[2][k]+t*t*t*CONTROLS[3][k] for k in range(2))
def inverse(z):
    a,b=0.,1.
    for _ in range(40):
        m=(a+b)/2
        if crown(m)[0]<z:a=m
        else:b=m
    return (a+b)/2
def parameters(t):
    z,top=crown(t)
    plan_z=5.900+(z-5.900)*(6.740-5.900)/(FRONT-5.900)
    hw=body.half_w(plan_z*1000)/1000
    radius=body.r_top(plan_z*1000)/1000-.020*smooth(.75,1,t)
    return z,top,hw,radius
def height(x,z):
    t=inverse(z);_,top,hw,r=parameters(t);dx=max(0,abs(x)-(hw-r))
    return top if dx<=0 else top-r+math.sqrt(max(0,r*r-dx*dx))
def analytic_normal(p):
    x,y,z=p;t=inverse(z);_,top,hw,r=parameters(t)
    # Exact endpoint tangent, not a finite difference near the vertical crown.
    # Face classification still keeps caps/well/step walls independently hard.
    if abs(z-FRONT)<2e-5:return Vector((0,0,1))
    if abs(x)>=hw-2e-5 and y<top-r+2e-4:
        e=.0001;a=max(z-e,5.9);b=min(z+e,FRONT)
        dw=(parameters(inverse(b))[2]-parameters(inverse(a))[2])/(b-a)
        return Vector((1 if x>0 else -1,0,-dw)).normalized()
    if abs(y-height(x,z))<.0003:
        e=.0001;dx=(height(x+e,z)-height(x-e,z))/(2*e)
        a=max(z-e,5.9);b=min(z+e,FRONT);dz=(height(x,b)-height(x,a))/(b-a)
        return Vector((-dx,1,-dz)).normalized()
    return None

def exterior_face(points):
    # Classify the face, not its rim vertices. Cap/well/step walls stay hard;
    # exterior triangles sharing a cap boundary retain analytic loft normals.
    if all(abs(p.z-5.9)<2e-5 for p in points) or all(abs(p.z-FRONT)<2e-5 for p in points) or all(abs(p.y-BOTTOM)<2e-5 for p in points):return False
    for p in points:
        z,top,hw,r=parameters(inverse(p.z))
        if abs(p.y-height(p.x,p.z))<.0005:continue
        if abs(abs(p.x)-hw)<.0005 and p.y<=top-r+.0005:continue
        return False
    return True

def make_object(name,vertices,faces):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob)
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    return ob
def prism(name,profile,start,end,axis):
    vertices=[]
    for value in (start,end):
        for a,b in profile:vertices.append((a,b,value) if axis=='Z' else (value,b,a))
    n=len(profile);faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return make_object(name,vertices,faces)
def subtract(obj,cutter):
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new('Exact real opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)

def step_outline():
    points=[Vector((a*.300,b*.220)) for a,b in [(-.50,-.50),(.50,-.50),(.42,-.10),(.10,.48),(-.08,.50),(-.34,.12)]]
    rounded=[]
    for i,p in enumerate(points):
        start=p+(points[i-1]-p).normalized()*.022;end=p+(points[(i+1)%len(points)]-p).normalized()*.022
        for k in range(6):
            t=k/5;q=(1-t)**2*start+2*(1-t)*t*p+t*t*end;rounded.append((6.100+q.x,1.370+q.y))
    return rounded

def optical_geometry(obj,lod):
    tree=BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],[list(p.vertices) for p in obj.data.polygons])
    mounts=[];vertices=[];normals=[];triangles=[];circle=64 if lod==0 else 40 if lod==1 else 24;tube=8 if lod==0 else 6 if lod==1 else 4
    for side in (-1,1):
        for main in (True,False):
            t=.650 if main else .720;z,y=crown(t);centre=Vector((side*(.940 if main else .655),y,z));normal=analytic_normal(centre);u=Vector((1,0,0));u=(u-normal*u.dot(normal)).normalized();v=normal.cross(u).normalized();radius=.143 if main else .050
            def sample(r,a):
                p=centre+u*(r*math.cos(a))+v*(r*math.sin(a));hit,n,face,distance=tree.ray_cast(p+normal*.2,-normal,.8)
                assert hit is not None,('lamp rim misses shoulder',lod,side,main,a)
                return hit,p
            rim=[sample(radius,i*2*math.pi/circle)[0] for i in range(circle)]
            recess=max(.005,-min((p-centre).dot(normal) for p in rim)+.005)
            # A true cylindrical opening in the tangent frame; original shoulder
            # remains curved all around it. Glass sits behind the deepest rim.
            ring=[centre+u*(radius*math.cos(i*2*math.pi/circle))+v*(radius*math.sin(i*2*math.pi/circle)) for i in range(circle)]
            cutterv=[tuple(p+normal*d) for d in (-.450,.200) for p in ring]
            cutterf=[tuple(range(circle-1,-1,-1)),tuple(range(circle,circle*2))]+[(i,(i+1)%circle,(i+1)%circle+circle,i+circle) for i in range(circle)]
            subtract(obj,make_object('True circular tangent aperture',cutterv,cutterf))
            start=len(vertices);minor=.002 if main else .0015;major=radius+minor
            for i in range(circle):
                a=i*2*math.pi/circle;radial=u*math.cos(a)+v*math.sin(a)
                for k in range(tube):
                    b=k*2*math.pi/tube;point,_=sample(major+minor*math.cos(b),a);p=point+normal*(.0008+minor*math.sin(b));n=(radial*math.cos(b)+normal*math.sin(b)).normalized();vertices.append(dict(x=p.x,y=p.y,z=p.z));normals.append(dict(x=n.x,y=n.y,z=n.z))
            for i in range(circle):
                for k in range(tube):
                    a=start+i*tube+k;b=start+((i+1)%circle)*tube+k;c=start+((i+1)%circle)*tube+(k+1)%tube;d=start+i*tube+(k+1)%tube;triangles.extend((a,b,c,a,c,d))
            name='lamp_F_'+('head_white_' if main else 'marker_white_')+('L' if side<0 else 'R')
            def vec(p):return dict(x=p.x,y=p.y,z=p.z)
            mount=dict(name=name,path='Model/5AT/engine/'+name,root_centre=vec(centre-normal*recess),glass_front_centre=vec(centre-normal*recess),surface_centre=vec(centre),outward_normal=vec(normal),horizontal_axis=vec(u),vertical_axis=vec(v),aperture_diameter=dict(x=radius*2,y=radius*2),backing_depth=.040,glass_recess=recess)
            mounts.append(mount)
            if not main:mounts.append(dict(mount,name=name.replace('_white_','_red_'),path=mount['path'].replace('_white_','_red_')))
    return dict(positions=vertices,normals=normals,triangles=triangles),mounts

def generate(lod):
    along,arc,flat=[(72,16,32),(40,10,20),(24,6,12)][lod]
    vertices=[]
    for j in range(along+1):
        t=j/along;z,top,hw,r=parameters(t)
        section=[(-hw,BOTTOM)]
        section += [(-hw+r-r*math.cos(math.pi/2*i/arc),top-r+r*math.sin(math.pi/2*i/arc)) for i in range(arc+1)]
        section += [(-hw+r+(2*hw-2*r)*i/flat,top) for i in range(1,flat)]
        section += [(hw-r+r*math.cos(math.pi/2-math.pi/2*i/arc),top-r+r*math.sin(math.pi/2-math.pi/2*i/arc)) for i in range(arc+1)]
        section += [(hw,BOTTOM)]
        vertices += [(x,y,z) for x,y in section]
    count=len(section);faces=[]
    for j in range(along):
        for i in range(count):
            a=j*count+i;b=j*count+(i+1)%count;c=b+count;d=a+count
            faces.append((a,d,c,b))
    faces += [tuple(range(count)),tuple((along+1)*count-1-i for i in range(count))]
    obj=make_object('Clean whole front LOD'+str(lod),vertices,faces)
    subtract(obj,prism('Existing central well',[(-.390,1.570),(.390,1.570),(.630,2.020),(-.630,2.020)],6.120,7.100,'Z'))
    for side in (-1,1):subtract(obj,prism('Exact retained upper step',step_outline(),min(side*1.010,side*1.420),max(side*1.010,side*1.420),'X'))
    lips,mounts=optical_geometry(obj,lod) if WITH_OPTICS else (None,[])
    bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000005);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0000001);bmesh.ops.triangulate(bm,faces=list(bm.faces));bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free();obj.data.update()
    bm=bmesh.new();bm.from_mesh(obj.data);bad=sum(not e.is_manifold for e in bm.edges);bm.free();assert not bad,(lod,bad)
    outv=[];outn=[];tri=[]
    for polygon in obj.data.polygons:
        assert len(polygon.vertices)==3
        is_exterior=exterior_face([obj.data.vertices[i].co for i in polygon.vertices])
        for index in polygon.vertices:
            p=obj.data.vertices[index].co;n=analytic_normal(p) if is_exterior else None
            if n is None:n=polygon.normal
            outv.append(dict(x=p.x,y=p.y,z=p.z));outn.append(dict(x=n.x,y=n.y,z=n.z));tri.append(len(tri))
    bpy.data.objects.remove(obj,do_unlink=True)
    return dict(lod=lod,positions=outv,normals=outn,triangles=tri,lips=lips,mounts=mounts,checks=dict(closed_manifold=True,triangles=len(tri)//3))

if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    levels=[generate(i) for i in range(3)]
    OUT.write_text(json.dumps(dict(status='blank_surface_pending_independent_review',controls=CONTROLS,
                                  rear_deck_slope=SLOPE,lower_cut=BOTTOM,rear_cut=5.9,
                                  levels=levels),separators=(',',':')),encoding='utf-8')
    print('CLEAN_FRONT_LOFT',OUT,[l['checks'] for l in levels])
