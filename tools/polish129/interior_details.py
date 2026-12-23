"""Manufacturing detail on established cab assemblies, preserving native parents."""
from author_core import *
from waterglass_pilot import geometry as water_geometry

def matching(stage,token,material='5AT_cab_surface'):
    return [(r,i) for r in stage.rows if token in r['path'] for i,m in enumerate(r['materials']) if stage.materials.get(m,'').endswith(material)]
def add(stage,rows,g,label,sample):
    for r,slot in rows:stage.append(r,g,label,slot,sample)

def equipment(stage):
    rows=matching(stage,'/cab_fittings/')
    g=Geometry()
    for x in [-.26,0,.26]:
        g.lathe((x,3.485,-2.81),(0,1,0),[(0,.027),(.009,.029),(.018,.024),(.025,.021)],20)
        g.bolt((x,3.50,-2.81),(0,1,0),.027,.008)
    for x in [-.31,.31]:
        g.box((x-.025,3.335,-2.78),(x+.025,3.38,-2.73))
        for dx in [-.016,.016]:g.bolt((x+dx,3.35,-2.782),(0,0,-1),.004,.004)
    for x,y in [(.47,3.08),(.65,2.72),(-.17,2.36),(.17,2.36)]:
        g.lathe((x,y,-2.735),(0,0,-1),[(0,.041),(.008,.043),(.018,.032),(.038,.027),(.055,.021)],24)
        g.bolt((x,y,-2.775),(0,0,-1),.028,.012)
        for dx in [-.032,.032]:g.bolt((x+dx,y,-2.744),(0,0,-1),.004,.004)
    add(stage,rows,g,'I02 fixed valve bonnets glands mounting feet',(.0,3.42,-2.85))
    g=Geometry()
    for x,y in [(-.26,3.45),(0,3.45),(.26,3.45),(.47,3.08),(.65,2.72)]:
        g.tube((x,y,-2.765),(x,y,-2.70),.010)
        g.bolt((x,y,-2.755),(0,0,1),.017,.013)
    for x in [-.17,.17]:
        g.tube((x,2.29,-2.765),(x,2.35,-2.765),.011)
        g.bolt((x,2.295,-2.765),(0,1,0),.018,.014)
        g.tube((x,2.29,-2.765),(x,2.29,-2.705),.011)
        g.lathe((x,2.285,-2.765),(0,1,0),[(0,.018),(.008,.018)],16)
    # Small fuel filter bowl, entirely behind the oil wheel's gripping plane.
    g.lathe((-.17,2.268,-2.762),(0,1,0),[(0,.012),(.006,.018),(.023,.018)],20)
    add(stage,rows,g,'I04 compact oil atomising steam and service takeoffs',(.0,3.42,-2.85))
    g=Geometry();g.tube((.042,2.135,-2.747),(.066,2.135,-2.747),.005,12);g.tube((.066,2.135,-2.747),(.066,2.135,-2.71),.005,12);g.bolt((.042,2.135,-2.747),(1,0,0),.008,.008)
    add(stage,rows,g,'I04 ignition protected gland and concealed continuation',(.05,2.13,-2.75))
    # Right gauge mirrors the accepted left route outside its guard.
    v,n,f,uv=Geometry().arrays() if False else (None,None,None,None)
    vv,nn,ff,features=water_geometry();vv[:,0]*=-1;nn[:,0]*=-1;ff=ff[:,[0,2,1]];g=Geometry();g.v=list(vv);g.n=list(nn);g.f=list(ff);g.uv=list(np.zeros((len(vv),2)))
    row=next(r for r in stage.rows if '/Water glass enclosure R/native_state_slot_0_' in r['path']);stage.append(row,g,'I03 right gauge steam water and drain plumbing',local=True)
    # Service routes remain independent of the water-gauge plumbing.

