"""Package the actual Unity review renders and final handover evidence."""
from pathlib import Path
import hashlib,json,html
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'renders/cab_materials_v1'
VIEWS=OUT/'unity_previews'
BUNDLE=ROOT/'build_out/test20_cab_materials'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

font_path=Path('C:/Windows/Fonts/segoeui.ttf')
def font(size):return ImageFont.truetype(str(font_path),size)

sheet=Image.new('RGB',(1600,1128),(24,29,33));draw=ImageDraw.Draw(sheet)
draw.text((24,13),'PROTO 5AT | Clean working cab',font=font(30),fill=(230,236,237))
draw.text((24,54),'Unity Editor previews | 4K master | In-game appearance pending',font=font(19),fill=(161,177,183))
panels=[('backhead','Brass and satin steel backhead'),('cloth_close','Slate woven upholstery - close view'),
        ('floor','Dark grey carpet'),('rear','Resin panels and charcoal polymers')]
for i,(view,label) in enumerate(panels):
    x=(i%2)*800;y=92+(i//2)*518
    im=Image.open(VIEWS/f'4K_day_{view}.png').convert('RGB').resize((800,500),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,y));draw.rectangle((x,y+466,x+800,y+500),fill=(24,29,33))
    draw.text((x+15,y+469),label,font=font(21),fill=(221,228,230))
sheet.save(OUT/'cab_materials_contact_sheet.png')

