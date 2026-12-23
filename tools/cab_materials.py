"""Deterministic, full-resolution cab surface authoring. No unwrap/bake calls.

Commands: preserve, author, verify, integrate. Sources are kept in the session
folder; author always reads those sources rather than its last output.
"""
from pathlib import Path
import argparse, json, hashlib, shutil, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'renders/cab_materials_v1'
SOURCE=OUT/'sources'
SEED=51009
SIZE=4096
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def preserve():
    OUT.mkdir(exist_ok=True); SOURCE.mkdir(exist_ok=True)
    if (OUT/'source_hashes.json').exists():
        print('Existing immutable source snapshot retained.'); return
    files=[ROOT/'PROTO_5AT_Paint_Kit_UV1.zip', ROOT/'Paint Kit/layout_lock.json',
           ROOT/'renders/textured_current/paint_layout.json',ROOT/'renders/textured_current/5AT_running_gear.blend',
           ROOT/'unity_src/Shaders/5ATDryInterior.shader',ROOT/'unity_src/Editor/Proto5ATTextures.cs',
           ROOT/'textures/fitting_uv_stamp.json']
    files+=sorted((ROOT/'textures').glob('*.png'))
    hashes={}
    for p in files:
        rel=p.relative_to(ROOT); hashes[str(rel)]=sha(p)
        if p.suffix!='.zip':
            dest=SOURCE/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,dest)
    (OUT/'source_hashes.json').write_text(json.dumps(hashes,indent=2))
    print('Preserved',len(hashes),'source hashes and originals.')

PALETTE={
    'fabric':((65,79,86),0,.10), 'carpet':((49,52,54),0,.07),
    'resin':((177,181,175),0,.30), 'cabinet':((133,141,142),0,.34),
    'polymer':((38,43,45),0,.36), 'rubber':((27,31,32),0,.13),
    'brass':((182,140,65),1,.58), 'steel':((161,168,172),.94,.56),
    'gunmetal':((85,94,100),.88,.43), 'coated_metal':((48,56,60),0,.34),
    'safety_red':((173,47,39),0,.38),
}

def classify(t):
    name,mat=t['object'],t['material']
    if name.startswith('needle_') or mat in ('dial_face','paint_white','paint_yellow'):
        return 'protected'
    if t.get('backhead'): return 'gunmetal'
    if mat in ('leather','cloth'): return 'fabric'
    if mat=='wood': return 'polymer'
    if mat=='brass': return 'brass'
    if mat=='steel_bright': return 'steel'
    if mat=='paint_red': return 'safety_red'
    if mat=='steel_dark':
        p=np.array(t['position'])
        if name=='cab_shell' and t['normal'][2]>.8 and abs(p[:,2].mean()-1.4)<.012: return 'carpet'
        return 'gunmetal'
    if mat=='cabinet_grey': return 'cabinet'
    if mat in ('cab_interior','paint_blue','paint_orange'): return 'resin'
    if mat=='paint_black':
        if 'window' in name: return 'rubber'
        if name in ('cab_handbrake_pillar','cab_fittings'): return 'coated_metal'
        return 'polymer'
    return 'protected'

def noise(p,scale=1,seed=0):
    """Continuous, seeded 3D value noise, including across UV island seams."""
    q=p*np.float32(scale); g=np.floor(q).astype(np.int32); f=q-g
    f=f*f*(3-2*f); result=np.zeros(p.shape[:-1],np.float32)
    for ix in (0,1):
        for iy in (0,1):
            for iz in (0,1):
                h=(g[...,0]+ix).astype(np.uint32)*np.uint32(73856093)
                h^=(g[...,1]+iy).astype(np.uint32)*np.uint32(19349663)
                h^=(g[...,2]+iz).astype(np.uint32)*np.uint32(83492791)
                h^=np.uint32(SEED+seed*7919);h^=h>>np.uint32(13);h*=np.uint32(1274126177);h^=h>>np.uint32(16)
                v=(h&np.uint32(65535)).astype(np.float32)/32767.5-1
                weight=(f[...,0] if ix else 1-f[...,0])*(f[...,1] if iy else 1-f[...,1])*(f[...,2] if iz else 1-f[...,2])
                result+=v*weight
    return result

