"""Read-only tyre/shoe fit from actual exported triangles and native slider data."""
from pathlib import Path
import argparse, hashlib, json, math, sys
import numpy as np

R = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pack', nargs='?', type=Path, default=R/'build_out/release0211_undercarriage_final/Wardale 5AT')
parser.add_argument('--report-dir', type=Path, default=R/'reference/cp54_undercarriage/tyre_fit_final')
args = parser.parse_args()
args.report_dir.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(R/'tools/asset_reader'))
import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler
bundle = args.pack/'ccl_bundle'
initial_hash = hashlib.sha256(bundle.read_bytes()).hexdigest()
env = UnityPy.load(str(bundle))
checks, results = [], []
def check(ok, label):
    checks.append({'passed': bool(ok), 'check': label})

def component(go, name):
    return next(go.assets_file.objects[c.path_id] for c in go.read().m_Components if go.assets_file.objects[c.path_id].type.name == name)

def parent_chain(go):
    t = component(go, 'Transform').read()
    chain = [t]
    while t.m_Father.path_id:
        t = t.m_Father.read(); chain.append(t)
    return chain

def root_name(go):
    return parent_chain(go)[-1].m_GameObject.read().m_Name

def path(go):
    return '/'.join(t.m_GameObject.read().m_Name for t in reversed(parent_chain(go)))

def transform_points(go, points):
    p = np.asarray(points, dtype=np.float64).copy()
    for t in parent_chain(go):
        s, q, z = t.m_LocalScale, t.m_LocalRotation, t.m_LocalPosition
        p *= np.array([s.x, s.y, s.z])
        u = np.array([q.x, q.y, q.z])
        uv = np.cross(u, p); uuv = np.cross(u, uv)
        p += 2*(q.w*uv + uuv) + np.array([z.x, z.y, z.z])
    return p

def mesh_geometry(go):
    obj = component(go, 'MeshFilter').read().m_Mesh.read()
    h = MeshHandler(obj); h.process()
    v = transform_points(go, h.m_Vertices)
    tri = np.array([t for sub in h.get_triangles() for t in sub], dtype=np.int32)
    return v, tri

# Mesh names select wheelset objects only; their centres, radii, tread station
# envelope and polygon surfaces below all come from actual serialized geometry.
wheels = []
for obj in env.objects:
    if obj.type.name != 'MeshFilter': continue
    d = obj.read(); go = obj.assets_file.objects[d.m_GameObject.path_id]
    name = go.read().m_Name
    if not (name.startswith('wheelset_') or name.startswith('bogie_wheelset_') or name.startswith('tender_wheelset_')): continue
    if not root_name(go).endswith('_template'): continue
    v, triangles = mesh_geometry(go)
    centre = transform_points(go, [[0, 0, 0]])[0]
    wheels.append({'name': name, 'path': path(go), 'root': root_name(go), 'centre': centre, 'v': v, 'tri': triangles})
check(len(wheels) == 9, 'Nine actual main-prefab wheelset meshes identified')

# Heated renderers supply the exact friction meshes; native proxy pointers and
# endPosition supply the actual application displacement, rather than guesses.
shoe_gos = []
for obj in env.objects:
    if obj.type.name != 'MonoBehaviour': continue
    d = obj.read()
    if d.m_Script.read().m_ClassName == 'ExtraBrakeRenderers':
        for pointer in obj.read_typetree()['Renderers']:
            renderer = obj.assets_file.objects[pointer['m_PathID']]
            go = obj.assets_file.objects[renderer.read().m_GameObject.path_id]
            if go.path_id not in {x.path_id for x in shoe_gos}: shoe_gos.append(go)
check(len(shoe_gos) == 34, 'All34 actual heated shoe renderers checked')

