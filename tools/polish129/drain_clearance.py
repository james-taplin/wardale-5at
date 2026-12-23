"""Correct rejected exposed drains: short seated entry, concealed below-floor continuation."""
from author_core import *
from waterglass_pilot import geometry as rejected_geometry

def revised():
 g=Geometry();v,n,f,features=rejected_geometry()
 for feature in features:
  if not feature['name'].startswith(('upper steam','lower water')):continue
  for face in f[feature['start_triangle']:feature['start_triangle']+feature['triangles']]:g.face(v[face],n[face])
 # Pipe lies in a YZ plane; rounded bends turn behind the backhead beneath the glass.
 x=-.081;r=.018
 pts=[(x,-.02,-.009),(x,-.06,-.009)]
 for a in np.linspace(0,np.pi/2,7)[1:]:pts.append((x,-.06-r*np.sin(a),-.009+r*(1-np.cos(a))))
 pts.append((x,-.078,.074))
 for a in np.linspace(0,np.pi/2,7)[1:]:pts.append((x,-.078-r*(1-np.cos(a)),.074+r*np.sin(a)))
 pts.append((x,-1.20,.092));pts=np.array(pts);t=np.gradient(pts,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];u=np.tile([1.,0,0],(len(t),1));w=np.cross(t,u);ang=np.arange(16)*2*np.pi/16;ns=u[:,None,:]*np.cos(ang)[None,:,None]+w[:,None,:]*np.sin(ang)[None,:,None];rings=pts[:,None,:]+.008*ns
 for i in range(len(pts)-1):
  for j in range(16):
   k=(j+1)%16;g.face([rings[i,j],rings[i+1,j],rings[i+1,k],rings[i,k]],[ns[i,j],ns[i+1,j],ns[i+1,k],ns[i,k]])
 for i,normal in [(0,-t[0]),(-1,t[-1])]:
  for j in range(16):g.face([pts[i],rings[i,j],rings[i,(j+1)%16]],normal)
 g.lathe((x,-.078,.045),(0,0,1),[(0,.014),(.005,.018),(.013,.018),(.018,.014)],24)
 # Concealed supports and floor sleeve retain a mechanically complete route.
 for y in [-.35,-.87]:
  g.tube((x,y-.009,.092),(x,y+.009,.092),.012,16)
  g.tube((x,y,.092),(x,y,.065),.006,12)
 g.tube((x,-1.15,.092),(x,-1.10,.092),.014,16)
 return g

if __name__=='__main__':
 stage=Stage(R/'build_out/polish129_geometry_final/Wardale 5AT');base=UnityPy.load(str(R/'build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle'));bo={o.path_id:o for o in base.objects};rows=[r for r in stage.rows if '/Water glass enclosure 'in r['path'] and '/native_state_slot_0_'in r['path']];print('Water gauge rows',len(rows),flush=True)
 for row in rows:
  obj,h,a,parts=stage.decode(row['mesh_id']);oldcount=bo[row['mesh_id']].read_typetree()['m_VertexData']['m_VertexCount'];mask=np.all(parts[0]>=oldcount,axis=1);assert mask.sum()==816,(row['path'],mask.sum());g=revised()
  if 'enclosure R/'in row['path']:
   v,n,f,uv=g.arrays();v[:,0]*=-1;n[:,0]*=-1;f=f[:,[0,2,1]];g.v=list(v);g.n=list(n);g.f=list(f);g.uv=list(uv)
  stage.append(row,g,'I03 drain clearance: seated rear entry and concealed continuation',remove=mask,local=True)
 stage.export('polish129_geometry_clearance_v2')

