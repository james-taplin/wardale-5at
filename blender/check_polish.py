"""Check visible openings and surface continuity on the loaded polish model.
Run with Blender -b <blend> -P check_polish.py. Does not change saved geometry.
"""
import os
import sys
import json
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import body

checks = []
def check(name, ok, detail):
    checks.append(dict(name=name, passed=bool(ok), detail=detail))
    print(('PASS ' if ok else 'FAIL ') + name + ': ' + str(detail))

chimney = bpy.data.objects['chimney']
for side in (-1, 1):
    hit, loc, normal, face = chimney.ray_cast(Vector((0, 5.118 + side*.270, 4.05)), Vector((0, 0, -1)))
    depth = 3.914 - loc.z if hit else None
    check('open chimney throat ' + str(side), hit and depth > .5, dict(depth_m=depth))
for x in (-.27, .27):
    hit, loc, normal, face = chimney.ray_cast(Vector((x, 5.118, 4.05)), Vector((0, 0, -1)))
    check('chimney rim retained ' + str(x), hit and loc.z > 3.88, list(loc))

fittings = bpy.data.objects['boiler_fittings']
for dz, expect_hit in ((124, False), (200, True)):
    hit, loc, normal, face = fittings.ray_cast(Vector((.040, -1.9, (body.FB_TOP+dz)/1000)),
                                             Vector((0, 1, 0)), distance=.36)
    check('whistle mouth' if not expect_hit else 'whistle bell', hit == expect_hit, dict(hit=hit))

for u in (3300, 4650):
    eps = .01
    left = (body.r_barrel(u)-body.r_barrel(u-eps))/eps
    right = (body.r_barrel(u+eps)-body.r_barrel(u))/eps
    check('boiler tangent at ' + str(u), abs(left-right) < .00002, dict(left=left, right=right))
for points, name, fn in ((body.TOP, 'nose crown', body.z_top), (body.BOT, 'skirt bottom', body.z_bot)):
    max_jump = 0
    for u, value in points[1:-1]:
        eps = .001
        left = (fn(u)-fn(u-eps))/eps
        right = (fn(u+eps)-fn(u))/eps
        max_jump = max(max_jump, abs(left-right))
    check(name + ' tangent continuity', max_jump < .001, dict(max_slope_jump=max_jump))

fairing=bpy.data.objects['fairing_valance']
for sx in (-1,1):
    for u,z in ((6.1,1.37),(6.26,.955)):
        hit,loc,normal,face=fairing.ray_cast(Vector((sx*1.6,u,z)),Vector((-sx,0,0)))
        check('recessed front step '+str((sx,u)),hit and abs(loc.x)<1.10,dict(hit=hit,back_x_m=loc.x))
hit,loc,normal,face=fairing.ray_cast(Vector((0,7.2,1.65)),Vector((0,-1,0)))
check('open well under smokebox',hit and loc.y<6.20,dict(back_y_m=loc.y))
check('high smokebox lamp',bpy.data.objects['lamp_F_smokebox_white'].location.z>3.15,'lamp centre above 3.15m')

import kin
positions=[kin.crosshead_s(i*2*kin.pi/144)+kin.G['K'] for i in range(145)]
offset=kin.G['cylinder_offset']
rear=min(positions)-60-(3830+offset)
front=4905+offset-(max(positions)+60)
check('piston stays inside barrel through full stroke',min(rear,front)>40,dict(rear_margin_mm=rear,front_margin_mm=front))

path = os.path.join(os.path.dirname(bpy.data.filepath), 'polish_checks.json')
with open(path, 'w') as out:
    json.dump(checks, out, indent=2)
if not all(c['passed'] for c in checks):
    raise RuntimeError('Polish checks failed; inspect ' + path)
