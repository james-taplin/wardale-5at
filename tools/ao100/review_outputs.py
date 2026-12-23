"""Matched exported-bundle pixel diffs and labelled source-image contacts."""
from pathlib import Path
import json,numpy as np,argparse
from PIL import Image,ImageDraw,ImageFont
R=Path(r'B:\GitHub repo\ccl_5AT');P=R/'reference/cp100_geometry_ao';ap=argparse.ArgumentParser();ap.add_argument('--dir',default='review_full');args=ap.parse_args();D=P/args.dir;out=P/('previews' if args.dir=='review_full' else args.dir+'_previews');out.mkdir(exist_ok=True)
report=json.loads((D/'native-pilot.json').read_text());assert report['status']!='failed',report.get('exception');font=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',22);small=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',16);results=[]
for file in D.glob('*_baseline.png'):
 stem=file.name.removesuffix('_baseline.png');off=D/(stem+'_ao_off.png');on=D/(stem+'_ao_on.png');assert off.exists() and on.exists();base=np.asarray(Image.open(file).convert('RGB'));aooff=np.asarray(Image.open(off).convert('RGB'));aoon=np.asarray(Image.open(on).convert('RGB'));diff=np.abs(base.astype(float)-aooff.astype(float));effect=np.abs(aooff.astype(float)-aoon.astype(float));entry=dict(view=stem,baseline_vs_off_mean_byte=float(diff.mean()),baseline_vs_off_max_byte=float(diff.max()),pixels_with_any_channel_delta_above1=int((diff.max(2)>1).sum()),off_vs_on_mean_byte=float(effect.mean()),off_vs_on_max_byte=float(effect.max()));results.append(entry)
 # No changes to source captures: compositing/resizing for contact only.
 contact=Image.new('RGB',(1800,488),(24,27,30));draw=ImageDraw.Draw(contact)
 for i,(path,label) in enumerate([(file,'Baseline'),(off,'AO OFF  preservation check'),(on,'AO ON')]):
  im=Image.open(path).convert('RGB').resize((600,450),Image.Resampling.LANCZOS);contact.paste(im,(i*600,38));draw.text((i*600+14,6),label,font=font,fill=(240,240,240))
 contact.save(out/(stem+'_matched.png'))
(D/'pixel-diffs.json').write_text(json.dumps(dict(status='measured_requires_independent_visual_review',rows=results),indent=2));print(json.dumps(results,indent=2))
# Compact independent-review index; originals remain full-size beside it.
chosen=['DeferredShading_cab_inside','DeferredShading_cab_wall','DeferredShading_cab_rear','DeferredShading_cab_exterior','DeferredShading_rod_frame','DeferredShading_tender','DeferredShading_distant','DeferredShading_open_cab_wall','DeferredShading_proxy_cab_inside']
thumbs=[]
for stem in chosen:
 file=out/(stem+'_matched.png')
 if file.exists():thumbs.append((stem,Image.open(file).resize((1200,325),Image.Resampling.LANCZOS)))
sheet=Image.new('RGB',(1200,len(thumbs)*350),(24,27,30));draw=ImageDraw.Draw(sheet)
for i,(name,im) in enumerate(thumbs):draw.text((12,i*350+2),name,font=small,fill='white');sheet.paste(im,(0,i*350+25))
sheet.save(out/'review_index.jpg',quality=94)
