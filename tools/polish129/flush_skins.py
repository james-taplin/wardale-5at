"""Replace intersecting orange paint sheets with UV-preserving shell patches."""
from author_core import *

def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def clean(poly):
    if len(poly)<3:return np.empty((0,2))
    p=np.asarray(poly);p=p[np.linalg.norm(p-np.roll(p,1,axis=0),axis=1)>1e-9]
    if len(p)<3 or abs(np.sum(cross(p,np.roll(p,-1,axis=0))))<2e-11:return np.empty((0,2))
    return p
def half(poly,a,b,inside=True):
    if not len(poly):return poly
    out=[];d=cross(b-a,poly-a)*(1 if inside else -1)
    for i,p in enumerate(poly):
        j=(i+1)%len(poly);q=poly[j];dp=d[i];dq=d[j]
        if dp>=-1e-12:out.append(p)
        if (dp>1e-12 and dq< -1e-12) or (dp< -1e-12 and dq>1e-12):out.append(p+(q-p)*dp/(dp-dq))
    return clean(out)
def subtract(poly,clip):
    if cross(clip[1]-clip[0],clip[2]-clip[0])<0:clip=clip[::-1]
    rest=poly;out=[]
    for a,b in zip(clip,np.roll(clip,-1,axis=0)):
        q=half(rest,a,b,False)
        if len(q):out.append(q)
        rest=half(rest,a,b,True)
        if not len(rest):break
    return out,rest
def weights(poly,triangle):
    ab=(poly-triangle[0])@np.linalg.inv(np.stack([triangle[1]-triangle[0],triangle[2]-triangle[0]],axis=1)).T
    return np.c_[1-ab.sum(1),ab]
def merge(stage):
    for row in stage.rows:
        if '/fairing_valance/' not in row['path']:continue
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];n=a[1];uv=a[4];f=parts[0];q=v[f];remove=np.zeros(len(f),bool);g=Geometry();stats=[]
        for sign in [-1,1]:
            skins=np.flatnonzero(np.all(abs(q[:,:,0]-sign*1.302)<1e-6,axis=1))
            assert len(skins)>100,(row['path'],sign,len(skins))
            skpoly={i:q[i,:,1:].astype(float) for i in skins};left={i:[p] for i,p in skpoly.items()}
            surface=np.flatnonzero(np.all(abs(q[:,:,0]-sign*1.3)<.001,axis=1)&(abs(cross(q[:,1,1:]-q[:,0,1:],q[:,2,1:]-q[:,0,1:]))>1e-9))
            hits=0
            for bi in surface:
                bp=q[bi,:,1:].astype(float);pieces=[bp];blo=bp.min(0);bhi=bp.max(0)
                for si,sp in skpoly.items():
                    if np.any(sp.max(0)<blo) or np.any(sp.min(0)>bhi):continue
                    outside,intersection=subtract(bp,sp)
                    if not len(intersection):continue
                    bw=weights(intersection,bp);sw=weights(intersection,sp);nn=bw@n[f[bi]];nn/=np.linalg.norm(nn,axis=1)[:,None]
                    g.face(bw@v[f[bi]],nn,sw@uv[f[si]]);hits+=1;remove[bi]=True
                    pieces=[r for p in pieces for r in subtract(p,sp)[0]]
                    left[si]=[r for p in left[si] for r in subtract(p,bp)[0]]
                if remove[bi]:
                    for p in pieces:
                        w=weights(p,bp);nn=w@n[f[bi]];nn/=np.linalg.norm(nn,axis=1)[:,None];g.face(w@v[f[bi]],nn,w@uv[f[bi]])
            assert hits>0,(row['path'],'no shell overlap')
            for si,polys in left.items():
                remove[si]=True
                for p in polys:
                    w=weights(p,skpoly[si]);nn=w@n[f[si]];nn/=np.linalg.norm(nn,axis=1)[:,None];g.face(w@v[f[si]],nn,w@uv[f[si]])
            stats.append(dict(side=sign,skin_faces=len(skins),patches=hits))
        # Clip intersections can coincide after native float32 quantization.
        # Remove only zero/under-1e-12 cross products from the generated patch.
        vv=np.asarray(g.v,dtype='f4');ff=np.asarray(g.f);areas=np.linalg.norm(np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]]),axis=1)
        dropped=areas<=1e-12;g.f=list(ff[~dropped]);print('float32 clipping slivers',int(dropped.sum()),float(areas[dropped].sum()/2),flush=True)
        stage.append(row,g,'E01 single surface orange paint patches',remove=remove,local=True)
        print('flush skins',row['path'],stats,flush=True)

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_equipment_integrated_v2/Wardale 5AT');merge(stage);stage.export('polish129_flush_skins')
