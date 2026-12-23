"""Portable gallery of unretouched Unity renders; never edits image pixels."""
from pathlib import Path
import shutil,json,hashlib,html
R=Path(__file__).resolve().parents[2]
OUT=Path('B:/GitHub repo/ccl_5AT/reviews/5AT Installed 3D Review 26 Oct 2026')
EXTERIOR=R/'reference/cp123_installed_visuals_v2'
CAB=R/'reference/cp123_installed_cab_views'
SKINS=R/'reference/cp122_dark_reflectors/concept_SM'

def main():
 OUT.mkdir(exist_ok=True);manifest=[]
 def img(source,group,caption):
  folder=OUT/group;folder.mkdir(exist_ok=True);destination=folder/source.name;shutil.copy2(source,destination)
  assert hashlib.sha256(source.read_bytes()).digest()==hashlib.sha256(destination.read_bytes()).digest()
  path=destination.relative_to(OUT).as_posix();manifest.append(dict(path=path,source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
  return '<figure><a href="'+html.escape(path)+'" target="_blank"><img loading="lazy" src="'+html.escape(path)+'" alt="'+html.escape(caption)+'"></a><figcaption>'+html.escape(caption)+'</figcaption></figure>'
 sections=[]
 def section(title,body):sections.append('<section><h2>'+html.escape(title)+'</h2>'+body+'</section>')
 views=['01_whole_front_threequarter','02_left_profile','03_front_sweep_and_lamps','04_front_side_contour','05_boiler_casings','06_casing_side_join','07_covers_and_straps','08_rear_threequarter']
 section('Installed build — actual materials and retained AO','<div class="grid">'+''.join(img(EXTERIOR/('installed_textured_AO_on_'+v+'.png'),'exterior',v.replace('_',' '))for v in views)+'</div>')
 comparison=''
 for v in ['03_front_sweep_and_lamps','05_boiler_casings']:
  comparison+='<h3>'+html.escape(v.replace('_',' '))+'</h3><div class="grid">'+img(EXTERIOR/('installed_textured_AO_on_'+v+'.png'),'exterior','Installed materials — existing AO ON')+img(EXTERIOR/('installed_textured_AO_off_'+v+'.png'),'exterior','Same camera and materials — AO OFF diagnostic')+'</div>'
 section('Separate existing AO from paint and geometry',comparison)
 body=''
 for v in ['03_front_sweep_and_lamps','04_front_side_contour','05_boiler_casings','06_casing_side_join','07_covers_and_straps']:
  body+='<h3>'+html.escape(v.replace('_',' '))+'</h3><div class="grid">'+img(EXTERIOR/('previous_101_clay_'+v+'.png'),'exterior','Earlier 1.0.1-beta geometry — same grey material and lights')+img(EXTERIOR/('installed_clay_'+v+'.png'),'exterior','Currently installed geometry — same grey material and lights')+'</div>'
 section('Geometry comparison — earlier release beside installed model',body)
 section('Distant model detail — LOD2','<div class="grid">'+''.join(img(EXTERIOR/('installed_clay_LOD2_'+v+'.png'),'exterior','Installed LOD2 geometry — '+v.replace('_',' '))for v in ['03_front_sweep_and_lamps','05_boiler_casings'])+'</div>')
 section('Cab and tender cubby','<p>Actual installed geometry. Studio lighting, AO off. Cubby light states and gauge needle poses are set for the render; these are not gameplay screenshots.</p><div class="grid">'+''.join(img(CAB/(name+'.png'),'cab',caption)for name,caption in [('rear_door_window_and_cubby_switch','Rear door glazing, seal and CUBBY switch'),('cubby_studio_forced_off','Tender cubby — lamp off'),('cubby_studio_forced_on','Tender cubby — lamp on'),('water_gauge_native_formula_50','Tender water gauge — render pose 50 percent'),('cab_control_visuals','Backhead control context'),('cab_floor_control_visuals','Floor control context')])+'</div>')
 body=''
 for part in ['handwheel','brake_grip','whistle_grip','tender_handbrake']:
  body+='<h3>'+part.replace('_',' ')+'</h3><div class="grid">'+img(CAB/('geometry_'+part+'_baseline.png'),'cab','Earlier 1.0.1-beta geometry')+img(CAB/('geometry_'+part+'_candidate.png'),'cab','Currently installed geometry')+'</div>'
 section('Control geometry — matched closeups',body)
 section('Separate 4K concept paints','<p>Earlier static Skin Manager fixture renders from the exact installed bundle and identical installed PNG files. Different studio lighting from the matched geometry comparisons above.</p><div class="grid">'+''.join(img(SKINS/(theme+'_ao_on_'+view+'.png'),'skins',theme+' — '+view.replace('_',' '))for theme in ['ConceptRoyalBlue','ConceptWhiteLine']for view in ['threequarter','front_steps','side_left','tender_wordmark'])+'</div>')
 page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>5AT installed model — 3D review</title><style>body{background:#181d23;color:#e6ebef;font:16px/1.5 system-ui;margin:0}main{max-width:1650px;margin:auto;padding:26px}h1{font-size:30px}h2{font-size:24px;border-top:1px solid #53606d;padding-top:22px}h3{font-size:18px;font-weight:500}a{color:#9dcef5}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}figure{margin:0 0 18px;background:#252b32;border:1px solid #45515d;border-radius:5px;overflow:hidden}img{display:block;width:100%;height:auto}figcaption{padding:10px 14px}.note{padding:16px;border-left:4px solid #e1b365;background:#2c2c2b}@media(max-width:800px){.grid{grid-template-columns:1fr}main{padding:14px}}</style><main><h1>5AT — actual installed model, 26 October 2026</h1><p>Open any image for the original full-resolution PNG. The grey renders isolate geometry; coloured renders show the current finish. All pictures are native Unity 3D renders with no AI image generation, image retouching or model corrections.</p><p class="note">This gallery is evidence for inspection, not a quality approval. Existing AO remains installed as requested. Visible lining streaks, glossy nose smears, front seams and casing transitions still need judgement. Grey materials and AO-off settings are temporary review states only. Cubby lighting and gauge poses are staged for the render. No installed model, physics, controls or textures were changed to create these pictures.</p>'''+''.join(sections)+'''<p>Installed bundle SHA256 872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b. Individual sources and hashes are recorded in manifest.json.</p></main></html>'''
 (OUT/'index.html').write_text(page,encoding='utf-8')
 (OUT/'manifest.json').write_text(json.dumps(dict(installed_bundle_sha256='872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b',files=manifest),indent=2)+'\n')
 print(json.dumps(dict(gallery=str(OUT/'index.html'),images=len({m['path']for m in manifest}),copied_images_byte_exact=True)))

if __name__=='__main__':main()
