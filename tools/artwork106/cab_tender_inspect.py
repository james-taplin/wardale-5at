exec(open(r'B:\GitHub repo\ccl_5AT\tools\artwork106\cab_faces.py').read().split('for i,x in O.items():')[0])
for i,x in O.items():
 if x.type.name=='MeshFilter':
  v=t(i);g=v['m_GameObject']['m_PathID'];p=path(g)
  if 'tender' in p.lower()and any(k in p.lower()for k in ['handbrake','master','valve','round','cub']):print(i,p,v['m_Mesh']['m_PathID'])
