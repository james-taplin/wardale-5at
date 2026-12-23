"""Current exported LOD0 UV templates, density evidence and paint-only OBJ.

Creates a separate draft kit; never replaces the locked Layout2 kit. Templates
are rasterised independently at2K/4K, not resized. Existing UVs stay exact.
"""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/artwork112'))
from front_paint_mask import read_rows

def main():
 out=R/'Paint Kit Artwork Part2';out.mkdir(exist_ok=True)
 rows=read_rows();reports=[]
 for atlas in ['engine','cab','tender']:
  subset=[r for r in rows if r['atlas']==atlas]
  lines=['# Actual exported LOD0 paint geometry; coordinates in metres','mtllib '+atlas+'.mtl','usemtl '+atlas];index=1;parts=[];density=[];degenerate=failed=0
  for row in subset:
   v,uv,tri=row['v'],row['uv'],row['tri'];assert np.isfinite(v).all()and np.isfinite(uv).all()
   area=np.linalg.norm(np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1)/2
   q=uv[tri];du=q[:,1]-q[:,0];dv=q[:,2]-q[:,0];ua=abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0])/2
   valid=area>1e-12;degenerate+=int((~valid).sum());failed+=int((valid&(ua<1e-14)).sum());density.extend(np.sqrt(ua[valid]/area[valid])*4096)
   bad=valid&(ua<1e-14)
   parts.append(dict(name=row['name'],triangles=len(tri),area_m2=float(area.sum()),collapsed_nondegenerate_triangles=int(bad.sum()),collapsed_area_m2=float(area[bad].sum()),density_4K_median=float(np.median(np.sqrt(ua[valid]/area[valid])*4096))if valid.any()else 0))
   lines.append('o '+row['name'].replace(' ','_').replace('/','_'))
   lines.extend('v %.8g %.8g %.8g'%tuple(x)for x in v);lines.extend('vt %.8g %.8g'%tuple(x)for x in uv)
   lines.extend('f '+' '.join('%d/%d'%(index+int(i),index+int(i))for i in t)for t in tri);index+=len(v)
  (out/(atlas+'.obj')).write_text('\n'.join(lines)+'\n')
  (out/(atlas+'.mtl')).write_text('newmtl '+atlas+'\nKd 1 1 1\n# Assign your native-size paint map in your painting application\n')
  occupancy={}
  for size in [2048,4096]:
   image=Image.new('RGBA',(size,size));draw=ImageDraw.Draw(image);coverage=Image.new('1',(size,size));cd=ImageDraw.Draw(coverage)
   for row in subset:
    colour=tuple(80+int(x)%160 for x in hashlib.sha256(row['name'].encode()).digest()[:3])+(210,)
    coords=row['uv']*size;coords[:,1]=size-coords[:,1]
    for t in row['tri']:
     p=[tuple(x)for x in coords[t]];draw.line(p+[p[0]],fill=colour,width=1);cd.polygon(p,fill=1)
   folder=out/(str(size)+'px');folder.mkdir(exist_ok=True);image.save(folder/(atlas+'_UV_overlay.png'));Image.new('RGBA',(size,size),(255,255,255,255)).save(folder/(atlas+'_blank.png'));occupancy[str(size)]=float(np.asarray(coverage).mean())
  reports.append(dict(atlas=atlas,parts=parts,triangles=sum(len(r['tri'])for r in subset),degenerate_geometry_triangles=degenerate,collapsed_nondegenerate_UV_triangles=failed,density_4K_px_per_m_percentiles=np.percentile(density,[0,5,50,95,100]).tolist(),occupied_fraction=occupancy))
 source=R/'build_out/artwork122_dark_reflectors/Wardale 5AT/ccl_bundle'
 (out/'coverage-and-density.json').write_text(json.dumps(dict(source_bundle_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),snapshot='reference/cp114_front/paint-kit.bin',scope='paint atlases only; authored glass/steel reflectors use separate materials and are excluded',intentional_overlap='Existing Layout2 mirrored/shared UVs preserved; casing paint shares corresponding boiler footprint. Independent left/right casing artwork is not supported.',reports=reports),indent=2)+'\n')
 (out/'START HERE.txt').write_text('''DRAFT PART2 PAINT KIT - CURRENT EXPORTED LOD0 GEOMETRY

Engine exterior, cab interior and tender have separate templates and OBJ files.
2048px and4096px overlays are independently rasterised from the same UVs.
Blank maps are native resolution painting canvases, not finished liveries.
Do not resize existing2K maps and describe them as new4K detail.

Existing Layout2 surface UVs remain locked. New front and casing surfaces reuse
the existing body paint material and supporting atlas charts. Casings share
boiler paint and cannot carry independently placed left/right lettering.
No new AO is included; previous AO remains in the staged vehicle for testing.

coverage-and-density.json identifies parts, actual chart occupancy and density.
It distinguishes degenerate geometry from failed UV charts. Numerical results
do not prove visual quality, mip behaviour or unrestricted overlap safety.
Thin old front seams and complete paint/LOD/light-state acceptance remain
open. This draft kit is not a final Nexus release or a substitute for testing
the actual exported vehicle with replacement textures and Skin Manager.
''')
 print(json.dumps(dict(kit=str(out),atlases=[dict(atlas=r['atlas'],parts=len(r['parts']),collapsed=r['collapsed_nondegenerate_UV_triangles'],occupancy=r['occupied_fraction'])for r in reports])),flush=True)

if __name__=='__main__':main()
