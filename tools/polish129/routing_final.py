from pathlib import Path
import json,html
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp129_polish'
def main():
 j=json.loads((P/'routing-proposal.json').read_text());j['status']='As-built visible routing and concealed-continuation design record; static native pose review only'
 j['geometry_sha256']='118d0ef847e3b568d6529e9d1aaf6b34cc47ffd5f779c6da15419be88bfac2db'
 for row in j['routes']:
  row['status']='Design interpretation; short visible connections supported on existing fixed equipment'
  if row['id']=='E2':row['support_continuation']='Fixed terminal strip and duct returns contain short complete wire entries. Door services remain concealed at the hinge-side entry; no free loop was added. Cabinet panel returns, hinges and latch follow the existing moving parent.'
  if row['id']=='P1':row['support_continuation']='Existing concealed instrument connections retained. Refined cases and restrained mount fixings do not join unrelated pressure systems or obstruct dial faces.'
  if row['id']=='T1':row['support_continuation']='Existing native fuel connection retained. Only fixed oil-master gland/pipe entry refined. Existing articulated drawbar, gangway and connection behavior tested separately; no speculative dangling hose added.'
  if row['id']=='G3L/R':row['support_continuation']='Each lower-block tee drops briefly into a rounded rearward bend and seated backhead penetration. The supported drain continues behind cladding through a below-floor sleeve. The rejected exposed vertical route crossing COMP ON has been removed. Static min/mid/max views preserve the existing controls; no live continuous-motion claim.'
 j['limits']=['Concealed services are design interpretations, not recovered prototype routing.','Current operator seats, brackets and footrests remain absent; restoration explicitly deferred to a separate reviewed change.','Static views and native fixtures do not establish live gameplay or VR acceptance.']
 (P/'routing-as-built.json').write_text(json.dumps(j,indent=2)+'\n')
 image='native_final_controls/pose_1.0_controls.png';assert(P/image).exists()
 labels=[('S1',600,120,970,85),('G1L/R',455,260,220,240),('G2L/R',455,450,220,440),('G3L/R',750,470,1000,440),('F1',520,510,220,540),('S2',665,510,1000,525),('E1',600,580,1000,590),('S3',835,360,1010,340),('P1',600,220,1000,210)]
 svg='<svg viewBox="0 0 1200 900" role="img" aria-label="As-built service locations"><image href="'+image+'" width="1200" height="900"/>'
 for tag,x,y,tx,ty in labels:svg+=f'<path d="M{x},{y} L{tx},{ty}" stroke="#77e4ef" stroke-width="2"/><circle cx="{x}" cy="{y}" r="5" fill="#77e4ef"/><rect x="{tx-45}" y="{ty-16}" width="90" height="30" rx="5" fill="#10252e"/><text x="{tx}" y="{ty+6}" text-anchor="middle" fill="white" font-size="18">{tag}</text>'
 svg+='</svg>'
 table='<table><tr><th>Route</th><th>Source and destination</th><th>Support and continuation</th></tr>'+''.join('<tr><td>'+html.escape(row['id']+' — '+row['assembly'])+'</td><td>'+html.escape(row['source_destination'])+'</td><td>'+html.escape(row['support_continuation'])+'</td></tr>'for row in j['routes'])+'</table>'
 page='<!doctype html><meta charset="utf-8"><title>5AT polish129 as-built services</title><style>body{background:#142028;color:#eaf0f4;font:16px/1.5 system-ui;max-width:1300px;margin:30px auto;padding:0 24px}svg{width:100%}table{border-collapse:collapse}td,th{border:1px solid #52616a;padding:12px;text-align:left;vertical-align:top}a{color:#77e4ef}</style><h1>As-built service routing</h1><p>Visible source/destination connections and credible concealed continuations. These are design interpretations, not prototype plumbing drawings. <a href="routing-overlay.html">Original pre-modelling overlay</a>.</p>'+svg+'<p>Cabinet E2, lamp routes E3 and tender T1 are outside this front-facing view; see their separate native views in the comparison page.</p>'+table+'<p>'+html.escape(' '.join(j['limits']))+'</p>'
 (P/'routing-as-built.html').write_text(page,encoding='utf-8')
if __name__=='__main__':main()