def surface(p,kind,t,density,height_only=False):
    """World-scale material, seam and wear fields. Height is measured in metres."""
    x,y,z=np.moveaxis(p,-1,0)
    n=np.array(t['normal']); axis=int(np.argmax(np.abs(n)))
    axes={0:(1,2),1:(0,2),2:(0,1)}[axis]
    a,b=p[...,axes[0]],p[...,axes[1]]
    bound=np.array(t.get('face_bounds',[np.min(t['position'],axis=0),np.max(t['position'],axis=0)]))
    edge=np.minimum.reduce([a-bound[0,axes[0]],bound[1,axes[0]]-a,b-bound[0,axes[1]],bound[1,axes[1]]-b])
    broad=noise(p,3.7,2); grain=noise(p,min(180,density*.34),9)
    variation=broad*.75+grain*.36
    height=grain*.000012
    smooth=PALETTE[kind][2]+broad*.008
    shade=np.ones_like(a)
    accent=np.zeros_like(a)
    if kind=='fabric':
        # The actual seat islands are only ~60 texels wide at 4K. Keep the
        # atlas weave below aliasing; the world-scale shader tile adds yarns.
        variation=grain*.9+broad*1.8
        height=grain*.000006
        seam=np.exp(-((edge-.013)/.0035)**2)
        stitches=seam*(.30+.70*(np.sin((a+b)*np.pi/.007)>0))
        height-=seam*.00035; height+=stitches*.00018
        # A gentle padded edge improves the flat cushion's response to light.
        height+=.0010*(1-np.exp(-np.maximum(edge,0)/.024))
        accent=stitches*6.0
        compression=np.exp(-((y+3.36)/.13)**2-((np.abs(x)-.97)/.19)**2)
        variation+=compression*2; smooth+=compression*.025
        shade-=np.exp(-np.maximum(edge,0)/.015)*.07
    elif kind=='carpet':
        # The locked floor has coplanar overlapping slabs. Fine grain sampled
        # through two UV islands exposes their different pixel grids. Keep
        # broad wear in the atlas; the shared world-space tile supplies pile.
        variation=broad*.8
        height=np.zeros_like(a)
        traffic=np.exp(-((x+.32)/.36)**2-((y+3.32)/.65)**2)+.65*np.exp(-((x-.53)/.36)**2-((y+3.48)/.6)**2)
        variation+=traffic*1.5; smooth+=traffic*.014
        # The source floor slabs overlap at x=+/-.62..65. Use the perimeter
        # of the complete floor, not each slab edge, to prevent visible seams.
        perimeter=np.minimum.reduce([1.275-np.abs(x),y+5.0,-2.66-y])
        binding=np.exp(-np.maximum(perimeter,0)/.010)
        variation-=binding*3.5; height-=binding*.0002
    elif kind in ('resin','cabinet'):
        variation=broad*1.1+grain*.48
        height=grain*.000007
        if kind=='resin' and t['object']=='cab_shell':
            # Fixed construction joints: paired vertical sections and a lower liner.
            if axis==0:
                dist=np.minimum.reduce([np.abs(y+3.88),np.abs(y+4.61),np.abs(z-2.13)])
                screws=np.zeros_like(a)
                for yy in (-4.67,-3.94,-2.90):
                    for zz in (1.61,2.39,3.43):
                        r=np.sqrt((y-yy)**2+(z-zz)**2)
                        screws+=np.exp(-((r-.006)/.0017)**2)
                height-=np.exp(-(dist/.0015)**2)*.00050
                height+=screws*.00020;shade-=np.exp(-(dist/.004)**2)*.020+screws*.035
            elif axis==2 and z.mean()>3.3:
                dist=np.minimum(np.abs(y+2.98),np.abs(y+4.48))
                height-=np.exp(-(dist/.0018)**2)*.00055; shade-=np.exp(-(dist/.005)**2)*.020
        shade-=np.exp(-np.maximum(edge,0)/.011)*.025
        # Modest handling smudges below windows, with no directional baked light.
        wear=np.exp(-((z-2.25)/.25)**2)*np.maximum(noise(p,9,12),0)
        variation-=wear*.9;smooth+=wear*.015
    elif kind in ('brass','steel','gunmetal'):
        brushing=np.sin((z*1.0+x*.13)*min(1900,density*.70)*np.pi+noise(p,10,5)*3)
        variation=brushing*.70+grain*.42+broad*.75
        height=brushing*.000004
        smooth+=brushing*.012+grain*.008
        if kind=='brass':
            shade-=np.exp(-np.maximum(edge,0)/.007)*.035
            smooth+=np.exp(-np.maximum(edge,0)/.007)*.015
        if t.get('backhead'):
            dist=np.minimum(np.abs(z-2.19),np.minimum(np.abs(x-.79),np.abs(x+.79)))
            line=np.exp(-(dist/.002)**2)
            height-=line*.0007;shade-=np.exp(-(dist/.005)**2)*.033
            contact=np.zeros_like(a)
            for xx,zz,rr in ((0,3.13,.18),(-.3,3.20,.11),(-.65,3.10,.125),(-.65,2.72,.11),(-.65,2.44,.09),(.26,3.20,.095),(.7,3.20,.085),(0,1.80,.125),(-.33,2.5,.05),(.33,2.5,.05),(.47,3.08,.045),(.65,2.72,.045),(.43,2.06,.045),(.7,2.06,.045)):
                r=np.sqrt((x-xx)**2+(z-zz)**2)
                contact+=np.exp(-((r-rr)/.015)**2)
            shade-=np.clip(contact,0,1)*.055
    elif kind in ('polymer','rubber','coated_metal','safety_red'):
        variation=broad*.80+grain*.70
        height=grain*(.000012 if kind=='rubber' else .000008)
        handling=np.exp(-((z-2.40)/.7)**2)*np.maximum(noise(p,11,20),0)
        smooth+=handling*.035;variation+=handling*.9
        if t['material']=='wood':
            height+=np.sin(a*240*np.pi)*.000025
    if height_only: return height
    color=np.array(PALETTE[kind][0],np.float32)
    color=np.clip((color+variation[...,None]+accent[...,None])*shade[...,None],0,255)
    return color,np.clip(smooth,0,.85),height

