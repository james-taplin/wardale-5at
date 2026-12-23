from author_core import *
from interior_details import matching

def rims(stage):
    for row in stage.rows:
        if 'wheelset_' not in row['path'] or 'Visual LOD' in row['path']:continue
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];f=parts[0];rad=np.linalg.norm(v[:,1:],axis=1);radius=.94 if '/[anim] wheels/' in row['path'] else .525 if 'tender' in row['path'] else .457
        mask=np.all(rad[f]>radius-.005,axis=1);g=Geometry();maxmove=0
        if not mask.any():continue
        for tri in f[mask]:
            vs=v[tri].astype(float);ns=a[1][tri].astype(float);uv=a[4][tri];vv=list(vs);nn=list(ns);uu=list(uv)
            for i,j in [(0,1),(1,2),(2,0)]:
                p=(vs[i]+vs[j])/2;old=p.copy();r=(np.linalg.norm(vs[i,1:])+np.linalg.norm(vs[j,1:]))/2;p[1:]*=r/np.linalg.norm(p[1:]);delta=p-old;distance=np.linalg.norm(delta)
                # Keep at least 0.5 mm of the native 1.5 mm profile margin.
                p=old+delta*min(1,.001/max(distance,1e-20));maxmove=max(maxmove,np.linalg.norm(p-old));n=ns[i]+ns[j];n/=np.linalg.norm(n);vv.append(p);nn.append(n);uu.append((uv[i]+uv[j])/2)
            for indices in [[0,3,5],[3,1,4],[5,4,2],[3,4,5]]:g.face(np.array(vv)[indices],np.array(nn)[indices],np.array(uu)[indices])
        assert maxmove<.0015,('Native tread profile margin exceeded',row['path'],maxmove)
        stage.append(row,g,'E03 near wheel circumference subdivision',remove=mask,local=True)
        print('rim radial correction',row['path'],maxmove,flush=True)

def brake_pins(stage):
    for row in stage.rows:
        if not row['path'].endswith('hanger and carrier'):continue
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0][np.unique(parts[0])];s=np.sign(np.median(v[:,0]));xc=s*(.626 if '[5AT brakes] coupled/' in row['path'] else .755)
        q=v[abs(v[:,0]-(xc+.032))<2e-6,1:]
        if len(q)<10:raise ValueError(('Native hanger pin not found',row['path']))
        q=np.unique(np.round(q.astype(float),6),axis=0);centre=q.mean(0);q=q[np.linalg.norm(q-centre,axis=1)>.02]
        fit=np.linalg.lstsq(np.c_[q,np.ones(len(q))],(q*q).sum(1),rcond=None)[0];y,z=fit[:2]/2;r=np.sqrt(fit[2]+y*y+z*z);assert abs(r-.035)<1e-4,(row['path'],r)
        g=Geometry()
        for sign in [-1,1]:g.bolt((xc+sign*.032,y,z),(sign,0,0),.013,.004)
        stage.append(row,g,'E03 hanger clevis pin retention',local=True)
    for row in stage.rows:
        if not row['path'].endswith('compensated double pull rods'):continue
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0][np.unique(parts[0])];lo=v.min(0);hi=v.max(0);xc=(hi[0]-.03);y=(hi[1]+lo[1])/2;z=(hi[2]+lo[2])/2;g=Geometry()
        for s in [-1,1]:
            g.lathe((s*xc,y,z),(0,0,1),[(-.07,.021),(-.06,.025),(.06,.025),(.07,.021)],6)
            for dz in [-.08,.07]:g.bolt((s*xc,y,z+dz),(0,0,1),.026,.01)
        stage.append(row,g,'E03 pull rod adjustment sleeves locknuts',local=True)

def opening_stops(stage):
    for row,slot in matching(stage,'/cab_shell/'):
        g=Geometry()
        for s in [-1,1]:
            for z in [-4.062,-2.78]:
                for y in [2.47,3.15]:
                    g.box((min(s*1.259,s*1.266),y-.009,z-.004),(max(s*1.259,s*1.266),y+.009,z+.004))
            # Short downward drainage spouts end outside the cab at the sill.
            for z in [-3.95,-2.9]:g.tube((s*1.298,2.454,z),(s*1.303,2.443,z),.0035,10)
        stage.append(row,g,'I13 fixed track stops and sill drainage',slot,sample=(1.26,2.47,-4.06))

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_geometry_integrated_v3/Wardale 5AT')
    rims(stage);brake_pins(stage);opening_stops(stage);stage.export('polish129_geometry_final')
