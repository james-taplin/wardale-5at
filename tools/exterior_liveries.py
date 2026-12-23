"""Compile generated weathering artwork and physical surface fields onto locked 5AT UVs.
No unwrap, geometry, stock artwork, cab or calibrated instrument changes.
Native-resolution 4096 maps; the imagegen source is a projected detail input,
not an enlarged atlas. Run author, verify, or package.
"""
from pathlib import Path
import sys,json,hashlib,shutil,zipfile
import numpy as np
from PIL import Image,ImageDraw
from cab_materials import pixels,pad_maps,noise

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'renders/exterior_liveries_v1'
SIZE=4096
VARIANTS={'Wardale':'5AT Wardale Service 4K','DVRT':'5AT DVRT Workhorse 4K'}
CHANNELS=('albedo','metallic','normal')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def tile_sample(tile,a,b):
    # Mirrored repeat joins the non-periodic generated image without hard tile edges.
    def mirror(v):
        q=np.mod(v,2);return np.where(q<=1,q,2-q)
    h,w=tile.shape
    xx=mirror(a)*(w-1);yy=mirror(b)*(h-1)
    ix=xx.astype(int);iy=yy.astype(int);fx=xx-ix;fy=yy-iy
    jx=np.minimum(ix+1,w-1);jy=np.minimum(iy+1,h-1)
    return (tile[iy,ix]*(1-fx)+tile[iy,jx]*fx)*(1-fy)+(tile[jy,ix]*(1-fx)+tile[jy,jx]*fx)*fy

def material(mat,variant):
    palettes={
      'paint_blue':((24,48,89),0,.57), 'paint_yellow':((233,179,29),0,.48),
      'paint_orange':((239,159,24),0,.50), 'paint_white':((192,201,204),.45,.57),
      'paint_black':((29,33,35),0,.32),'soot':((19,21,22),0,.09),
      'steel_dark':((71,77,80),.84,.42),'steel_bright':((167,175,177),.94,.68),
      'tyre_steel':((158,167,171),.98,.72),'cast_iron':((47,51,53),.65,.28),
      'rubber':((25,28,28),0,.14),'paint_red':((135,42,30),0,.39),
      'cabinet_grey':((89,97,98),0,.34),'cab_interior':((165,171,163),0,.32)}
    if variant=='DVRT':
        palettes.update(paint_blue=((49,51,49),0,.28),paint_yellow=((50,51,48),0,.25),
          paint_orange=((42,44,42),0,.24),paint_white=((125,132,130),.55,.43),
          steel_bright=((138,147,148),.87,.55),paint_black=((29,32,31),0,.22))
    return palettes.get(mat,((60,65,65),0,.3))

def surface(p,t,variant,tile):
    x,y,z=p.T;mat=t['material'];name=t['object'];n=np.array(t['normal'])
    axis=int(np.argmax(np.abs(n)))
    a,b=(y,-z) if axis==0 else (x,-z) if axis==1 else (y,x)
    # Weathering anchored in model metres. Never depends on UV orientation.
    tex=(tile_sample(tile,a/2+.271,b/2+.137)-.5)*2
    broad=noise(p,2.3,71);fine=noise(p,145,32)
    worn=variant=='DVRT';strength=1 if worn else .33
    color,metal,smooth=material(mat,variant)
    rgb=np.tile(np.array(color,np.float32),(len(p),1))
    rgb+=((tex*22+broad*6+fine*1.5)*strength)[:,None]
    metal=np.full(len(p),metal,dtype=np.float32);sm=np.full(len(p),smooth,dtype=np.float32)
    painted=mat.startswith('paint_') or mat in ('cabinet_grey','cast_iron')
    low=np.clip((1.65-z)/1.30,0,1)
    roof=np.clip((z-2.95)/.8,0,1)
    nearstack=np.exp(-((y-5.20)/2.8)**2)*roof if t['atlas']=='engine' else roof*.25
    soot=np.clip((roof*.17+nearstack*.29)*(1+broad*.3)*strength,0,.7)
    dirt=np.clip((low*.45+.05)*strength*(.7+tex*.65+broad*.18),0,.7)
    oil=np.clip((1.20-z)/1.2,0,1)*np.clip(-tex*1.1+broad*.25,0,.7)*strength
    # Narrow irregular gravity streaks, strongest below roof/equipment shoulders.
    streakpos=p.copy();streakpos[:,2]*=.045
    streak=np.maximum(noise(streakpos,24,85)-.27,0)*strength
    streak*=np.clip((3.65-z)/.30,0,1)*np.clip((z-.8)/.4,0,1)
    rgb*=1-soot[:,None]
    rgb=rgb*(1-dirt[:,None])+np.array([82,70,52])*dirt[:,None]
    rgb=rgb*(1-oil[:,None])+np.array([22,25,23])*oil[:,None]
    rgb-=streak[:,None]*np.array([23,22,18])
    # Component boundaries, never triangulation boundaries, locate seam deposits.
    bound=np.array(t['bounds']);axes={0:(1,2),1:(0,2),2:(0,1)}[axis]
    edge=np.minimum.reduce([p[:,k]-bound[0,k] for k in axes]+[bound[1,k]-p[:,k] for k in axes])
    seam=np.exp(-np.maximum(edge,0)/.014)*strength
    if painted:
        rgb*=1-(seam*.13)[:,None]
        chipnoise=noise(p,85,13)
        chips=np.clip((chipnoise-.27)*3,0,1)*np.exp(-np.maximum(edge,0)/.016)*strength
        # Local paint failure is small and irregular, not blanket orange rust.
        rust=np.clip((tex+.04)*.7,0,.55)*low*strength*.45
        rust+=chips*.55
        rgb=rgb*(1-rust[:,None])+np.array([108,64,32])*rust[:,None]
        rgb=rgb*(1-(chips*.20)[:,None])+np.array([112,118,116])*(chips*.20)[:,None]
        metal=np.maximum(metal,chips*.42)
    else:rust=np.zeros_like(z)
    # Bare running surfaces stay bright; their recesses retain oily dirt.
    if mat in ('steel_bright','tyre_steel'):
        rgb=rgb*.8+np.array(color)*.2
        sm+=oil*.08
    sm+=tex*.055*strength-dirt*.20-soot*.22-rust*.16-oil*.03
    metal*=np.clip(1-dirt*.9-soot*.8-rust*.9,0,1)
    return np.clip(rgb,0,255),np.clip(metal,0,1),np.clip(sm,.06,.85)