def pixels(t):
    p=np.array(t['uv'],np.float32)*SIZE;p[:,1]=SIZE-p[:,1]
    lo=np.maximum(0,np.floor(p.min(0)).astype(int));hi=np.minimum(SIZE-1,np.ceil(p.max(0)).astype(int))
    if np.any(hi<lo):return None
    a=p[1]-p[0];b=p[2]-p[0];det=a[0]*b[1]-a[1]*b[0]
    if abs(det)<1e-9:return None
    xx=np.arange(lo[0],hi[0]+1,dtype=np.float32)[None,:]+.5-p[0,0]
    yy=np.arange(lo[1],hi[1]+1,dtype=np.float32)[:,None]+.5-p[0,1]
    u=(xx*b[1]-yy*b[0])/det;v=(yy*a[0]-xx*a[1])/det
    good=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
    iy,ix=np.nonzero(good)
    if not len(ix): return None
    pos=np.array(t['position'],np.float32)
    world=pos[0]+u[good,None]*(pos[1]-pos[0])+v[good,None]*(pos[2]-pos[0])
    return iy+lo[1],ix+lo[0],world

def uv_mask(triangles,kind=None):
    # Draw the vector geometry at 4x; never enlarge an existing raster mask.
    im=Image.new('L',(SIZE*4,SIZE*4));draw=ImageDraw.Draw(im)
    for t in triangles:
        if kind is not None and t['kind']!=kind:continue
        if t['kind']=='protected':continue
        draw.polygon([(u*SIZE*4,(1-v)*SIZE*4) for u,v in t['uv']],fill=255)
    return im.resize((SIZE,SIZE),Image.Resampling.BOX)

