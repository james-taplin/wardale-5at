from pathlib import Path
import shutil,html
R=Path(__file__).resolve().parents[2];P=R/'reference/cp132_tender';D=Path('B:/GitHub repo/ccl_5AT/reviews/5AT Tender Structure Review 28 Oct 2026');D.mkdir(exist_ok=True)
cards=[]
for name,label in [('side','Sideframe and secondary suspension'),('quarter','Front bogie and fixed body support'),('bearing','Bearing and pivot interface'),('rear','Rear bogie')]:
 images=[]
 for state,title in [('baseline','Before — public 1.1'),('ao_on','After — geometry candidate')]:
  src=P/'inspection-native'/f'DeferredShading_tender132_{name}_{state}.png';dest=D/(name+'_'+state+'.png');shutil.copy2(src,dest)
  images.append(f'<figure><figcaption>{title}</figcaption><a href="{dest.name}"><img src="{dest.name}" alt="{html.escape(label)} {state}"></a></figure>')
 cards.append(f'<section><h2>{label}</h2><div class="pair">'+''.join(images)+'</div></section>')
doc='''<!doctype html><meta charset="utf-8"><title>5AT tender structure review</title><style>body{margin:0;background:#111923;color:#e0e9ef;font:16px/1.6 system-ui}main{max-width:1600px;margin:auto;padding:32px}h1{font-size:30px}p{max-width:1000px;color:#becbd5}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0;background:#202c37}figcaption{padding:12px}img{width:100%;display:block}section{margin:35px 0}a{color:#8ec8e9}@media(max-width:850px){.pair{grid-template-columns:1fr}}</style><main><h1>Tender structure refinement</h1><p>Matched native Unity renders of the actual exported bundles with the same camera lighting paint and Strong AO settings. A camera-mounted inspection fill reveals the dark chassis finish. Click any view for full size.</p><p>The bogies already pivot natively. The changes make that structure visible: flanged sideframes with lightening openings, web stiffeners, built-up centre bolsters and concentric bearing flanges. Fixed saddles remain attached to the tender body. Existing chassis material, paint maps and physics are retained.</p><p>Staged for review only — installed game and public 1.1 ZIPs are unchanged. Existing AO remains; new vertices sample neutral white rather than unrelated old shadows. No fresh AO bake or continuous driving test is claimed.</p>'''+''.join(cards)+'</main>'
(D/'index.html').write_text(doc,encoding='utf-8');print(D/'index.html')