def author():
    data=json.loads((OUT/'measured_geometry.json').read_text())
    components={c['id']:c for c in data['components']}
    tile=np.array(Image.open(OUT/'artwork/weathering_source.png').convert('L'),np.float32)/255
    for t in data['triangles']:
        c=components[t['component']];t['bounds']=[c['min'],c['max']]
    stats=[]
    for atlas in ('engine','tender'):
        ts=[t for t in data['triangles'] if t['atlas']==atlas]
        source={ch:np.array(Image.open(OUT/f'sources/textures/5AT_{atlas}_{ch}.png').convert('RGBA')) for ch in CHANNELS}
        protected=np.zeros((SIZE,SIZE),bool)
        # Cab pass owns this engine-atlas region, including its 8 px padding.
        if atlas=='engine':protected|=np.array(Image.open(ROOT/'renders/cab_materials_v1/layers/engine_edit_mask_4K.png'))>0
        protected[:512,:]=True # existing Unity fitting cells are neutral hardware
        for t in ts:
            if t['material'] not in ('dial_face',):continue
            pp=pixels(t)
            if pp is not None:protected[pp[0],pp[1]]=True
        for variant in VARIANTS:
            maps={ch:a.copy() for ch,a in source.items()};painted=np.zeros_like(protected)
            for i,t in enumerate(ts):
                if t['material']=='dial_face':continue
                pp=pixels(t)
                if pp is None:continue
                iy,ix,p=pp;use=~protected[iy,ix];iy=iy[use];ix=ix[use];p=p[use]
                if not len(p):continue
                rgb,metal,sm=surface(p,t,variant,tile)
                maps['albedo'][iy,ix,:3]=(rgb+.5).astype(np.uint8)
                maps['albedo'][iy,ix,3]=255
                maps['metallic'][iy,ix]=np.stack([metal*255,np.full_like(sm,255),np.zeros_like(sm),sm*255],-1).astype(np.uint8)
                # Keep calibrated baked tangent normals; surface relief is already
                # present. Do not derive false dents from dark soot/albedo.
                painted[iy,ix]=True
                if i%10000==0:print(variant,atlas,i,'/',len(ts),flush=True)
            mask=pad_maps(list(maps.values()),painted,protected,8)
            maps['normal']=source['normal'].copy()
            path=OUT/variant;path.mkdir(exist_ok=True)
            for ch,a in maps.items():
                assert np.array_equal(a[protected],source[ch][protected])
                # Skin Manager 4.4.1 aliases the metallic map to AO on Standard
                # materials without AO: G=1 means neutral AO, including backhead.
                if ch=='metallic':a[:,:,1]=255
                Image.fromarray(a).save(path/f'5AT_{atlas}_{ch}.png')
            Image.fromarray(mask.astype(np.uint8)*255).save(path/f'{atlas}_coverage.png')
            stats.append(dict(variant=variant,atlas=atlas,painted_texels=int(painted.sum()),protected_texels=int(protected.sum())))
            print('Saved',variant,atlas,flush=True)
    (OUT/'authoring.json').write_text(json.dumps(dict(resolution=SIZE,stats=stats,artwork_sha256=sha(OUT/'artwork/weathering_source.png'),
      note='Native 4K UV rasterization from measured triangles. Generated detail source is projected at two metres; not an upscaled atlas. Original positive-Y normal maps preserved. G=255 for Skin Manager AO fallback.'),indent=2))
    finish_normals()