def pad_maps(maps,painted,protected,radius=8):
    """Grow edge texels through unoccupied padding, never through other UV faces."""
    filled=painted.copy()
    for _ in range(radius):
        todo=np.zeros_like(filled)
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,-1),(-1,1),(1,-1)):
            src=(slice(max(0,-dy),min(SIZE,SIZE-dy)),slice(max(0,-dx),min(SIZE,SIZE-dx)))
            dst=(slice(max(0,dy),min(SIZE,SIZE+dy)),slice(max(0,dx),min(SIZE,SIZE+dx)))
            take=filled[src]&~filled[dst]&~protected[dst]&~todo[dst]
            for array in maps: array[dst][take]=array[src][take]
            todo[dst]|=take
        filled|=todo
    return filled

def downsample(im,mode):
    a=np.asarray(im).astype(np.float32)/255
    if mode=='albedo':
        rgb=a[...,:3];linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        small=np.stack([np.array(Image.fromarray(linear[...,i]).resize((2048,2048),Image.Resampling.LANCZOS)) for i in range(3)],-1)
        small=np.clip(small,0,1);rgb=np.where(small<=.0031308,small*12.92,1.055*small**(1/2.4)-.055)
        result=np.concatenate([rgb,np.ones((2048,2048,1),np.float32)],-1)
    elif mode=='normal':
        normal=a[...,:3]*2-1
        normal=np.stack([np.array(Image.fromarray(normal[...,i]).resize((2048,2048),Image.Resampling.BOX)) for i in range(3)],-1)
        normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-8)
        result=np.concatenate([normal*.5+.5,np.ones((2048,2048,1),np.float32)],-1)
    else:
        # Independent channels: alpha is smoothness, never colour transparency.
        result=np.stack([np.array(Image.fromarray(a[...,i]).resize((2048,2048),Image.Resampling.BOX)) for i in range(4)],-1)
    return Image.fromarray(np.uint8(np.clip(result*255+.5,0,255)))

