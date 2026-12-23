"""Front-only UV seams, correct paint regions and independent dark inner well.

Geometry positions are retained; seam vertices interpolate original attributes.
Old UV/AO prefix and unrelated objects are protected. No new shader/runtime.
"""
from pathlib import Path
import sys,json,copy,hashlib,shutil,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools/artwork112'),str(R/'tools/artwork124')]
from paint_export import extract
from mesh_tools import *
import UnityPy

SEAM=6.100;FRONT=6.754
FRONT_IDS=[-5013787014341487435,3359462976904222666,-5489603431736333554]

def clip(poly,axis,value,positive):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=(a['p'][axis]-value)*(1 if positive else-1);db=(b['p'][axis]-value)*(1 if positive else-1);ia=da>=-1e-9;ib=db>=-1e-9
  if ia:result.append(a)
  if ia!=ib:
   t=da/(da-db);result.append(dict(p=a['p']+(b['p']-a['p'])*t,w=a['w']+(b['w']-a['w'])*t))
 return result

def inside_well(points,normal):
 # Actual Boolean cutter planes; a generic 'cavity' tag also includes outside
 # fragments and must never be used as a surface/material classifier.
 x,y,z=points.T;hw=.39+(y-1.57)*(.24/.45);inside=(y>=1.57-.0002)&(y<=2.02+.0002)&(abs(x)<=hw+.0002)&(z>=6.12-.0002)
 if not inside.all():return False
 planes=[(y-1.57,[0,1,0]),(y-2.02,[0,-1,0]),(x-hw,[-1,.24/.45,0]),(x+hw,[1,.24/.45,0]),(z-6.12,[0,0,1])]
 return any(np.max(abs(d))<.00025 and np.dot(normal,np.asarray(n)/np.linalg.norm(n))>.5 for d,n in planes)

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=R/'build_out/artwork122_dark_reflectors/Wardale 5AT/ccl_bundle');p.add_argument('--out',default='artwork124_front_uv_pilot_v3');args=p.parse_args();source=args.source;out=R/'build_out'/args.out;assert not out.exists();assert hashlib.sha256(source.read_bytes()).hexdigest()=='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b'
 E,O,T,tr,W,filters,extract_mesh=extract(source);before={i:o.get_raw_data()for i,o in O.items()};changed=set();added=[];reports=[]
 def save(i,t):O[i].save_typetree(t);changed.add(i)
 # Existing native-compatible constant-painted-metal material, separate from
 # engine atlas/theme replacements. Original AO textures are not rebaked.
 template=next(i for i,o in O.items()if o.type.name=='Material'and T(i).get('m_Name')=='cast_iron');grey=copy.deepcopy(T(template));grey['m_Name']='5AT124 inner well dark grey';props=grey['m_SavedProperties'];props['m_Colors']=[(k,dict(r=.065,g=.075,b=.085,a=1))if k=='_Color'else(k,v)for k,v in props['m_Colors']];props['m_Floats']=[(k,.15 if k=='_Metallic'else .23 if k=='_Glossiness'else v)for k,v in props['m_Floats']];grey_id=add_object(O,template,'well material',grey);added.append(grey_id)
 donors=np.load(R/'reference/cp112_part2/fairing-donor.npz');dv=donors['vertices'];dt=donors['triangles'];parent=np.arange(len(dv))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return int(i)
 for f in dt:
  for i,j in zip(f,f[1:]):
   i,j=root(int(i)),root(int(j))
   if i!=j:parent[max(i,j)]=min(i,j)
 labels=np.array([root(i)for i in range(len(dv))]);charts={}
 for name,g in [('yellow',8938),('blue',8800)]:
  uv=donors['uv0'][labels==g,:2];charts[name]=(uv.min(0)+1.5/2048,uv.max(0)-1.5/2048)
 # Front native exact support samples define the developed longitudinal curve.
 a,_=read_mesh(O[FRONT_IDS[0]]);frontgo=next(g for g,(_,m)in filters.items()if m==FRONT_IDS[0]);matrix=W(tr[frontgo]);v=a[0]@matrix[:3,:3].T+matrix[:3,3];zs,counts=np.unique(np.round(v[:,2],6),return_counts=True);zs=zs[counts>=125];tops=np.array([v[abs(v[:,2]-z)<.000002,1].max()for z in zs]);valid=zs>=5.9-1e-5;zs=zs[valid];tops=tops[valid];distance=np.r_[0,np.cumsum(np.sqrt(np.diff(zs)**2+np.diff(tops)**2))];Dmax=float(np.interp(SEAM,zs,distance));Dfront=float(distance[-1]);Hmax=1.45+Dfront-Dmax
 def uv_for(points,colour):
  lo,hi=charts[colour];x,y,z=points.T;top=np.interp(z,zs,tops);along=np.interp(z,zs,distance);virtual_y=1.45+Dfront-along+(y-top);xdev=x+np.sign(x)*(1-np.exp(-np.maximum(FRONT-z,0)/.12))*np.maximum(top-y,0)
  if colour=='blue':
   # Blue new deck uses a valid continuous planar/developed chart, not the
   # former yellow-recoloured footprint. No legacy UVs behind the seam move.
   vertical=(virtual_y-.42)/max(1.45+Dfront-distance[0]-.42+.005,.1)
  else:vertical=(virtual_y-.74)/max(Hmax-.74,.1)
  result=np.c_[lo[0]+(1-(xdev+2.55)/5.10)*(hi[0]-lo[0]),lo[1]+vertical*(hi[1]-lo[1])]
  assert (result>=lo-1e-6).all()and(result<=hi+1e-6).all(),('Front chart overflow',colour,result.min(0),result.max(0),lo,hi)
  return result
 targets=[]
 for mid in FRONT_IDS:targets.append((mid,True))
 # Old lower front geometry is retained physically, including its apron/lip.
 # Only front-facing/side skin above existing yellow-panel baseline is painted.
 for go,(fid,mid)in filters.items():
  name=T(go).get('m_Name','');parent_tr=T(tr[go]).get('m_Father',{}).get('m_PathID');pn=T(T(parent_tr)['m_GameObject']['m_PathID']).get('m_Name','')if parent_tr else''
  if pn=='fairing_valance'and(name.startswith('native_state_slot_0_')or name in ['Visual LOD1','Visual LOD2']):targets.append((mid,False))
 targets=list(dict.fromkeys(targets));assert len(targets)==6,targets
 for mid,isnew in targets:
  go=next(g for g,(_,m)in filters.items()if m==mid);matrix=W(tr[go]);a,parts=read_mesh(O[mid]);original={k:x.copy()for k,x in a.items()};world=a[0]@matrix[:3,:3].T+matrix[:3,3];output=[[],[]];more={k:[]for k in a};n0=len(world);affected=grey_count=split_count=0;micro_count=0;micro_area=0.
  for f in np.concatenate(parts):
   points=world[f];normal=np.cross(points[1]-points[0],points[2]-points[0]);area=np.linalg.norm(normal)
   if area<1e-14:output[0].append(f);continue
   normal/=area;well=inside_well(points,normal)
   step_zone=(points[:,2].min()>5.94 and points[:,2].max()<6.27 and points[:,1].min()>1.24 and points[:,1].max()<1.50 and abs(points[:,0]).min()>1.009)
   if step_zone and (abs(points[:,0]).max()<1.076 or abs(normal[0])<.5):well=True
   lower_step=(points[:,2].min()>6.10 and points[:,2].max()<6.42 and points[:,1].min()>.85 and points[:,1].max()<1.06 and abs(points[:,0]).min()>1.009)
   if lower_step and(abs(points[:,0]).max()<1.076 or abs(normal[0])<.5):well=True
   skin=(points[:,2].max()>=5.8999 and points[:,1].max()>=.7399 and (abs(normal[0])>.4 or normal[2]>.2 or normal[1]>.4))
   selected=isnew or well or skin
   if not selected:output[0].append(f);continue
   if isnew and not well and (np.max(abs(points[:,1]-1.2))<.0002 or np.max(abs(points[:,2]-5.9))<.0002):well=True
   polys=[([dict(p=p,w=np.eye(3)[j])for j,p in enumerate(points)],None)]
   if not well:
    base=polys[0][0];behind=clip(base,2,SEAM,False);front=clip(base,2,SEAM,True);polys=[(behind,'blue')]
    if isnew:polys.append((front,'yellow'))
    elif front:polys += [(clip(front,1,.740,False),'blue'),(clip(front,1,.740,True),'yellow')]
    split_count+=int(points[:,2].min()<SEAM<points[:,2].max())+int(not isnew and points[:,1].min()<.74<points[:,1].max())
   for poly,colour in polys:
    if len(poly)<3:continue
    for j in range(1,len(poly)-1):
     tri=[poly[0],poly[j],poly[j+1]];pnts=np.asarray([p['p']for p in tri]);weights=np.asarray([p['w']for p in tri]);ar=np.linalg.norm(np.cross(pnts[1]-pnts[0],pnts[2]-pnts[0]))
     if ar<1e-13:continue
     values={k:weights@value[f]for k,value in original.items()};slot=1 if well else 0
     if well:
      axis=np.argmax(abs(normal));axes=[k for k in range(3)if k!=axis];values[4][:,:2]=pnts[:,axes]
     elif isnew or colour=='yellow'or pnts[:,2].min()>=SEAM-1e-7:
      values[4][:,:2]=uv_for(pnts,colour)
      q=values[4][:,:2].astype('f4').astype('f8');duv=q[1]-q[0];dvv=q[2]-q[0]
      if abs(duv[0]*dvv[1]-duv[1]*dvv[0])<1e-14 and ar<2e-7:
       # Positive-area Boolean dust below a pixel at every intended scale:
       # local neutral-paint footprint, no AO chart or geometry change.
       c=q.mean(0);eps=.125/4096;values[4][:,:2]=c+np.array([[0,eps],[-eps,-eps],[eps,-eps]]);micro_count+=1;micro_area+=ar/2
     if not well:
      q=values[4][:,:2].astype('f4').astype('f8');duv=q[1]-q[0];dvv=q[2]-q[0]
      if abs(duv[0]*dvv[1]-duv[1]*dvv[0])<1e-14 and ar<2e-7:
       lo,hi=charts[colour];eps=.125/4096;c=np.clip(q.mean(0),lo+eps,hi-eps);values[4][:,:2]=c+np.array([[0,eps],[-eps,-eps],[eps,-eps]]);micro_count+=1;micro_area+=ar/2
     start=n0+len(more[0]);output[slot].append([start,start+1,start+2]);grey_count+=int(well)
     for k in more:more[k].extend(values[k])
     affected+=1
  for k in a:a[k]=np.concatenate([a[k],np.asarray(more[k],dtype='f4')])
  output=[np.asarray(f,dtype='i4').reshape(-1,3)for f in output]
  # Repair tangent frames for the new projection; preserve old unused prefix
  # normals/AO attributes and all unaffected legacy UV samples exactly.
  tangents(a,output)
  for k in original:
   a[k][:n0]=original[k]
   assert np.array_equal(a[k][:n0],original[k]),(mid,k)
  assert len(output[1])>0
  write_mesh(O[mid],a,output);changed.add(mid)
  rid=next(i for i,o in O.items()if o.type.name=='MeshRenderer'and T(i)['m_GameObject']['m_PathID']==go);rt=copy.deepcopy(T(rid));rt['m_Materials']=rt['m_Materials'][:1]+[ref(grey_id)];save(rid,rt)
  uv=a[4][output[0]];pa=a[0][output[0]];e=uv[:,1]-uv[:,0];f=uv[:,2]-uv[:,0];ua=abs(e[:,0]*f[:,1]-e[:,1]*f[:,0]);aa=np.linalg.norm(np.cross(pa[:,1]-pa[:,0],pa[:,2]-pa[:,0]),axis=1);bad=(ua<1e-14)&(aa>1e-12);newbad=bad&(output[0].min(1)>=n0)
  if newbad.any():
   print(json.dumps(dict(bad_mesh=mid,faces=[dict(area=float(aa[k]/2),points=pa[k].tolist(),uv=uv[k].tolist())for k in np.where(newbad)[0][:10]])),flush=True)
  assert not newbad.any(),('Collapsed new paint faces',mid,int(newbad.sum()))
  reports.append(dict(mesh=mid,new_shell=isnew,original_vertices=n0,vertices=len(a[0]),paint_triangles=len(output[0]),grey_triangles=grey_count,split_source_faces=split_count,affected_triangles=affected,subpixel_neutral_triangles=micro_count,subpixel_area_m2=micro_area))
 ab=next(i for i,o in O.items()if o.type.name=='AssetBundle');bt=copy.deepcopy(T(ab));bt['m_PreloadTable'] += [ref(i)for i in added];bt['m_Container'][0][1]['preloadSize']=len(bt['m_PreloadTable']);save(ab,bt)
 package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 V=UnityPy.load(str(file));VO={i.path_id:i for i in V.objects};assert all(VO[i].get_raw_data()==raw for i,raw in before.items()if i not in changed)
 receipt=dict(status='front_regions_staged_requires_texture_repair_and_native_review',sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc(V),changed_ids=sorted(changed),added_ids=added,colour_seam_world_z=SEAM,blue_apron_retained=True,grey_well_material=grey_id,original_AO_textures_exact=True,all_other_objects_exact=True,rows=reports)
 (out/'front-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
