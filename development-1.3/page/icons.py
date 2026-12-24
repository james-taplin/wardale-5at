"""Draws the 5AT's own small pictures in the plain flat style the game uses: engine and tender for the catalogue, and the licence badge.
python icons.py OUT_FOLDER"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; S = 8; os.makedirs(OUT, exist_ok=True)
BLUE, DEEP, ORANGE, DARK, GLASS, BLACK, STEEL = (36, 84, 170), (17, 43, 98), (222, 128, 14), (40, 42, 45), (24, 26, 28), (0, 0, 0), (150, 154, 158)


class Pic:
    def __init__(s, w, h): s.im = Image.new('RGBA', (w * S, h * S)); s.d = ImageDraw.Draw(s.im); s.size = (w, h)
    def box(s, x0, y0, x1, y1, c, r=0, corners=(1, 1, 1, 1)): s.d.rounded_rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], r * S, fill=c + (255,), corners=tuple(map(bool, corners)))
    def poly(s, pts, c): s.d.polygon([(x * S, y * S) for x, y in pts], fill=c + (255,))
    def wheel(s, x, y, r, c=BLACK): s.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S - 1, (y + r) * S - 1], fill=c + (255,))
    def save(s, name): s.im.resize(s.size, Image.LANCZOS).save(os.path.join(OUT, name))


# engine, chimney to the left like the game's own; rail at y 98 as theirs
p = Pic(284, 100); g = 98
p.box(74, 26, 90, 40, DARK, 3, (1, 1, 0, 0)); p.box(71, 24, 93, 29, DARK, 2)                        # chimney with its lip
p.box(103, 29, 133, 38, DEEP, 4.5); p.box(142, 30, 154, 40, BLUE, 5, (1, 1, 0, 0))                  # feedwater heater, dome
p.box(48, 36, 238, 67, DEEP, 12); p.box(48, 36, 238, 55, BLUE, 12, (1, 1, 0, 0)); p.box(48, 36, 62, 67, ORANGE, 12, (1, 0, 0, 1)); p.box(66, 33, 96, 58, DARK, 3)   # boiler, orange front, smoke deflector
p.box(191, 24, 238, 67, BLUE, 8, (1, 1, 0, 0)); p.box(48, 57, 238, 60, ORANGE); p.box(191, 60, 238, 67, DEEP, 8, (0, 0, 1, 0)); p.box(199, 32, 229, 50, GLASS, 4)   # closed cab, waistline, window
for x in (62, 88): p.wheel(x, g - 10, 10)
for x in (124, 158, 192): p.wheel(x, g - 16, 16)
p.box(118, g - 19, 198, g - 13, STEEL, 3); p.save('5AT_icon_engine.png')

p = Pic(284, 100)
p.box(62, 28, 222, 67, DEEP, 8); p.box(62, 28, 222, 55, BLUE, 8, (1, 1, 0, 0)); p.poly([(205, 24), (224, 24), (224, 42), (212, 28)], (0, 0, 0)) if 0 else None
p.box(62, 57, 222, 60, ORANGE); p.box(76, 22, 104, 29, DARK, 3, (1, 1, 0, 0)); p.box(150, 22, 178, 29, DARK, 3, (1, 1, 0, 0))
for x in (80, 108, 176, 204): p.wheel(x, g - 12, 12)
p.save('5AT_icon_tender.png')

# licence badge: grey frame, pale card, LOCO over the class on the loco's own colour
p = Pic(256, 256); p.box(0, 0, 256, 256, (83, 83, 83), 22); p.box(33, 33, 223, 223, (211, 211, 211), 14); p.box(49, 116, 207, 207, (62, 116, 214), 8)
f = lambda n: ImageFont.truetype(os.path.join(os.environ['WINDIR'], 'Fonts', 'consolab.ttf'), n * S)
for t, y, n in (('LOCO', 74, 72), ('5AT', 162, 78)): p.d.text((128 * S, y * S), t, font=f(n), fill=(0, 0, 0, 255), anchor='mm')
p.save('icon.png')
