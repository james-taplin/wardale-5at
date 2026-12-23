"""Cabinet/latch and two representative recovered grips, all existing states."""
from author_core import *

def cabinet(stage):
    for row in stage.rows:
        path=row['path']
        if '/cab_electrical_door' not in path or any(k in path for k in ['/Indicator ','/cabinet_door_art']):continue
        if path.rsplit('/',1)[-1] not in ['cab_electrical_door','Visual LOD1','Visual LOD2']:continue
        g=Geometry()
        # Folded sheet returns stay inside the original cabinet opening.
        for lo,hi in [((-1.165,2.513,-4.854),(-1.161,3.097,-4.841)),((-.579,2.513,-4.854),(-.575,3.097,-4.841)),((-1.161,2.513,-4.854),(-.579,2.517,-4.841)),((-1.161,3.093,-4.854),(-.579,3.097,-4.841))]:g.box(lo,hi)
        stage.append(row,g,'I05 folded door returns',sample=(-1.1,2.52,-4.838))
        g=Geometry();g.box((-.608,2.742,-4.838),(-.592,2.798,-4.833))
        for y in [2.749,2.791]:g.bolt((-.6,y,-4.832),(0,0,1),.003,.002)
        for y in [2.60,3.00]:g.lathe((-1.175,y,-4.840),(0,1,0),[(-.026,.006),(-.024,.007),(.024,.007),(.026,.006)],16)
        stage.append(row,g,'I05 latch escutcheon and hinge pins',sample=(-.6,2.77,-4.8))

def grips(stage,names=('train_brake','whistle')):
    for row in stage.rows:
        name=next((n for n in names if '/Controls/Control '+n+'/' in row['path']),None)
        if not name:continue
        obj,h,attrs,parts=stage.decode(row['mesh_id']);v=attrs[0];f=parts[0]
        if name=='train_brake':origin=(0,-.3,0);axis=(0,0,1);lo=.015;hi=.095;r=.022;mask=np.all(v[f,1]<-.27,axis=1)
        elif name=='whistle':origin=(0,-.26,0);axis=(1,0,0);lo=-.02;hi=.02;r=.024;mask=np.all(v[f,1]<-.23,axis=1)
        else:raise ValueError(name)
        assert 12<=mask.sum()<=80,(name,row['path'],mask.sum())
        g=Geometry();ease=.0012;g.lathe(origin,axis,[(lo,r-ease),(lo+ease*.3,r-ease*.3),(lo+ease,r),(hi-ease,r),(hi-ease*.3,r-ease*.3),(hi,r-ease)],32 if 'Visual LOD' not in row['path'] else 20)
        stage.append(row,g,'I06 '+name+' analytic grip only',local=True,remove=mask,uv_transfer=True)

if __name__=='__main__':
    stage=Stage(R/'build_out/polish129_waterglass_pilot_v3/Wardale 5AT');cabinet(stage);grips(stage)
    print('Prepared',len(stage.edits),'bounded edits',flush=True);stage.export('polish129_cabinet_lever_pilot')
