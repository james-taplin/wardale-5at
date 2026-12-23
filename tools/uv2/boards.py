"""Labelled preview boards from actual-map Blender renders (uniform resize + labels only)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(sys.argv[1])
F = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', 30); FS = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', 22)
def board(name, title, rows, cols, cells, w=800, h=450):
    im = Image.new('RGB', (cols * w, rows * h + 56), (22, 24, 28)); dr = ImageDraw.Draw(im)
    dr.text((14, 12), title, font=F, fill=(240, 236, 220))
    for i, (path, label) in enumerate(cells):
        t = Image.open(R / path).convert('RGB').resize((w, h), Image.LANCZOS)
        d = ImageDraw.Draw(t); d.rectangle((0, h - 34, w, h), fill=(0, 0, 0)); d.text((10, h - 30), label, font=FS, fill=(255, 220, 120))
        im.paste(t, ((i % cols) * w, 56 + (i // cols) * h))
    im.save(R / name, quality=90); print(name)
note = '  (Blender Cycles renders of the actual delivered PNGs on the built 0.2.12 meshes - not in-game)'
board('01_four_liveries.jpg', '5AT Wardale Liveries - UV layout 2' + note, 2, 2,
      [('WardaleService/three_quarter.png', 'Wardale Blue Service'), ('WardaleHardWorked/three_quarter.png', 'Wardale Blue Hard Worked'),
       ('DVRTMaintained/three_quarter.png', 'DVRT Black Maintained'), ('DVRTWorkhorse/three_quarter.png', 'DVRT Black Workhorse')])
board('02_before_after_exterior.jpg', 'Before (Detailed 2.0.4, layout 1) vs after (Service, layout 2)', 3, 2,
      [('before_Detailed204/close_cabside.png', 'before - cab side'), ('WardaleService/close_cabside.png', 'after - cab side'),
       ('before_Detailed204/close_gear.png', 'before - running gear (42 px/m)'), ('WardaleService/close_gear.png', 'after - running gear (189 px/m)'),
       ('before_Detailed204/macro_tender.png', 'before - tender at 0.6 m'), ('WardaleHardWorked/macro_tender.png', 'after - Hard Worked tender at 0.6 m')])
board('03_shared_cab.jpg', 'Shared cab - before vs after', 4, 2,
      [('before_Detailed204/cab_backhead.png', 'before - backhead'), ('WardaleService/cab_backhead.png', 'after - backhead'),
       ('before_Detailed204/cab_left.png', 'before - cab wall'), ('WardaleService/cab_left.png', 'after - cab wall'),
       ('before_Detailed204/cab_floor.png', 'before - floor'), ('WardaleService/cab_floor.png', 'after - steel tread-plate floor'),
       ('before_Detailed204/macro_backhead.png', 'before - backhead at 0.5 m'), ('WardaleService/macro_backhead.png', 'after - backhead at 0.5 m')])
board('04_weathering.jpg', 'Weathering details', 3, 3,
      [('WardaleHardWorked/close_smokebox.png', 'Hard Worked - smokebox'), ('WardaleHardWorked/close_cabside.png', 'Hard Worked - cab side'), ('WardaleHardWorked/rear_three_q.png', 'Hard Worked - tender'),
       ('DVRTWorkhorse/close_smokebox.png', 'Workhorse - smokebox'), ('DVRTWorkhorse/close_cabside.png', 'Workhorse - cab side'), ('DVRTWorkhorse/rear_three_q.png', 'Workhorse - tender'),
       ('DVRTMaintained/close_smokebox.png', 'Maintained - smokebox'), ('DVRTMaintained/close_gear.png', 'Maintained - running gear'), ('WardaleService/rear_three_q.png', 'Service - tender')])
