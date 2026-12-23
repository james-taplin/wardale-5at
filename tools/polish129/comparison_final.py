from pathlib import Path
import json,html
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp129_polish'
def main():
 receipt=json.loads((R/'build_out/polish129_ao_final/candidate-receipt.json').read_text());sections=[]
 for folder,title in [('native_final_DVRT_New','DVRT New'),('native_final_DVRT','DVRT'),('native_final_clay','Clay')]:
  p=P/folder;j=json.loads((p/'native-pilot.json').read_text());assert j['status']!='failed'
  views=['polish_drain_right','polish_drain_left','cab_inside','polish_gauges','polish_cabinet','cab_rear','cab_wall','polish_spring_detail','polish_louver','rod_frame','polish_swoosh','body','front_sweep','boiler_casings','tender','tender_vestibule','distant']
  rows=[]
  for view in views:
   files=[p/('DeferredShading_'+view+'_'+state+'.png')for state in ['baseline','ao_on']]
   if not all(f.exists()for f in files):continue
   rows.append('<h3>'+html.escape(view.replace('polish_','').replace('_',' '))+'</h3><div class="pair">'+''.join('<figure><a href="'+f.relative_to(P).as_posix()+'"><img loading="lazy" src="'+f.relative_to(P).as_posix()+'"></a><figcaption>'+label+'</figcaption></figure>'for f,label in zip(files,['Exact CP128 · AO 0.7','Polish129 · fresh AO 1.0']))+'</div>')
  lodrows=[]
  for view in ['body','polish_spring_detail','polish_louver','polish_gauges','polish_swoosh']:
   for lod in range(3):
    files=[p/(f'DeferredShading_detail_{view}_LOD{lod}_{state}.png')for state in ['baseline','ao_on']]
    if not all(f.exists()for f in files):continue
    lodrows.append('<h3>'+html.escape(view.replace('polish_','').replace('_',' '))+f' · LOD{lod}</h3><div class="pair">'+''.join('<figure><a href="'+f.relative_to(P).as_posix()+'"><img loading="lazy" src="'+f.relative_to(P).as_posix()+'"></a><figcaption>'+label+'</figcaption></figure>'for f,label in zip(files,['Exact CP128','Polish129']))+'</div>')
  sections.append('<details '+('open'if title=='DVRT New'else'')+'><summary>'+title+'</summary>'+''.join(rows)+('<details><summary>Matched LOD detail checks</summary>'+''.join(lodrows)+'</details>'if lodrows else'')+'</details>')
 travel=[]
 for view in ['controls','cabinet','door_windows','door_windows_right','rear_door','roof_hatch_inside','roof_hatch_outside','tender_openings','tender_openings_right']:
  files=[P/'native_final_controls'/f'pose_{f}_{view}.png'for f in ['0.0','0.5','1.0']]
  assert all(f.exists()for f in files),view
  travel.append('<h3>'+view.replace('_',' ')+'</h3><div class="pair">'+''.join('<figure><a href="'+f.relative_to(P).as_posix()+'"><img loading="lazy" src="'+f.relative_to(P).as_posix()+'"></a><figcaption>'+label+'</figcaption></figure>'for f,label in zip(files,['Minimum','Middle','Maximum']))+'</div>')
 sections.append('<details><summary>Exported travel limits</summary>'+''.join(travel)+'</details>')
 native=[]
 for folder,report,label in [('native_final_serialization','serialization-checks.json','Exact CCL custom serialization and negative control'),('native_final_controls','checks.json','Controls, gauges, MAIN and connections'),('native_final_contracts','native-contracts.json','Private AO, repaint, emission and wet shaders'),('native_final_repair','repair-contracts.json','Damage and repair'),('native_final_optional','native-skin-review.json','Optional liveries')]:
  j=json.loads((P/folder/report).read_text());assert j['status']!='failed';native.append('<li><a href="'+folder+'/'+report+'">'+label+'</a></li>')
 page='''<!doctype html><meta charset="utf-8"><title>5AT polish129 native comparisons</title><style>body{background:#17232b;color:#edf3f6;font:16px/1.5 system-ui;margin:30px auto;max-width:1600px;padding:0 20px}h1{font-size:28px}h3{font-size:19px;margin-top:32px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0;min-width:0}img{width:100%;display:block}figcaption{padding:8px}a{color:#8ee3ef}summary{font-size:24px;cursor:pointer;padding:16px 0}code{overflow-wrap:anywhere}.note{color:#ffd58e}@media(max-width:800px){.pair{grid-template-columns:1fr}}</style><h1>Wardale 5AT · polish129</h1><p>Matched native Unity views of the exact CP128 baseline and the corrected final candidate. Click an image for full resolution. Both geometry and AO changed; the requested final strength is1.0.</p><p class="note">Static Editor evidence. Live driving, continuous motion, VR and frame-time performance are not established by these captures. Seats remain a separate reviewed change.</p>'''
 page+='<p>Final bundle SHA256: <code>'+receipt['candidate_sha256']+'</code></p><p><a href="routing-as-built.html">As-built routing</a> · <a href="routing-overlay.html">Original routing proposal</a> · <a href="FINAL_REPORT.md">Change list, costs and limits</a></p><ul>'+''.join(native)+'</ul>'+''.join(sections)
 (P/'comparisons.html').write_text(page,encoding='utf-8');print('Final native comparison page written')
if __name__=='__main__':main()
