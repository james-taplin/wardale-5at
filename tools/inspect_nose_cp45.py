from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'renders/exterior_liveries_v2/measured_geometry.json').read_text(encoding='utf-8'))
print('Keys',list(data));print('Triangle schema',data['triangles'][0])
names=sorted({t['object'] for t in data['triangles'] if 'boiler' in t['object'] or 'smoke' in t['object'] or 'nose' in t['object']})
print('Boiler objects',names)
for name in names:
    rows=[t for t in data['triangles'] if t['object']==name and t['material']=='paint_yellow']
    print(name,'yellow triangles',len(rows))
    for t in rows[:8]:print(t)
