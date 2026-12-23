"""Triangle report per object / collection (excludes ground + hidden proxies).
  blender -b <file.blend> -P tri_report.py"""
import bpy

rows = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    col = ob.users_collection[0].name
    if col in ('ground', 'proxies'):
        continue
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    rows.append((t, col, ob.name))
rows.sort(reverse=True)
tot = sum(r[0] for r in rows)
bycol = {}
for t, c, n in rows:
    bycol[c] = bycol.get(c, 0) + t
print('TRI TOTAL %d in %d objects' % (tot, len(rows)))
for c, t in sorted(bycol.items(), key=lambda x: -x[1]):
    print('TRI COLL %-10s %7d' % (c, t))
for t, c, n in rows[:25]:
    print('TRI OBJ  %-32s %-10s %7d' % (n, c, t))
