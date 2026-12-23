"""Composite the ortho side render under the drawing (drawing lines in red)."""
import sys, numpy as np
from PIL import Image
draw = Image.open(sys.argv[1]).convert('RGB').crop((0, 90, 1720, 665))
ren = Image.open(sys.argv[2]).convert('RGBA')
assert ren.size == draw.size, (ren.size, draw.size)
bg = Image.new('RGBA', draw.size, (255, 255, 255, 255))
bg.alpha_composite(ren)
out = np.asarray(bg.convert('RGB')).astype(float)
d = np.asarray(draw).astype(float).mean(2)
mask = d < 140
out[mask] = [220, 0, 0]
img = Image.fromarray(out.astype('uint8'))
img.save(sys.argv[3])
