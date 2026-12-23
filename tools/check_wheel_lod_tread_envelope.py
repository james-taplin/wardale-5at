"""Read-only reduced wheel LOD tyre-envelope check; no repeated shoe test."""
from pathlib import Path
import argparse, hashlib, json, sys
import numpy as np

R = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pack', nargs='?', type=Path, default=R/'build_out/release0211_undercarriage_final/Wardale 5AT')
parser.add_argument('--report-dir', type=Path, default=R/'reference/cp54_undercarriage/tyre_fit_final')
args = parser.parse_args()
saved_args = sys.argv
sys.argv = ['check_undercarriage_tyre_fit', str(args.pack), '--report-dir', str(args.report_dir)]
# Reuse only serialized-transform/mesh reader helpers, before tyre tests begin.
helper = R/'tools/check_undercarriage_tyre_fit.py'
globals_for_helpers = {'__file__':str(helper)}
exec(helper.read_text(encoding='utf-8').split('wheels = []')[0], globals_for_helpers)
sys.argv = saved_args
env = globals_for_helpers['env']
root_name, path = globals_for_helpers['root_name'],globals_for_helpers['path']
mesh_geometry = globals_for_helpers['mesh_geometry']
base_report = json.loads((args.report_dir/'report.json').read_text(encoding='utf-8'))
bundle = args.pack/'ccl_bundle'
sha = hashlib.sha256(bundle.read_bytes()).hexdigest()
checks, rows = [], []
def check(ok, text):checks.append({'passed':bool(ok),'check':text})
check(sha == base_report['bundleSHA256'], 'Same exact bundle as positive base-wheel/shoe clearance audit')

def clip(poly, axis_side, bound, keep_above):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        xa,xb=axis_side*a[0],axis_side*b[0]
        ia=xa>=bound-1e-12 if keep_above else xa<=bound+1e-12
        ib=xb>=bound-1e-12 if keep_above else xb<=bound+1e-12
        if ia:result.append(a)
        if ia!=ib:
            t=(bound-xa)/(xb-xa);result.append(a+(b-a)*t)
    return result

profile_rows = {}
for row in base_report['shoeResults']:
    profile_rows.setdefault((row['wheel'],row['side']),row)

for obj in env.objects:
    if obj.type.name != 'MeshFilter':continue
    go = obj.assets_file.objects[obj.read().m_GameObject.path_id]
    name=go.read().m_Name
    if name not in ('Visual LOD1','Visual LOD2'):continue
    go_path=path(go);parent_path=go_path.rsplit('/',1)[0]
    if (parent_path,'L') not in profile_rows:continue
    vertices,triangles=mesh_geometry(go)
    for side_name, side in [('L',-1),('R',1)]:
        reference=profile_rows[parent_path,side_name]
        centre=np.array(reference['actualWheelCentre'])
        x0,x1=reference['actualTreadEndpointXs'];r0,r1=reference['actualTreadEndpointRadii']
        slope=(r1-r0)/(x1-x0)
        excesses=[];polygons=0
        for tri in triangles:
            poly=clip(list(vertices[tri]),side,.725,True)
            if len(poly)<3:continue
            poly=clip(poly,side,.810,False)
            if len(poly)<3:continue
            polygons+=1
            for point in poly:
                radial=np.linalg.norm(point[1:]-centre[1:])
                envelope=r0+slope*(abs(point[0])-x0)+.000005
                excesses.append(float(radial-envelope))
        check(polygons>0,go_path+' '+side_name+' actual reduced triangles intersect shoe band')
        worst=max(excesses)
        check(worst<=.000002,go_path+' '+side_name+' complete clipped tyre/whole-wheel triangles remain inside base coned upper envelope')
        rows.append({'wheel':parent_path,'lod':name,'side':side_name,'mesh':obj.read().m_Mesh.read().m_Name,'triangleCount':len(triangles),
                     'bandIntersectingTriangles':polygons,'maxEnvelopeExcessMetres':worst,'baseActualWheelCentre':centre.tolist(),'baseTreadEndpointXs':[x0,x1],'baseTreadEndpointRadii':[r0,r1]})

check(len(rows)==36,'Both reduced LODs of all9 wheelsets checked on both sides')
check(hashlib.sha256(bundle.read_bytes()).hexdigest()==sha,'Bundle remained unchanged through reduced-wheel check')
report={'bundleSHA256':sha,'checks':len(checks),'failures':sum(not c['passed'] for c in checks),'rows':rows,'checkResults':checks,
        'method':'Every actual LOD1/LOD2 triangle is clipped geometrically to each signedX tread band .725..810. Its clipped polygon vertices are compared with the measured base coned tread upper envelope. The radial-norm-minus-linear-envelope function is convex, so its maximum over each clipped triangle polygon occurs at a vertex; this covers complete faces without sampling gaps. Existing5micrometre envelope margin plus2micrometre comparison tolerance accommodates export numeric precision.',
        'limits':'Only reduced wheel geometry/profile against the established base envelope; no repeat of shoe dense tests, suspension/yaw, renderer transitions or live gameplay.'}
(args.report_dir/'wheel_lod_envelope.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(args.report_dir/'wheel_lod_envelope_checks.txt').write_text('\n'.join(('PASS ' if c['passed'] else 'FAIL ')+c['check'] for c in checks)+f"\nChecks: {len(checks)}; failures: {report['failures']}\n",encoding='utf-8')
print(json.dumps({'bundleSHA256':sha,'checks':len(checks),'failures':report['failures'],'rows':len(rows),'worstEnvelopeExcessMm':1000*max(r['maxEnvelopeExcessMetres'] for r in rows)},indent=2))
for c in checks:
    if not c['passed']:print('FAIL',c['check'])
sys.exit(1 if report['failures'] else 0)
