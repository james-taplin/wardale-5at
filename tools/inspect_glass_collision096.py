"""Read-only pane topology/native comparable inventory for the 0.9.6 fix."""
from pathlib import Path
import collections, json, sys
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
out = ROOT / 'reference/cp65_glass_logs'
out.mkdir(parents=True, exist_ok=True)
bundle = Path(sys.argv[1]) if len(sys.argv)>1 else Path(r'B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT/ccl_bundle')
report_name = sys.argv[2] if len(sys.argv)>2 else 'collider_inventory.json'
bundle_label = 'candidate096' if len(sys.argv)>1 else 'baseline095'
rows = []
for label, source in [(bundle_label, bundle),
                      ('native', Path(r'B:/SteamLibrary/steamapps/common/Derail Valley/DerailValley_Data/resources.assets'))]:
    env = UnityPy.load(str(source)); objects = {o.path_id: o for o in env.objects}; cache = {}
    def tree(k):
        if k not in cache: cache[k] = objects[k].read_typetree()
        return cache[k]
    def ref(p): return p['m_PathID']
    def components(go): return [ref(x['component']) for x in tree(go)['m_Component']]
    def transform(go): return next(c for c in components(go) if objects[c].type.name == 'Transform')
    def path(go):
        t = tree(transform(go)); parent = ref(t['m_Father'])
        return (path(ref(tree(parent)['m_GameObject'])) + '/' if parent else '') + tree(go)['m_Name']
    def rigidbodies(go):
        found=[]
        while go:
            for cid in components(go):
                if objects[cid].type.name == 'Rigidbody': found.append({'path':path(go),'data':tree(cid)})
            parent=ref(tree(transform(go))['m_Father'])
            go=ref(tree(parent)['m_GameObject']) if parent else 0
        return found
    if label == 'native':
        stock = json.loads((ROOT / 'reference/cp57_damage/native_stock_windows.json').read_text())
        for controller in stock:
            for group in controller['fields']['windowColliders']:
                go = ref(group)
                for cid in components(go):
                    if objects[cid].type.name.endswith('Collider'):
                        rows.append({'source': label, 'controller': controller['refs']['m_GameObject']['name'],
                                     'path': path(go), 'type': objects[cid].type.name, 'data': tree(cid), 'ancestorRigidbodies':rigidbodies(go)})
        continue
    for o in env.objects:
        if o.type.name != 'MeshCollider': continue
        d = tree(o.path_id); go = ref(d['m_GameObject']); p = path(go)
        if '/5AT glass collision/' not in p: continue
        mesh = objects[ref(d['m_Mesh'])]; mh = MeshHandler(mesh.read()); mh.process()
        v = np.array(mh.m_Vertices); tris = np.array(mh.m_IndexBuffer).reshape(-1,3)
        parent = list(range(len(v))); weld = {}
        def find(i):
            while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
            return i
        def join(a,b): parent[find(a)] = find(b)
        for i, pt in enumerate(v):
            key = tuple(np.round(pt,5))
            if key in weld: join(i,weld[key])
            else: weld[key] = i
        for a,b,c in tris: join(a,b); join(a,c)
        groups = collections.defaultdict(list)
        for tri in tris: groups[find(int(tri[0]))].extend(map(int,tri))
        details = []
        for g in groups.values():
            vs = v[sorted(set(g))]; _, singular, axes = np.linalg.svd(vs-vs.mean(0),full_matrices=False)
            details.append({'vertices':len(vs),'triangles':len(g)//3,'bounds':[vs.min(0).tolist(),vs.max(0).tolist()],
                            'maximumPlaneOffset':float(np.max(np.abs((vs-vs.mean(0))@axes[-1])))})
        rows.append({'source':label,'path':p,'mesh':tree(mesh.path_id)['m_Name'], 'convex':d['m_Convex'], 'panes':details})
(out/report_name).write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