def author():
    data=json.loads((OUT/'measured_geometry.json').read_text());triangles=data['triangles']
    layers=OUT/'layers';layers.mkdir(exist_ok=True)
    output=OUT/'maps_4K';output.mkdir(exist_ok=True);small=OUT/'maps_2K';small.mkdir(exist_ok=True)
    # Rejoin the bounds of triangles from one source polygon for stitching fields.
    bounds={};densities={}
    for t in triangles:
        key=(t['atlas'],t['object'],t['polygon']);p=np.array(t['position'])
        if key not in bounds:bounds[key]=[p.min(0),p.max(0)]
        else:bounds[key]=[np.minimum(bounds[key][0],p.min(0)),np.maximum(bounds[key][1],p.max(0))]
        uv=np.array(t['uv']);wa=np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))/2
        ua=abs(np.linalg.det(np.array([uv[1]-uv[0],uv[2]-uv[0]])))/2
        if wa>1e-12:densities.setdefault(t['component'],[]).append(SIZE*np.sqrt(ua/wa))
    density={k:float(np.median(v)) for k,v in densities.items()}
    for t in triangles:
        t['kind']=classify(t); t['face_bounds']=[v.tolist() for v in bounds[t['atlas'],t['object'],t['polygon']]]
    stats=[]
    for atlas in ('cab','engine'):
        active=[t for t in triangles if t['atlas']==atlas]
        sources={mode:np.array(Image.open(SOURCE/f'textures/5AT_{atlas}_{mode}.png').convert('RGBA')) for mode in ('albedo','metallic','normal')}
        authored={mode:a.copy() for mode,a in sources.items()}
        painted=np.zeros((SIZE,SIZE),bool);protected=np.zeros_like(painted)
        classes=np.zeros((SIZE,SIZE),np.uint8);kind_ids={k:i+1 for i,k in enumerate(PALETTE)}
        heightmap=np.full((SIZE,SIZE),32768,np.uint16)
        if atlas=='engine':
            # Exact coverage of all other engine faces blocks padding contamination.
            layout=json.loads((SOURCE/'renders/textured_current/paint_layout.json').read_text())['engine']
            occ=Image.new('L',(SIZE,SIZE));d=ImageDraw.Draw(occ)
            chosen={(t['object'],t['polygon']) for t in active}
            for row in layout:
                if (row['object'],row['polygon']) in chosen:continue
                d.polygon([(u*SIZE,(1-v)*SIZE) for u,v in row['uv']],fill=255)
            protected|=np.array(occ)>0
        for index,t in enumerate(active):
            sampled=pixels(t)
            if sampled is None:continue
            iy,ix,p=sampled;kind=t['kind']
            if kind=='protected':protected[iy,ix]=True;continue
            rho=max(30,density[t['component']])
            color,smooth,h=surface(p,kind,t,rho)
            uv=np.array(t['uv']);world=np.array(t['position']);n=np.array(t['normal'])
            deriv=np.linalg.solve(np.array([uv[1]-uv[0],uv[2]-uv[0]]),np.array([world[1]-world[0],world[2]-world[0]]))
            tangent=deriv[0]-n*np.dot(n,deriv[0]);tangent/=max(np.linalg.norm(tangent),1e-8)
            bitangent=np.cross(n,tangent);bitangent*=1 if np.dot(bitangent,deriv[1])>=0 else -1
            eps=max(.0003,1/rho*.4)
            du=(surface(p+tangent*eps,kind,t,rho,True)-surface(p-tangent*eps,kind,t,rho,True))/(2*eps)
            dv=(surface(p+bitangent*eps,kind,t,rho,True)-surface(p-bitangent*eps,kind,t,rho,True))/(2*eps)
            detail=np.stack([-du,-dv,np.ones_like(du)],-1);detail/=np.linalg.norm(detail,axis=-1,keepdims=True)
            baseline=sources['normal'][iy,ix,:3].astype(np.float32)/127.5-1
            baseline/=np.maximum(np.linalg.norm(baseline,axis=-1,keepdims=True),1e-7)
            tt=baseline+np.array([0,0,1]);uu=detail*np.array([-1,-1,1])
            nn=tt*np.sum(tt*uu,axis=-1,keepdims=True)/np.maximum(tt[:,2:3],1e-6)-uu
            nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-8)
            authored['albedo'][iy,ix,:3]=np.uint8(np.clip(color+.5,0,255));authored['albedo'][iy,ix,3]=255
            authored['metallic'][iy,ix]=np.stack([np.full_like(smooth,PALETTE[kind][1]*255),np.zeros_like(smooth),np.zeros_like(smooth),smooth*255],-1).clip(0,255).astype(np.uint8)
            authored['normal'][iy,ix,:3]=np.uint8(np.clip((nn*.5+.5)*255+.5,0,255));authored['normal'][iy,ix,3]=255
            painted[iy,ix]=True;classes[iy,ix]=kind_ids[kind]
            heightmap[iy,ix]=np.uint16(np.clip(32768+h*16000000,0,65535))
            if index%2000==0:print('Author',atlas,index,'/',len(active),flush=True)
        mask=uv_mask(active);mask.save(layers/f'{atlas}_coverage_4K.png')
        grown=pad_maps(list(authored.values()),painted,protected)
        Image.fromarray(grown.astype(np.uint8)*255).save(layers/f'{atlas}_edit_mask_4K.png')
        Image.fromarray(classes).save(layers/f'{atlas}_material_ids_4K.png')
        Image.fromarray(heightmap).save(layers/f'{atlas}_height_16bit.png')
        for kind in sorted(set(t['kind'] for t in active)-{'protected'}):
            cm=uv_mask(active,kind);cm.save(layers/f'{atlas}_{kind}_mask_4K.png')
            stats.append(dict(atlas=atlas,material=kind,texels=int(np.count_nonzero(classes==kind_ids[kind]))))
        for mode,array in authored.items():
            # Protect every non-target texel, including separately mapped calibration.
            assert np.array_equal(array[~grown],sources[mode][~grown])
            Image.fromarray(array).save(output/f'5AT_{atlas}_{mode}.png')
            if atlas=='cab':downsample(Image.fromarray(array),mode).save(small/f'5AT_{atlas}_{mode}.png')
        # Actual pixel crops, unscaled; atlas thumbnails are only an overview.
        previews=OUT/'previews';previews.mkdir(exist_ok=True)
        thumb=Image.fromarray(authored['albedo']);thumb.thumbnail((1024,1024));thumb.save(previews/f'{atlas}_atlas_overview.png')
        if atlas=='cab':
            for kind in ('fabric','carpet','resin','brass','steel'):
                yy,xx=np.nonzero(classes==kind_ids[kind]);
                if not len(xx):continue
                # Densest 256-pixel tile, rather than a centroid in empty UV space.
                bins=np.bincount((yy//256)*16+xx//256,minlength=256);tile=int(bins.argmax());cx=(tile%16)*256;cy=(tile//16)*256
                box=(cx,cy,cx+512,cy+512);box=(min(cx,SIZE-512),min(cy,SIZE-512),min(cx,SIZE-512)+512,min(cy,SIZE-512)+512)
                sheet=Image.new('RGB',(1024,550),(25,29,33));draw=ImageDraw.Draw(sheet)
                sheet.paste(Image.fromarray(sources['albedo']).crop(box).convert('RGB'),(0,38));sheet.paste(Image.fromarray(authored['albedo']).crop(box).convert('RGB'),(512,38))
                draw.text((8,10),f'SOURCE | {kind} | 1:1 crop {box}',fill='white');draw.text((520,10),'AUTHORED 4K | 1:1 pixels',fill='white')
                sheet.save(previews/f'{kind}_before_after_1to1.png')
    design=dict(seed=SEED,master_resolution=4096,optional_resolution=2048,palette=PALETTE,material_ids=kind_ids,
                fields='World-space material grain; finite-difference tangent relief; physically located joints, stitching and handling wear.',
                normal_encoding='RGB tangent-space, positive Y; imported NormalMap by Unity. Metallic R, smoothness A; G/B zero.',
                backhead='Measured rear-facing boiler plate only; engine atlas exterior pixels protected.',
                stats=stats,texel_density_by_component=density)
    (OUT/'design_and_measurements.json').write_text(json.dumps(design,indent=2))
    print('Native 4K maps, 2K cab maps and separated masks/height layers written.',flush=True)
    detail_assets()

def detail_assets():
    """Native 1024-pixel periodic microdetail; not enlarged atlas artwork."""
    n=1024;u=np.arange(n,dtype=np.float32)[None,:]/n;v=np.arange(n,dtype=np.float32)[:,None]/n
    rng=np.random.default_rng(SEED)
    raw=rng.normal(size=(n,n)).astype(np.float32)
    fy=np.fft.fftfreq(n)[:,None];fx=np.fft.fftfreq(n)[None,:]
    filtered=np.fft.ifft2(np.fft.fft2(raw)*np.exp(-(fx*fx+fy*fy)*190)).real.astype(np.float32)
    filtered/=filtered.std();filtered=np.clip(filtered,-2.6,2.6)/2.6
    carpet_tint=np.fft.ifft2(np.fft.fft2(raw)*np.exp(-(fx*fx+fy*fy)*6000)).real.astype(np.float32)
    carpet_tint/=carpet_tint.std();carpet_tint=np.clip(carpet_tint,-2.6,2.6)/2.6
    warp=np.sin(u*64*2*np.pi);weft=np.sin(v*64*2*np.pi)
    twill=np.sin((u-v)*32*2*np.pi)
    yarn=warp*.48+weft*.30+twill*.20
    tile=np.empty((n,n,4),np.uint8)
    tile[...,0]=np.uint8(np.clip(127.5+yarn*53,0,255))
    tile[...,1]=np.uint8(np.clip(127.5+filtered*62,0,255))
    tile[...,2]=np.uint8(np.clip(127.5+yarn*25+filtered*10,0,255))
    tile[...,3]=np.uint8(np.clip(127.5+carpet_tint*80,0,255))
    Image.fromarray(tile).save(OUT/'maps_4K/5AT_cab_microdetail.png')
    for size in (4096,2048):
        fabric=Image.open(OUT/'layers/cab_fabric_mask_4K.png')
        carpet=Image.open(OUT/'layers/cab_carpet_mask_4K.png')
        if size==2048:
            fabric=fabric.resize((size,size),Image.Resampling.BOX);carpet=carpet.resize((size,size),Image.Resampling.BOX)
        mask=Image.merge('RGBA',(fabric,carpet,Image.new('L',(size,size)),Image.new('L',(size,size),255)))
        mask.save(OUT/('maps_4K' if size==4096 else 'maps_2K')/'5AT_cab_detail_mask.png')
    (OUT/'layers/microdetail_encoding.json').write_text(json.dumps(dict(resolution=1024,tile_metres=.16,
        channels=dict(R='fabric height',G='carpet height',B='fabric tint modulation',A='carpet tint modulation'),
        detail_mask=dict(R='fabric',G='carpet',B='unused',A='opaque'),
        notes='Linear data, repeat wrap, mipmaps. Model-space projection in metre coordinates stays attached as the train moves. Native 2.5 mm yarns; atlas colour and wear remain UV aligned. Carpet overlay deferred per James.'),indent=2))
    Image.fromarray(tile).resize((512,512),Image.Resampling.BOX).save(OUT/'previews/microdetail_channels_overview.png')

def verify():
    checks=[];outputs={}
    def check(ok,label):
        checks.append(dict(passed=bool(ok),check=label))
        if not ok: print('FAIL',label,flush=True)
    zip_path=ROOT/'PROTO_5AT_Paint_Kit_UV1.zip'
    with zipfile.ZipFile(zip_path) as archive:
        for atlas,folder in (('cab','Cab/cab'),('engine','Exterior/engine')):
            for mode in ('albedo','metallic','normal'):
                member=f'Paint Kit/{folder}/5AT_{atlas}_{mode}_4K.png'
                check(hashlib.sha256(archive.read(member)).hexdigest()==sha(SOURCE/f'textures/5AT_{atlas}_{mode}.png'),f'{atlas} {mode} snapshot matches supplied kit')
    measurements=json.loads((OUT/'measured_geometry.json').read_text())
    check(measurements['source_sha256']==sha(SOURCE/'renders/textured_current/5AT_running_gear.blend'),'Measured mesh matches preserved locked source')
    for atlas in ('cab','engine'):
        mask=np.array(Image.open(OUT/f'layers/{atlas}_edit_mask_4K.png'))>0
        for mode in ('albedo','metallic','normal'):
            path=OUT/f'maps_4K/5AT_{atlas}_{mode}.png';im=Image.open(path);a=np.array(im)
            original=np.array(Image.open(SOURCE/f'textures/5AT_{atlas}_{mode}.png').convert('RGBA'))
            check(im.size==(4096,4096) and im.mode=='RGBA',f'{atlas} {mode} 4K RGBA')
            check(np.array_equal(a[~mask],original[~mask]),f'{atlas} {mode} all pixels outside measured edit mask unchanged')
            if mode=='metallic':
                check(np.all(a[mask,1:3]==0),f'{atlas} metallic G/B unused and zero')
                check(np.ptp(a[mask,3])>(60 if atlas=='cab' else 0),f'{atlas} authored smoothness data in alpha')
            if mode=='albedo':check(np.all(a[mask,3]==255),f'{atlas} painted surfaces opaque')
            if mode=='normal':
                n=a[mask,:3].astype(np.float32)/127.5-1;length=np.linalg.norm(n,axis=-1)
                check(np.all((length>.988)&(length<1.012)),f'{atlas} authored normals normalized within 8-bit quantization')
                check(np.all(n[:,2]>0),f'{atlas} tangent normals face outward')
            outputs[str(path.relative_to(ROOT))]=dict(sha256=sha(path),changed_pixels=int(np.count_nonzero(np.any(a!=original,axis=-1))))
    for mode in ('albedo','metallic','normal'):
        path=OUT/f'maps_2K/5AT_cab_{mode}.png';im=Image.open(path)
        check(im.size==(2048,2048) and im.mode=='RGBA',mode+' optional 2K RGBA')
        outputs[str(path.relative_to(ROOT))]=dict(sha256=sha(path))
    masks=[]
    for path in sorted((OUT/'layers').glob('*_mask_4K.png')):
        a=np.array(Image.open(path));levels=int(np.unique(a).size)
        masks.append(dict(name=path.name,distinct_coverage_levels=levels))
        if 'edit_mask' not in path.name:check(levels>2,path.name+' independently supersampled vector boundary')
    design=json.loads((OUT/'design_and_measurements.json').read_text())
    check(sum(t.get('backhead',False) for t in measurements['triangles'])==84,'Exactly 84 measured backhead triangles; no exterior repaint')
    check(all(classify(t)=='polymer' for t in measurements['triangles'] if t['material']=='wood'),'All mapped wood replaced by polymer')
    check(any(s['material']=='carpet' and s['texels']>100000 for s in design['stats']),'Measured floor has full-resolution carpet detail')
    detail=Image.open(OUT/'maps_4K/5AT_cab_microdetail.png');check(detail.size==(1024,1024),'Microdetail is a native 1024-pixel tile')
    for size,folder in ((4096,'maps_4K'),(2048,'maps_2K')):
        path=OUT/f'{folder}/5AT_cab_detail_mask.png';mask=Image.open(path)
        check(mask.size==(size,size),str(size)+' detail mask preserves atlas coordinates')
        outputs[str(path.relative_to(ROOT))]=dict(sha256=sha(path))
    outputs[str((OUT/'maps_4K/5AT_cab_microdetail.png').relative_to(ROOT))]=dict(sha256=sha(OUT/'maps_4K/5AT_cab_microdetail.png'))
    result=dict(checks=checks,failures=sum(not c['passed'] for c in checks),outputs=outputs,masks=masks,
                game_validation='Pending; numeric and offline visual checks do not prove in-game acceptance.')
    (OUT/'texture_validation.json').write_text(json.dumps(result,indent=2))
    print(len(checks),'texture checks;',result['failures'],'failures',flush=True)
    if result['failures']:raise SystemExit(1)

def integrate():
    verify()
    # Protect the source code that is also affected by the material integration.
    manifest=json.loads((OUT/'source_hashes.json').read_text())
    for rel in ('unity_src/Editor/Proto5ATBuild.cs',):
        if rel not in manifest:
            p=ROOT/rel;manifest[rel]=sha(p);dest=SOURCE/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    (OUT/'source_hashes.json').write_text(json.dumps(manifest,indent=2))
    for atlas in ('cab','engine'):
        for mode in ('albedo','metallic','normal'):
            filename=f'5AT_{atlas}_{mode}.png'
            path=OUT/'maps_4K'/filename
            shutil.copy2(path,ROOT/'textures'/filename)
            shutil.copy2(path,ROOT/'PROTO 5AT/Assets/5AT/Textures'/filename)
    for mode in ('albedo','metallic','normal'):
        shutil.copy2(OUT/f'maps_2K/5AT_cab_{mode}.png',ROOT/f'PROTO 5AT/Assets/5AT/Textures/5AT_cab_{mode}_2K.png')
    for filename in ('5AT_cab_microdetail.png','5AT_cab_detail_mask.png'):
        shutil.copy2(OUT/'maps_4K'/filename,ROOT/'textures'/filename)
        shutil.copy2(OUT/'maps_4K'/filename,ROOT/'PROTO 5AT/Assets/5AT/Textures'/filename)
    shutil.copy2(OUT/'maps_2K/5AT_cab_detail_mask.png',ROOT/'PROTO 5AT/Assets/5AT/Textures/5AT_cab_detail_mask_2K.png')
    print('Verified maps integrated into source and Unity textures; optional 2K maps remain separate.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['preserve','author','verify','integrate'])
    args=parser.parse_args()
    if args.command=='preserve': preserve()
    elif args.command=='author': author()
    elif args.command=='verify': verify()
    elif args.command=='integrate': integrate()
