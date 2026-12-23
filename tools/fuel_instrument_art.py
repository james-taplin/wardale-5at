"""Original 5AT instrument faces; deterministic artwork, no source model edits."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
out = root / 'textures'
out.mkdir(exist_ok=True)
font = 'C:/Windows/Fonts/arialbd.ttf'
ink = (30, 35, 37)
paper = (230, 226, 205)

image = Image.new('RGB', (1024, 1024), paper)
d = ImageDraw.Draw(image)
d.ellipse((24, 24, 1000, 1000), outline=ink, width=5)
for value in range(31):
    a = math.radians(-135 + 270 * value / 30)
    def pt(r): return (512 + r * math.sin(a), 512 - r * math.cos(a))
    major = value % 5 == 0
    d.line((pt(405 if major else 435), pt(470)), fill=ink, width=8 if major else 4)
    if major:
        d.text(pt(352), str(value), font=ImageFont.truetype(font, 66), fill=ink, anchor='mm')
d.text((512, 700), 'FUEL FLOW', font=ImageFont.truetype(font, 72), fill=ink, anchor='mm')
d.text((512, 787), 'L / min', font=ImageFont.truetype(font, 61), fill=ink, anchor='mm')
d.text((512, 855), 'METERED FEED', font=ImageFont.truetype(font, 30), fill=ink, anchor='mm')
image.save(out / '5AT_fuel_flow.png')

label = Image.new('RGB', (512, 160), (25, 30, 32))
d = ImageDraw.Draw(label)
d.rounded_rectangle((4, 4, 508, 156), radius=10, outline=(190, 180, 147), width=4)
d.text((256, 80), 'FUEL CUT', font=ImageFont.truetype(font, 74), fill=paper, anchor='mm')
label.save(out / '5AT_fuel_cut_label.png')
print('Fuel flow face and FUEL CUT label generated.')
