"""Tender assembly polish using native visual meshes and retained parents."""
from author_core import *
from interior_details import matching,add

def swept(g,points,r,segments=8):
    points=np.asarray(points);t=np.gradient(points,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    u=np.cross(t,[0,0,1]);u/=np.linalg.norm(u,axis=1)[:,None];v=np.cross(t,u)
    angles=np.arange(segments)*2*np.pi/segments;ns=u[:,None,:]*np.cos(angles)[None,:,None]+v[:,None,:]*np.sin(angles)[None,:,None];rings=points[:,None,:]+r*ns
    for i in range(len(points)-1):
        for j in range(segments):
            k=(j+1)%segments;g.face([rings[i,j],rings[i+1,j],rings[i+1,k],rings[i,k]],[ns[i,j],ns[i+1,j],ns[i+1,k],ns[i,k]])
    for i,n in [(0,-t[0]),(-1,t[-1])]:
        for j in range(segments):g.face([points[i],rings[i,j],rings[i,(j+1)%segments]],n)

def springs(stage):
    for row in stage.rows:
        if '/tender_bogie_' not in row['path'] or 'Visual LOD2' in row['path']:continue
        if not any(stage.materials.get(m,'')=='5AT_underframe_matte' for m in row['materials']):continue
        # The original source is local XY in the horizontal plane, Z up.
        for s in [-1,1]:
            locations=[(s*.95,a+d,.64,.86,.07) for a in [-.9225,.9225] for d in [-.07,.07]]+[(s*.86,d,.8,.99,.08) for d in [-.14,.14]]
            for ix,(x,y,lo,hi,outer) in enumerate(locations):
                obj,h,attrs,parts=stage.decode(row['mesh_id']);v=attrs[0];f=parts[0];rad=np.linalg.norm(v[:,:2]-[x,y],axis=1)
                sel=(rad<outer+.0001)&(rad>outer-.0141)&(v[:,2]>lo-.0001)&(v[:,2]<hi+.0001);mask=np.all(sel[f],axis=1)
                assert mask.sum()>=32,(row['path'],x,y,mask.sum())
                wire=.010;turns=4;steps=turns*(24 if 'Visual LOD1' not in row['path'] else 16);a=np.linspace(0,turns*2*np.pi,steps+1);radius=outer-wire
                points=np.c_[x+radius*np.cos(a),y+radius*np.sin(a),np.linspace(lo+wire,hi-wire,steps+1)]
                g=Geometry();swept(g,points,wire,8 if 'Visual LOD1' not in row['path'] else 6)
                stage.append(row,g,'E04 open coil '+str(s)+' '+str(ix),remove=mask,local=True,uv_transfer=True)

def vestibule(stage):
    rows=matching(stage,'/tender_vestibule_fittings/','5AT_tender_surface');g=Geometry()
    g.lathe((-.26,2.15,3.365),(0,0,1),[(0,.038),(.01,.040),(.025,.031),(.058,.025)],24)
    g.bolt((-.26,2.15,3.415),(0,0,1),.031,.013)
    g.tube((-.26,2.11,3.39),(-.26,2.06,3.39),.011);g.tube((-.26,2.06,3.39),(-.26,2.06,3.35),.011)
    g.lathe((.22,2.21,3.5625),(0,1,0),[(0,.038),(.010,.041),(.022,.038)],24)
    for dx in [-.045,.045]:
        for dz in [-.045,.045]:g.bolt((.22+dx,1.432,3.5625+dz),(0,1,0),.005,.004)
    add(stage,rows,g,'I18 oil valve gland entry and fixed handbrake collar',(-.26,2.15,3.4))
    g=Geometry();g.tube((.13,3.18,3.39),(.19,3.18,3.39),.0045,12);g.tube((.19,3.18,3.39),(.19,3.30,3.39),.0045,12)
    g.bolt((.13,3.18,3.39),(1,0,0),.008,.01)
    for y in [3.21,3.28]:g.tube((.19,y,3.37),(.19,y,3.394),.007,12)
    for x in [-.14,.14]:g.bolt((x,3.18,3.425),(0,0,1),.004,.003)
    add(stage,rows,g,'I18 lamp mounts gland and supported concealed feed',(.14,3.18,3.4))

def louvers(stage):
    for row in stage.rows:
        if '/Openable battery_door_' not in row['path']:continue
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];f=parts[0]
        s=-1 if 'battery_door_RF' in row['path'] else 1
        x=v[:,0]*s;z=v[:,2];y=v[:,1]
        panel=np.all((x[f]>=-.0011)&(x[f]<=.0081)&(y[f]>=-.7601)&(y[f]<=.0001)&(z[f]>=-.3351)&(z[f]<=.3351),axis=1)
        # Only the six large faces of the flat panel, not narrow hinges/latch.
        spans=np.ptp(v[f],axis=1);panel &= np.max(spans,axis=1)>.65
        assert panel.sum()>=8,(row['path'],'panel',panel.sum())
        g=Geometry()
        def box(ya,yb,za,zb):g.box((min(-.001*s,.008*s),ya,za),(max(-.001*s,.008*s),yb,zb))
        box(-.76,-.64,-.335,.335);box(-.12,0,-.335,.335)
        heights=[-.185+.06*k for k in range(7)];start=-.335
        for low in heights:box(-.64,-.12,start,low);start=low+.022
        box(-.64,-.12,start,.335)
        stage.append(row,g,'E04 battery panel true ventilation slots',remove=panel,local=True,uv_transfer=True)
        obj,h,a,parts=stage.decode(row['mesh_id']);v=a[0];f=parts[0];x=v[:,0]*s
        bars=np.all((x[f]>=.0079)&(x[f]<=.0161)&(v[f,1]>=-.6401)&(v[f,1]<=-.1199),axis=1)
        # Include only original raised-bar box surfaces, not newly inserted panel.
        bars &= np.all(f<len(a[0])-len(g.arrays()[0]),axis=1)
        assert bars.sum()>=28,(row['path'],'bars',bars.sum(),len(a[0]),len(g.arrays()[0]),v[f[bars]].min(axis=(0,1)),v[f[bars]].max(axis=(0,1)))
        blades=Geometry()
        for low in heights:
            one=Geometry();one.box((-.0015,-.64,-.012),(.0015,-.12,.012))
            theta=np.deg2rad(18);rot=np.array([[np.cos(theta),0,np.sin(theta)],[0,1,0],[-np.sin(theta),0,np.cos(theta)]])
            vv,nn,ff,uv=one.arrays();vv=vv@rot.T;nn=nn@rot.T;vv[:,0]+=.0115;vv[:,2]+=low+.011;vv[:,0]*=s;nn[:,0]*=s
            if s<0:ff=ff[:,[0,2,1]]
            base=len(blades.v);blades.v.extend(vv);blades.n.extend(nn);blades.uv.extend(uv);blades.f.extend(ff+base)
        stage.append(row,blades,'E04 sloped louver blades with open throats',remove=bars,local=True,uv_transfer=True)

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_instruments_controls/Wardale 5AT');springs(stage);vestibule(stage);louvers(stage);print('Tender prepared',len(stage.edits),flush=True);stage.export('polish129_tender_equipment')


