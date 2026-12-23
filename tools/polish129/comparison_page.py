"""Build a local side-by-side review from actual native frames, never renders."""
from capture_baseline import R,OUT
import json,html
def main():
    sections=[]
    for folder,views,title in [('native_cleanup',['boiler_casings','front_side_contour','cab_inside'],'Confirmed-defect cleanup'),('native_waterglass_v3_studio',['cab_inside'],'One left water-glass pilot · studio lighting')]:
        p=OUT/folder;report=p/'native-pilot.json'
        if not report.exists():continue
        result=json.loads(report.read_text());assert result['status']!='failed',result
        for path in ['Forward','DeferredShading']:
            for view in views:
                files=[p/(path+'_'+view+'_'+state+'.png') for state in ['baseline','ao_on']]
                assert all(f.exists() for f in files)
                sections.append('<h2>'+html.escape(title+' · '+path+' · '+view)+'</h2><div class="pair">'+''.join('<figure><img src="'+f.relative_to(OUT).as_posix()+'"><figcaption>'+label+'</figcaption></figure>' for f,label in zip(files,['Baseline','Candidate']))+'</div>')
    text='''<!doctype html><meta charset="utf-8"><title>CP129 native pilot comparisons</title><style>body{background:#17232b;color:#edf3f6;font:16px/1.5 system-ui;margin:30px}h1{font-size:28px}h2{font-size:20px;margin-top:40px}.pair{display:flex;gap:16px}figure{margin:0;flex:1;min-width:0}img{width:100%}figcaption{padding:8px}a{color:#8ee3ef}.warning{color:#ffd58e}</style><h1>CP129 native pilot comparisons</h1><p class="warning">Work in progress. These are bounded static Editor views, not final visual acceptance, gameplay, VR or performance evidence. Full geometry polishing is incomplete.</p><p><a href="routing-overlay.html">Pre-modelling routing proposal</a> · <a href="INTEGRATION_AND_STATUS.md">Exact scope and remaining work</a></p>'''+''.join(sections)
    (OUT/'comparisons.html').write_text(text,encoding='utf-8')
if __name__=='__main__':main()
