"""Clean, richer cab material revision, compiled on the published UVs.
Reuses the existing measured material authoring pipeline, not an unwrap/bake.
"""
from pathlib import Path
import json,sys,hashlib,shutil
import numpy as np
from PIL import Image
import cab_materials as base

ROOT=base.ROOT;OUT=ROOT/'renders/cab_materials_v2';SOURCE=OUT/'sources'
base.OUT=OUT;base.SOURCE=SOURCE
base.PALETTE.update({
 'fabric':((31,54,59),0,.07),'carpet':((32,35,34),0,.065),
 'resin':((108,122,111),0,.20),'cabinet':((70,85,79),0,.23),
 'polymer':((27,33,31),0,.22),'rubber':((20,23,22),0,.10),
 'brass':((153,118,53),.90,.43),'steel':((126,141,144),.89,.43),
 'gunmetal':((53,63,64),.70,.30),'coated_metal':((35,43,40),0,.20),
 'safety_red':((140,40,31),0,.26),'backhead':((43,51,49),.04,.22)})
old_surface=base.surface;old_classify=base.classify

def classify(t):
    return 'backhead' if t.get('backhead') else old_classify(t)

def ellipse(a,b,ca,cb,ra,rb):return np.exp(-((a-ca)/ra)**2-((b-cb)/rb)**2)

def traffic(p):
    x,y,z=p.T
    return np.clip(.65*ellipse(x,y,0,-4.05,.31,1.05)+.8*ellipse(x,y,-.47,-3.29,.26,.40)+.65*ellipse(x,y,.51,-3.39,.25,.38),0,1)

def surface(p,kind,t,density,height_only=False):
    original_kind='gunmetal' if kind=='backhead' else kind
    if height_only:return old_surface(p,original_kind,t,density,True)
    rgb,sm,h=old_surface(p,original_kind,t,density)
    x,y,z=p.T;name=t['object'];grain=base.noise(p,75,107);broad=base.noise(p,5,109)
    if kind=='backhead':
        rgb+=np.array(base.PALETTE[kind][0])-np.array(base.PALETTE[original_kind][0])
        sm=np.full_like(sm,.22)+broad*.009
        # Slight handling warmth around maintenance points; clean graphite enamel.
        contact=ellipse(x,z,.7,2.06,.13,.12)+ellipse(x,z,-.65,2.44,.12,.12)
        rgb-=contact[:,None]*1.8;sm+=contact*.018
    if kind=='resin':
        # The lining is coherent across doors and shell. Darker lower enamel,
        # muted sage centre, warmer light-grey roof; no baked directional light.
        upper=np.clip((z-2.80)/.62,0,1)
        lower=np.clip((2.10-z)/.38,0,1)
        rgb+=upper[:,None]*np.array([16,13,13])-lower[:,None]*np.array([22,22,18])
        # Scuffed kick zones near entrances, irregular and low contrast.
        if 'door' in name:
            kick=np.exp(-((z-1.65)/.15)**2)*np.clip(grain+.25,0,.7)
            rgb+=kick[:,None]*3.5;sm-=kick*.014
        # Finger contact on actual side/rear door pull coordinates.
        touch=np.zeros(len(p),np.float32)
        if name in ('cab_door_L','cab_door_R'):touch=ellipse(y,z,-4.69,2.035,.065,.075)
        elif name=='cab_rear_door':touch=ellipse(x,z,.255,2.10,.070,.080)
        rgb-=touch[:,None]*(3.5+grain[:,None]*1.1);sm+=touch*.038
    if kind=='cabinet':
        touch=ellipse(x,z,-.60,2.77,.060,.055) if name=='cab_electrical_door' else np.zeros(len(p))
        rgb-=touch[:,None]*2.5;sm+=touch*.03
    if kind=='fabric':
        # Actual millimetre weave is supplied by the shader tile. Broad two-tone
        # colour supports the small seat islands without drawing oversized yarns.
        rgb+=broad[:,None]*np.array([1.0,1.7,1.8])
        fade=ellipse(x,y,-.97,-3.36,.21,.15)+ellipse(x,y,.97,-3.36,.21,.15)
        rgb+=fade[:,None]*np.array([2.2,2.0,1.4]);sm+=fade*.009
    if kind=='carpet':
        wear=traffic(p)
        # Flattened pile and a faint warm-grey heel scuff, no muddy footprints.
        rgb+=wear[:,None]*np.array([6.0,5.5,4.1]);sm+=wear*.032
        heel=ellipse(x,y,-.51,-3.27,.13,.20)+ellipse(x,y,.53,-3.38,.12,.19)
        scuff=np.clip(base.noise(p*np.array([1,3,.1]),18,203)+.15,0,.8)*heel
        rgb+=scuff[:,None]*np.array([3.5,3.0,2.0]);sm+=scuff*.025
    if kind in ('steel','brass','gunmetal'):
        # Fine skin-oil smudges on pulls and handles, expressed mostly in gloss.
        ispull=('window' in name or 'door' in name) and kind=='steel'
        iscontrol=name.startswith('ctl_') and kind in ('steel','brass')
        if ispull or iscontrol:
            p0=np.array(t.get('face_bounds',[p.min(0),p.max(0)]));centre=(p0[0]+p0[1])/2
            touch=np.exp(-np.sum(((p-centre)/np.array([.045,.06,.08]))**2,axis=1))
            mottling=np.clip(.5+grain*.7+broad*.2,0,1)
            rgb-=touch[:,None]*mottling[:,None]*np.array([3.8,3.1,2.2]);sm+=touch*mottling*.045
    return np.clip(rgb,0,255),np.clip(sm,.045,.65),h