def verify():
    checks=[]
    def check(ok,msg):
        checks.append(dict(pass_=bool(ok),name=msg))
        if not ok:raise AssertionError(msg)
    for variant in VARIANTS:
        for atlas in ('engine','tender'):
            mask=np.array(Image.open(OUT/variant/f'{atlas}_coverage.png'))>0
            for ch in CHANNELS:
                p=OUT/variant/f'5AT_{atlas}_{ch}.png';im=Image.open(p);a=np.array(im)
                src=np.array(Image.open(OUT/f'sources/textures/5AT_{atlas}_{ch}.png'))
                check(im.size==(4096,4096) and im.mode=='RGBA',f'{variant}/{atlas}/{ch}: native 4K RGBA')
                if ch=='metallic':src[:,:,1]=255
                check(np.array_equal(a[~mask],src[~mask]),f'{variant}/{atlas}/{ch}: protected regions unchanged')
                if ch=='metallic':check(np.all(a[:,:,1]==255),f'{variant}/{atlas}: neutral AO for SkinManager fallback')
                else:check(np.all(a[:,:,3]==255),f'{variant}/{atlas}/{ch}: opaque')
                if ch=='normal':
                    normalmask=np.array(Image.open(OUT/'boiler_normal_correction.png'))>0 if atlas=='engine' else np.zeros_like(mask)
                    check(np.array_equal(a[~normalmask],src[~normalmask]),f'{variant}/{atlas}: normals outside corrected boiler region preserved')
            check(sha(OUT/variant/f'5AT_{atlas}_albedo.png')!=sha(OUT/f'sources/textures/5AT_{atlas}_albedo.png'),f'{variant}/{atlas}: finished artwork differs from prototype')
    for p in (OUT/'sources/textures').glob('*.png'):
        check(sha(p)==sha(ROOT/'textures'/p.name),'Original retained '+p.name)
    report=dict(checks=checks,count=len(checks),failures=sum(not c['pass_'] for c in checks))
    (OUT/'validation.json').write_text(json.dumps(report,indent=2));print('PASS',len(checks),'checks')

def finish_normals():
    # The inherited boiler normal bake embossed triangulation onto its smooth
    # shell. Native render A/B with BumpScale=0 isolated this from the mesh.
    # Use a neutral tangent normal on this continuous painted wrapper, leaving
    # the mesh's smooth normals and actual relief in charge of the shape.
    data=json.loads((OUT/'measured_geometry.json').read_text())
    mask=np.zeros((SIZE,SIZE),bool)
    for t in data['triangles']:
        if t['atlas']!='engine' or t['object']!='boiler' or t['material']!='paint_blue':continue
        pp=pixels(t)
        if pp is not None:mask[pp[0],pp[1]]=True
    # Grow only into unoccupied padding, never adjacent mapped faces.
    occupied=Image.new('L',(SIZE,SIZE));d=ImageDraw.Draw(occupied)
    for row in json.loads((ROOT/'renders/textured_current/paint_layout.json').read_text())['engine']:
        if row['object']=='boiler' and row['material']=='paint_blue':continue
        d.polygon([(u*SIZE,(1-v)*SIZE) for u,v in row['uv']],fill=255)
    protected=np.array(occupied)>0
    protected|=np.array(Image.open(ROOT/'renders/cab_materials_v1/layers/engine_edit_mask_4K.png'))>0
    mask&=~protected
    for v in VARIANTS:
        p=OUT/v/'5AT_engine_normal.png';a=np.array(Image.open(OUT/'sources/textures/5AT_engine_normal.png'))
        a[mask]=[128,128,255,255];grown=pad_maps([a],mask,protected,8)
        Image.fromarray(a).save(p)
    Image.fromarray(grown.astype(np.uint8)*255).save(OUT/'boiler_normal_correction.png')
    meta=json.loads((OUT/'authoring.json').read_text());meta['boiler_normal_correction']=dict(texels=int(grown.sum()),
      reason='Native render A/B isolated inherited triangular shading to the painted boiler normal bake. Neutral tangent normals restore smooth mesh shading; other atlas regions remain unchanged.')
    (OUT/'authoring.json').write_text(json.dumps(meta,indent=2))
    print('Corrected boiler normal region:',int(grown.sum()),'texels')

