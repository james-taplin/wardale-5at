from pathlib import Path
import json,html
R=Path(__file__).resolve().parents[2];P=R/'reference/cp130_zfight';F=P/'final';D=R/'build_out/polish130_complete'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
r=read(D/'candidate-receipt.json');a=read(P/'exported-audit.json');ao=read(P/'floor-AO-receipt.json');rear=read(P/'rear-reflector-receipt.json');v=read(F/'visual-review.json');b=read(F/'viewer/browser-validation.json');i=read(F/'installation.json')
assert v['status']=='passed'and b['status']=='passed'and i['status']=='installed_byte_verified'
assert all(x==r['candidate_sha256']for x in [rear['candidate_sha256'],v['candidate_sha256'],b['bundleSHA256'],i['candidate_sha256']])
page='<!doctype html><meta charset="utf-8"><title>5AT correction130 comparisons</title><style>body{background:#172127;color:#edf2f5;font:16px/1.5 system-ui;margin:24px}section{margin:32px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}img{width:100%}h2{font-size:19px}a{color:#98d9ff}</style><h1>5AT correction130</h1><p>Installed private correction: water-glass contact faces, cab-floor seams and their AO, and rear dark-grey lamp backings. Left: test129. Right: corrected candidate. Matched native static captures; not live-driving acceptance.</p>'
for name,title in [('water_contact_0','Water-glass mounts — left viewpoint'),('water_contact_1','Water-glass mounts — central viewpoint'),('water_contact_2','Water-glass mounts — right viewpoint'),('floor_rear_1','Cab floor looking rearward'),('floor_front_1','Cab floor looking forward'),('rear_lights','Rear lamps'),('rear_head_close','Rear headlight interior'),('rear_markers_close','Rear marker interiors')]:
 page+=f'<section><h2>{title}</h2><div class="pair">'
 for suffix,label in [('baseline','Before'),('ao_on','After')]:
  file=f'final/native_comparison/DeferredShading_{name}_{suffix}.png';assert(P/file).exists();page+=f'<div>{label}<img src="{file}"></div>'
 page+='</div></section>'
(P/'comparisons.html').write_text(page,encoding='utf-8')
text=f'''# Installed private correction130

Version {i['version']}; bundle SHA256 `{r['candidate_sha256']}`. Installed bytes verified with rollback at `{i['backup']}`. No release package.

- Water-glass upper/lower seating faces coincided with the backhead at z=-2.730m. Their front faces now project4mm into the cab while remaining attached behind the cladding. Both sides corrected.
- Existing cab floor panels overlapped in30mm longitudinal seams,20mm cross seams, and25mm front tread strips. Trimmed their shared boundaries at all three LODs, with10micrometres allowance for transform precision. Exported triangle-intersection audit reports0m² overlap at each LOD. Walking colliders unchanged.
- Geometry-only repair still showed old baked dark floor stripes with AO on. Rejected that pilot and rebaked the10 affected floor triangles per LOD using native Cycles/OPTIX64x64 samples in the corrected fixed-engine context. All receiver pixel centres covered. Original UVs and Strong1.0 remain; only affected existing cab AO pixels and corresponding compressed mip blocks changed. All other BC7 blocks remain byte-exact.
- Six permanent rear backing surfaces use the exact front `Polish_steel_dark` material. Existing CCL MeshGrabberFilter resolves the same native lens geometry at runtime; backings sit2mm behind the lenses. No native mesh, shader or texture was copied into the package. Existing lens, beam and controller objects are byte-exact.

Five existing visual meshes and one private AO texture changed. Rear backing adds30 small serialized objects (six each of GameObject, Transform, MeshFilter, MeshRenderer and native MeshGrabberFilter), with parent/preload registration. All other original objects remain exact across these staged deltas. Existing explosion408/408 repair is retained. Seats remain a separate reviewed restoration.

Native before/after captures cover three positions at water mounts and both floor directions, plus rear lamp close-ups. Native checks resolve all six rear grabbers, confirm material identity with front backings, active visibility and2mm offset. Exact CCL custom serialization and exported controls/gauges/emission checks pass. Browser checks cover actual exported source hashes, AO, finishes, resolution and new floor/rear presets. Static checks do not claim a live driving or VR session.

[Before/after comparisons](comparisons.html) · [Visual review](final/visual-review.json) · [Geometry audit](exported-audit.json) · [Floor AO proof](floor-AO-receipt.json) · [Rear backing proof](rear-reflector-receipt.json) · [Native import](final/native_serialization/serialization-checks.json) · [Native controls](final/native_controls/checks.json) · [Browser](final/viewer/browser-validation.json) · [Installation](final/installation.json).

Viewer: http://127.0.0.1:8877/review130.html
'''
(P/'FINAL_REPORT.md').write_text(text,encoding='utf-8');print('Report and matched comparisons written')