views=[('backhead','Backhead'),('driver_seat','Driver seat'),('cloth_close','Cloth close-up'),('floor','Floor'),('rear','Rear panels')]
cards=''.join(f'<article><h2>{html.escape(title)}</h2><a target="_blank"><img data-view="{key}" alt="{html.escape(title)}"></a></article>' for key,title in views)
gallery='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>5AT cab material review</title><style>
body{margin:0;background:#181d21;color:#e6ebec;font:17px/1.5 Segoe UI,Arial,sans-serif}main{max-width:1500px;margin:auto;padding:28px}
h1{margin:0;font-size:30px}p{color:#abbac0;max-width:980px}nav{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:24px 0}
select{font:inherit;color:#e6ebec;background:#2a333a;border:1px solid #50616b;padding:8px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:22px}
article{background:#232b30;padding:12px}h2{font-size:19px;margin:0 0 10px}img{display:block;width:100%;height:auto}a{color:#a9c8d6}
@media(max-width:500px){main{padding:15px}section{grid-template-columns:1fr}}
</style><main><h1>PROTO 5AT cab material review</h1>
<p>Clean, maintained working cab: slate fabric, dark grey carpet, brass and satin steel, grey resins and charcoal polymers. These are renders of the actual Unity prefabs. Game lighting and repaint acceptance are pending.</p>
<nav><label>Review <select id="mode"><option value="4K_day">4K - daylight</option><option value="4K_lamp">4K - warm lamp</option><option value="2K_day">2K alternative - daylight</option></select></label><span>Click a render for its full resolution.</span></nav>
<section>CARDS</section><p>The 2K alternative reduces the cab atlas only. Both resolutions share the same native world-scale fabric and carpet detail tile. The backhead is part of the 4K engine atlas.</p>
<p><a href="INTEGRATION_AND_VALIDATION.txt">Integration, validation and rollback notes</a> · <a href="texture_validation.json">Texture checks</a> · <a href="delivery_hashes.json">Delivery hashes</a></p></main>
<script>function update(){document.querySelectorAll('img').forEach(im=>{im.src='unity_previews/'+document.getElementById('mode').value+'_'+im.dataset.view+'.png';im.parentElement.href=im.src})}document.getElementById('mode').onchange=update;update()</script></html>'''.replace('CARDS',cards)
(OUT/'cab_materials_review.html').write_text(gallery,encoding='utf-8')

validation=json.loads((OUT/'texture_validation.json').read_text())
audit=json.loads((BUNDLE/'cab_materials_export_audit.json').read_text())
review=(VIEWS/'material_review_checks.txt').read_text()
build=(BUNDLE/'validation.txt').read_text()
version=json.loads((BUNDLE/'PROTO 5AT/Info.json').read_text(encoding='utf-8-sig'))['Version']
files=list((OUT/'maps_4K').glob('*.png'))+list((OUT/'maps_2K').glob('*.png'))
files+=list((OUT/'layers').glob('*'))+list(VIEWS.glob('*.png'))
files+=[ROOT/'tools/cab_materials.py',ROOT/'blender/cab_texture_measure.py',ROOT/'unity_src/Shaders/5ATDryInterior.shader',
        ROOT/'unity_src/Editor/Proto5ATTextures.cs',ROOT/'unity_src/Editor/Proto5ATCabMaterialsReview.cs',
        ROOT/'unity_src/ReviewCabMaterials.ps1',ROOT/'tools/audit_cab_materials_bundle.py',ROOT/'tools/cab_materials_gallery.py',
        BUNDLE/'PROTO 5AT/ccl_bundle',OUT/'cab_materials_contact_sheet.png',OUT/'cab_materials_review.html']
hashes={str(p.relative_to(ROOT)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files if p.is_file()}
(OUT/'delivery_hashes.json').write_text(json.dumps(hashes,indent=2))
text=f'''PROTO 5AT - CAB MATERIALS V1
9 October 2026 | Cab material pass / combined candidate {version} | Not installed by this chat

DELIVERY
Native 4096 RGBA cab and targeted engine albedo, metallic/smoothness and tangent
normal maps: maps_4K/. Optional 2048 cab alternatives: maps_2K/.
Separated coverage, material masks, IDs and height layers: layers/.
Actual Unity renders: unity_previews/. Review gallery: cab_materials_review.html.
Staged CCL pack: build_out/test20_cab_materials/PROTO 5AT (project-relative).
Nothing has been installed into the game.

DESIGN AND RESOLUTION
Slate woven seats with restrained stitching and contact wear; dark grey carpet;
satin graphite backhead, muted brass and steel; grey resin liner and cabinets;
charcoal polymers replace the wooden finishes. Geometry remains locked.
The seat atlas provides ~147 texels/metre at 4K, only ~60 across a cushion.
A native 1024 linear repeating data tile supplies 2.5 mm yarns and fine carpet
pile/tint in model metre coordinates. Detail stays attached to moving geometry
and is retained in the optional 2K review.
Both main atlas sizes contain broad material variation, seams, relief and wear.
2K albedo uses linear-light filtering; material channels are filtered separately;
averaged normals are renormalized. No sharpening halos are added.

INTEGRATION
Authoritative source: unity_src/Editor/Proto5ATTextures.cs and
unity_src/Shaders/5ATDryInterior.shader. Assets/5AT copies are generated.
Dry Interior retains a default .28 smoothness cap; the cab material uses .85.
Instrument material keeps .28 and its calibrated artwork. Albedo is sRGB;
metallic R and smoothness A are linear; G/B are unused. RGB tangent normals
import as NormalMap. Texture alpha is data, never transparency.
Microdetail R/G stores fabric/carpet height; B/A stores their tint.
Detail mask R/G selects fabric/carpet. Tile repeats every .16 m with mipmaps.
The shader uses masked triplanar sampling and tangent-space relief. Its runtime
GPU cost has not been measured. Repaint materials must retain these bindings
to retain microdetail; a generic shader with only the three atlas maps cannot.
The floor has an existing visible overlay/overlap artifact. James explicitly
asked to leave that alone and focus on the textures. No geometry repair or
shader normal override is shipped. Broad atlas wear and model-space grain
provide the carpet material; the overlay remains visible in some previews.
The backhead plate belongs to the engine atlas. Only 84 measured rear-facing
triangles and safe padding were changed; exterior art outside that mask is
unchanged. Independent radio selection of backhead art needs a material plan.

VALIDATION
Texture checks: {len(validation['checks'])}; failures: {validation['failures']}.
Bundle audit: {len(audit['checks'])}; failures: {audit['failures']}.
Bundle comparison verifies meshes, UVs, tangents and protected texture pixels
against the preserved 0.1.18 UV candidate. This combined build also captures
lighting and buzzer changes from the separately authorized controls chat:
{json.dumps(audit.get('component_delta',{}),sort_keys=True)}
Those behavior changes are not presented as texture-only or validated here.
The controls chat owns the final combined release/handover and its acceptance.
Optional 2K maps are review assets, not included in the 4K bundle.
Unity build: {build.strip().splitlines()[-1]}
Reports: build_out/test20_cab_materials/validation.txt and build_report.txt.
Unity shader/import/render checks:
{review.strip()}

VISUAL REVIEW
Offline previews cover daylight, warm cab light, wide seats and close weave,
backhead, floor and rear liner. Close-up weave is intentionally subtle at
normal viewing distance. These previews prove editor appearance only.

PENDING GAME ACCEPTANCE
Load the candidate on a NEW engine/tender after closing the game for installation.
Check normal cab and lamp lighting, seated readability, carpet joins, texture
shimmer at movement/distance, smoothness under native weather and both paint
radio targets. Check existing controls, gauges, glass, water columns, fire and
FUEL CUT/FUEL FLOW indications, save/reload and performance. No acceptance claim
has been made for these checks, and no functional controls were intentionally changed.

REPRODUCTION AND ROLLBACK
Use the bundled Python runtime with tools/cab_materials.py author, verify,
integrate; integrate only while Unity is closed. Never re-unwrap or re-bake.
Then unity_src/Build.ps1 -OutputName test20_cab_materials; wait for exit before
unity_src/ReviewCabMaterials.ps1. Review uses instantiated copies, saves no scene
or prefab and does not deploy. tools/audit_cab_materials_bundle.py audits output.
sources/ retains original maps, locked blend/layout, shader/build source and
documents. source_hashes.json records original SHA-256; delivery_hashes.json
records this delivery. To roll back this cab pass, restore the six preserved
cab/engine PNG maps and only the preserved cab shader/texture-importer sources,
synchronize textures into Unity Assets/5AT/Textures, and rebuild. Do not restore
the historical Build.cs or unrelated control/release files over the other chat's
changes. The preserved 0.1.18 bundle is also available in
sources/build_out/test19_paint_uv/PROTO 5AT/ccl_bundle. Preserve installed .17
unless a separate deployment is requested. The supplied Paint Kit ZIP is intact.
'''
(OUT/'INTEGRATION_AND_VALIDATION.txt').write_text(text,encoding='utf-8')
print('Contact sheet, review gallery, delivery hashes and handover written.')