def quads_from_triangles(v, triangles):
    # A face is established by actual triangle adjacency. Each exported shoe
    # quad has its own four vertices, including the two internal triangles.
    edges, adjacent = {}, {}
    for i, tri in enumerate(triangles):
        adjacent[i] = set()
        for a, b in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):
            edge = tuple(sorted((int(a),int(b))))
            if edge in edges:
                j = edges[edge]; adjacent[i].add(j); adjacent[j].add(i)
            else: edges[edge] = i
    seen, faces = set(), []
    for i in range(len(triangles)):
        if i in seen: continue
        todo, group = [i], []
        while todo:
            j = todo.pop()
            if j in seen: continue
            seen.add(j); group.append(j); todo.extend(adjacent[j]-seen)
        indices = sorted({int(k) for j in group for k in triangles[j]})
        if len(group) == 2 and len(indices) == 4:
            t = v[triangles[group[0]]]
            normal = np.cross(t[1]-t[0], t[2]-t[0]); normal /= np.linalg.norm(normal)
            faces.append({'indices': indices, 'triangles': group, 'normal': normal, 'points': v[indices]})
    return faces

def barycentric(n):
    return np.array([[i/n,j/n,1-(i+j)/n] for i in range(n+1) for j in range(n+1-i)], dtype=np.float64)
coarse_weights, dense_weights = barycentric(10), barycentric(128)

def radial_hits(points, centre, triangle_points):
    delta = points[:,1:] - centre[None,1:]
    rr = np.linalg.norm(delta, axis=1)
    direction = np.column_stack([np.zeros(len(points)), delta/rr[:,None]])
    origin = np.column_stack([points[:,0],np.full(len(points),centre[1]),np.full(len(points),centre[2])])
    a, edge1, edge2 = triangle_points[:,0], triangle_points[:,1]-triangle_points[:,0], triangle_points[:,2]-triangle_points[:,0]
    pvec = np.cross(direction[:,None,:], edge2[None,:,:])
    determinant = np.sum(edge1[None,:,:]*pvec,axis=2)
    inverse = np.divide(1,determinant,out=np.zeros_like(determinant),where=abs(determinant)>1e-10)
    tvec = origin[:,None,:]-a[None,:,:]
    u = np.sum(tvec*pvec,axis=2)*inverse
    qvec = np.cross(tvec,edge1[None,:,:])
    vv = np.sum(direction[:,None,:]*qvec,axis=2)*inverse
    distance = np.sum(edge2[None,:,:]*qvec,axis=2)*inverse
    good = (abs(determinant)>1e-10)&(u>=-1e-6)&(vv>=-1e-6)&(u+vv<=1+1e-6)&(distance>0)
    radius = np.max(np.where(good,distance,-np.inf),axis=1)
    return rr, radius

