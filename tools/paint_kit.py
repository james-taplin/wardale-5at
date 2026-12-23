"""Publish paint templates directly from the UVs used by Blender and Unity.
No illustrative or inferred layouts: the JSON is emitted by the actual builders.
"""
from pathlib import Path
import json, csv, colorsys, io, zipfile, hashlib, html, sys
from xml.etree.ElementTree import Element, SubElement, tostring
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build_out/test19_paint_uv'
OUT=ROOT/'Paint Kit'
OUT.mkdir(exist_ok=True)
layouts=json.loads((ROOT/'renders/textured_current/paint_layout.json').read_text())
for row in json.loads((BUILD/'fitting_uv_layout.json').read_text())['faces']:
    layouts[row['group']].append({'object':row['part']+' / face '+str(row['face']), 'material':'final fittings',
                                  'polygon':row['face'],'uv':[[p['x'],p['y']] for p in row['uv']]})

def rgba_png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()

def ora(path,size,base,wire,ids,labels):
    root=Element('image',{'version':'0.0.3','w':str(size),'h':str(size),'name':'5AT paint template'})
    stack=SubElement(root,'stack')
    layers=[('Labels — HIDE before export',labels,False),('UV wire — HIDE before export',wire,True),
            ('Part colours — guide only',ids,False),('Your paint',Image.new('RGBA',(size,size)),True),('Base paint',base,True)]
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr('mimetype','image/openraster',compress_type=zipfile.ZIP_STORED)
        for i,(name,im,visible) in enumerate(layers):
            source=f'data/layer{i}.png';z.writestr(source,rgba_png(im))
            SubElement(stack,'layer',{'name':name,'src':source,'opacity':'1.0','visibility':'visible' if visible else 'hidden',
                                     'composite-op':'svg:src-over','x':'0','y':'0'})
        z.writestr('stack.xml',tostring(root,encoding='utf-8',xml_declaration=True))
        merged=Image.alpha_composite(base,wire);z.writestr('mergedimage.png',rgba_png(merged))
        merged.thumbnail((256,256));z.writestr('Thumbnails/thumbnail.png',rgba_png(merged))

report={'base_resolution':4096,'template_resolutions':[2048,4096], 'atlases':[],
        'layout_note':'All sizes use identical normalized UV coordinates. PNG/SVG origin top left; UV origin bottom left.'}
previews=[]
for group,faces in layouts.items():
    folder=OUT/('Cab' if group=='cab' else 'Exterior')/group;folder.mkdir(parents=True,exist_ok=True)
    parts=sorted(set(f['object'] for f in faces));index={p:i+1 for i,p in enumerate(parts)}
    colours={p:tuple(round(c*255) for c in colorsys.hsv_to_rgb((i*.61803398875)%1,.50,.9))+(255,) for i,p in enumerate(parts)}
    base=Image.open(ROOT/f'textures/5AT_{group}_albedo.png').convert('RGBA')
    assert base.size==(4096,4096)
    for mode in ('albedo','metallic','normal'):
        source=ROOT/f'textures/5AT_{group}_{mode}.png'
        (folder/f'5AT_{group}_{mode}_4K.png').write_bytes(source.read_bytes())
    with (folder/'part_legend.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['ID','Part','Guide colour','Original materials'])
        for p in parts:writer.writerow([index[p],p,'#'+''.join(f'{c:02x}' for c in colours[p][:3]),'; '.join(sorted(set(x['material'] for x in faces if x['object']==p)))])
    edges=set();centres={};ranges=[]
    for f in faces:
        poly=f['uv'];ranges.extend(poly)
        area=abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly))))/2
        if area>centres.get(f['object'],(0,None))[0]:centres[f['object']]=(area,tuple(sum(v[k] for v in poly)/len(poly) for k in (0,1)))
        for a,b in zip(poly,poly[1:]+poly[:1]):
            a=tuple(round(v,7) for v in a);b=tuple(round(v,7) for v in b)
            edges.add(tuple(sorted((a,b))))
    assert all(-.0001<=x<=1.0001 and -.0001<=y<=1.0001 for x,y in ranges)
    for size in (2048,4096):
        label='2K' if size==2048 else '4K'
        wire=Image.new('RGBA',(size,size));dw=ImageDraw.Draw(wire)
        ids=Image.new('RGBA',(size,size));di=ImageDraw.Draw(ids)
        labels=Image.new('RGBA',(size,size));dl=ImageDraw.Draw(labels)
        def xy(p):return (p[0]*size,(1-p[1])*size)
        for f in faces:di.polygon([xy(p) for p in f['uv']],fill=colours[f['object']])
        for a,b in edges:dw.line([xy(a),xy(b)],fill=(255,255,255,180),width=1)
        font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16 if size==2048 else 24)
        for p,(_,centre) in centres.items():
            x,y=xy(centre);text=str(index[p]);box=dl.textbbox((x,y),text,font=font,anchor='mm')
            dl.rectangle((box[0]-3,box[1]-2,box[2]+3,box[3]+2),fill=(255,247,216,235));dl.text((x,y),text,font=font,fill=(20,24,28,255),anchor='mm')
        wire.save(folder/f'UV_wire_{label}.png');ids.save(folder/f'Part_colours_{label}.png');labels.save(folder/f'Part_labels_{label}.png')
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 1 1">',
             '<title>5AT '+group+' — identical normalized UV layout at 2K and 4K</title>',
             '<g fill="none" stroke="#222" stroke-width="'+str(1/size)+'">']
        for a,b in sorted(edges):svg.append(f'<path d="M{a[0]:.7f},{1-a[1]:.7f} L{b[0]:.7f},{1-b[1]:.7f}"/>')
        svg.extend(['</g>','</svg>']);(folder/f'UV_wire_{label}.svg').write_text('\n'.join(svg),encoding='utf-8')
        paint=base if size==4096 else base.resize((size,size),Image.Resampling.LANCZOS)
        ora(folder/f'5AT_{group}_paint_{label}.ora',size,paint,wire,ids,labels)
        if size==2048:
            preview=Image.alpha_composite(Image.alpha_composite(ids,wire),labels);preview.thumbnail((900,900));preview.save(folder/'layout_preview.png');previews.append((group,preview))
    report['atlases'].append({'name':group,'parts':len(parts),'polygons':len(faces),'unique_edges':len(edges),
                             'min_uv':[min(p[k] for p in ranges) for k in (0,1)],'max_uv':[max(p[k] for p in ranges) for k in (0,1)]})
    print('Published',group,flush=True)
canvas=Image.new('RGB',(2700,970),(28,32,40));draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',32)
for i,(group,preview) in enumerate(previews):
    canvas.paste(preview,(i*900,60),preview);draw.text((i*900+20,15),{'engine':'LOCOMOTIVE EXTERIOR','tender':'TENDER EXTERIOR','cab':'CAB INTERIOR'}[group],font=font,fill='white')
canvas.save(OUT/'UV_layout_overview.png')
(OUT/'template_manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
