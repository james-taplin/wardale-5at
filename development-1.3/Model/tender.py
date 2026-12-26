"""Tender: the handrails of the front ladder. In 1.2 they rose above the roof, bent over and stopped in the air; now they come down to the roof like the hoops of the rear ladders."""
from forge import *; import forge
from frame import ringed, xy
BODY = 'PROTO5AT_tender_template/Model/5AT/tender/tender_body'; X, ROOF, FLOOR = -.3755, 3.736, 1.405
BARE = ('uv', (.92993, .92651))     # bright steel in every paint; the sheet beside the ladder belongs to other places, and body colour from there made a rail half blue


def hoops():
    p = Part()
    for z in (-6.3075, -5.8475):
        p.always(tube([(X, FLOOR, z), (X, 4.0, z), (X - .30, 4.0, z), (X - .30, ROOF - .01, z)], .0165, seg(14, 6), bend=.1499), None, 40, BARE)
        for x, y in ((X - .30, ROOF), (X, FLOOR)): M = frame((x, y, z), (0, 1, 0)); p.add(lathe([(.0165, -.004), (.040, -.004), (.040, .007), (.022, .010), (.020, .022)], seg(18, 8)), M, 32, BARE, only=1); ringed(p, M @ xy(.007), .031, 4, .010)
    return p


def edits(): return {BODY: ([((.355, 1.49, -6.330), (.545, 4.01, -6.285)), ((.355, 1.49, -5.870), (.545, 4.01, -5.825))], {0: hoops()})}, {}
