"""Printed cab label plates (checkpoint 92): one atlas cell per all-caps caption.

Writes textures/cab_labels/5AT_cab_labels.png and 5AT_cab_labels.txt
(caption|x|y|w|h in pixels, top-left origin). 4 px = 1 mm on the plate face:
84 px cells are 21 mm plates with ~8 mm capitals. The builder reads the layout.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'textures' / 'cab_labels'
CAPTIONS = ['REGULATOR', 'WHISTLE', 'REVERSER', 'OIL FEED', 'ATOMISER', 'BURNER', 'BLOWER FANS',
            'INJECTOR', 'TENDER FUEL', 'LUBRICATOR', 'DYNAMO', 'COMP ON', 'DYNAMO ON', 'LUBE ON',
            'DAMPER', 'BLOWDOWN', 'CYLINDER COCKS', 'SANDER', 'BRAKE CUTOUT', 'TRAIN BRAKE',
            'INDEPENDENT BRAKE', 'BRAKE RELEASE', 'HEADLIGHTS', 'CAB LIGHT', 'BUZZER', 'WIPERS',
            'COMPRESSOR', 'MAIN', 'LIGHTS', 'AUX']
W, H, CELL_H, PAD, GAP = 2048, 512, 84, 26, 6
PLATE, BORDER, INK = (34, 37, 41), (92, 96, 98), (232, 229, 212)
FONT = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 44)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (W, H), PLATE)
    draw = ImageDraw.Draw(image)
    rows, x, y = [], GAP, GAP
    # Solid plate cell for the plate edges and the standoff pillar.
    draw.rectangle((x, y, x + 31, y + CELL_H - 1), fill=PLATE)
    rows.append(('__EDGE__', x, y, 32, CELL_H))
    x += 32 + GAP
    for caption in CAPTIONS:
        left, top, right, bottom = draw.textbbox((0, 0), caption, font=FONT)
        width = (right - left) + 2 * PAD
        if x + width + GAP > W:
            x, y = GAP, y + CELL_H + GAP
        if y + CELL_H + GAP > H:
            raise SystemExit('atlas full')
        draw.rectangle((x, y, x + width - 1, y + CELL_H - 1), fill=PLATE)
        draw.rectangle((x + 5, y + 5, x + width - 6, y + CELL_H - 6), outline=BORDER, width=3)
        draw.text((x + width / 2, y + CELL_H / 2 + 1), caption, font=FONT, fill=INK, anchor='mm')
        rows.append((caption, x, y, width, CELL_H))
        x += width + GAP
    image.save(OUT / '5AT_cab_labels.png')
    (OUT / '5AT_cab_labels.txt').write_text('\n'.join('|'.join(map(str, r)) for r in rows) + '\n')
    print(f'{len(CAPTIONS)} captions, rows used to y={y + CELL_H}')


if __name__ == '__main__':
    main()
