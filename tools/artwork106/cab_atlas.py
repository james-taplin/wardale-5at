exec(open(r'B:\GitHub repo\ccl_5AT\tools\artwork106\cab_faces.py').read().split('for i,x in O.items():')[0])
v=t(8428859320048918335)
for k,q in v['m_SavedProperties']['m_TexEnvs']:
 if k=='_MainTex':
  mid=q['m_Texture']['m_PathID'];im=O[mid].read().image;im.save(R/'reference/cp106_artwork/cab/existing-instruments-atlas.png');print(im.size)
