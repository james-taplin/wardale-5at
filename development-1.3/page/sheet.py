"""python sheet.py OUT.jpg "label=picture" ...   catalogue pages side by side"""
import sys
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype('arialbd.ttf', 30); P = [a.split('=', 1) for a in sys.argv[2:]]; im = Image.new('RGB', (len(P) * 1020 - 20, 1344), (30, 30, 30)); d = ImageDraw.Draw(im)
for i, (t, p) in enumerate(P): im.paste(Image.open(p).resize((1000, 1294), Image.LANCZOS), (i * 1020, 50)); d.text((i * 1020 + 10, 8), t, font=f, fill='white')
im.save(sys.argv[1], quality=90)