for go in shoe_gos:
    shoe_path = path(go)
    v, triangles = mesh_geometry(go)
    faces = quads_from_triangles(v, triangles)
    # Infer arc centre from normal lines of the actual curved quads. Radial
    # end caps are excluded by their longer YZ span, not by mesh labels.
    arc_faces = [f for f in faces if np.ptp(f['points'][:,0])>.05 and abs(f['normal'][0])<.4 and
                 max(np.linalg.norm(a[1:]-b[1:]) for a in f['points'] for b in f['points'])<.055]
    matrix = np.array([[-f['normal'][2],f['normal'][1]] for f in arc_faces])
    rhs = np.array([np.dot(matrix[i],f['points'].mean(axis=0)[1:]) for i,f in enumerate(arc_faces)])
    yz, _, _, _ = np.linalg.lstsq(matrix,rhs,rcond=None)
    inferred = np.array([0,yz[0],yz[1]])
    available = [w for w in wheels if w['root'] == root_name(go)]
    wheel = min(available,key=lambda w: np.linalg.norm(w['centre'][1:]-inferred[1:]))
    centre = wheel['centre']
    check(np.linalg.norm(centre[1:]-inferred[1:])<.001, shoe_path+' actual shoe arc is associated with correct wheel within1mm; clearance uses actual facets')
    inner_faces = [f for f in arc_faces if np.dot(f['normal'][1:],f['points'].mean(axis=0)[1:]-centre[1:])<0]
    inner_tri = np.array([triangles[i] for f in inner_faces for i in f['triangles']])
    check(len(inner_tri)>0, shoe_path+' actual concave friction faces identified')
    inner_points = v[inner_tri]
    side = 1 if v[:,0].mean()>0 else -1
    check(np.min(np.abs(inner_points[:,:,0]))>=.72499 and np.max(np.abs(inner_points[:,:,0]))<=.81001, shoe_path+' friction band stays in actual tread lateral range')

    slider = go.assets_file.objects[component(go,'Transform').read().m_Father.read().m_GameObject.path_id]
    holder = slider.assets_file.objects[component(slider,'Transform').read().m_Father.read().m_GameObject.path_id]
    proxy = next(c.read() for c in holder.read().m_Components if holder.assets_file.objects[c.path_id].type.name=='MonoBehaviour' and c.read().m_Script.read().m_ClassName=='IndicatorSliderProxy')
    end, start = proxy.endPosition, proxy.startPosition
    displacement = transform_points(holder,[[end.x,end.y,end.z]])[0]-transform_points(holder,[[start.x,start.y,start.z]])[0]
    check(abs(np.linalg.norm(displacement)-.008)<.000002, shoe_path+' actual native slider endPosition is8mm')

    wv, wt = wheel['v'], wheel['tri']
    radial = np.linalg.norm(wv[:,1:]-centre[None,1:],axis=1)
    reference_radius = np.mean(np.linalg.norm(v[inner_tri].reshape(-1,3)[:,1:]-centre[None,1:],axis=1))
    mask = np.all(radial[wt]>.95*reference_radius,axis=1)&np.all(side*wv[wt,0]>.67,axis=1)&np.all(side*wv[wt,0]<.831,axis=1)
    tyre = wv[wt[mask]]
    # Actual conical tread faces span the whole requested band. Their endpoint
    # vertex radial maxima bound every interpolated facet at any spin phase.
    ax = np.abs(tyre[:,:,0])
    tread = tyre[(ax.min(axis=1)<.72501)&(ax.max(axis=1)>.80999)]
    check(len(tread)>0, shoe_path+' actual tyre triangles span the shoe band')
    x0, x1 = np.abs(tread[:,:,0]).min(),np.abs(tread[:,:,0]).max()
    tr = np.linalg.norm(tread[:,:,1:]-centre[None,None,1:],axis=2)
    r0 = np.max(tr[np.abs(np.abs(tread[:,:,0])-x0)<.000002])
    r1 = np.max(tr[np.abs(np.abs(tread[:,:,0])-x1)<.000002])
    slope = (r1-r0)/(x1-x0)
    envelope = lambda x: r0+slope*(np.abs(x)-x0)+.000005 #5µm numeric margin
    lipschitz = math.sqrt(1+slope*slope)
    profiles = []
    angles = np.linspace(0,2*math.pi,144,endpoint=False)
    for x in np.linspace(.725,.810,6):
        points = np.column_stack([np.full(len(angles),side*x),centre[1]+np.cos(angles)*reference_radius,centre[2]+np.sin(angles)*reference_radius])
        _, radii = radial_hits(points,centre,tyre)
        check(np.all(np.isfinite(radii)),shoe_path+f' tyre ray hits at absX{x:.3f}')
        profiles.append({'absX':float(x),'facetRadiusMin':float(radii.min()),'facetRadiusMax':float(radii.max()),'allPhaseEnvelope':float(envelope(x))})

    row = {'shoe':shoe_path,'wheel':wheel['path'],'side':'R' if side>0 else 'L','actualWheelCentre':centre.tolist(),'actualShoeArcCentre':inferred.tolist(),'shoeMinusWheelCentre':(inferred-centre).tolist(),'shoeCentreFitError':float(np.linalg.norm(centre[1:]-inferred[1:])),
           'sliderDisplacement':displacement.tolist(),'actualTreadEndpointXs':[float(x0),float(x1)],'actualTreadEndpointRadii':[float(r0),float(r1)],'tyreProfileSamples':profiles,'positions':{}}
    for label, move in [('released',np.zeros(3)),('applied',displacement)]:
        samples = np.concatenate([coarse_weights @ (t+move) for t in inner_points])
        shoe_r, tyre_r = radial_hits(samples,centre,tyre)
        finite = np.isfinite(tyre_r)
        check(np.all(finite),shoe_path+' '+label+' all friction samples hit actual tyre facets')
        gaps = shoe_r-tyre_r
        guaranteed = []
        for t in inner_points:
            dense = dense_weights @ (t+move)
            rr = np.linalg.norm(dense[:,1:]-centre[None,1:],axis=1)
            sampled = np.min(rr-envelope(dense[:,0]))
            max_edge = max(np.linalg.norm(t[i]-t[j]) for i,j in ((0,1),(1,2),(2,0)))
            # Every point lies within maxEdge/128 of a grid point. The gap
            # function's Lipschitz bound supplies a conservative lower bound
            # between dense samples, rather than claiming samples alone prove it.
            guaranteed.append(sampled-lipschitz*max_edge/128)
        minimum_bound = min(guaranteed)
        check(minimum_bound>0,shoe_path+' '+label+' complete friction triangles clear coned tread at all tyre spin phases (conservative bound)')
        row['positions'][label]={'sampleCount':len(samples),'actualFacetGapMin':float(gaps.min()),'actualFacetGapMax':float(gaps.max()),'allTriangleAllSpinClearanceLowerBound':float(minimum_bound)}
    check(row['positions']['released']['actualFacetGapMax']<.020,shoe_path+' released gap below20mm')
    check(row['positions']['applied']['actualFacetGapMax']<.010,shoe_path+' applied faceted visual gap below10mm')
    results.append(row)

