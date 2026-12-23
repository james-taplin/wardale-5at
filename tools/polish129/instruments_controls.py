"""Selective recovered grips, instrument rings and pointer thickness."""
from author_core import *
from interior_details import matching

def remaining_grips(stage):
    names=['regulator','independent_brake','cylinder_cocks','damper','blowdown']
    for row in stage.rows:
        name=next((n for n in names if '/Controls/Control '+n+'/' in row['path']),None)
        if not name:continue
        obj,h,attrs,parts=stage.decode(row['mesh_id']);v=attrs[0];f=parts[0]
        if name=='regulator':origin=(.38*np.sin(np.deg2rad(70)),0,-.38*np.cos(np.deg2rad(70)));axis=(0,1,0);lo=-.16;hi=-.04;r=.032;mask=np.all(v[f,0]>.30,axis=1)&np.all(v[f,1]<-.035,axis=1)
        elif name=='independent_brake':origin=(0,-.23,0);axis=(0,0,1);lo=.012;hi=.080;r=.018;mask=np.all(v[f,1]<-.20,axis=1)
        else:
            yy=-.24 if name=='cylinder_cocks' else -.26;origin=(0,yy,0);axis=(1,0,0);lo=-.016;hi=.016;r=.022;mask=np.all(v[f,1]<yy+.025,axis=1)
        assert 12<=mask.sum()<=100,(name,row['path'],mask.sum())
        g=Geometry();ease=.0012;g.lathe(origin,axis,[(lo,r-ease),(lo+ease*.3,r-ease*.3),(lo+ease,r),(hi-ease,r),(hi-ease*.3,r-ease*.3),(hi,r-ease)],32 if 'Visual LOD' not in row['path'] else 20)
        stage.append(row,g,'I06 '+name+' analytic grip only',local=True,remove=mask,uv_transfer=True)

def cases(stage):
    gauges=[(0,3.13,.175),(-.30,3.20,.105),(-.65,3.10,.12),(-.65,2.72,.105),(-.65,2.44,.085),(.26,3.20,.09),(.70,3.20,.08)]
    for row,slot in matching(stage,'/cab_fittings/'):
        if 'Visual LOD2' in row['path']:continue # Far LOD retains its existing simplified instrument faces.
        for index,(x,y,r) in enumerate(gauges):
            obj,h,attrs,parts=stage.decode(row['mesh_id']);m=np.array(row['matrix']);v=attrs[0]@m[:3,:3].T+m[:3,3];f=parts[slot];rad=np.linalg.norm(v[:,:2]-[x,y],axis=1)
            selected=(rad>=r*.895)&(rad<=r*1.045)&(v[:,2]>=-2.81)&(v[:,2]<=-2.78)
            mask=np.all(selected[f],axis=1)
            assert mask.sum()>5,('case ring absent',index,row['path'],mask.sum())
            g=Geometry();g.lathe((x,y,-2.787),(0,0,-1),[(0,r*1.04),(.014,r*1.04),(.017,r*.99),(.017,r*.95),(0,r*.90),(0,r*1.04)],64 if 'Visual LOD2' not in row['path'] else 32,caps=False)
            stage.append(row,g,'I07 analytic case bezel '+str(index),slot,remove=mask,uv_transfer=True)
            g=Geometry()
            if 'Visual LOD2' not in row['path']:
                for a in [np.pi*.25,np.pi*.75,np.pi*1.25,np.pi*1.75]:g.bolt((x+r*.995*np.cos(a),y+r*.995*np.sin(a),-2.804),(0,0,-1),.0027,.0018)
                stage.append(row,g,'I07 bezel retainers '+str(index),slot,sample=(x+r, y,-2.80))

def pointer_and_lenses(stage):
    for row in stage.rows:
        p=row['path']
        if '/Fuel flow gauge/Needle/Pointer' in p:
            obj,h,a,parts=stage.decode(row['mesh_id']);g=Geometry();v=a[0];n=a[1];faces=parts[0];normal=n[0]/np.linalg.norm(n[0]);back=v-normal*.0012
            for face in faces:g.face(back[face],-normal)
            edges={}
            for face in faces:
                for i,j in zip(face,np.roll(face,-1)):
                    key=tuple(sorted((int(i),int(j))));edges[key]=edges.get(key,0)+1
            for (i,j),count in edges.items():
                if count!=1:continue
                ns=np.cross(v[j]-v[i],normal);ns/=np.linalg.norm(ns);g.face([v[i],v[j],back[j],back[i]],ns)
            stage.append(row,g,'I08 fuel pointer 1.2mm closed thickness',local=True)
        elif p.endswith('/Fuel flow gauge/Spindle'):
            obj,h,a,parts=stage.decode(row['mesh_id']);c=(a[0].min(0)+a[0].max(0))/2;n=a[1][0];g=Geometry();g.lathe(c,n,[(0,.0065),(.0018,.0065),(.0025,.0055)],24);stage.append(row,g,'I08 finished fuel pointer spindle cap',local=True)
        elif (('/Ancillary status/' in p and p.endswith('/Ring')) or p.endswith('/Fuel cut warning/Retaining ring')):
            obj,h,a,parts=stage.decode(row['mesh_id']);used=np.unique(parts[0]);v=a[0][used];extent=v.max(0)-v.min(0);axis=int(np.argmin(extent));plane=[i for i in range(3) if i!=axis];c=(v.min(0)+v.max(0))/2;r=max(extent[plane])/2;g=Geometry();n=np.zeros(3);n[axis]=1
            for sign in [-1,1]:
                q=c.copy();q[plane[0]]+=sign*r*.85;q[axis]=v.max(0)[axis];g.bolt(q,n,.0015,.0012)
            stage.append(row,g,'I08 lens seating retainer pins',local=True)

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_interior_equipment/Wardale 5AT');remaining_grips(stage);cases(stage);pointer_and_lenses(stage);print('Controls prepared',len(stage.edits),flush=True);stage.export('polish129_instruments_controls')