def cabinet_interior(stage):
    rows=matching(stage,'/cab_electrical_cabinet/');g=Geometry()
    for x in [-1.155,-.585]:
        g.box((x-.008,2.535,-4.969),(x+.008,3.075,-4.951))
        for y in [2.54,3.07]:g.bolt((x,y,-4.949),(0,0,1),.0045,.003)
    for x in [-1.145,-.60]:
        for y in [2.515,3.095]:g.box((x-.013,y-.010,-4.975),(x+.013,y+.010,-4.965))
    # Ducts terminate clear of the existing DIN rails, isolator and toggles.
    for y in [2.72,3.04]:g.box((-1.13,y-.012,-4.957),(-.81,y+.012,-4.934))
    for k in range(6):
        x=-1.12+k*.052;g.box((x-.014,2.675,-4.954),(x+.014,2.702,-4.928));g.bolt((x,2.69,-4.927),(0,0,1),.003,.002)
    add(stage,rows,g,'I05 cabinet mounting feet terminal strip and duct returns',(-1.175,2.60,-4.90))
    g=Geometry()
    for k in range(6):
        x=-1.12+k*.052;g.tube((x,2.702,-4.934),(x,2.708,-4.934),.0022,8)
        g.tube((x,3.028,-4.938),(x,3.002,-4.938),.0022,8)
    add(stage,rows,g,'I05 complete short terminal and breaker wire entries',(-1.13,2.77,-4.925))
    # Door wiring is concealed at the hinge-side entry; no unverified free loop.

def fixtures(stage):
    rows=matching(stage,'/cab_fittings/');g=Geometry()
    for z in [-4.03,-3.91,-3.79,-3.67]:
        g.lathe((-1.256,2.35,z),(1,0,0),[(0,.030),(.003,.032),(.006,.030)],24)
        for dz in [-.037,.037]:g.bolt((-1.252,2.35,z+dz),(1,0,0),.003,.002)
    add(stage,rows,g,'I09 fixed switch collars and plate fixings',(-1.255,2.35,-4.03))
    g=Geometry();g.lathe((0,3.755,-4.45),(0,1,0),[(0,.034),(.008,.038),(.015,.034)],24)
    for x,z in [(-.045,-4.45),(.045,-4.45)]:g.bolt((x,3.77,z),(0,-1,0),.004,.004)
    g.tube((.03,3.777,-4.45),(.12,3.777,-4.45),.005,12);g.tube((.12,3.777,-4.45),(.12,3.777,-4.8),.005,12)
    for z in [-4.52,-4.74]:g.tube((.12,3.771,z),(.12,3.786,z),.008,12)
    add(stage,rows,g,'I15 roof lamp seating gland and supported conduit',(.03,3.74,-4.45))
    # Ring fixings stay outside the sealed aperture, throat and fire planes.
    for row in stage.rows:
        if '/Refractory throat and retaining ring' not in row['path']:continue
        g=Geometry()
        for a in np.linspace(0,2*np.pi,6,endpoint=False):g.bolt((.089*np.cos(a),1.94+.089*np.sin(a),-2.765),(0,0,-1),.0035,.0025)
        stage.append(row,g,'I16 retaining ring fasteners',sample=(.09,1.94,-2.765))

def seats(stage):
    for row,slot in matching(stage,'/cab_fittings/'):
        for s in [-1,1]:
            for suffix,lo,hi,radius in [('cushion',(min(s*.79,s*1.18),1.96,-3.56),(max(s*.79,s*1.18),2.03,-3.18),.009),('backrest',(min(s*1.18,s*1.26),1.96,-3.56),(max(s*1.18,s*1.26),2.45,-3.18),.010)]:
                obj,h,attrs,parts=stage.decode(row['mesh_id']);m=np.array(row['matrix']);v=attrs[0]@m[:3,:3].T+m[:3,3];mask=np.all((v[parts[slot]]>=np.array(lo)-.0001)&(v[parts[slot]]<=np.array(hi)+.0001),axis=(1,2))
                if not mask.any():continue
                g=Geometry();g.rounded_box(lo,hi,radius);stage.append(row,g,'I12 rounded '+str(s)+' '+suffix,slot,remove=mask,uv_transfer=True)
    g=Geometry()
    for s in [-1,1]:
        for z in [-3.30,-3.48]:
            for y in [1.76,1.94]:g.bolt((s*1.239,y,z),(-s,0,0),.006,.004)
        for x in [s*.92,s*1.08]:g.bolt((x,1.672,-3.04),(0,1,0),.005,.003)
    add(stage,matching(stage,'/cab_fittings/'),g,'I11 I12 bracket and footrest attachment fixings',(.95,1.665,-3.04))

