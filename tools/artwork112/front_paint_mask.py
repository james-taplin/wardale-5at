"""Raster a compact front repaint mask from the actual native LOD0 snapshot.

Native-size2K/4K coverage,4x4 subpixel taps, no upscaled mask. Existing UVs
are untouched. Atlas padding grows only into unused texels, never neighbours.
"""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
R=Path(__file__).resolve().parents[2];P=R/'reference/cp115_front_paint';P.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'tools/uv2'));from uv2lib import _Reader

def read_rows():
 r=_Reader((R/'reference/cp114_front/paint-kit.bin').read_bytes());assert r.string()=='5ATPAINT114';rows=[]
 for _ in range(r.i32()):
  name=r.string();atlas=r.string();count=r.i32();data=r.arr('<f4',count*8).reshape(count,8);faces=r.arr('<i4',r.i32()).reshape(-1,3);rows.append(dict(name=name,atlas=atlas,v=data[:,:3],n=data[:,3:6],uv=data[:,6:8],tri=faces))
 assert r.o==len(r.d);return rows

def main():
 rows=read_rows();regions=np.load(R/'reference/cp112_part2/-5013787014341487435-front-param.npz')['region'];reports=[]
 for size in [2048,4096]:
  covered=Image.new('1',(size,size));draw=ImageDraw.Draw(covered);legacy=Image.new('1',(size,size));legacy_draw=ImageDraw.Draw(legacy);new_conservative=Image.new('1',(size,size));new_draw=ImageDraw.Draw(new_conservative);samples=np.zeros((size,size),np.uint16);geometry=np.zeros_like(samples);new_samples=np.zeros_like(samples);selected=0
  for row in rows:
   if row['atlas']!='engine':continue
   uv=row['uv']*size;uv[:,1]=size-uv[:,1]
   for f in row['tri']:
    points=[tuple(p)for p in uv[f]];draw.polygon(points,fill=1)
    if 'Artwork106_front_shell_LOD0'not in row['name']:legacy_draw.polygon(points,fill=1)
   isnew='Artwork106_front_shell_LOD0'in row['name'];isold='/fairing_valance/'in row['name']
   if not(isnew or isold):continue
   if isnew:assert len(row['tri'])==len(regions)
   for index,f in enumerate(row['tri']):
    points=row['v'][f];normal=np.cross(points[1]-points[0],points[2]-points[0]);center=points.mean(0)
    # The complete new front is yellow, including cutout returns. Boolean
    # fragments at the shoulder can share the cavity chart; excluding that
    # chart leaves blue slivers on otherwise continuous exterior panels.
    if isnew:new_draw.polygon([tuple(p)for p in uv[f]],fill=1)
    if isold and not(normal[2]>.1*np.linalg.norm(normal)or normal[0]*center[0]>.1*np.linalg.norm(normal)or normal[1]>.5*np.linalg.norm(normal)):continue
    if points[:,2].max()<5.88 or points[:,1].max()<.72:continue
    q=uv[f].astype('f8');m=np.stack([q[1]-q[0],q[2]-q[0]],axis=1)
    if abs(np.linalg.det(m))<1e-10:continue
    lo=np.maximum(np.floor(q.min(0)).astype(int),0);hi=np.minimum(np.ceil(q.max(0)).astype(int),size)
    if (hi<=lo).any():continue
    xx,yy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1]));view=samples[lo[1]:hi[1],lo[0]:hi[0]];inverse=np.linalg.inv(m)
    for iy,dy in enumerate([.125,.375,.625,.875]):
     for ix,dx in enumerate([.125,.375,.625,.875]):
      ab=np.stack([xx+dx-q[0,0],yy+dy-q[0,1]],-1)@inverse.T;w=np.concatenate([1-ab.sum(-1,keepdims=True),ab],-1);valid=w.min(-1)>=-1e-8;world=w@points
      geometry[lo[1]:hi[1],lo[0]:hi[0]]|=np.where(valid,1<<(iy*4+ix),0).astype('u2');valid&=(world[...,2]>=5.9)&(world[...,1]>=.74);bits=np.where(valid,1<<(iy*4+ix),0).astype('u2');view|=bits
      if isnew:new_samples[lo[1]:hi[1],lo[0]:hi[0]]|=bits
    selected+=1
  lut=np.array([int(i).bit_count()for i in range(256)],dtype='u1');coverage=lut[samples&255]+lut[samples>>8];denom=lut[geometry&255]+lut[geometry>>8];normalised=np.divide(coverage,denom,out=np.zeros(coverage.shape,dtype='f4'),where=denom>0);core=np.maximum(np.round(normalised*255).astype('u1'),np.asarray(new_conservative).astype('u1')*255);image=Image.fromarray(core);padding=4 if size==2048 else 8;grown=np.asarray(image.filter(ImageFilter.MaxFilter(padding*2+1)));protected=np.asarray(legacy)&(normalised==0);result=np.where(protected,core,grown).astype('u1');Image.fromarray(result).save(P/('front_mask_'+str(size)+'.png'))
  report=dict(size=size,triangles=selected,covered_pixels=int((result>0).sum()),full_pixels=int((result==255).sum()),fractional_pixels=int(((result>0)&(result<255)).sum()),padding_pixels=padding,native_size_raster=True);reports.append(report);print(json.dumps(report),flush=True)
  image=Image.fromarray(np.asarray(new_conservative).astype('u1')*255);grown=np.asarray(image.filter(ImageFilter.MaxFilter(padding*2+1)));result=np.where(protected,np.asarray(image),grown).astype('u1');Image.fromarray(result).save(P/('front_new_surface_'+str(size)+'.png'))
 (P/'mask-report.json').write_text(json.dumps(reports,indent=2)+'\n')
if __name__=='__main__':main()
