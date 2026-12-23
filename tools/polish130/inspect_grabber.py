exec(open(r'B:\GitHub repo\ccl_5AT\tools\polish130\inspect_lights.py').read().split('for rid,o in O.items():')[0])
go=773399882067060346
print('GO',T(go));print('TR',T(tr[go]));
for i,x in O.items():
 if x.type.name!='MonoBehaviour':continue
 t=T(i)
 if t.get('m_GameObject',{}).get('m_PathID')==go:print(i,t)