check(hashlib.sha256(bundle.read_bytes()).hexdigest()==initial_hash,'Final bundle remained immutable during tyre-fit check')
report={'bundle':str(bundle),'bundleSHA256':initial_hash,'checks':len(checks),'failures':sum(not x['passed'] for x in checks),
        'geometryBasis':'Actual exported MeshFilter transforms, friction-face triangles, tyre-facet ray intersections and native IndicatorSliderProxy endPosition. No nominal wheel radius selected from mesh names.',
        'limits':'Static prefab alignment. Actual facet gaps sample barycentric grids at the exported wheel phase. A dense128 barycentric grid with a Lipschitz/cell-diameter bound proves positive clearance over full friction triangles against a measured coned tread upper envelope, also covering tyre spin phase. The inherited leading native/visual axle rounding difference is retained explicitly; wheel association allows1mm, but clearance rays/bounds use the actual wheel mesh centre/facets. Does not cover bogie yaw, suspension, body/rigging clearance, wear simulation or live pressure timing.',
        'shoeResults':results,'checkResults':checks}
(args.report_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(args.report_dir/'checks.txt').write_text('\n'.join(('PASS ' if c['passed'] else 'FAIL ')+c['check'] for c in checks)+f"\nChecks: {len(checks)}; failures: {report['failures']}\n",encoding='utf-8')
summary={'bundleSHA256':initial_hash,'checks':len(checks),'failures':report['failures'],'shoeCount':len(results)}
for position in ('released','applied'):
    summary[position]={'facetGapMinMm':1000*min(x['positions'][position]['actualFacetGapMin'] for x in results),'facetGapMaxMm':1000*max(x['positions'][position]['actualFacetGapMax'] for x in results),'allTriangleAllSpinClearanceLowerBoundMm':1000*min(x['positions'][position]['allTriangleAllSpinClearanceLowerBound'] for x in results)}
print(json.dumps(summary,indent=2))
for c in checks:
    if not c['passed']: print('FAIL',c['check'])
sys.exit(1 if report['failures'] else 0)