def package():
    dest=ROOT/'build_out/5AT_Exterior_Liveries_4K/5AT_Exterior_Liveries_4K';dest.mkdir(parents=True,exist_ok=True)
    info=dict(Id='5AT_Exterior_Liveries_4K',DisplayName='5AT Exterior Liveries - Wardale and DVRT 4K',Version='1.0.0',Author='Prepared for James',ManagerVersion='0.27.3',Requirements=['SkinManagerMod','DVCustomCarLoader','PROTO5AT'],LoadAfter=['SkinManagerMod','DVCustomCarLoader','PROTO5AT'])
    (dest/'Info.json').write_text(json.dumps(info,indent=2))
    for variant,title in VARIANTS.items():
        for atlas,car in [('engine','PROTO5AT'),('tender','PROTO5AT_tender')]:
            folder=dest/(variant+'_'+atlas);folder.mkdir(exist_ok=True)
            (folder/'skin.json').write_text(json.dumps(dict(Name=title,CarId=car,BaseTheme='DVRT'),indent=2))
            for ch in CHANNELS:
                src=OUT/variant/f'5AT_{atlas}_{ch}.png'
                if ch=='metallic':
                    # Installed Skin Manager creates every non-normal texture
                    # as sRGB. Pre-encode R so its shader sample remains linear;
                    # alpha smoothness is never gamma transformed.
                    a=np.array(Image.open(src));r=a[:,:,0].astype(np.float32)/255
                    a[:,:,0]=np.uint8(np.clip(np.where(r<=.0031308,r*12.92,1.055*r**(1/2.4)-.055)*255+.5,0,255))
                    Image.fromarray(a).save(folder/src.name)
                else:shutil.copy2(src,folder)
    (dest/'theme_config.json').write_text(json.dumps(dict(Version='0.2.0',Themes=[dict(Name=n,HideFromStores=False,PreventRandomSpawning=True,CanPrice=25000) for n in VARIANTS.values()]),indent=2))
    manifest={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}
    (dest/'file_sha256.json').write_text(json.dumps(manifest,indent=2));print(dest)

def verify_package():
    dest=ROOT/'build_out/5AT_Exterior_Liveries_4K/5AT_Exterior_Liveries_4K';checks=[]
    def check(ok,msg):
        checks.append(dict(pass_=bool(ok),name=msg))
        if not ok:raise AssertionError(msg)
    for v,title in VARIANTS.items():
        for atlas,car in [('engine','PROTO5AT'),('tender','PROTO5AT_tender')]:
            folder=dest/(v+'_'+atlas);cfg=json.loads((folder/'skin.json').read_text())
            check(cfg==dict(Name=title,CarId=car,BaseTheme='DVRT'),f'{v}/{atlas}: correct theme and car ID')
            check(len(list(folder.glob('*.png')))==3,f'{v}/{atlas}: three exterior maps only')
            for ch in CHANNELS:
                p=folder/f'5AT_{atlas}_{ch}.png';im=Image.open(p);a=np.array(im)
                master=OUT/v/p.name;src=np.array(Image.open(master))
                check(im.mode=='RGBA' and im.size==(4096,4096),f'{v}/{atlas}/{ch}: delivered native 4K RGBA')
                if ch!='metallic':check(sha(p)==sha(master),f'{v}/{atlas}/{ch}: exact master copy')
                else:
                    r=a[:,:,0]/255.;linear=np.where(r<=.04045,r/12.92,((r+.055)/1.055)**2.4)
                    check(np.max(np.abs(linear-src[:,:,0]/255.))<.0045,f'{v}/{atlas}: metallic linear recovery within 8-bit quantization')
                    check(np.array_equal(a[:,:,3],src[:,:,3]),f'{v}/{atlas}: linear smoothness unchanged')
                    check(np.all(a[:,:,1]==255),f'{v}/{atlas}: neutral AO')
    for row in json.loads((OUT/'geometry_source_hashes.json').read_text(encoding='utf-8-sig')):
        check(sha(ROOT/row['path']).lower()==row['sha256'].lower(),'Geometry/UV/bundle unchanged: '+row['path'])
    manifest={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file() and p.name!='file_sha256.json'}
    (dest/'file_sha256.json').write_text(json.dumps(manifest,indent=2))
    (OUT/'package_validation.json').write_text(json.dumps(dict(checks=checks,count=len(checks),failures=0,files=manifest),indent=2))
    print('PASS',len(checks),'package/UV checks')

if __name__=='__main__':globals()[sys.argv[1]]()
