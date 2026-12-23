"""Generate original, numerically specified instrument and label artwork."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures';OUT.mkdir(exist_ok=True)
S=2048;CELL=512
im=Image.new('RGBA',(S,S),(238,234,220,255));d=ImageDraw.Draw(im)
FONT=Path('C:/Windows/Fonts/arial.ttf');BOLD=Path('C:/Windows/Fonts/arialbd.ttf')
def font(size,bold=False):return ImageFont.truetype(str(BOLD if bold else FONT),size)
def text(x,y,value,size=24,fill=(25,29,32),bold=False):d.text((x,y),str(value),font=font(size,bold),fill=fill,anchor='mm')
gauges=[('boiler_pressure','BOILER','psi',350,14,270,305),('steam_chest','STEAM CHEST','psi',350,14,270,None),
('speedometer','SPEED','km/h',200,20,270,None),('brake_duplex','PIPE / RESERVOIR','bar',10,10,270,None),
('brake_cylinder','BRAKE CYLINDER','bar',6,12,270,None),('oil_level','FUEL','%',100,10,270,None),
('steam_temp','BOILER TEMP','C',500,10,270,None),('battery_volts','BATTERY','V',90,9,120,None)]
manifest={'size':S,'gauges':{},'labels':{}}
for index,(name,title,unit,maximum,steps,sweep,red) in enumerate(gauges):
    x=(index%4)*CELL;y=(index//4)*CELL;cx=x+256;cy=y+256
    d.ellipse((x+12,y+12,x+500,y+500),fill=(241,237,223),outline=(35,40,44),width=5)
    def point(a,r):a=math.radians(a);return(cx+math.sin(a)*r,cy-math.cos(a)*r)
    for k in range(steps+1):
        angle=-sweep/2+sweep*k/steps;major=(k%2==0 or k==steps) if name!='battery_volts' else k%3==0
        d.line((point(angle,217),point(angle,184 if major else 198)),fill=(27,31,34),width=5 if major else 3)
        if major:
            px,py=point(angle,155);text(px,py,round(maximum*k/steps),32,bold=True)
    if red:
        angle=-sweep/2+sweep*red/maximum;d.line((point(angle,215),point(angle,175)),fill=(180,23,24),width=8)
    text(cx,cy+52,title,21 if len(title)>12 else 25,bold=True)
    text(cx,cy+87,unit,25)
    if name=='brake_duplex':text(cx,cy+121,'RED PIPE / BLACK RES',16)
    text(cx,cy+176,'5AT',19,bold=True)
    manifest['gauges'][name]=[x,y,CELL,CELL]
labels=['OIL FEED','ATOMISER','FEED PUMP','BLOWER','GENERATOR','LUBRICATOR','IGNITION',
        'R-OFF-F','CAB','BUZZER','WIPERS','AIR', 'ELECTRICAL SERVICES','MAIN','LIGHTS','AUX','BUZZ',
        '72 V AUXILIARY SYSTEM','CHARGE','FUEL','WATER','BRAKE CUTOUT']
for i,name in enumerate(labels):
    w,h=512,112;x=(i%4)*w;y=1024+(i//4)*h
    d.rounded_rectangle((x+8,y+8,x+w-8,y+h-8),radius=12,fill=(23,29,35),outline=(162,167,165),width=3)
    text(x+w/2,y+h/2,name,28 if len(name)>15 else 36,fill=(236,233,214),bold=True)
    manifest['labels'][name]=[x,y,w,h]
im.save(OUT/'5AT_instruments.png')
(OUT/'instrument_layout.json').write_text(json.dumps(manifest,indent=2))
print('Created 8 calibrated dials and',len(labels),'labels')

