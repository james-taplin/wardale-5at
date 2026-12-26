"""Copies the finished exterior sheets into the folder the mod registers its paints from, so that it can never lag behind the painted model: python paint/ship.py PAINT_FOLDER"""
import sys, os, shutil, hashlib; H = os.path.dirname(os.path.abspath(__file__)); out = H + '/../ModData/BuiltinPaints'; new = 0
for finish in ('DVRT', 'DVRT_New', 'Null', 'Relic', 'Relic_Rusty'):
    for sheet in ('engine', 'tender'):
        for kind in ('albedo', 'metallic', 'normal'):
            a, b = f'{sys.argv[1]}/{finish}/5AT_{sheet}_{kind}.png', f'{out}/{finish}_{sheet}/5AT_{sheet}_{kind}.png'; same = os.path.exists(b) and hashlib.sha256(open(a, 'rb').read()).digest() == hashlib.sha256(open(b, 'rb').read()).digest()
            if not same: shutil.copyfile(a, b); new += 1
print('W13 paints for the mod:', new, 'of 30 sheets renewed')