base.classify=classify;base.surface=surface

def detail_assets():
    base.detail_assets()
    # Woven herringbone/alternating twill in the native 1024 periodic tile.
    # The repeat is 0.16 m; 64 threads gives 2.5 mm yarn, not a printed plaid.
    n=1024;u=np.arange(n,dtype=np.float32)[None,:]/n;v=np.arange(n,dtype=np.float32)[:,None]/n
    columns=np.floor(u*8).astype(int);slope=np.where(columns%2==0,1,-1)
    twill=np.sin(2*np.pi*(u*64+slope*v*64))
    cross=np.sin(u*64*2*np.pi)*.45+np.sin(v*64*2*np.pi)*.35
    path=OUT/'maps_4K/5AT_cab_microdetail.png';tile=np.array(Image.open(path))
    tile[:,:,0]=np.uint8(np.clip(127.5+(twill*.42+cross*.58)*44,0,255))
    tile[:,:,2]=np.uint8(np.clip(127.5+twill*21+cross*15,0,255))
    Image.fromarray(tile).save(path)
    # Worn floor patches carry less pile relief, while retaining the same tile.
    path=OUT/'maps_4K/5AT_cab_detail_mask.png';mask=np.array(Image.open(path))
    for t in json.loads((OUT/'measured_geometry.json').read_text())['triangles']:
        if classify(t)!='carpet':continue
        pp=base.pixels(t)
        if pp is None:continue
        iy,ix,p=pp;mask[iy,ix,1]=np.uint8(mask[iy,ix,1]*(1-traffic(p)*.38))
    Image.fromarray(mask).save(path)
    Image.fromarray(mask).resize((2048,2048),Image.Resampling.BOX).save(OUT/'maps_2K/5AT_cab_detail_mask.png')

def author():
    base.author();detail_assets()

def verify():
    checks=[]
    def check(ok,msg):
        checks.append(dict(passed=bool(ok),check=msg))
        if not ok:raise AssertionError(msg)
    hashes={}
    for atlas in ('cab','engine'):
        mask=np.array(Image.open(OUT/f'layers/{atlas}_edit_mask_4K.png'))>0
        for mode in ('albedo','metallic','normal'):
            path=OUT/f'maps_4K/5AT_{atlas}_{mode}.png';im=Image.open(path);a=np.array(im)
            src=np.array(Image.open(SOURCE/f'textures/5AT_{atlas}_{mode}.png'))
            check(im.size==(4096,4096) and im.mode=='RGBA',f'{atlas}/{mode}: native 4K RGBA')
            check(np.array_equal(a[~mask],src[~mask]),f'{atlas}/{mode}: all non-target texels unchanged')
            if mode=='metallic':
                check(np.all(a[mask,1:3]==0),f'{atlas}: material data channel packing')
                check(np.percentile(a[mask,3],95)<150,f'{atlas}: restrained smoothness')
            elif mode=='normal':
                n=a[mask,:3]/127.5-1
                check(np.all(np.abs(np.linalg.norm(n,axis=1)-1)<.012),f'{atlas}: normalized tangent normals')
            else:check(np.all(a[mask,3]==255),f'{atlas}: opaque paint')
            hashes[str(path.relative_to(ROOT))]=base.sha(path)
    a=np.array(Image.open(OUT/'maps_4K/5AT_cab_albedo.png'))[:,:,:3]
    old=np.array(Image.open(SOURCE/'textures/5AT_cab_albedo.png'))[:,:,:3]
    ids=np.array(Image.open(OUT/'layers/cab_material_ids_4K.png'));palette=list(base.PALETTE)
    for kind in ('resin','cabinet','fabric','carpet','brass','steel'):
        m=ids==palette.index(kind)+1
        check(a[m].mean()<old[m].mean(),kind+': richer/darker than installed baseline')
    check(Image.open(OUT/'maps_4K/5AT_cab_microdetail.png').size==(1024,1024),'Native 1024 micro-weave tile')
    for p in (SOURCE/'textures').glob('*.png'):
        check(base.sha(p)==base.sha(ROOT/'textures'/p.name),'Current source unchanged before integration: '+p.name)
    result=dict(checks=checks,failures=0,outputs=hashes,game_validation='Pending; game remains running, no deployment.')
    (OUT/'texture_validation.json').write_text(json.dumps(result,indent=2));print('PASS',len(checks),'cab texture checks')

def integrate():
    verify()
    for atlas in ('cab','engine'):
        for mode in ('albedo','metallic','normal'):
            name=f'5AT_{atlas}_{mode}.png'
            for folder in (ROOT/'textures',ROOT/'PROTO 5AT/Assets/5AT/Textures'):shutil.copy2(OUT/'maps_4K'/name,folder/name)
    for name in ('5AT_cab_detail_mask.png','5AT_cab_microdetail.png'):
        for folder in (ROOT/'textures',ROOT/'PROTO 5AT/Assets/5AT/Textures'):shutil.copy2(OUT/'maps_4K'/name,folder/name)
    for name in ('5AT_cab_albedo','5AT_cab_metallic','5AT_cab_normal','5AT_cab_detail_mask'):
        shutil.copy2(OUT/f'maps_2K/{name}.png',ROOT/f'PROTO 5AT/Assets/5AT/Textures/{name}_2K.png')
    print('Integrated source assets only; installed game pack untouched.')

if __name__=='__main__':globals()[sys.argv[1]]()
