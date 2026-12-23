import json,numpy as np
from pathlib import Path
from cab_rims import refine
p=Path(r'B:\GitHub repo\ccl_5AT\reference\cp106_artwork\cab\control_bevel\bac89f1f40f37dce-input.json');d=json.loads(p.read_text());key='-3437072783312724891_1.0,1.0,1.0';a=d[key];src={int(k):np.asarray(v)for k,v in a['attrs'].items()};b,parts,p=refine(src,[np.asarray(f)for f in a['parts']]);print(p);print('lo',src[0].min(0),b[0].min(0),'hi',src[0].max(0),b[0].max(0))
