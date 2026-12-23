"""Analytic handwheel rim refinement on existing per-triangle UV charts.

Original spoke/hub triangle attribute records are retained exactly. Only the
separate toroidal rim component is replaced. No chart packing or unwrap.
"""
import numpy as np, math

def rim_component(attrs,parts):
 v=attrs[0];rad=np.linalg.norm(v[:,[0,2]],axis=1);radius=rad.max();weld={};rem=[]
 for p in v:
  key=tuple(np.round(p,6));rem.append(weld.setdefault(key,len(weld)))
 parent=list(range(len(weld)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 eligible=[]
 for slot,part in enumerate(parts):
  for at,face in enumerate(part):
   if (rad[face]>.8*radius).all():
    ids=[find(rem[int(k)])for k in face]
    for j in ids[1:]:parent[j]=ids[0]
    eligible.append((slot,at,face))
 groups={}
 for slot,at,face in eligible:groups.setdefault(find(rem[int(face[0])]),[]).append((slot,at,face))
 choices=[]
 for group in groups.values():
  ids=np.unique(np.concatenate([x[2]for x in group]));a=np.sort(np.unique(np.round(np.arctan2(v[ids,2],v[ids,0]),4)))
  if len(a)>=6 and np.diff(np.r_[a,a[0]+2*math.pi]).max()<1.6:
   choices.append((len(group),group,ids))
 if not choices:raise ValueError('No isolated full circular rim component')
 _,faces,ids=max(choices,key=lambda q:q[0]);return faces,ids

def refine(attrs,parts):
 axis=int(np.argmin(np.ptp(attrs[0],axis=0)));plane=[k for k in range(3)if k!=axis];perm=[plane[0],axis,plane[1]];inv=np.argsort(perm)
 canonical={k:a.copy()for k,a in attrs.items()}
 for k in [0,1]:canonical[k]=canonical[k][:,perm]
 if 2 in canonical:canonical[2][:,:3]=canonical[2][:,:3][:,perm]
 result,outparts,proof=_refine(canonical,parts)
 for k in [0,1]:result[k]=result[k][:,inv]
 if 2 in result:result[2][:,:3]=result[2][:,:3][:,inv]
 if np.linalg.det(np.eye(3)[perm])<0:
  for part in outparts:
   use=(part>=len(attrs[0])).all(1);part[use]=part[use][:,[0,2,1]]
 proof['axis']=axis
 assert all(np.array_equal(result[k][:len(attrs[k])],attrs[k])for k in attrs)
 return result,outparts,proof

def _refine(attrs,parts):
 faces,ids=rim_component(attrs,parts);v=attrs[0];rad=np.linalg.norm(v[ids][:,[0,2]],axis=1)
 major=(rad.max()+rad.min())/2;rx=(rad.max()-rad.min())/2;yc=(v[ids,1].max()+v[ids,1].min())/2;ry=(v[ids,1].max()-v[ids,1].min())/2
 assert rx>1e-4 and ry>1e-4 and rx<major*.3
 removed={(slot,at)for slot,at,_ in faces};outparts=[[face.tolist()for at,face in enumerate(part)if(slot,at)not in removed]for slot,part in enumerate(parts)]
 out={k:list(a)for k,a in attrs.items()};N=4
 for slot,at,face in faces:
  base={k:a[face]for k,a in attrs.items()};p=base[0];rr=np.linalg.norm(p[:,[0,2]],axis=1)
  param=np.column_stack((np.arctan2(p[:,2],p[:,0]),np.arctan2((p[:,1]-yc)/ry,(rr-major)/rx)))
  param[1:]=param[0]+(param[1:]-param[0]+math.pi)%(2*math.pi)-math.pi
  grid={}
  for i in range(N+1):
   for j in range(N-i+1):
    w=np.array([1-(i+j)/N,i/N,j/N]);theta,phi=w@param;r=major+rx*math.cos(phi);pos=np.array([r*math.cos(theta),yc+ry*math.sin(phi),r*math.sin(theta)])
    normal=np.array([math.cos(phi)/rx*math.cos(theta),math.sin(phi)/ry,math.cos(phi)/rx*math.sin(theta)]);normal/=np.linalg.norm(normal)
    row={k:w@a for k,a in base.items()};row[0]=pos;row[1]=normal
    if 2 in row:
     tangent=row[2][:3]-normal*np.dot(row[2][:3],normal);length=np.linalg.norm(tangent)
     if length<1e-8:tangent=np.array([-math.sin(theta),0,math.cos(theta)]);length=1.
     row[2]=np.r_[tangent/length,base[2][int(np.argmax(w)),3]]
    index=len(out[0]);grid[i,j]=index
    for k in out:out[k].append(row[k])
  def emit(a,b,c):
   tri=[grid[a],grid[b],grid[c]];pp=np.array([out[0][x]for x in tri]);nn=np.array([out[1][x]for x in tri]).mean(0)
   if np.dot(np.cross(pp[1]-pp[0],pp[2]-pp[0]),nn)<0:tri[1],tri[2]=tri[2],tri[1]
   outparts[slot].append(tri)
  for i in range(N):
   for j in range(N-i):
    emit((i,j),(i+1,j),(i,j+1))
    if i+j<N-1:emit((i+1,j),(i+1,j+1),(i,j+1))
 result={k:np.asarray(a)for k,a in out.items()};parts=[np.asarray(a,dtype=int).reshape(-1,3)for a in outparts]
 assert all(np.array_equal(result[k][:len(attrs[k])],attrs[k])for k in attrs)
 return result,parts,dict(source_rim_faces=len(faces),subdivisions=N,major_radius=float(major),tube_radial=float(rx),tube_depth=float(ry),original_spoke_hub_attributes_exact=True,uv_method='original per-triangle chart barycentric interpolation')