def openings(stage):
    for row in stage.rows:
        p=row['path'];leaf=p.rsplit('/',1)[-1]
        if 'Openable ' not in p or leaf not in ['cab_door_L','cab_door_R','cab_rear_door','roof_hatch','Visual LOD1','Visual LOD2']:continue
        slots=[i for i,m in enumerate(row['materials']) if stage.materials.get(m,'').endswith('5AT_cab_surface')]
        if not slots:continue
        g=Geometry();sample=None
        if '/cab_door_' in p:
            s=-1 if '/cab_door_L' in p else 1
            for y in [1.60,2.96]:
                g.tube((s*1.29,y-.03,-4.725),(s*1.29,y+.03,-4.725),.009,16)
                for dy in [-.02,.02]:g.bolt((s*1.272,y+dy,-4.708),(-s,0,0),.0035,.002)
            sample=(s*1.27,2.2,-4.2)
        elif '/cab_rear_door' in p:
            for y in [1.65,3.05]:
                for dy in [-.045,.045]:g.bolt((-.30,y+dy,-4.97),(0,0,1),.0035,.003)
            g.box((.22,2.065,-4.973),(.28,2.135,-4.969));sample=(.25,2.1,-4.93)
        elif '/roof_hatch' in p:
            for x in [-.37,.37]:
                for z in [-3.95,-3.25]:g.bolt((x,3.791,z),(0,-1,0),.004,.003)
            sample=(.35,3.80,-3.8)
        if sample is not None:stage.append(row,g,'I13 I14 opening attachment detail',slots[0],sample)
    for row,slot in matching(stage,'/Slider/cab_side_window_'):
        s=-1 if '/cab_side_window_L' in row['path'] else 1;g=Geometry()
        for y in [2.505,3.122]:
            for z in [-4.025,-3.505]:g.bolt((s*1.252,y,z),(-s,0,0),.0028,.002)
        stage.append(row,g,'I13 moving sash corner fixings',slot,(s*1.26,2.50,-3.51))

def liner(stage):
    rows=matching(stage,'/cab_shell/');g=Geometry()
    for s in [-1,1]:
        x=s*1.263;lo=min(x,x-s*.002);hi=max(x,x-s*.002)
        for z in [-3.1,-3.62]:
            g.box((lo,1.72,z-.008),(hi,2.40,z+.008))
            for y in [1.78,2.32]:g.bolt((x-s*.002,y,z),(-s,0,0),.003,.0015)
    # Terminated rear liner strips stop at the existing door and cabinet.
    for x in [-.45,.60]:g.box((x-.007,3.34,-4.972),(x+.007,3.66,-4.970))
    add(stage,rows,g,'I10 removable liner cover strips and sparse screws',(1.262,2.2,-3.1))
    g=Geometry()
    for z in [-4.94,-4.72]:g.box((-.30,1.398,z-.012),(.30,1.402,z+.012))
    for x in [-.30,.30]:g.box((x-.004,1.399,-4.72),(x+.004,1.401,-4.35))
    for x in [-.25,.25]:
        for z in [-4.67,-4.4]:g.bolt((x,1.401,z),(0,1,0),.004,.0015)
    add(stage,rows,g,'I11 flush threshold and access cover edge strips',(0,1.4,-4.7))

def rear_equipment(stage):
    rows=matching(stage,'/cab_rear_fittings/');g=Geometry()
    # Native rear fitting coordinates confirmed from the retained source part.
    g.tube((.45,2.035,-4.88),(.49,2.035,-4.88),.003,12)
    g.box((.452,1.785,-4.802),(.488,1.808,-4.797))
    for x in [.448,.492]:g.bolt((x,1.795,-4.8),(0,0,1),.003,.002)
    g.lathe((.548,1.60,-4.88),(0,1,0),[(0,.010),(.035,.010),(.045,.007)],16)
    for x in [.74,1.09]:
        g.box((x-.014,1.875,-4.918),(x+.014,1.92,-4.912))
        g.bolt((x,1.895,-4.91),(0,0,1),.003,.003)
        g.tube((x-.018,1.891,-4.72),(x+.018,1.891,-4.72),.004,12)
    for x in [.68,1.15]:g.bolt((x,1.71,-4.72),(0,1,0),.004,.003)
    add(stage,rows,g,'I17 extinguisher pin buckle nozzle and toolbox fixings',(.47,2.04,-4.88))

def all_details(stage):
    equipment(stage);cabinet_interior(stage);fixtures(stage);openings(stage);liner(stage);rear_equipment(stage)
    # CP43 deliberately removed operator seats, brackets and footrests. CP128
    # referenced triangles confirm they remain absent; do not add floating
    # bracket bolts or resurrect archived source geometry.

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_cabinet_lever_pilot/Wardale 5AT');all_details(stage);print('Interior prepared',len(stage.edits),flush=True);stage.export('polish129_interior_equipment')
