from author_core import *
from interior_details import matching

def details(stage):
    for row,slot in matching(stage,'/boiler/','5AT_engine_surface'):
        obj,h,a,p=stage.decode(row['mesh_id']);v=a[0];g=Geometry()
        for y in [.52,1.42,2.62,3.72]:
            vv=v[np.unique(p[slot])];q=vv[(vv[:,1]>=y-.001)&(vv[:,1]<=y+.046)];assert len(q);top=q[:,2].max()
            for x in [-.024,.024]:
                g.box((x-.008,y+.009,top-.003),(x+.008,y+.036,top+.005));g.bolt((x,y+.0225,top+.005),(0,0,1),.004,.003)
            g.tube((-.016,y+.0225,top+.002),(.016,y+.0225,top+.002),.003,12)
        stage.append(row,g,'E02 restrained boiler band closure ears',slot,local=True,sample=(.02,.5425,top))
    for row,slot in matching(stage,'/boiler_fittings/','5AT_engine_surface'):
        obj,h,a,p=stage.decode(row['mesh_id']);v=a[0][np.unique(p[slot])];g=Geometry()
        for y in np.arange(3.9,-1.51,-.9):
            q=v[(abs(v[:,1]-y)<.012)&(abs(v[:,2]-3.24)<.011)];assert len(q),(row['path'],y)
            for s in [-1,1]:
                x=np.min(abs(q[:,0]));g.lathe((s*x,y,3.24),(s,0,0),[(0,.020),(.004,.020),(.007,.016)],16)
        stage.append(row,g,'E02 handrail stanchion seating collars',slot,local=True,sample=(.95,-1.5,3.24))
    for row,slot in matching(stage,'/smoke_deflectors/','5AT_engine_surface'):
        g=Geometry()
        for s in [-1,1]:
            for y,z in [(4.3,2.9),(5.9,2.9),(5.9,2.35),(4.3,2.5)]:
                g.box((min(s*1.164,s*1.168),y-.035,z-.032),(max(s*1.164,s*1.168),y+.035,z+.032))
                for dy in [-.025,.025]:g.bolt((s*1.164,y+dy,z),(-s,0,0),.004,.003)
        stage.append(row,g,'E02 deflector stay attachment pads and fixings',slot,local=True,sample=(1.17,4.3,2.9))
    for row in stage.rows:
        if '/connecting_rod_' not in row['path'] or '/Oil seat ' in row['path'] or 'Visual LOD2' in row['path']:continue
        obj,h,a,p=stage.decode(row['mesh_id']);v=a[0][np.unique(p[0])];s=np.sign(np.median(v[:,0]));g=Geometry()
        for ang in np.arange(6)*np.pi/3:
            g.bolt((s*1.048,3.195+.082*np.cos(ang),.082*np.sin(ang)),(s,0,0),.006,.004)
        stage.append(row,g,'E03 connecting rod bearing cover retention',local=True,sample=(s*1.048,3.195,0))
    for row,slot in matching(stage,'/tender_body/','5AT_tender_surface'):
        g=Geometry()
        for s in [-1,1]:
            for y in [-14.02,-13.57]:
                for z in [.8,1.7]:
                    g.lathe((s*1.29,y,z),(s,0,0),[(0,.025),(.005,.025),(.008,.018)],16)
                    for dy in [-.017,.017]:g.bolt((s*1.298,y+dy,z),(s,0,0),.004,.003)
        stage.append(row,g,'E04 rear ladder attachment feet',slot,local=True,sample=(1.29,-14.02,.8))
    for row in stage.rows:
        if '/tender_bogie_' not in row['path'] or 'Visual LOD2' in row['path']:continue
        if not any(stage.materials.get(m,'')=='5AT_underframe_matte' for m in row['materials']):continue
        g=Geometry()
        for s in [-1,1]:
            for y in [-.9225,.9225]:
                for ang in np.arange(4)*np.pi/2+np.pi/4:g.bolt((s*1.062,y+.064*np.cos(ang),.525+.064*np.sin(ang)),(s,0,0),.006,.004)
        stage.append(row,g,'E04 axlebox cover fixings',local=True,sample=(1.062,.9225,.525))

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_flush_skins/Wardale 5AT');details(stage);stage.export('polish129_exterior_attachments')
