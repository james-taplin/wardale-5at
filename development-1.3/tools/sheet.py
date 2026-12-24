"""Joins pictures into one labelled sheet: python sheet.py out.jpg WIDTHxHEIGHT "label=file" ..."""
import sys; from PIL import Image, ImageDraw, ImageFont
w, h = map(int, sys.argv[2].split('x')); A = [a.split('=', 1) for a in sys.argv[3:]]; o = Image.new('RGB', (2 * w, (len(A) + 1) // 2 * h)); D = ImageDraw.Draw(o); f = ImageFont.truetype('arial.ttf', 24)
for i, (t, p) in enumerate(A): x, y = w * (i % 2), h * (i // 2); o.paste(Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); b = D.textlength(t, font=f); D.rectangle((x, y, x + b + 20, y + 36), fill=(0, 0, 0)); D.text((x + 10, y + 4), t, font=f, fill=(255, 255, 255))
o.save(sys.argv[1], quality=88)
